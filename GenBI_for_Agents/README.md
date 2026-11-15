# GenBI for Agents — Governed Text-to-SQL BI with WrenAI + Ollama Cloud

Languages: **English** | [日本語](./README_ja.md)

A generative-BI (GenBI) workspace that runs the full [WrenAI](https://github.com/Canner/WrenAI) production stack against **Ollama Cloud** and verifies every feature live through its GraphQL API. Ask business questions in plain English; get governed SQL planned through a semantic model (MDL), executed on your own engine, and returned as table + chart + narrative — with business-rule instructions and question/SQL pairs steering every prompt.

**The one rule that matters:** the LLM never talks to your database. It plans SQL against the semantic model, the plan is validated and corrected in retry loops, and only the engine executes the final query.

- 📖 **Full walkthrough:** [WrenAI_Userguide.html](./WrenAI_Userguide.html) — elevator pitch, non-technical & technical guides, glossary, and a replayable GraphQL verification log
- 🎬 **Demo video:** `render_demo_video.py` regenerates `wrenai_demo.mp4` (14 scenes, 1920×1080) from scratch with PIL + ffmpeg
- 🗃️ **Sample data:** 4-table e-commerce dataset (20 customers · 18 products · 352 orders · 874 order items), shipped as `wrenai_init_sql.sql` (DuckDB init SQL) and `sample_ecommerce.sqlite` (SQLite twin)

## What's Inside

| Path | What it is |
|---|---|
| `WrenAI/` | Vendored WrenAI source (upstream `main` + legacy product stack: `docker/`, `wren-ui`, `wren-ai-service`, `wren-engine`, `wren-launcher`) with a ready-to-use Ollama Cloud config |
| `WrenAI/docker/config.yaml` | Working LiteLLM config: chat → `gpt-oss:120b` on Ollama Cloud, embeddings → local `nomic-embed-text` |
| `WrenAI/docker/.env.example` | Compose env template (fill in your `OLLAMA_API_KEY`; the real `.env` never leaves your machine) |
| `WrenAI/check_setup.py` | Smoke test: Ollama Cloud chat round-trip + `wren_langchain` import check |
| `create_sample_db.py` | Deterministic generator for the sample dataset; `--verify` cross-checks SQLite vs DuckDB |
| `wrenai_init_sql.sql` | Paste as init SQL in the UI (or bootstrap) to seed the engine with the sample data |
| `sample_ecommerce.sqlite` | Same sample data in SQLite for local analysis outside WrenAI |
| `render_demo_video.py` | Renders the feature-demo MP4 slide deck (pure-ASCII text, amber narration bands) |
| `WrenAI_Userguide.html` | Self-contained user guide — 10 features verified live with replayable GraphQL calls |

## How the Stack Works

Five containers on one bridge network:

```
YOU ASK (natural language)
   └─ wren-ui :3000          Next.js app + GraphQL API /api/graphql
        └─ wren-ai-service :5555   LLM pipelines: UNDERSTANDING → SEARCHING → PLANNING
                                   → GENERATING → (CORRECTING) → FINISHED
             ├─ gpt-oss:120b @ https://ollama.com/v1   (chat, your API key)
             ├─ nomic-embed-text @ localhost:11434     (embeddings, local Ollama)
             └─ Qdrant :6333      schema/instructions/SQL-pair memory
        └─ wren-engine :8080       Apache DataFusion MDL planner → DuckDB execution
        └─ ibis-server :8000       22+ warehouse connectors
OUTPUT: governed SQL + table + chart + narrative, every step inspectable
```

Key design decisions:

- **Chat on the cloud, embeddings local** — ollama.com serves chat models only (`/v1/embeddings` returns 404), so reasoning runs on one billing key on Ollama Cloud while the 768-dim embedder runs free on local Ollama.
- **`api_key_name` indirection** — `config.yaml` names the env var, not the secret; keys live only in `docker/.env` (git-ignored).
- **Legacy v1 for the product, main for the engine/SDK** — text-to-SQL pipelines live on the upstream `legacy/v1` branch (docker images 0.29–0.32); `main` evolved into an agent-facing semantic engine without built-in LLM. This checkout carries both.
- **GraphQL as the verification surface** — the UI is just a client of one API; every verified feature is replayable as a single JSON POST.

## Verified Live (2026-11)

10/10 features green against the running stack — all replayable via `POST http://localhost:3000/api/graphql`:

| Feature | Mutation/Query | Result |
|---|---|---|
| Text-to-SQL asking task | `createAskingTask` / `askingTask` | 3/3 FINISHED, governed SQL |
| SQL correction retry | built-in pipelines | bad phrasing → runnable SQL |
| Execute + read rows | `previewData` | real rows back from engine |
| Thread + narrative answer | `createThread`, `threadResponse` | md narrative + SQL |
| Chart generation | chart pipeline | BAR chart scene |
| Chart adjustment | chart pipeline (`adjustment: true`) | BAR → PIE |
| Business instruction | `createInstruction` | persisted, Qdrant-indexed |
| SQL pair memory | `createSqlPair` | persisted, few-shot recall |
| Relationship | `createRelation` | `MANY_TO_ONE orders→customers`, MDL join registered |
| Calculated field | `createCalculatedField` | engine-validated (`id=105`), deploy SUCCESS |

Plus: dashboard item persisted with layout, 6 project-level + 2 thread-level recommended questions generated FINISHED.

## Quick Start

```bash
# 0) prerequisites: Docker, Python 3.10+, a local Ollama with nomic-embed-text,
#    and an Ollama Cloud API key (https://ollama.com)

# 1) configure the key (never commit this file)
cd GenBI_for_Agents/WrenAI/docker
cp .env.example .env            # then fill in OLLAMA_API_KEY

# 2) start the stack (first run pulls ~2 GB of images)
docker compose --env-file .env up -d

# 3) keep local Ollama running for embeddings
#    http://localhost:11434 with nomic-embed-text pulled

# 4) open the UI and sign up
#    http://localhost:3000

# 5) connect DuckDB, paste wrenai_init_sql.sql as init SQL,
#    select all 4 tables, deploy the model, and ask your first question
```

Python side (CLI/SDK against the semantic layer):

```powershell
.venv\Scripts\activate
python -m pip install -e WrenAI\core\wren
python -m pip install WrenAI\sdk\wren-langchain
python WrenAI\check_setup.py          # smoke-test ollama cloud chat + imports
python create_sample_db.py --verify   # regenerate + cross-check sample data
```

Agent-side client (any OpenAI-compatible SDK):

```python
from dotenv import load_dotenv; load_dotenv()
from openai import OpenAI
client = OpenAI(base_url=os.environ["OLLAMA_BASE_URL"] + "/v1",
                api_key=os.environ["OLLAMA_API_KEY"])
# model: OLLAMA_MODEL (default gpt-oss:120b)
```

## Example Questions (sample dataset)

- "Which are the top 3 cities with the highest number of orders?" → window-function SQL → São Paulo · Rio · Belo Horizonte
- "Top 5 product categories by shipping cost" → five-CTE query → chart scene + narrative
- "Show invalid columns" → deliberately bad phrasing → corrected into runnable SQL with a harmless placeholder instead of erroring

## Security Notes

- **Never commit `.env`** — every real key stays in git-ignored `.env` files (`root`, `WrenAI/.env`, `WrenAI/docker/.env`). Only `*.env.example` templates with placeholders are committed.
- The root `.gitignore` excludes `.env`, `*.sqlite`, virtualenvs, and generated artifacts.
- The PostHog API key in upstream docker env examples is a public client-side analytics token shipped upstream; telemetry is disabled (`TELEMETRY_ENABLED=false`).
- The demo video (`.mp4`) is not committed — regenerate with `render_demo_video.py` if needed.

## Upstream & Licensing

WrenAI is vendored from [Canner/WrenAI](https://github.com/Canner/WrenAI) (AGPL-3.0 / Apache-2.0 / CC-BY-4.0 tri-license — see `WrenAI/LICENSE*`). Part of the [AI/ML Engineering Portfolio](../../README-FULL.md).
