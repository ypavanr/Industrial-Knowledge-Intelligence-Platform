"""Prompting and response-parsing logic, decoupled from any specific LLM
provider — `classify_text` accepts an injected provider so it's trivially
testable with a fake, and defaults to whatever `LLM_PROVIDER` selects."""
import json
import re
from dataclasses import dataclass

from shared.llm import LLMProvider, get_llm_provider

CATEGORIES = [
    "Inventory",
    "Inspection",
    "Vendor",
    "Manual",
    "Work Order",
    "Incident",
    "Drawing",
    "Safety",
    "Quality",
    "Maintenance",
]

MAX_PROMPT_CHARS = 6000

_PROMPT_TEMPLATE = """You are a document classifier for an industrial maintenance and reliability knowledge platform.

Classify the following document into EXACTLY ONE of these categories:
{categories}

Respond with ONLY a single JSON object, no other text, in this exact shape:
{{"type": "<one of the categories above, verbatim>", "confidence": <float between 0 and 1>}}

Document text:
---
{text}
---
"""


@dataclass
class ClassificationResult:
    label: str
    confidence: float


def build_prompt(text: str) -> str:
    truncated = text[:MAX_PROMPT_CHARS]
    return _PROMPT_TEMPLATE.format(categories="\n".join(f"- {c}" for c in CATEGORIES), text=truncated)


def parse_classification_response(raw: str) -> ClassificationResult:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError(f"no JSON object found in LLM response: {raw!r}")

    data = json.loads(match.group(0))
    label = str(data["type"]).strip()
    confidence = float(data["confidence"])

    if label not in CATEGORIES:
        raise ValueError(f"LLM returned an unrecognized category: {label!r}")
    if not (0.0 <= confidence <= 1.0):
        raise ValueError(f"LLM returned an out-of-range confidence: {confidence}")

    return ClassificationResult(label=label, confidence=confidence)


def classify_text(text: str, provider: LLMProvider | None = None) -> ClassificationResult:
    provider = provider or get_llm_provider()
    prompt = build_prompt(text)
    raw_response = provider.complete(prompt)
    return parse_classification_response(raw_response)
