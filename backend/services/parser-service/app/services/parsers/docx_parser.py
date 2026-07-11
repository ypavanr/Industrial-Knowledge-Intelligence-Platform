import io
import uuid

import docx

from shared.schemas import ParsedDocument, ParsedHeading, ParsedImage, ParsedTable

_HEADING_STYLES = {f"Heading {i}": i for i in range(1, 10)}
_HEADING_STYLES.update({f"Heading{i}": i for i in range(1, 10)})


def parse_docx(document_id: uuid.UUID, filename: str, data: bytes) -> ParsedDocument:
    document = docx.Document(io.BytesIO(data))

    text_parts: list[str] = []
    hierarchy: list[ParsedHeading] = []
    for para in document.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
        level = _HEADING_STYLES.get(para.style.name if para.style else "")
        if level is not None and para.text.strip():
            hierarchy.append(ParsedHeading(level=level, text=para.text))

    tables: list[ParsedTable] = []
    for tbl_index, table in enumerate(document.tables):
        rows = [[cell.text for cell in row.cells] for row in table.rows]
        tables.append(ParsedTable(index=tbl_index, rows=rows))

    images = [ParsedImage(index=i) for i, rel in enumerate(document.part.rels.values()) if "image" in rel.reltype]

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text="\n".join(text_parts),
        tables=tables,
        images=images,
        pages=1,  # DOCX has no fixed page concept without a rendering engine
        requires_ocr=False,
        hierarchy=hierarchy,
        parser="python-docx",
    )
