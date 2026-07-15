import re
import fitz
import pytesseract
from PIL import Image
import torch
import io
import json

from transformers import AutoModelForObjectDetection, TableTransformerForObjectDetection
from rapidocr_onnxruntime import RapidOCR
from gliner import GLiNER

from shared.logging import get_logger
from shared.schemas.routing import RoutingResult
from shared.schemas.extraction import (
    ExtractionData,
    OCREscalation,
    TableOutput,
    EntityOutput,
    ValidationFlags,
)

logger = get_logger(__name__)

# Document Type -> GLiNER labels mapping
LABEL_MAP = {
    "Equipment Manual": ["equipment tag", "part number", "manufacturer", "revision number", "date", "specification value"],
    "Inspection Report": ["inspector name", "equipment tag", "date", "finding", "severity", "corrective action"],
    "Incident Report": ["root cause", "corrective action", "equipment tag", "regulatory reference", "date", "personnel", "severity"],
    "Vendor Document": ["vendor name", "PO number", "invoice number", "line item description", "amount", "date"],
    "Work Order": ["work order number", "technician", "equipment tag", "date", "failure type", "completion status"],
    "Safety Document": ["hazard type", "ppe requirement", "equipment tag", "procedure step reference"],
    "Agreement": ["party name", "effective date", "contract term", "sla metric"],
    "Training": ["training", "question", "answer", "guide"],
}

class ExtractorEngine:
    def __init__(self):
        # We load lightweight models here. TrOCR and TableTransformer are heavy, so we might want to load them lazily,
        # but for this script we will load them.
        self.gliner_model = GLiNER.from_pretrained("urchade/gliner_small")
        self.rapid_ocr = RapidOCR()
        
        # Table Transformer (heavy, approx 110MB)
        self.table_model = TableTransformerForObjectDetection.from_pretrained("microsoft/table-transformer-detection")
        
        # TrOCR (Very heavy, we load lazily)
        self.trocr_processor = None
        self.trocr_model = None
        
        self.ocr_threshold = 85.0

    def _load_trocr(self):
        if self.trocr_model is None:
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel
            self.trocr_processor = TrOCRProcessor.from_pretrained("microsoft/trocr-base-handwritten")
            self.trocr_model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-handwritten")
    
    def extract(self, file_path: str, routing: RoutingResult) -> ExtractionData:
        # 1. Check if we should even process this (e.g. P&ID is a separate track)
        if routing.document_type == "P&ID" or routing.analysis.drawing_density > 50:
            logger.info("Skipping text extraction for P&ID / High Drawing Density")
            return ExtractionData(text="", ocr_used=False)
            
        doc = fitz.open(file_path)
        
        extracted_text = []
        ocr_used = False
        ocr_engine_used = None
        escalations = []
        low_conf_pages = []
        
        # Phase 1: Text & OCR
        for page_num in range(len(doc)):
            page = doc[page_num]
            if not routing.analysis.ocr_required:
                text = page.get_text()
                extracted_text.append(text)
                continue
                
            # OCR is required
            ocr_used = True
            pix = page.get_pixmap(dpi=300)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            
            # Step 1: Tesseract
            ocr_engine_used = "tesseract"
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            
            text_parts = []
            confidences = []
            for i, conf in enumerate(data["conf"]):
                if int(conf) > -1:
                    text_parts.append(data["text"][i])
                    confidences.append(float(conf))
                    
            avg_conf = sum(confidences) / len(confidences) if confidences else 0
            page_text = " ".join(text_parts)
            
            # Step 2: Escalation to RapidOCR
            if avg_conf < self.ocr_threshold:
                escalations.append(OCREscalation(page=page_num+1, escalated_to="rapidocr", reason=f"confidence {avg_conf:.1f} < threshold {self.ocr_threshold}"))
                res, _ = self.rapid_ocr(pix.tobytes("png"))
                
                rapid_text = []
                rapid_confs = []
                if res:
                    for line in res:
                        rapid_text.append(line[1])
                        rapid_confs.append(float(line[2]) * 100) # RapidOCR returns 0-1
                
                avg_conf = sum(rapid_confs) / len(rapid_confs) if rapid_confs else 0
                page_text = "\n".join(rapid_text)
                ocr_engine_used = "rapidocr"
                
                # Step 3: Escalation to TrOCR (for handwritten)
                if avg_conf < self.ocr_threshold and routing.document_type in ["Inspection Report", "Work Order"]:
                    escalations.append(OCREscalation(page=page_num+1, escalated_to="trocr", reason=f"confidence {avg_conf:.1f} < threshold {self.ocr_threshold} & handwritten plausible"))
                    self._load_trocr()
                    pixel_values = self.trocr_processor(img, return_tensors="pt").pixel_values
                    generated_ids = self.trocr_model.generate(pixel_values)
                    page_text = self.trocr_processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
                    # We don't have a direct confidence from generate without logits, so we just accept it
                    ocr_engine_used = "trocr"
                    # We will still flag it if it's very messy
                    if not page_text.strip():
                        low_conf_pages.append(page_num + 1)
                elif avg_conf < self.ocr_threshold:
                    low_conf_pages.append(page_num + 1)
            
            extracted_text.append(page_text)
            
        full_text = "\n".join(extracted_text)
        
        # Phase 2: Tables
        tables = []
        if routing.analysis.contains_tables and routing.analysis.table_density > 0:
            # We don't have a perfect page-by-page mapping of tables from routing in this simplified model,
            # so we will just run Table Transformer on the first 3 pages if it contains tables.
            for page_num in range(min(len(doc), 3)):
                page = doc[page_num]
                pix = page.get_pixmap()
                img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                
                # We use huggingface pipeline or manual
                # Simplified representation of Table Transformer usage
                from torchvision import transforms
                transform = transforms.Compose([
                    transforms.Resize(800),
                    transforms.ToTensor(),
                    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
                ])
                pixel_values = transform(img).unsqueeze(0)
                with torch.no_grad():
                    outputs = self.table_model(pixel_values)
                
                # Thresholding
                probas = outputs.logits.softmax(-1)[0, :, :-1]
                keep = probas.max(-1).values > 0.9
                
                if keep.any():
                    tables.append(TableOutput(
                        page=page_num+1,
                        tool="table_transformer",
                        rows=int(keep.sum().item()), # highly simplified
                        columns=0,
                        structure=[]
                    ))

        # Phase 3: Entities
        entities = []
        labels = LABEL_MAP.get(routing.document_type, [])
        
        # Regex pass first
        # Simple date regex
        date_matches = re.finditer(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{2}/\d{2}/\d{4}\b", full_text)
        for m in date_matches:
            entities.append(EntityOutput(type="date", value=m.group(0), source="regex", confidence=1.0))
            
        if "PO number" in labels:
            po_matches = re.finditer(r"\bPO-\d{5,}\b", full_text)
            for m in po_matches:
                entities.append(EntityOutput(type="PO number", value=m.group(0), source="regex", confidence=1.0))
        
        # Equipment tags e.g. P-101A, V-205
        tag_matches = re.finditer(r"\b[A-Z]-\d{3,4}[A-Z]?\b", full_text)
        for m in tag_matches:
            entities.append(EntityOutput(type="equipment tag", value=m.group(0), source="regex", confidence=1.0))

        # GLiNER Pass (for whatever is remaining)
        # We chunk text if it's too long
        chunk_size = 1000
        text_chunks = [full_text[i:i+chunk_size] for i in range(0, len(full_text), chunk_size)]
        
        for chunk in text_chunks[:5]: # limit to first 5 chunks for performance in this MVP
            predicted = self.gliner_model.predict_entities(chunk, labels)
            for p in predicted:
                # Deduplicate against regex matches
                if not any(e.value == p["text"] for e in entities):
                    entities.append(EntityOutput(
                        type=p["label"],
                        value=p["text"],
                        source="gliner",
                        confidence=round(p["score"], 2)
                    ))
                    
        # Validation Flags
        mismatch = False
        if routing.document_type == "Vendor Document":
            amounts = [float(e.value.replace('$','').replace(',','')) for e in entities if e.type == "amount" and re.match(r"^\$?\d+(,\d{3})*(\.\d{2})?$", e.value)]
            if amounts:
                total = max(amounts)
                line_items = [a for a in amounts if a != total]
                if line_items and sum(line_items) != total:
                    mismatch = True
                    
        val_flags = ValidationFlags(
            low_confidence_pages=low_conf_pages,
            line_item_sum_mismatch=mismatch
        )

        return ExtractionData(
            text=full_text,
            ocr_used=ocr_used,
            ocr_engine=ocr_engine_used,
            ocr_escalations=escalations,
            tables=tables,
            entities=entities,
            validation_flags=val_flags
        )
