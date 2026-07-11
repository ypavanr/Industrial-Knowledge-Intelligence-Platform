"""PDF parsing: PyMuPDF first (fast, handles most real-world PDFs), falling
back to pdfplumber if PyMuPDF fails to open the file at all. Either way, if
extracted text is too sparse to be useful, we flag requires_ocr so the OCR
worker (Step 3) picks it up instead of shipping empty/garbage text forward.
"""
import fitz  # PyMuPDF

from shared.schemas import ParsedDocument, ParsedHeading, ParsedImage, ParsedPageText, ParsedTable

# Below this many non-whitespace characters per page (on average), treat the
# PDF as scanned/image-only rather than trust the sparse extracted text.
MIN_CHARS_PER_PAGE = 20


def parse_pdf(document_id, filename: str, data: bytes) -> ParsedDocument:
    try:
        return _parse_with_pymupdf(document_id, filename, data)
    except Exception:
        return _parse_with_pdfplumber(document_id, filename, data)


def _parse_with_pymupdf(document_id, filename: str, data: bytes) -> ParsedDocument:
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        page_texts: list[ParsedPageText] = []
        tables: list[ParsedTable] = []
        images: list[ParsedImage] = []
        full_text_parts: list[str] = []

        for page_index, page in enumerate(doc):
            page_num = page_index + 1
            text = page.get_text("text")
            page_texts.append(ParsedPageText(page=page_num, text=text))
            full_text_parts.append(text)

            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                try:
                    base_image = doc.extract_image(xref)
                    images.append(
                        ParsedImage(
                            page=page_num,
                            index=img_index,
                            width=base_image.get("width"),
                            height=base_image.get("height"),
                            format=base_image.get("ext"),
                        )
                    )
                except Exception:
                    continue

            for tbl_index, tbl in enumerate(page.find_tables().tables):
                try:
                    tables.append(ParsedTable(page=page_num, index=tbl_index, rows=tbl.extract()))
                except Exception:
                    continue

        full_text = "\n".join(full_text_parts)
        hierarchy = [
            ParsedHeading(level=entry[0], text=entry[1], page=entry[2])
            for entry in doc.get_toc()
        ]

        requires_ocr = (len(full_text.strip()) / max(len(doc), 1)) < MIN_CHARS_PER_PAGE

        return ParsedDocument(
            document_id=document_id,
            filename=filename,
            text=full_text,
            tables=tables,
            images=images,
            pages=len(doc),
            requires_ocr=requires_ocr,
            page_texts=page_texts,
            hierarchy=hierarchy,
            parser="pymupdf",
        )
    finally:
        doc.close()


def _parse_with_pdfplumber(document_id, filename: str, data: bytes) -> ParsedDocument:
    import io

    import pdfplumber

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        page_texts = []
        tables = []
        full_text_parts = []

        for page_index, page in enumerate(pdf.pages):
            page_num = page_index + 1
            text = page.extract_text() or ""
            page_texts.append(ParsedPageText(page=page_num, text=text))
            full_text_parts.append(text)

            for tbl_index, tbl in enumerate(page.extract_tables()):
                tables.append(ParsedTable(page=page_num, index=tbl_index, rows=[[c or "" for c in row] for row in tbl]))

        full_text = "\n".join(full_text_parts)
        requires_ocr = (len(full_text.strip()) / max(len(pdf.pages), 1)) < MIN_CHARS_PER_PAGE

        return ParsedDocument(
            document_id=document_id,
            filename=filename,
            text=full_text,
            tables=tables,
            images=[],
            pages=len(pdf.pages),
            requires_ocr=requires_ocr,
            page_texts=page_texts,
            hierarchy=[],
            parser="pdfplumber",
        )
