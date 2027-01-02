Languages: **English** | [日本語](README.ja.md)

---

# DocFlow — AI Document Intelligence & Invoice Approval Engine

An invoice-approval workflow where **AI reads, code decides, humans own risk**: an invoice PDF
(even a pure image-only scan) is read by an LLM with per-field confidence, but every financial
decision is made by deterministic validation, ordered policy rules — and only genuinely risky
invoices reach a human reviewer, with the full evidence side-by-side.

> FastAPI · Ledger Room UI (single-file HTML/CSS/JS) · SQLite · PyMuPDF · Tesseract OCR · Ollama (live or mock) · pytest


## Demo

Screenshots from the shipped **DocFlow Ledger Room** UI (`ui/index.html`), served by the same FastAPI app as the API at `/` — a plum sidebar with Review inbox / All invoices / Upload invoice, a KPI strip, a clickable invoice ledger and an evidence-first case file. Type your reviewer name in the sidebar before approving or rejecting; the Upload dialog can replay any shipped sample PDF.

**Overview** — the Review inbox landing page with KPI strip and empty state:

![DocFlow Ledger Room overview](docs/screenshots/00_overview.png)

**All invoices** — every scenario's final status on one ledger, with status filter chips:

![All invoices ledger](docs/screenshots/ui_allinvoices.png)

**Decision stamp + workflow strips** — invoice d2 (billed 150, PO says 100) shows policy decision `EXCEPTION · R004-mismatch`, reasons, pipeline and human-loop strips:

![Quantity-mismatch decision case file](docs/screenshots/ui_review_banner.png)

**Evidence-first case file** — original document preview, extracted fields with per-field confidence, all validation and match checks:

![Evidence panel with extracted fields and checks](docs/screenshots/ui_review_evidence.png)

**Invoice vs PO — per line** — the exact mismatch side by side: Product A 150 vs 100, Product B matches:

![Per-line invoice vs PO comparison table](docs/screenshots/ui_review_mismatch_table.png)

**Missing-PO exception (d5)** — policy decision `EXCEPTION · R003-missing-po` parked in review; request info from the action card:

![Missing-PO exception detail](docs/screenshots/ui_review_missing_po_banner.png)

**Duplicate blocked (d3)** — R001 rejects a duplicate invoice pre-insert; the upload dialog reports the result without creating a row:

![Duplicate invoice rejected in upload dialog](docs/screenshots/ui_duplicate_blocked.png)

- **Review inbox** lists only open exceptions waiting on a human — safe small invoices never appear
- **Upload invoice** modal accepts any PDF and offers one-click replay of the shipped samples
- **Audit trail** shows one timestamped event per stage with expandable payloads, replayable months later

**Full guide:** [`userguide.html`](./userguide.html) — 4-tab walkthrough (pitch, non-technical,
technical, glossary) with the new UI screenshots. **Scenario walkthroughs:** [`demo_script.md`](./demo_script.md);
step-by-step test matrix: [`howtotest.md`](./howtotest.md).

## Sample documents (data/invoices/, 10 scenarios)

| sample | scenario | expected decision |
|---|---|---|
| `d1_normal` | normal ¥850k invoice, PO-12345 | MANAGER_REVIEW (R007 band) |
| `d2_qty_mismatch` | billed 150, PO says 100 | EXCEPTION (R004) |
| `d3_duplicate` | invoice number already paid | REJECT (R001), blocked pre-insert |
| `d4_bank_change` | bank account ≠ vendor master | HUMAN_REVIEW (R002) |
| `d5_missing_po` | PO-99999 not in the PO system | EXCEPTION (R003) |
| `d6_low_confidence` | degraded scan, confidence capped | HUMAN_REVIEW (R005) |
| `d7_high_value` | ¥1.2M invoice | FINANCE_REVIEW (R006) |
| `d8_currency_mismatch` | USD invoice vs JPY PO | EXCEPTION (R004) |
| `d9_small` | ¥60k, everything green | AUTO_APPROVE (R008) |
| `d10_scanned` | image-only scan (zero text layer) | MANAGER_REVIEW via OCR (HUMAN_REVIEW without Tesseract) |

Samples regenerate deterministically with `tools/make_sample_invoices.py`; each has a
`*_ground_truth.json` used by mock extraction and the eval harness.

## How to Run

```bash
py -3.11 -m venv .venv
.venv/Scripts/pip install -r requirements.txt
copy .env.example .env    # then paste your Ollama key (or keep EXTRACTION_MODE=mock for offline)

# eval harness: 10 scenarios through the real pipeline → evaluation/report.md + results.json
.venv/Scripts/python.exe -m evaluation.run_eval

# API + Ledger Room UI (single server) — seed the DB first if data/docflow.db is missing
.venv/Scripts/python.exe -c "import app.db; app.db.seed('data/docflow.db')"
.venv/Scripts/python.exe -m uvicorn app.api.main:app --port 8000
#    → open http://localhost:8000 · type your reviewer name in the sidebar

# legacy Streamlit reviewer (optional, separate terminal)
.venv/Scripts/python.exe -m streamlit run ui/reviewer.py

# tests
.venv/Scripts/python.exe -m pytest tests/ -q
```

Setup and verification steps for every scenario are in [`howtotest.md`](./howtotest.md).
The project was developed against **Python 3.11/3.12** on Windows.

## API Routes (app/api/main.py)

`GET /health` · `POST /invoices/upload` · `GET /invoices[?status=]` · `GET /invoices/{id}`
(assembled from audit events) · `GET /invoices/{id}/audit` · `GET /invoices/{id}/document` ·
`POST /invoices/{id}/review` · `DELETE /invoices/{id}` (delete-for-retest, refuses seeded
fixtures) · `GET /exceptions`

## Testing / Evaluation

```bash
.venv/Scripts/python.exe -m pytest tests/ -q          # 101 passed, 1 skipped (live LLM)
.venv/Scripts/python.exe -m evaluation.run_eval       # 6-level harness → report.md
```

The eval harness runs all 10 scenarios through the real pipeline in one fresh DB and reports:
field accuracy (critical fields `total_amount` / `bank_account` / `vendor` weighted ×5), match
accuracy, exception recall, false approvals, latency (avg + p95), and estimated review-time
saved. Latest shipped results live in [`evaluation/report.md`](./evaluation/report.md); on the
sample suite: **decision accuracy 1.0, match accuracy 1.0, exception recall 1.0, false approvals
0**. These are **sample/project evaluation results on 10 seeded scenarios**, not general
production performance claims.

## Key AI Engineering Concepts

- Document AI with per-field confidence scoring and OCR fallback
- Deterministic policy engine as a pure function (no LLM in the decision path)
- Human-in-the-loop review with evidence-first UI
- Append-only audit trail driving the UI state machine
- Mock-first LLM testing (offline-replayable demos and test suites)

## Safety / Reliability

- Duplicate guard is **pre-insert** (idempotency without orphan rows)
- Arithmetic is always recomputed in code — LLM-stated totals are never trusted
- Every check is emitted on every run (a missing check is itself suspicious)
- Graceful OCR degradation: no Tesseract binary → image-only pages read as poor quality → human
  review, never a 500
- Corrections re-run the whole verification chain (no confidence laundering)

## Project Layout

```text
app/           ingest, extraction, validation, matching, policy, workflow, audit, api
ui/            Ledger Room UI (index.html, served at /) + legacy Streamlit reviewer.py (optional)
data/          sample invoices + ground truth (DB & uploads are gitignored, created at runtime)
evaluation/    6-level eval harness → report.md + results.json
tests/         pytest per phase (conftest regenerates samples)
tools/         make_sample_invoices.py, build_userguide.py, capture_screens.py
```

## How This Project Differs

Document AI where the LLM is confined to *reading*: a deterministic, ordered policy engine makes
every financial call, humans own the risky minority, and an append-only audit trail makes every
decision replayable. Unlike a chat-with-PDF demo, the AI component here is deliberately
untrusted — the value is in what surrounds it.

## AI-Assisted Development

This project was developed using AI-assisted coding workflows. Architecture, implementation
decisions, testing, debugging and validation were reviewed and refined during development.