import io
import uuid

import openpyxl

from shared.schemas import ParsedDocument, ParsedTable


def parse_xlsx(document_id: uuid.UUID, filename: str, data: bytes) -> ParsedDocument:
    workbook = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)

    tables: list[ParsedTable] = []
    text_parts: list[str] = []

    for sheet_index, sheet_name in enumerate(workbook.sheetnames):
        sheet = workbook[sheet_name]
        rows: list[list[str]] = []
        for row in sheet.iter_rows(values_only=True):
            str_row = ["" if cell is None else str(cell) for cell in row]
            rows.append(str_row)
            text_parts.append(" ".join(c for c in str_row if c))

        tables.append(ParsedTable(page=sheet_index + 1, index=0, rows=rows))

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text="\n".join(text_parts),
        tables=tables,
        images=[],
        pages=len(workbook.sheetnames),
        requires_ocr=False,
        parser="openpyxl",
    )
