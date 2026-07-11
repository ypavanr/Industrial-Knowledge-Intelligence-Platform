import pytest

from app.services.classify import (
    CATEGORIES,
    ClassificationResult,
    build_prompt,
    classify_text,
    parse_classification_response,
)
from shared.llm.base import LLMProvider


class FakeProvider(LLMProvider):
    def __init__(self, response: str):
        self.response = response
        self.last_prompt: str | None = None

    def complete(self, prompt: str) -> str:
        self.last_prompt = prompt
        return self.response


def test_build_prompt_includes_all_categories_and_text():
    prompt = build_prompt("Bearing temperature exceeded 95C on Motor RM-05.")
    for category in CATEGORIES:
        assert category in prompt
    assert "Motor RM-05" in prompt


def test_build_prompt_truncates_long_text():
    long_text = "x" * 20000
    prompt = build_prompt(long_text)
    assert len(prompt) < 20000


def test_parse_classification_response_extracts_json():
    result = parse_classification_response('{"type": "Manual", "confidence": 0.98}')
    assert result == ClassificationResult(label="Manual", confidence=0.98)


def test_parse_classification_response_tolerates_surrounding_text():
    raw = 'Sure, here is the classification:\n{"type": "Incident", "confidence": 0.87}\nLet me know if you need more.'
    result = parse_classification_response(raw)
    assert result.label == "Incident"
    assert result.confidence == 0.87


def test_parse_classification_response_rejects_unknown_category():
    with pytest.raises(ValueError):
        parse_classification_response('{"type": "Nonsense", "confidence": 0.9}')


def test_parse_classification_response_rejects_out_of_range_confidence():
    with pytest.raises(ValueError):
        parse_classification_response('{"type": "Manual", "confidence": 1.5}')


def test_parse_classification_response_rejects_no_json():
    with pytest.raises(ValueError):
        parse_classification_response("I cannot classify this document.")


def test_classify_text_uses_injected_provider():
    fake = FakeProvider('{"type": "Work Order", "confidence": 0.91}')
    result = classify_text("Work order WO-1042 for compressor repair.", provider=fake)

    assert result.label == "Work Order"
    assert result.confidence == 0.91
    assert "WO-1042" in fake.last_prompt
