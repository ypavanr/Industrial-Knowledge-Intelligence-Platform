from PIL import Image, ImageDraw, ImageFont


def _make_text_image(text: str) -> Image.Image:
    img = Image.new("RGB", (800, 150), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    draw.text((20, 40), text, fill="black", font=font)
    return img


def test_tesseract_engine_extracts_expected_text():
    from app.services.ocr_engine import TesseractEngine

    image = _make_text_image("Motor RM-05 vibration alert")
    text, confidence = TesseractEngine().ocr_image(image)

    assert "RM-05" in text or "RM-O5" in text  # tolerate OCR near-misses on similar glyphs
    assert 0.0 <= confidence <= 1.0
    assert confidence > 0.3


def test_get_ocr_engine_returns_tesseract_by_default(monkeypatch):
    monkeypatch.setenv("OCR_ENGINE", "tesseract")
    from shared.config import get_settings

    get_settings.cache_clear()
    from app.services.ocr_engine import TesseractEngine, get_ocr_engine

    assert isinstance(get_ocr_engine(), TesseractEngine)
    get_settings.cache_clear()


def test_get_ocr_engine_rejects_unsupported_engine(monkeypatch):
    monkeypatch.setenv("OCR_ENGINE", "paddleocr")
    from shared.config import get_settings

    get_settings.cache_clear()
    from app.services.ocr_engine import get_ocr_engine

    try:
        import pytest

        with pytest.raises(ValueError):
            get_ocr_engine()
    finally:
        get_settings.cache_clear()
