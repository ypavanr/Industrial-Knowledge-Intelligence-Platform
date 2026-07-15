# Prompt for Antigravity — Extraction Stage (Post-Classification)

The Document Intelligence Router is built and working: every document now has
a `document_type`, a `recommended_pipeline`, and a full `routing_result` JSON
(page count, `ocr_required`, `contains_tables`, `table_density`,
`contains_vector_graphics`, `drawing_density`, `language`, complexity score)
stored in Postgres and published on `document.routed`.

**Build the Extraction Stage now.** This replaces the stub Parser/OCR/
Metadata workers from the router task with real, working extraction logic.

**Scope — read before generating anything:**

This task extracts structured text, tables, and entities per document. It
does **not** build the knowledge graph (no Neo4j, no relationship inference,
no entity resolution/linking across documents) — that is a separate future
task. This task ends when a fully-extracted, entity-tagged structured record
exists per document, ready for a later stage to consume.

**Stick to free, low-compute, self-hostable tools only** — the same stack
already evaluated in this project (GLiNER, Table Transformer, Tesseract/
RapidOCR, PyMuPDF, python-docx, openpyxl, ezdxf, YOLOv8). Do not introduce
paid APIs (Mistral OCR, OpenAI, Claude, etc.) or heavy vision-language models
(Qwen-VL, etc.) in this task — those remain optional future upgrades, not
part of this build.

---

## Core principle: consume the router's flags, don't recompute them

The whole point of the router was to determine, cheaply, what each document
actually needs. The extraction worker must **read `routing_result` and act on
it** — don't re-run scanned/text-layer detection, don't re-check for tables,
don't reprocess every page of every document at full cost. Specifically:

- If `ocr_required: false` → go straight to the born-digital parser. Never run
  OCR on a document the router already confirmed has a usable text layer.
- If `ocr_required: true` → run OCR (see escalation policy below).
- If `contains_tables: false` or `table_density` below a configurable
  threshold → skip table-structure extraction entirely, treat table-like
  content as plain text. Only invoke the (comparatively heavy, ~110MB,
  1–3s/page) Table Transformer model on pages the router already flagged as
  table-dense — never run it on every page of every document by default.
- If `contains_vector_graphics: true` with high `drawing_density` → route to
  the separate CAD/P&ID track (ezdxf/YOLOv8), not the standard text/table
  extraction path.

This routing-flag reuse is what keeps average compute low — you are not
choosing between "cheap but inaccurate" and "accurate but expensive" per
document type; you are spending the expensive tools only on the specific
pages/documents that actually need them, which the router already identified
for free.

---

## OCR Escalation Policy (for documents where `ocr_required: true`)

Don't default to the heaviest engine everywhere — escalate only when needed:

```
1. Run Tesseract (lightest, ~30-50MB, fastest) as the first pass
2. If a page's average OCR confidence falls below a configurable threshold
   (e.g. 0.85 — the same threshold that caught every real error found when
   this was tested earlier in this project):
     Re-run that specific page only with RapidOCR (still lightweight,
     ~10-15MB, and demonstrated better real-world accuracy in prior testing)
3. If RapidOCR confidence is still low AND the document_type is one where
   handwriting is plausible (Inspection Reports, Work Orders, field logs):
     Flag the page for TrOCR (only worth its ~336MB-1.3GB footprint for
     genuinely suspected handwriting, not printed text)
4. Anything still below threshold after step 3: store with a
   low_confidence_flag = true and route to a human review queue — do not
   keep escalating indefinitely
```

This means most documents only ever touch Tesseract; RapidOCR only runs on
the specific pages that need it; TrOCR only runs on the rare page that's
both low-confidence and plausibly handwritten. Log which engine actually
processed each page — this is your compute-cost audit trail.

---

## Entity Extraction: one model, per-type label sets

Use a **single GLiNER model instance** (the small/ONNX-quantized variant,
~188MB) for all document types — don't load a different entity-extraction
model per type. GLiNER's whole value is that you pass it different entity
labels at inference time without retraining, so the same loaded model serves
every pipeline; you're only changing the label list per call, not the model.

**Before calling GLiNER, run a regex pass first** for patterns you already
know the shape of (equipment tags like `P-101A`/`V-205`, dates, PO numbers,
work order numbers). Regex is free, instant, and near-100% precision on known
formats. Only send text through GLiNER for entity types regex can't reliably
catch, or as a second pass to catch anything regex missed. This ordering
(regex first, GLiNER second) is itself a compute-saving decision — GLiNER
inference (~50-150ms/doc) is cheap but not free, and there's no reason to
spend it on entities regex already resolved with certainty.

---

## Per-Document-Type Extraction Plan

| Document Type | Parser | OCR needed? | Table Tool | GLiNER Entity Labels | Notes |
|---|---|---|---|---|---|
| **Equipment Manual** | PyMuPDF (text layer) | Only if router flagged `ocr_required` (rare for manuals — usually born-digital) | Table Transformer on flagged spec/parameter tables | `equipment tag`, `part number`, `manufacturer`, `revision number`, `date`, `specification value` | Long documents (100+ pages) — process page-by-page, don't load full text into one GLiNER call; chunk by page or section |
| **Inspection Report** | PyMuPDF if text layer exists; otherwise straight to OCR | **Common** — inspection forms are frequently scanned/handwritten | Table Transformer — checklists are genuinely tabular and structure matters here | `inspector name`, `equipment tag`, `date`, `finding`, `severity`, `corrective action` | Highest-priority candidate for the TrOCR handwriting escalation step — expect more low-confidence flags here than other types |
| **Incident Report** | PyMuPDF / python-docx (usually born-digital narrative text) | Rare | Low priority — mostly prose, not tabular | `root cause`, `corrective action`, `equipment tag`, `regulatory reference`, `date`, `personnel`, `severity` | Narrative-heavy — this is where regex catches the least and GLiNER does the most work |
| **Vendor Document** (invoice/PO/quotation) | PyMuPDF if text layer; commonly scanned | **Common** — many vendor documents are scanned | Table Transformer — **line items must be structurally correct**, this is financial data | `vendor name`, `PO number`, `invoice number`, `line item description`, `amount`, `date` | Add a validation check: sum extracted line-item amounts and compare to the extracted total — a mismatch is a strong, free signal that OCR/table extraction made an error on this document, independent of any confidence score |
| **Work Order** | PyMuPDF / python-docx | Occasional | Low-moderate — depends on form structure | `work order number`, `technician`, `equipment tag`, `date`, `failure type`, `completion status` | Mix of structured header fields (regex-friendly) + free narrative (GLiNER-friendly) — run both |
| **Safety Document** (LOTO, hazard assessments) | PyMuPDF / python-docx | Occasional | Low priority | `hazard type`, `ppe requirement`, `equipment tag`, `procedure step reference` | Documents may contain warning icons/symbols — recognizing those visually is out of scope for this task; extract surrounding text only |
| **Agreement** | PyMuPDF / python-docx | Rare | Low priority | `party name`, `effective date`, `contract term`, `sla metric` | Lowest priority for your industrial use case — implement but don't over-invest here |
| **Drawing / P&ID** (routed via `contains_vector_graphics`/`drawing_density`, not `document_type` alone) | N/A — separate track | N/A | N/A | N/A | DXF → `ezdxf` structural parse. P&ID-as-image/PDF → YOLOv8n/s symbol detector (trained on Dataset-P&ID). This is a distinct extraction path from the text-based types above — do not attempt to run GLiNER/table extraction on these; symbol/tag/line-graph extraction is its own problem, not a text-entity problem |

---

## Output Schema

```json
{
  "document_id": "uuid",
  "document_type": "Inspection Report",
  "extraction": {
    "text": "full extracted text, chunked by page if long",
    "ocr_used": true,
    "ocr_engine": "tesseract",
    "ocr_escalations": [
      {"page": 3, "escalated_to": "rapidocr", "reason": "confidence 0.71 < threshold 0.85"}
    ],
    "tables": [
      {
        "page": 2,
        "tool": "table_transformer",
        "rows": 14,
        "columns": 6,
        "structure": [ "...cell-level data..." ]
      }
    ],
    "entities": [
      {"type": "equipment tag", "value": "P-101A", "source": "regex", "confidence": 1.0},
      {"type": "finding", "value": "corrosion at flange joint", "source": "gliner", "confidence": 0.83}
    ],
    "validation_flags": {
      "low_confidence_pages": [3],
      "line_item_sum_mismatch": false
    }
  },
  "extracted_at": "2026-07-13T10:00:00Z"
}
```

---

## Database Schema

```
extraction_results
  document_id         UUID FK -> documents.document_id (unique)
  document_type        text
  extracted_text        text
  tables                jsonb
  entities              jsonb
  ocr_engine_log        jsonb      -- which engine ran on which page, and why (compute audit trail)
  validation_flags      jsonb
  low_confidence        boolean    -- true if any page/entity fell below threshold
  extracted_at           timestamptz
```

Keep `ocr_engine_log` — this is what lets you later answer "how much compute
did we actually spend, and where" rather than guessing.

---

## Testing / Evaluation

Extend the router's evaluation approach to extraction:

- Run the extraction worker against the synthetic corpus (which has
  ground-truth entities in its `_structured.json` files) and report
  field-level precision/recall per entity type, not just an overall score
- Run it against the two real anchor cases (Kleen Energy incident report,
  OVHcloud incident report) built earlier in this project — these have
  known real entities (equipment tags, regulatory clauses, root cause text)
  to validate against
- Report the OCR escalation rate (what fraction of documents needed
  RapidOCR or TrOCR beyond the Tesseract first pass) — this tells you
  whether the compute-saving escalation policy is actually working as
  intended, or whether most documents are escalating anyway
- For Vendor Documents specifically, report how often the line-item-sum
  validation check fires — a high rate signals either a genuine extraction
  problem or a data-quality issue worth knowing about either way

---

## Hard Constraints

- **No knowledge graph construction in this task** — no Neo4j, no
  relationship extraction between documents, no entity resolution/linking.
  Stop at a structured, entity-tagged record per document.
- **No paid APIs, no heavy VL models** — this task uses only the free,
  self-hostable tools already established in this project.
- **Consume the router's flags — don't recompute them.** Re-detecting
  `ocr_required` or `contains_tables` from scratch defeats the purpose of
  having built the router.
- **One GLiNER model instance, per-type label lists** — not a different
  model per document type.
- **Escalate OCR engines only on demonstrated low confidence**, never as a
  default — most documents should only ever touch the lightest engine in
  the chain.
- Generate this complete in one pass, consistent with how the router was
  built — extraction logic, per-type routing, DB schema, and the evaluation
  script, all in this task.
