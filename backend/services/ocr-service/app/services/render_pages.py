"""Turns the original source file into a list of per-page PIL images ready
for OCR. Plain images are a single 'page'; PDFs get each page rasterized."""
import io

import fitz  # PyMuPDF
from PIL import Image

RENDER_DPI = 300  # good OCR accuracy/speed tradeoff for typical scanned docs

IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/tiff"}


def render_pages(mime_type: str, data: bytes) -> list[Image.Image]:
    if mime_type in IMAGE_MIME_TYPES:
        return [Image.open(io.BytesIO(data)).convert("RGB")]

    if mime_type == "application/pdf":
        images = []
        doc = fitz.open(stream=data, filetype="pdf")
        try:
            zoom = RENDER_DPI / 72
            matrix = fitz.Matrix(zoom, zoom)
            for page in doc:
                pix = page.get_pixmap(matrix=matrix)
                images.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))
        finally:
            doc.close()
        return images

    raise ValueError(f"OCR worker cannot render pages for mime_type={mime_type!r}")
