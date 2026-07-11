"""Structural CAD parsing for DXF (the only CAD format with a reliable
open-source parser — DWG is proprietary and only stored, not parsed, per the
ingestion service's `parseable` flag)."""
import io
import uuid
from collections import Counter

import ezdxf

from shared.schemas import ParsedDocument, ParsedTable


def parse_dxf(document_id: uuid.UUID, filename: str, data: bytes) -> ParsedDocument:
    doc = ezdxf.read(io.StringIO(data.decode("utf-8", errors="replace")))
    msp = doc.modelspace()

    text_parts: list[str] = []
    entity_counts: Counter[str] = Counter()
    layers = sorted({layer.dxf.name for layer in doc.layers})

    for entity in msp:
        entity_counts[entity.dxftype()] += 1
        if entity.dxftype() in ("TEXT", "MTEXT"):
            content = entity.dxf.text if entity.dxftype() == "TEXT" else entity.text
            if content:
                text_parts.append(content)

    summary_rows = [["Entity Type", "Count"]] + [[k, str(v)] for k, v in entity_counts.most_common()]
    layer_row = ["Layers", ", ".join(layers)]

    text = "\n".join(text_parts) or "(DXF drawing with no embedded text annotations)"

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text=text,
        tables=[ParsedTable(index=0, rows=summary_rows), ParsedTable(index=1, rows=[["Metadata", ""], layer_row])],
        images=[],
        pages=1,
        requires_ocr=False,
        parser="ezdxf",
    )
