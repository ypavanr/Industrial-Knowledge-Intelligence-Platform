"""Prompting and response-parsing logic for structured metadata extraction.

The typed fields mirror the `metadata` table's fixed columns exactly, so
mapping the LLM's JSON straight onto the ORM model needs no translation
layer. Anything the model finds that doesn't fit a known field goes into
`extra` — real documents surface fields we didn't anticipate, and a rigid
schema would silently drop them.
"""
import json
import re
from dataclasses import dataclass, field
from datetime import date

from shared.llm import LLMProvider, get_llm_provider

KNOWN_FIELDS = [
    "equipment",
    "asset_id",
    "machine",
    "part_number",
    "vendor",
    "department",
    "failure_type",
    "work_order",
    "serial_number",
    "drawing_number",
    "date",
    "revision",
    "technician",
    "plant",
    "location",
    "safety_tags",
    "quality_tags",
]

MAX_PROMPT_CHARS = 6000

_DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y", "%B %d, %Y", "%b %d, %Y", "%d %B %Y")

_PROMPT_TEMPLATE = """You are an information extraction system for an industrial maintenance and \
reliability knowledge platform. Extract structured metadata from the document text below.

Return ONLY a single JSON object with exactly these keys (use null for anything not present):
- equipment (string): equipment/asset name mentioned, e.g. "Compressor C-204"
- asset_id (string): an asset tag/ID code if present
- machine (string): specific machine/unit name if distinct from equipment
- part_number (string): a part or component number, e.g. "SKF6205"
- vendor (string): manufacturer or supplier name
- department (string): department or team responsible
- failure_type (string): type of failure/issue described, e.g. "High vibration"
- work_order (string): work order number, e.g. "WO-1042"
- serial_number (string): equipment serial number
- drawing_number (string): drawing/document number
- date (string, YYYY-MM-DD if possible): the primary date referenced
- revision (string): document revision code
- technician (string): technician or author name
- plant (string): plant/site name
- location (string): location within the plant
- safety_tags (array of strings): any safety-related tags/keywords
- quality_tags (array of strings): any quality-related tags/keywords
- extraction_confidence (float 0-1): your confidence in this extraction overall
- extra (object): any other clearly useful structured fields you find that don't fit above, as key: value pairs

Document text:
---
{text}
---
"""


@dataclass
class ExtractedMetadata:
    equipment: str | None = None
    asset_id: str | None = None
    machine: str | None = None
    part_number: str | None = None
    vendor: str | None = None
    department: str | None = None
    failure_type: str | None = None
    work_order: str | None = None
    serial_number: str | None = None
    drawing_number: str | None = None
    doc_date: date | None = None
    revision: str | None = None
    technician: str | None = None
    plant: str | None = None
    location: str | None = None
    safety_tags: list[str] = field(default_factory=list)
    quality_tags: list[str] = field(default_factory=list)
    extraction_confidence: float = 0.0
    extra_metadata: dict = field(default_factory=dict)


def build_prompt(text: str) -> str:
    return _PROMPT_TEMPLATE.format(text=text[:MAX_PROMPT_CHARS])


def _parse_date(raw: str | None) -> tuple[date | None, str | None]:
    """Returns (parsed_date, raw_string_if_unparseable)."""
    if not raw:
        return None, None
    for fmt in _DATE_FORMATS:
        try:
            from datetime import datetime

            return datetime.strptime(raw, fmt).date(), None
        except ValueError:
            continue
    return None, raw


def parse_extraction_response(raw: str) -> ExtractedMetadata:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError(f"no JSON object found in LLM response: {raw!r}")

    data = json.loads(match.group(0))

    confidence = data.get("extraction_confidence")
    confidence = float(confidence) if confidence is not None else 0.0
    if not (0.0 <= confidence <= 1.0):
        raise ValueError(f"extraction_confidence out of range: {confidence}")

    parsed_date, unparseable_date = _parse_date(data.get("date"))

    extra = dict(data.get("extra") or {})
    if unparseable_date:
        extra["date_raw"] = unparseable_date

    # Anything the model added at the top level beyond the known schema also
    # lands in extra, rather than being silently dropped.
    for key, value in data.items():
        if key not in KNOWN_FIELDS and key not in ("extraction_confidence", "extra") and value is not None:
            extra.setdefault(key, value)

    def _str_or_none(key: str) -> str | None:
        value = data.get(key)
        return str(value) if value is not None else None

    def _list_of_str(key: str) -> list[str]:
        value = data.get(key)
        if not value:
            return []
        return [str(v) for v in value] if isinstance(value, list) else [str(value)]

    return ExtractedMetadata(
        equipment=_str_or_none("equipment"),
        asset_id=_str_or_none("asset_id"),
        machine=_str_or_none("machine"),
        part_number=_str_or_none("part_number"),
        vendor=_str_or_none("vendor"),
        department=_str_or_none("department"),
        failure_type=_str_or_none("failure_type"),
        work_order=_str_or_none("work_order"),
        serial_number=_str_or_none("serial_number"),
        drawing_number=_str_or_none("drawing_number"),
        doc_date=parsed_date,
        revision=_str_or_none("revision"),
        technician=_str_or_none("technician"),
        plant=_str_or_none("plant"),
        location=_str_or_none("location"),
        safety_tags=_list_of_str("safety_tags"),
        quality_tags=_list_of_str("quality_tags"),
        extraction_confidence=confidence,
        extra_metadata=extra,
    )


def extract_metadata(text: str, provider: LLMProvider | None = None) -> ExtractedMetadata:
    provider = provider or get_llm_provider()
    prompt = build_prompt(text)
    raw_response = provider.complete(prompt)
    return parse_extraction_response(raw_response)
