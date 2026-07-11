"""OCR engine abstraction. Tesseract is the Phase 1 default (lightest, most
reliable Docker footprint, no GPU dependency). PaddleOCR/EasyOCR can be added
later as alternate `OCREngine` implementations selected via `OCR_ENGINE`
without touching the dispatch/consumer code.
"""
from abc import ABC, abstractmethod

from PIL import Image


class OCREngine(ABC):
    @abstractmethod
    def ocr_image(self, image: Image.Image) -> tuple[str, float]:
        """Returns (extracted_text, confidence in [0, 1])."""
        raise NotImplementedError


class TesseractEngine(OCREngine):
    def ocr_image(self, image: Image.Image) -> tuple[str, float]:
        import pytesseract
        from pytesseract import Output

        # image_to_string preserves reading order/paragraph breaks via
        # Tesseract's own page segmentation (default PSM 3: fully automatic).
        text = pytesseract.image_to_string(image)

        data = pytesseract.image_to_data(image, output_type=Output.DICT)
        confidences = [int(c) for c in data["conf"] if str(c).lstrip("-").isdigit() and int(c) >= 0]
        avg_confidence = (sum(confidences) / len(confidences) / 100.0) if confidences else 0.0

        return text.strip(), round(avg_confidence, 4)


def get_ocr_engine() -> OCREngine:
    from shared.config import get_settings

    engine_name = get_settings().ocr_engine.lower()
    if engine_name == "tesseract":
        return TesseractEngine()
    raise ValueError(f"unsupported OCR_ENGINE={engine_name!r} (only 'tesseract' is available in Phase 1)")
