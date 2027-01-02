Languages: **English** | [日本語](README.ja.md)

---

# Enterprise Knowledge Assistant — Hybrid Graph RAG

> A fully local RAG chatbot over 11 enterprise HR/policy PDFs. A hybrid retriever fuses semantic vector search, BM25 keyword search and knowledge-graph relationships; a calibrated **evidence gate** refuses to answer *before the LLM is ever called* when the documents don't support the question; every claim carries real filenames.

**Live demo:** https://knowledge.rajmohan.online

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![LlamaIndex](https://img.shields.io/badge/LlamaIndex-0.14-Rasa?logo=data&logoColor=white)
![Cognee](https://img.shields.io/badge/Cognee-Knowledge%20Graph-1.4.2-blue)
![Qdrant](https://img.shields.io/badge/Vector%20Store-Qdrant-DC244C?logo=qdrant&logoColor=white)
![Ollama](https://img.shields.io/badge/LLM-Ollama%20Cloud%20gpt--oss%3A120b-white?logo=ollama)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-30_automated-4ade80)


## Demo Video

[![Enterprise Knowledge Assistant Demo](https://img.youtube.com/vi/xhG9u-uPp8Y/0.jpg)](https://youtu.be/xhG9u-uPp8Y)

## Evidence Atlas — hosted web UI

A dedicated three-column investigation workspace for the hosted demo (not the Streamlit layout):

- **Retrieval mode switch** — Hybrid, Semantic, Keyword and Graph, each running its own leg against the same corpus
- **Live evidence gate meter** — best cosine score plotted against the calibrated 0.55 threshold; a red pin below the threshold means the LLM was never called
- **Evidence board** — RRF rank, per-leg VECTOR/BM25 badges, cosine and BM25 scores, graph triplets, and the exact LLM prompt context
- **Knowledge-graph explorer** — a force-directed map of the exported Cognee snapshot (440 entities, 622 relationships) with search, node selection and a relationship drawer
- **Self-contained hosting** — the FastAPI backend seeds its own Qdrant collection from a bundled index on first start; query embeddings come from a local Ollama container on the VPS, so the live app has no dependency on the authoring machine

| Overview | Grounded answer | Refusal at the gate | Knowledge graph |
|:---:|:---:|:---:|:---:|
| ![Overview](docs/screenshots/01-overview.png) | ![Grounded answer](docs/screenshots/02-grounded-answer.png) | ![Refusal](docs/screenshots/04-refusal.png) | ![Graph](docs/screenshots/05-graph-view.png) |

## Why This Project Exists

Demonstrates hybrid vector + lexical + graph retrieval where grounding isn't a prompt instruction — it's a mechanical gate: a hallucinated answer is impossible by construction, not by hoping the prompt behaves.

## What This Project Demonstrates

- Three-leg hybrid retrieval — semantic vector search, BM25 keyword search, knowledge-graph triplets — fused with Reciprocal Rank Fusion (rank-only math)
- A data-calibrated **evidence gate** (best cosine ≥ 0.55) that refuses *before any LLM call* on thin evidence
- Knowledge-graph ingestion via Cognee: 1,604 nodes / 4,605 relationships from an 11-PDF enterprise corpus
- A 58-question golden dataset (7 categories) with **quality gates that fail the build** (exit 1) on metric drops
- Interactive knowledge-graph visualization with provenance (source chunk + pipeline per node)
- Evidence Atlas web UI — mode switching, an auditable evidence board and a graph explorer for the hosted demo

## Architecture

```text
INGESTION (one-time)
11 HR PDFs → Cognee (chunk → graph → embed) → Qdrant (131 chunks · 768-d)
                                            → Knowledge graph (1,604 nodes · 4,605 rels)
                                            → Hash ledger (skip duplicates)

QUERY TIME
Question (Evidence Atlas web UI / Streamlit chat)
  → Hybrid retriever (vector + BM25 + graph triplets → RRF fusion)
  → Evidence gate (best cosine ≥ 0.55?) ── no → refuse, LLM never called
  → Ollama LLM (grounded prompt) → Answer + file citations
```

## Workflow

1. **Ingest once** — Cognee chunks the PDFs, extracts entities/relationships into a knowledge graph, embeds everything into local Qdrant; a hash ledger skips already-ingested documents
2. **Ask** — the hybrid retriever runs three legs in parallel; RRF fuses the two chunk legs (every hit records *which legs found it* — "vector+bm25 ✔"); graph triplets (`travel expenses ──includes_section──> air travel`) ride alongside
3. **Gate** — the evidence gate compares the best cosine score against the calibrated 0.55 threshold; unrelated questions (scored ≤ 0.53 in testing) are refused mechanically — zero hallucination risk
4. **Generate** — the grounded prompt synthesizes only from retrieved evidence; every answer carries a Sources list of real corpus filenames
5. **Inspect** — the Evidence board exposes the full evidence chain: per-hit cosine scores, BM25 ranking, RRF fusion order, graph triplets and the exact prompt context; the graph view opens the Cognee knowledge map (the original Streamlit app also exposes Story/Flow/Force layouts and per-node provenance)

## Technology Stack

| Area | Technology |
|---|---|
| LLM | Ollama Cloud (`gpt-oss:120b`) or local `qwen3:8b` |
| Embeddings | `nomic-embed-text` (768-d) via local Ollama |
| RAG Framework | LlamaIndex 0.14 |
| Knowledge Graph | Cognee 1.4.2 (entity/relationship extraction) |
| Vector DB | Qdrant (local, 6 collections) |
| Retrieval | BM25 (`rank-bm25`), cosine vectors, graph-triplet search, RRF |
| UI | Evidence Atlas web UI (FastAPI + single-file HTML) · Streamlit chat + sidebar (original local app) |
| Hosted demo | Docker on VPS: FastAPI app + Qdrant + Ollama embedder containers on an internal network |
| Testing | pytest (30 tests) |

## Key AI Engineering Concepts

- **Refuse before you generate** — the gate makes refusal mechanical, not prompt-dependent
- **Three legs beat one** — vectors find meaning, BM25 finds exact policy IDs (`ACME-HR-002`), the graph finds relationships (what governs what)
- **Measure, don't assume** — 58-question evaluation with a quality-gates file that fails CI when a metric drops

## Safety / Reliability

- Evidence gate refuses before generation when evidence is thin (calibrated threshold, unit-tested)
- Grounded prompt layer as a second defense — both refusal layers are unit-tested
- Hash-ledger ingestion skips duplicates; live service health probes in the UI (real probes, not placeholders)
- Every answer cites real filenames; unsupported questions get an honest "could not be found"
- API keys stay in `.env` files only — never in the image, UI, or repository

## Testing / Evaluation

Verified results from the shipped baseline (58 questions, 7 categories — factual, paraphrase, multi-hop, distractor, unsupported):

| Metric | Result |
|---|---|
| Citation accuracy | **96%** |
| Context relevance (retrieval precision) | **94%** |
| Refusal accuracy (gate + prompt layers) | 91% |
| Answer correctness (corpus-verified keywords) | 84% |
| Faithfulness (LLM-judged) | 77.5% (gate at 85% — exposed as the improvement backlog) |

- **30 pytest tests** covering fusion, evidence gate, groundedness, ingestion, Qdrant, retrieval, golden dataset, configuration and health
- `quality_gates.yaml` fails the run (exit 1) when a metric drops — CI-ready
- The dashboard exposes weak metrics out loud (retrieval strong, generation honesty as the improvement backlog) instead of hiding it

## Demo

8 real-run Evidence Atlas screenshots in [`docs/screenshots/`](docs/screenshots/) — overview, grounded answer, triplets, refusal at the gate, graph explorer, keyword mode, prompt context and mobile:

| Overview | Grounded answer | Refusal | Graph view |
|:---:|:---:|:---:|:---:|
| ![Overview](docs/screenshots/01-overview.png) | ![Answer](docs/screenshots/02-grounded-answer.png) | ![Refusal](docs/screenshots/04-refusal.png) | ![Graph](docs/screenshots/05-graph-view.png) |

Full walkthrough: [`Enterprise Knowledge Assistant_Userguide.html`](Enterprise%20Knowledge%20Assistant_Userguide.html) — Evidence Atlas guide with UI walkthrough, technical explanation, hosted setup and glossary. Testing manual: [`howtotest.md`](howtotest.md).

## How to Run

```powershell
# 1. Install (Python 3.11 tested for the original Streamlit app)
pip install -r requirements.txt

# 2. Configure .env (copy from .env.example)
#    OLLAMA_API_KEY=<your ollama.com key>
#    OLLAMA_CLOUD_BASE_URL=https://ollama.com/v1
#    OLLAMA_EMBED_MODEL=nomic-embed-text (local daemon)
#    QDRANT_URL=http://localhost:6333

# 3. Start services (order matters): local Ollama → Qdrant → Streamlit
#    - Ollama daemon: ollama serve  (embeddings, port 11434)
#    - Qdrant:        start your local Qdrant instance (port 6333)
# 4. Run the app
.\.venv\Scripts\python.exe -m streamlit run app\main.py

# 5. Tests (30) and evaluation
pytest tests/
python scripts/evaluate_rag.py
```

Requires: local Ollama with `nomic-embed-text` (embeddings — cloud plan has no embedding models), a local Qdrant instance, and an Ollama Cloud API key for the LLM. Ingestion via `scripts/ingest_corpus.py`; interactive graph via `scripts/visualize_graph.py`.

### Run the Evidence Atlas web UI locally

```powershell
pip install -r web_ui/requirements.txt

# Same .env values: OLLAMA_API_KEY, OLLAMA_LLM_MODEL=gpt-oss:120b
# Optional overrides: QDRANT_URL, OLLAMA_LOCAL_URL, QDRANT_COLLECTION, TOP_K, EVIDENCE_MIN_SCORE
python web_ui/server.py          # http://localhost:8000

# Regenerate the bundled index + graph snapshot from local Qdrant (optional)
python scripts/export_web_index.py
```

`web_ui/server.py` seeds Qdrant collection `DocumentChunk_text` from `web_ui/knowledge_index.json` (131 chunks with 768-d vectors) and the graph from `web_ui/graph.json` when the collection is empty. On the hosted VPS the same app runs with a Qdrant container and an Ollama `nomic-embed-text` container on an internal Docker network; the API key stays in `/opt/eka/.env` (`600`).

## Project Structure

```text
Enterprise-Knowledge-Assistant/
├── app/
│   ├── main.py             # Streamlit entry point (original local app)
│   ├── config/             # settings from .env (models, thresholds, paths)
│   ├── ingestion/          # Cognee ingestion + hash ledger
│   ├── knowledge/          # knowledge-graph access (nodes, edges, triplets)
│   ├── retrieval/          # hybrid retriever: vector + BM25 + graph → RRF fusion
│   ├── llm/                # Ollama local/cloud client + grounded prompt
│   ├── evaluation/         # evidence gate + quality-gates evaluation
│   ├── vectorstore/        # Qdrant adapter (6 collections)
│   ├── ui/                 # Streamlit components (chat, sidebar, debug panel)
│   └── static/             # graph visualization assets
├── web_ui/                 # hosted Evidence Atlas demo
│   ├── server.py           # FastAPI backend: /ask, /health, /meta, /graph
│   ├── index.html          # single-file Evidence Atlas UI
│   ├── knowledge_index.json# 131 chunks + 768-d vectors + doc/page provenance
│   ├── graph.json          # Cognee graph snapshot (440 entities, 622 relationships)
│   ├── requirements.txt    # fastapi, uvicorn, rank-bm25
│   └── Dockerfile          # python:3.12-slim image, port 8000
├── data/
│   ├── documents/          # the 11-file HR/policy PDF corpus
│   └── eval/               # golden_dataset.jsonl (58 questions) + quality_gates.yaml
├── evaluation/             # evaluation run outputs (results.csv/json)
├── scripts/                # ingest, evaluate, visualize graph, probes, judges
│   └── export_web_index.py # export Qdrant chunks + graph snapshot for web_ui
├── tests/                  # 12 test modules / 30 tests
├── docs/screenshots/       # 8 Evidence Atlas captures
└── Enterprise Knowledge Assistant_Userguide.html
```

## How This Project Differs

Hybrid vector + BM25 + **knowledge-graph** retrieval with a mechanical evidence gate — compared with Production RAG's two-leg hybrid and regression-gate approach, and the Knowledge Graph Builder (which constructs graphs from user data rather than fusing graph evidence into RAG answers).

## AI-Assisted Development

This project was developed using AI-assisted coding workflows. Architecture, implementation decisions, testing, debugging and validation were reviewed and refined during development.
