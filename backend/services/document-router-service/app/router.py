import datetime
import io
import json
import logging
import math
import os
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import langdetect
import magic
import pdfplumber
import pytesseract
import yaml
from docx import Document
from openpyxl import load_workbook
from PIL import Image

from shared.schemas.routing import (
    ComplexityScore,
    DocumentAnalysis,
    FileMetadata,
    KeywordMatch,
    RoutingResult,
)

logger = logging.getLogger(__name__)

class DocumentRouterEngine:
    def __init__(self, config_path: str):
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
        self.categories = self.config.get("categories", {})
        self.pipelines = self.config.get("pipelines", {})
        self.confidence_threshold = self.config.get("confidence_threshold", 90)

    def route_document(self, doc_id: uuid.UUID, file_path: str, filename: str) -> RoutingResult:
        logger.info(f"Routing document {doc_id} ({filename})")
        
        # Stage 1
        file_metadata = self._analyze_file(file_path, filename)
        
        # Stage 2
        content_sample, analysis = self._sample_content(file_path, file_metadata)
        
        # Stage 3
        doc_type, confidence, matched_keywords = self._classify(content_sample, filename, analysis)
        
        # Stage 4
        requires_llm = confidence < self.confidence_threshold
        classification_method = "rule_based"
        recommended_pipeline = self.pipelines.get(doc_type, "default_pipeline")
        
        complexity = self._calculate_complexity(file_metadata, analysis)
        
        result = RoutingResult(
            document_id=doc_id,
            document_type=doc_type,
            confidence=confidence,
            classification_method=classification_method,
            requires_llm_classification=requires_llm,
            matched_keywords=matched_keywords,
            recommended_pipeline=recommended_pipeline,
            file=file_metadata,
            analysis=analysis,
            complexity=complexity,
            routed_at=datetime.datetime.utcnow(),
        )
        return result

    def _analyze_file(self, file_path: str, filename: str) -> FileMetadata:
        stat = os.stat(file_path)
        size_mb = stat.st_size / (1024 * 1024)
        ext = os.path.splitext(filename)[1].lower()
        mime_type = magic.from_file(file_path, mime=True)
        
        page_count = None
        page_count_estimated = False
        encrypted = False
        creation_date = None
        modification_date = None

        try:
            if mime_type == "application/pdf":
                doc = fitz.open(file_path)
                page_count = doc.page_count
                encrypted = doc.is_encrypted
                creation_date = doc.metadata.get("creationDate")
                modification_date = doc.metadata.get("modDate")
                doc.close()
            elif ext == ".docx" or mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                doc = Document(file_path)
                page_count = len(doc.paragraphs) // 30  # Rough estimate
                page_count = max(1, page_count)
                page_count_estimated = True
                creation_date = str(doc.core_properties.created) if doc.core_properties.created else None
                modification_date = str(doc.core_properties.modified) if doc.core_properties.modified else None
            elif ext in [".xlsx", ".xls"] or mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
                wb = load_workbook(file_path, read_only=True)
                page_count = len(wb.sheetnames)  # Treat sheets as pages
            elif mime_type.startswith("image/"):
                page_count = 1
        except Exception as e:
            logger.warning(f"Error extracting deep metadata for {file_path}: {e}")

        # Fallback to filesystem times
        if not creation_date:
            creation_date = datetime.datetime.fromtimestamp(stat.st_ctime).isoformat()
        if not modification_date:
            modification_date = datetime.datetime.fromtimestamp(stat.st_mtime).isoformat()

        return FileMetadata(
            extension=ext,
            mime_type=mime_type,
            size_mb=round(size_mb, 2),
            page_count=page_count,
            page_count_estimated=page_count_estimated,
            encrypted=encrypted,
            creation_date=str(creation_date),
            modification_date=str(modification_date)
        )

    def _sample_content(self, file_path: str, file_metadata: FileMetadata) -> Tuple[str, DocumentAnalysis]:
        content_sample = ""
        scanned = False
        ocr_required = False
        contains_tables = False
        contains_images = False
        contains_vector_graphics = False
        table_density = 0.0
        drawing_density = 0.0
        language = "en"
        content_sample_source = "none"

        pages_to_sample = 2

        if file_metadata.mime_type == "application/pdf" and not file_metadata.encrypted:
            doc = fitz.open(file_path)
            total_drawings = 0
            
            sampled_pages = min(pages_to_sample, doc.page_count)
            for i in range(sampled_pages):
                page = doc[i]
                
                # Check images and vectors
                img_list = page.get_images()
                if len(img_list) > 0:
                    contains_images = True
                    
                drawings = page.get_drawings()
                if len(drawings) > 0:
                    contains_vector_graphics = True
                    total_drawings += len(drawings)
                
                text = page.get_text()
                # Heuristic for scanned: very few chars but contains large images covering page
                if len(text.strip()) < 50 and len(img_list) > 0:
                    scanned = True
                    ocr_required = True
                    content_sample_source = "ocr"
                    # Run OCR on the rendered page
                    pix = page.get_pixmap(dpi=150)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_text = pytesseract.image_to_string(img)
                    content_sample += ocr_text + "\n"
                else:
                    content_sample_source = "text_layer"
                    content_sample += text + "\n"
            
            doc.close()
            
            if sampled_pages > 0:
                drawing_density = round(total_drawings / sampled_pages, 2)
            else:
                drawing_density = 0.0
            
            # Check for tables using pdfplumber on sample pages
            try:
                with pdfplumber.open(file_path) as pdoc:
                    table_count = 0
                    for i in range(min(pages_to_sample, len(pdoc.pages))):
                        tables = pdoc.pages[i].find_tables()
                        if tables:
                            contains_tables = True
                            table_count += len(tables)
                    table_density = round(table_count / min(pages_to_sample, len(pdoc.pages)), 2)
            except Exception as e:
                logger.warning(f"Error checking tables: {e}")

        elif file_metadata.mime_type.startswith("image/"):
            scanned = True
            ocr_required = True
            content_sample_source = "ocr"
            try:
                img = Image.open(file_path)
                content_sample = pytesseract.image_to_string(img)
            except Exception as e:
                logger.warning(f"OCR failed for image {file_path}: {e}")
        
        elif file_metadata.extension in [".docx", ".txt"]:
            content_sample_source = "text_layer"
            if file_metadata.extension == ".docx":
                try:
                    doc = Document(file_path)
                    content_sample = "\n".join([p.text for p in doc.paragraphs[:100]])
                except:
                    pass
            else:
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content_sample = f.read(4000)
                except:
                    pass

        # Language detection
        if len(content_sample.strip()) > 10:
            try:
                language = langdetect.detect(content_sample)
            except:
                pass

        analysis = DocumentAnalysis(
            scanned=scanned,
            ocr_required=ocr_required,
            contains_tables=contains_tables,
            contains_images=contains_images,
            contains_vector_graphics=contains_vector_graphics,
            table_density=table_density,
            drawing_density=drawing_density,
            language=language,
            content_sample_source=content_sample_source
        )
        return content_sample, analysis

    def _classify(self, content: str, filename: str, analysis: DocumentAnalysis) -> Tuple[str, float, List[KeywordMatch]]:
        content_lower = content.lower()
        filename_lower = filename.lower()
        
        scores = {cat: 0 for cat in self.categories.keys()}
        matched = {cat: [] for cat in self.categories.keys()}
        
        for cat, data in self.categories.items():
            keywords = data.get("keywords", {})
            for kw, weight in keywords.items():
                kw_lower = kw.lower()
                
                # Count in filename (extra weight)
                fn_count = filename_lower.count(kw_lower)
                
                # Count in content
                content_count = len(re.findall(r'\b' + re.escape(kw_lower) + r'\b', content_lower))
                
                total_count = fn_count + content_count
                if total_count > 0:
                    points = (fn_count * weight * 2) + (content_count * weight)
                    scores[cat] += points
                    matched[cat].append(KeywordMatch(keyword=kw, weight=weight, count=total_count))
        
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        top_cat = sorted_scores[0][0]
        top_score = sorted_scores[0][1]
        
        if top_score == 0:
            return "Unknown", 0.0, []
        
        if len(sorted_scores) > 1:
            second_score = sorted_scores[1][1]
        else:
            second_score = 0
            
        # P&ID Heuristic Override:
        # If it contains high drawing density and isn't explicitly named manual/report
        is_explicit = "manual" in filename_lower or "report" in filename_lower
        if analysis.contains_vector_graphics and analysis.drawing_density > 50.0 and not is_explicit:
            if top_score < 20 or top_cat != "P&ID":  
                # Override rule
                return "P&ID", 95.0, [KeywordMatch(keyword="heuristic:high_drawing_density", weight=10, count=1)]
            
        # Margin-based confidence: difference between top and second divided by top (scale to 100)
        margin = (top_score - second_score) / top_score if top_score > 0 else 0
        confidence = min(100.0, round(margin * 100 + (top_score / 10), 2)) # slight bump for absolute score
        
        # Ensure max 100
        confidence = min(100.0, max(0.0, confidence))
        
        return top_cat, confidence, matched[top_cat]

    def _calculate_complexity(self, file_metadata: FileMetadata, analysis: DocumentAnalysis) -> ComplexityScore:
        score = 0
        
        pages = file_metadata.page_count or 1
        if pages > 50:
            score += 30
        elif pages > 10:
            score += 15
            
        if analysis.ocr_required:
            score += 30
            
        if analysis.contains_tables:
            score += min(20, int(analysis.table_density * 10))
            
        if analysis.contains_vector_graphics:
            score += min(20, int(analysis.drawing_density * 5))
            
        score = min(100, score)
        
        if score > 80:
            level = "Very High"
        elif score > 60:
            level = "High"
        elif score > 30:
            level = "Medium"
        else:
            level = "Low"
            
        return ComplexityScore(
            score=score,
            level=level,
            formula_version="v1"
        )
