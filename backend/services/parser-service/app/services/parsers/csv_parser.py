import io
import uuid

import pandas as pd

from shared.schemas import ParsedDocument, ParsedTable


def parse_csv(document_id: uuid.UUID, filename: str, data: bytes) -> ParsedDocument:
    df = pd.read_csv(io.BytesIO(data), dtype=str, keep_default_na=False)

    rows = [list(df.columns)] + df.astype(str).values.tolist()
    text = "\n".join(", ".join(row) for row in rows)

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text=text,
        tables=[ParsedTable(index=0, rows=rows)],
        images=[],
        pages=1,
        requires_ocr=False,
        parser="pandas",
    )
