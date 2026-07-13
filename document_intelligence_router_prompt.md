# Prompt for Antigravity — Pipeline Redesign: Document Intelligence Router

We are redesigning the ingestion pipeline. Replace the current Parser/OCR/
Classifier/Metadata chain design with a new **Document Intelligence Router**
that runs immediately after ingestion and makes all downstream routing
decisions deterministically — no LLM, no VL model, anywhere in this phase.

**Scope of this task — read carefully before generating anything:**

Build the Document Intelligence Router **completely, in one pass** — file
analysis, content sampling, keyword classification, routing decision, API,
database schema, RabbitMQ wiring, config files, and a test/evaluation script.
Do not implement actual content extraction (full-document parsing, embeddings,
LLM/VL-based metadata extraction) in this task — that is deliberately future
work. Downstream services (Parser, OCR, Metadata Extraction) should exist only
as **stub consumers**: they subscribe to the router's output event, log that
they received it, write a placeholder `status='pending_extraction'` row, and
do nothing else. This lets the full pipeline run end-to-end for testing
without doing any real extraction yet.

Keep the RabbitMQ + independent-microservices architecture from the existing
design. The Ingestion Service (upload, hashing, MinIO storage, initial
Postgres row, `document.uploaded` event) does not change.

---

## Why this exists

The goal is to avoid running expensive parsing, OCR, embeddings, or LLM calls
on every document by default. Instead, a cheap, fast, fully deterministic
router looks at the document first and decides what it actually needs — and
records that decision transparently so it can be audited and tuned. Every
field the router outputs must be explainable: for any decision, it should be
possible to point to the exact rule, keyword match, or statistic that produced
it. No hidden model reasoning, no black-box confidence numbers.

---

## Architecture

```
Ingestion Service (unchanged)
        │ publishes document.uploaded
        ▼
Document Intelligence Router (NEW — this task)
        │  Stage 1: File Analyzer
        │  Stage 2: First-2-Pages Content Sampler
        │  Stage 3: Keyword & Rule-Based Classifier
        │  Stage 4: Routing Decision
        │
        ├─▶ writes full structured result to Postgres (document_routing table)
        └─▶ publishes document.routed (payload = the full structured JSON)
                │
                ├─▶ Parser Worker (STUB for now — logs + no-ops)
                ├─▶ OCR Worker (STUB for now — logs + no-ops)
                └─▶ Metadata Extraction Worker (STUB for now — logs + no-ops)
```

---

## Stage 1 — File Analyzer

Lightweight metadata only — must not fully parse or render the document.

**Extract:**
- File extension
- MIME type
- File size (MB)
- Page count (see per-format notes below)
- Encrypted / password-protected (boolean)
- Creation date (if available in document metadata)
- Modification date (if available in document metadata)

**Libraries (all lightweight, all free, all deterministic):**

| Need | Library | Notes |
|---|---|---|
| MIME type | `python-magic` | Content-sniffing, not extension-based — catches mislabeled files |
| PDF metadata (pages, encrypted, dates) | `PyMuPDF` (`fitz`) | `doc.page_count`, `doc.is_encrypted`, `doc.metadata['creationDate'/'modDate']`. Fast — do not render pages here, just open and read metadata. |
| DOCX metadata | `python-docx` | `doc.core_properties.created` / `.modified`. **Note:** DOCX has no fixed page count without rendering — approximate using paragraph/section count, or leave `page_count: null` with a `page_count_estimated: true` flag rather than guessing silently. |
| XLSX/CSV | `openpyxl` | Use sheet count / row count in place of "pages" — this format doesn't have pages; be explicit about that in the schema (`sheet_count` instead of forcing a fake `page_count`). |
| Images | — | `page_count = 1` always |
| Fallback dates | filesystem `mtime`/`ctime` | Use only if the document itself has no embedded metadata |

**Do not** use OCR, layout models, or any ML model in this stage — it's pure
metadata reading, should complete in well under 100ms per document.

---

## Stage 2 — First-2-Pages Content Sampler

This is new versus the earlier design. Most documents signal their type
clearly on page 1 (title page, "Instruction Manual," "Sustainability Report,"
letterhead, etc.) — use that instead of processing the whole document.

**Logic:**
```
IF document has an extractable text layer (check via Stage 1's PyMuPDF open):
    Extract raw text from page 1 and page 2 only (PyMuPDF get_text())
ELSE (no text layer — i.e. scanned, or Stage 1 detected page.get_images() 
      covering most of the page with near-zero page.chars, exactly like 
      the Trimble PDF tested earlier in this project):
    Render page 1 and page 2 only to images (PyMuPDF get_pixmap, ~150-200 DPI)
    Run OCR on those 2 rendered images ONLY — not the full document
    Use Tesseract as the default engine (lightest, fastest to deploy);
    RapidOCR is an acceptable swap-in if better accuracy is needed later —
    keep the OCR call behind an interface so it's swappable without 
    touching the router logic
```

This gives you a `content_sample` (raw text, first ~2 pages) at a small
fraction of the cost of OCRing or parsing the full document, which is exactly
the point of the router — cheap upfront signal before committing to expensive
full processing.

**Also extract from Stage 1/2 combined (needed for the `analysis` object):**

| Field | How to compute | Method type |
|---|---|---|
| `scanned` | text layer char count ≈ 0 while page has embedded images covering most of the page area (the exact check that revealed the Trimble PDF was actually a screenshot, from earlier in this project) | Deterministic count/ratio check |
| `ocr_required` | same signal as `scanned` | Deterministic |
| `contains_images` | `page.get_images()` count > 0 (PyMuPDF) | Deterministic count |
| `contains_vector_graphics` | `page.get_drawings()` count > 0 (PyMuPDF) — high vector-path counts are a strong signal for CAD-exported PDFs and P&IDs specifically | Deterministic count |
| `contains_tables` / `table_density` | Use `pdfplumber`'s line/whitespace-based table detection (`page.find_tables()`), which looks for ruling lines and consistent word-column alignment — **do not** use a neural table-structure model (Table Transformer, Docling's TableFormer) here; that's reserved for the later extraction phase. This stage needs a fast geometric heuristic, not an ML model, to stay consistent with "deterministic, explainable" routing. | Geometric heuristic, not ML |
| `drawing_density` | ratio of vector-path count to page area, or fraction of sampled pages with high vector-path counts | Deterministic ratio |
| `language` | `langdetect` (pure heuristic, zero model download) as the default; `fasttext`'s `lid.176.ftz` (~917 KB compressed model) as an optional upgrade if accuracy on short samples turns out to matter | Lightweight statistical, not an LLM |

---

## Stage 3 — Keyword & Rule-Based Classification

Deterministic classifier, no LLM. Runs against the Stage 2 `content_sample`
(first 2 pages) plus the filename (cheap, often very informative — e.g.
`Work_Order_1234.pdf`, `SOP_Boiler_Cleaning.docx`).

**Implementation requirements:**
- Keyword dictionaries must be **configurable** (YAML or JSON file, not
  hardcoded in Python) so categories/keywords can be tuned without a code
  change or redeploy
- Support **weighted keywords**, not just flat lists — some terms are much
  stronger signals than others (e.g. "root cause" is a near-certain Incident
  signal; "failure" alone is weaker and appears across categories). Structure
  each category as `{keyword: weight}`, not a plain list.
- Count occurrences case-insensitively across the content sample + filename;
  filename matches should carry extra weight (a filename literally containing
  "Work_Order" is a stronger signal than the word appearing once in body text)
- Compute a **margin-based confidence score**: don't just normalize the
  winning category's share of total hits — compare the top-scoring category
  against the second-best. A large gap between #1 and #2 means high
  confidence; a close call between two categories means genuine ambiguity,
  which the raw share-of-hits method would hide. Scale this margin to a
  0–100 confidence score.
- If confidence ≥ configurable threshold (default 90): classification is
  final, `classification_method: "rule_based"`, `requires_llm_classification:
  false`
- If confidence < threshold: still return the best guess, but set
  `requires_llm_classification: true` — **do not call an LLM to resolve
  this now.** That fallback is explicitly future work. Just flag it so a
  later stage (or a human reviewer) knows this document needs a second look.

**Starter keyword dictionary** (corrected from the draft — the original had
Safety/Agreement keywords crossed; hazard/warning/emergency/lockout/tagout
are Safety terms, not Agreement terms. Confirm this taxonomy against your
actual 15-category list before finalizing; this is a reasonable starting
config, not a final one):

```yaml
Equipment Manual:
  manual: 3
  instruction manual: 4
  installation: 2
  maintenance: 2
  specification: 2
  troubleshooting: 3
  revision history: 3
  warning: 1
  caution: 1

Inspection:
  inspection: 4
  verified: 2
  approved: 2
  signature: 1
  checklist: 3

Incident:
  incident: 4
  root cause: 5
  corrective action: 4
  severity: 3
  failure: 2

Vendor:
  quotation: 4
  invoice: 4
  purchase order: 4
  vendor: 3
  supplier: 3

Work Order:
  work order: 5
  technician: 3
  completion: 2
  job: 1

Safety:
  ppe: 4
  hazard: 3
  warning: 1
  emergency: 3
  lockout: 4
  tagout: 4

Agreement:
  agreement: 4
  contract: 4
  terms and conditions: 4
  sla: 3
  effective date: 2
  party: 2
```

Note some keywords appear in multiple categories (e.g. "warning" in both
Equipment Manual and Safety) — that's expected and fine; the weighting and
margin-based confidence score handle overlap, they don't need to be disjoint.

---

## Stage 4 — Routing Decision

Deterministic lookup, not a model call. Given `document_type` (from Stage 3)
and the `analysis` flags (from Stage 2), assign `recommended_pipeline` from a
**configurable mapping table** (again YAML/JSON, not hardcoded):

```yaml
Equipment Manual: manual_pipeline
Inspection: inspection_pipeline
Incident: incident_pipeline
Vendor: vendor_pipeline
Work Order: work_order_pipeline
Safety: safety_pipeline
Agreement: agreement_pipeline
```

If `ocr_required: true`, downstream this should signal the (currently
stubbed) OCR worker to run before parsing; if `contains_vector_graphics: true`
with high `drawing_density`, this is a signal for a future P&ID-specific
pipeline — for now, just record the flag, don't build that pipeline yet.

**Complexity score**: compute a deterministic 0–100 score as a weighted
combination of page/sheet count, table_density, drawing_density,
contains_images, and ocr_required (e.g. simple weighted sum, normalized).
Bucket into Low/Medium/High/Very High with configurable thresholds. Document
the exact formula in code comments — this must be auditable, not a black box.

---

## Output Schema

```json
{
  "document_id": "uuid",
  "document_type": "Equipment Manual",
  "confidence": 96,
  "classification_method": "rule_based",
  "requires_llm_classification": false,
  "matched_keywords": [
    {"keyword": "installation", "weight": 2, "count": 3},
    {"keyword": "maintenance", "weight": 2, "count": 5},
    {"keyword": "troubleshooting", "weight": 3, "count": 1}
  ],
  "recommended_pipeline": "manual_pipeline",
  "file": {
    "extension": ".pdf",
    "mime_type": "application/pdf",
    "size_mb": 8.3,
    "page_count": 124,
    "page_count_estimated": false,
    "encrypted": false,
    "creation_date": "2019-04-11",
    "modification_date": "2023-08-02"
  },
  "analysis": {
    "scanned": false,
    "ocr_required": false,
    "contains_tables": true,
    "contains_images": true,
    "contains_vector_graphics": false,
    "table_density": 0.42,
    "drawing_density": 0.03,
    "language": "English",
    "content_sample_source": "text_layer"
  },
  "complexity": {
    "score": 68,
    "level": "High",
    "formula_version": "v1"
  },
  "routed_at": "2026-07-13T10:00:00Z"
}
```

---

## Database Schema

```
document_routing
  document_id             UUID FK -> documents.document_id (unique)
  document_type            text
  confidence                float
  classification_method     text        -- 'rule_based' | 'llm_pending' (never 'llm' in this phase)
  requires_llm_classification boolean
  recommended_pipeline      text
  routing_result             jsonb       -- the full structured object above, verbatim
  routed_at                  timestamptz
```

Store the full JSON verbatim in `routing_result` in addition to the indexed
convenience columns — you'll want to query/aggregate on it later without a
schema migration, and it's your audit trail for tuning the keyword weights
and confidence threshold over time.

---

## Testing / Evaluation

Since the immediate goal is to validate classification accuracy before
building anything downstream, include a standalone evaluation script:

- Run the router against the synthetic document corpus already built for
  this project (work orders, inspection reports, incident reports, SOPs,
  which have known ground-truth `document_type` in their structured JSON)
- Report accuracy, a confusion matrix per category, and the distribution of
  confidence scores for correct vs. incorrect classifications
- Report how many documents fell below the LLM-fallback threshold, and look
  at a sample of those — this tells you whether the threshold is well-tuned
  or too conservative/permissive
- This script should be runnable standalone (`python evaluate_router.py
  --corpus ./synthetic_data/output`), not require the full RabbitMQ/Docker
  stack to be running

---

## Hard Constraints — do not violate these

- **No LLM calls anywhere in this task.** Not for classification, not for
  routing, not for confidence scoring. If you find yourself reaching for an
  LLM to resolve ambiguity, stop — mark `requires_llm_classification: true`
  and move on. That resolution is explicitly out of scope for this phase.
- **No VL (vision-language) models anywhere in this task.** OCR (Tesseract/
  RapidOCR) is fine for the 2-page content sample when a text layer is
  absent — that's traditional OCR, not a VL model, and it's the smallest
  tool that solves that specific problem.
- **No full-document parsing or embeddings in this task.** The router reads
  metadata and, at most, 2 pages. Anything beyond that belongs to the
  (currently stubbed) downstream extraction workers.
- **Every score and decision must be traceable to a rule, count, or
  formula** — no opaque model confidence numbers. If asked "why did this
  document get 96% confidence as Equipment Manual," the answer should be
  readable directly from `matched_keywords` and the margin calculation.
- **Generate this complete in one pass** — Stage 1 through 4, config files,
  DB schema, RabbitMQ wiring, and the evaluation script, all in this single
  task. Downstream Parser/OCR/Metadata workers should exist only as stubs
  that consume `document.routed` and no-op, so the full pipeline runs
  end-to-end for testing.
