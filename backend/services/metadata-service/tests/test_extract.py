import datetime
import json

import pytest

from app.services.extract import build_prompt, extract_metadata, parse_extraction_response
from shared.llm.base import LLMProvider


class FakeProvider(LLMProvider):
    def __init__(self, response: str):
        self.response = response
        self.last_prompt: str | None = None

    def complete(self, prompt: str) -> str:
        self.last_prompt = prompt
        return self.response


def test_build_prompt_lists_known_fields_and_includes_text():
    prompt = build_prompt("Compressor C-204 tripped on high vibration.")
    for field_name in ("equipment", "asset_id", "part_number", "safety_tags", "quality_tags"):
        assert field_name in prompt
    assert "Compressor C-204" in prompt


def test_parse_extraction_response_maps_known_fields():
    raw = json.dumps(
        {
            "equipment": "Compressor C-204",
            "asset_id": None,
            "machine": None,
            "part_number": "SKF6205",
            "vendor": None,
            "department": None,
            "failure_type": "High vibration",
            "work_order": "WO-1042",
            "serial_number": None,
            "drawing_number": None,
            "date": "2026-07-06",
            "revision": None,
            "technician": None,
            "plant": None,
            "location": None,
            "safety_tags": ["lockout-tagout"],
            "quality_tags": [],
            "extraction_confidence": 0.91,
            "extra": {"rca_number": "RCA-1042"},
        }
    )

    result = parse_extraction_response(raw)

    assert result.equipment == "Compressor C-204"
    assert result.part_number == "SKF6205"
    assert result.failure_type == "High vibration"
    assert result.work_order == "WO-1042"
    assert result.doc_date == datetime.date(2026, 7, 6)
    assert result.safety_tags == ["lockout-tagout"]
    assert result.quality_tags == []
    assert result.extraction_confidence == 0.91
    assert result.extra_metadata == {"rca_number": "RCA-1042"}


def test_parse_extraction_response_puts_unparseable_date_in_extra():
    raw = json.dumps({"date": "sometime last week", "extraction_confidence": 0.5, "extra": {}})
    result = parse_extraction_response(raw)

    assert result.doc_date is None
    assert result.extra_metadata["date_raw"] == "sometime last week"


def test_parse_extraction_response_captures_unexpected_top_level_fields():
    raw = json.dumps({"equipment": "Pump P-12", "extraction_confidence": 0.8, "gasket_type": "Viton"})
    result = parse_extraction_response(raw)

    assert result.equipment == "Pump P-12"
    assert result.extra_metadata["gasket_type"] == "Viton"


def test_parse_extraction_response_rejects_out_of_range_confidence():
    with pytest.raises(ValueError):
        parse_extraction_response(json.dumps({"extraction_confidence": 1.4}))


def test_parse_extraction_response_rejects_missing_json():
    with pytest.raises(ValueError):
        parse_extraction_response("no json here")


def test_extract_metadata_uses_injected_provider():
    fake = FakeProvider(json.dumps({"equipment": "Motor RM-05", "extraction_confidence": 0.7, "extra": {}}))
    result = extract_metadata("Motor RM-05 bearing temperature exceeded 95C.", provider=fake)

    assert result.equipment == "Motor RM-05"
    assert "RM-05" in fake.last_prompt
