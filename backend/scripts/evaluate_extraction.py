import os
import json
import uuid
import sys
from pathlib import Path

# Add extraction service directory to path
backend_dir = Path(__file__).parent.parent
extraction_dir = backend_dir / "services" / "extraction-service"
sys.path.append(str(backend_dir))
sys.path.append(str(extraction_dir))

from app.services.extractor import ExtractorEngine
from shared.schemas.routing import RoutingResult, FileMetadata, DocumentAnalysis, ComplexityScore

def evaluate_extraction(corpus_dir: str):
    print(f"Evaluating Extraction Engine on corpus: {corpus_dir}")
    
    extractor = ExtractorEngine()
    total_docs = 0
    escalated_pages = 0
    total_pages = 0
    validation_failures = 0
    
    for filename in os.listdir(corpus_dir):
        if not filename.endswith(".pdf"):
            continue
            
        file_path = os.path.join(corpus_dir, filename)
        ground_truth_path = os.path.join(corpus_dir, filename.replace(".pdf", "_structured.json"))
        
        # We need mock routing flags. In reality we'd pull from DB, but for evaluation we construct a mock.
        # We'll determine document type via ground truth or filename heuristics for the test
        doc_type = "Equipment Manual"
        if "incident" in filename.lower(): doc_type = "Incident Report"
        elif "inspection" in filename.lower(): doc_type = "Inspection Report"
        elif "vendor" in filename.lower() or "invoice" in filename.lower(): doc_type = "Vendor Document"
        
        # Simplified routing mock
        routing = RoutingResult(
            document_id=uuid.uuid4(),
            document_type=doc_type,
            confidence=95.0,
            classification_method="mock",
            requires_llm_classification=False,
            recommended_pipeline="mock_pipeline",
            file=FileMetadata(extension="pdf", mime_type="application/pdf", size_mb=1.0, page_count=1),
            analysis=DocumentAnalysis(
                scanned=True,
                ocr_required=True, # force OCR for testing escalation
                contains_tables=True,
                contains_images=False,
                contains_vector_graphics=False,
                table_density=2.0,
                drawing_density=0.0,
                language="en",
                content_sample_source="text_layer"
            ),
            complexity=ComplexityScore(score=10, level="low", formula_version="1.0")
        )
        
        print(f"\nProcessing: {filename} ({doc_type})")
        try:
            result = extractor.extract(file_path, routing)
            total_docs += 1
            
            # Print Escalation Metrics
            pages = len(result.text.split("\n")) # very rough approx for printing
            total_pages += pages
            
            if result.ocr_escalations:
                print(f"  [!] OCR Escalations Triggered:")
                for esc in result.ocr_escalations:
                    print(f"      Page {esc.page} -> {esc.escalated_to} ({esc.reason})")
                    escalated_pages += 1
            else:
                print("  [✓] Processed strictly with base OCR/Text")
                
            # Print Validation Flags
            if result.validation_flags.line_item_sum_mismatch:
                print(f"  [X] Validation Failed: Line Item Sum Mismatch!")
                validation_failures += 1
                
            # Entity matching if ground truth exists
            if os.path.exists(ground_truth_path):
                with open(ground_truth_path, 'r') as f:
                    ground_truth = json.load(f)
                    gt_entities = ground_truth.get("entities", [])
                    print(f"  Entities Found: {len(result.entities)} / Ground Truth: {len(gt_entities)}")
                    
        except Exception as e:
            print(f"  [ERROR] {e}")

    print("\n" + "="*40)
    print("EVALUATION SUMMARY")
    print(f"Documents Processed: {total_docs}")
    if total_docs > 0:
        print(f"OCR Escalation Rate: {escalated_pages} pages escalated")
        print(f"Validation Failures: {validation_failures}")
        
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=str, default="../../synthetic_corpus")
    args = parser.parse_args()
    
    evaluate_extraction(args.corpus)
