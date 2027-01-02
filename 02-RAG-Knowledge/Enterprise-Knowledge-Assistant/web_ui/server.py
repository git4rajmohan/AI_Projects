"""Evidence Atlas — hosted web demo for the Enterprise Knowledge Assistant.

Lightweight FastAPI service that keeps the project's retrieval design:
vector leg (Qdrant + nomic-embed-text), BM25 keyword leg, knowledge-graph
triplet leg, Reciprocal Rank Fusion, and the evidence gate that refuses before
the LLM when the best cosine score is below the calibrated threshold.

Runs self-contained: Qdrant is seeded from knowledge_index.json on first start.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from rank_bm25 import BM25Okapi

BASE = Path(__file__).resolve().parent
INDEX = json.loads((BASE / "knowledge_index.json").read_text(encoding="utf-8"))
GRAPH = json.loads((BASE / "graph.json").read_text(encoding="utf-8"))

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333").rstrip("/")
OLLAMA_LOCAL_URL = os.getenv("OLLAMA_LOCAL_URL", "http://localhost:11434").rstrip("/")
EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "gpt-oss:120b")
OLLAMA_CLOUD_URL = os.getenv("OLLAMA_CLOUD_URL", "https://ollama.com/api/chat")
OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY", "")
TOP_K = int(os.getenv("TOP_K", "8"))
LEG_DEPTH = max(TOP_K, 12)
THRESHOLD = float(os.getenv("EVIDENCE_MIN_SCORE", "0.55"))
COLLECTION = os.getenv("QDRANT_COLLECTION", "DocumentChunk_text")
VECTOR_NAME = "text"
TOKEN_RE = re.compile(r"[a-z0-9]+")

REFUSAL_MESSAGE = (
    "I don't have enough evidence in the provided documents "
    "to answer this question reliably."
)
GROUNDED_PROMPT = """\
Answer the user's question using only the provided enterprise
knowledge context.

If the context does not contain enough information to answer,
say that the information could not be found in the available
documents.

Do not invent facts, policies, numbers, dates, sources, or page
numbers.

Preserve exact numbers and dates from the evidence.

When multiple documents provide evidence, distinguish them clearly.

Provide source citations for claims supported by retrieved evidence.
"""

EXAMPLES = [
    {"label": "Grounded answer", "q": "How many annual leave days do employees receive in their first two years?"},
    {"label": "Exact policy ID", "q": "What does policy ACME-IT-001 say about VPN usage for remote employees?"},
    {"label": "Multi-hop", "q": "Who approves expense reports over $5,000 and which policy covers it?"},
    {"label": "Gateway refusal", "q": "What is the capital of Australia?"},
]


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


# ---- index built once at import ------------------------------------------ #
CHUNKS: list[dict] = INDEX["chunks"]
DOCUMENTS: list[dict] = INDEX["documents"]
_BM25 = BM25Okapi([tokenize(c["text"]) for c in CHUNKS]) if CHUNKS else None

_NODE_BY_ID = {n["id"]: n for n in GRAPH["nodes"]}
TRIPLETS: list[dict] = []
for link in GRAPH["links"]:
    src = _NODE_BY_ID.get(link["source"])
    dst = _NODE_BY_ID.get(link["target"])
    if not src or not dst:
        continue
    TRIPLETS.append({
        "subject": src["name"],
        "subject_type": src.get("type", "Entity"),
        "relationship": link["relation"],
        "object": dst["name"],
        "object_type": dst.get("type", "Entity"),
        "subject_description": src.get("description", ""),
        "object_description": dst.get("description", ""),
        "edge_text": link.get("text", ""),
    })
_TRIPLET_BM25 = (
    BM25Okapi([
        tokenize(" ".join([t["subject"], t["relationship"], t["object"], t["subject_description"], t["object_description"], t["edge_text"]]))
        for t in TRIPLETS
    ])
    if TRIPLETS
    else None
)

_seed_lock = threading.Lock()
_seeded = False


def _http(method: str, url: str, payload: Any | None = None, headers: dict | None = None, timeout: float = 30) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body) if body else {}


def seed_qdrant() -> int:
    """Create the collection and upsert the bundled chunks when empty."""
    global _seeded
    with _seed_lock:
        if _seeded:
            return len(CHUNKS)
        try:
            _http("GET", f"{QDRANT_URL}/collections")
        except Exception:
            _http("GET", f"{QDRANT_URL}/readyz", timeout=5)
        try:
            info = _http("GET", f"{QDRANT_URL}/collections/{COLLECTION}", timeout=10)
            count = int(info.get("result", {}).get("points_count") or 0)
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
            count = -1
        if count <= 0:
            if count == -1:
                _http("PUT", f"{QDRANT_URL}/collections/{COLLECTION}", {
                    "vectors": {VECTOR_NAME: {"size": len(CHUNKS[0]["vector"]), "distance": "Cosine"}},
                })
            points = [
                {"id": c["id"], "vector": {VECTOR_NAME: c["vector"]},
                 "payload": {"text": c["text"], "document": c["document"], "page": c.get("page")}}
                for c in CHUNKS
            ]
            for i in range(0, len(points), 64):
                _http("PUT", f"{QDRANT_URL}/collections/{COLLECTION}/points?wait=true", {"points": points[i:i + 64]})
        _seeded = True
        return len(CHUNKS)


def _wait_and_seed(attempts: int = 30) -> bool:
    for _ in range(attempts):
        try:
            seed_qdrant()
            return True
        except Exception:
            time.sleep(2)
    return False


@asynccontextmanager
async def lifespan(_app: FastAPI):
    threading.Thread(target=_wait_and_seed, daemon=True).start()
    yield


app = FastAPI(title="Evidence Atlas API", docs_url=None, redoc_url=None, lifespan=lifespan)


# ---- retrieval legs ------------------------------------------------------ #
def embed_query(query: str) -> list[float]:
    payload = _http("POST", f"{OLLAMA_LOCAL_URL}/api/embed", {"model": EMBED_MODEL, "input": query}, timeout=120)
    embs = payload.get("embeddings") or [payload.get("embedding")]
    if not embs or not embs[0]:
        raise RuntimeError(f"Query embedding failed for {EMBED_MODEL!r}")
    return embs[0]


def vector_leg(query: str, top_k: int) -> list[dict]:
    if not _seeded:
        seed_qdrant()
    vec = embed_query(query)
    data = _http("POST", f"{QDRANT_URL}/collections/{COLLECTION}/points/query", {
        "query": vec, "using": VECTOR_NAME, "limit": top_k, "with_payload": True,
    }, timeout=30)
    hits = []
    for p in data.get("result", {}).get("points", []):
        payload = p.get("payload") or {}
        hits.append({
            "chunk_id": str(p.get("id")),
            "text": payload.get("text", ""),
            "document": payload.get("document", "unknown (provenance not resolvable)"),
            "page": payload.get("page"),
            "score": float(p.get("score") or 0.0),
        })
    return hits


def bm25_leg(query: str, top_k: int) -> list[dict]:
    if _BM25 is None:
        return []
    scores = _BM25.get_scores(tokenize(query))
    ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)[:top_k]
    hits = []
    for idx, score in ranked:
        if score <= 0.0:
            continue
        c = CHUNKS[idx]
        hits.append({
            "chunk_id": c["id"], "text": c["text"], "document": c["document"],
            "page": c.get("page"), "score": float(score),
        })
    return hits


def graph_leg(query: str, top_k: int) -> list[dict]:
    if _TRIPLET_BM25 is None:
        return []
    scores = _TRIPLET_BM25.get_scores(tokenize(query))
    ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)[:top_k]
    hits = []
    for idx, score in ranked:
        if score <= 0.0:
            continue
        t = TRIPLETS[idx]
        hits.append({**t, "score": float(score)})
    return hits


def rrf_fuse(vector_hits: list[dict], bm25_hits: list[dict], k: int = 60) -> list[dict]:
    state: dict[str, dict] = {}
    for rank, h in enumerate(vector_hits, start=1):
        e = state.setdefault(h["chunk_id"], {
            "chunk_id": h["chunk_id"], "text": h["text"], "document": h["document"], "page": h.get("page"),
            "vector_score": None, "bm25_score": None, "rrf_score": 0.0, "contributed_by": [],
        })
        e["rrf_score"] += 1.0 / (k + rank)
        e["vector_score"] = h["score"]
        e["contributed_by"].append("vector")
    for rank, h in enumerate(bm25_hits, start=1):
        e = state.setdefault(h["chunk_id"], {
            "chunk_id": h["chunk_id"], "text": h["text"], "document": h["document"], "page": h.get("page"),
            "vector_score": None, "bm25_score": None, "rrf_score": 0.0, "contributed_by": [],
        })
        e["rrf_score"] += 1.0 / (k + rank)
        e["bm25_score"] = h["score"]
        e["contributed_by"].append("bm25")
    fused = list(state.values())
    fused.sort(key=lambda h: (-h["rrf_score"], 0 if len(h["contributed_by"]) > 1 else 1))
    return fused


def gate_check(best_vector_score: float | None, has_other_evidence: bool) -> dict:
    if best_vector_score is None:
        if has_other_evidence:
            return {"allowed": True, "best_score": 0.0, "threshold": THRESHOLD, "reason": "non-vector evidence retrieved"}
        return {"allowed": False, "best_score": 0.0, "threshold": THRESHOLD, "reason": "no vector evidence retrieved"}
    if best_vector_score < THRESHOLD:
        return {"allowed": False, "best_score": best_vector_score, "threshold": THRESHOLD,
                "reason": f"best evidence score {best_vector_score:.3f} is below the sufficiency threshold {THRESHOLD:.3f}"}
    return {"allowed": True, "best_score": best_vector_score, "threshold": THRESHOLD, "reason": "sufficient evidence"}


def triplet_to_text(t: dict) -> str:
    parts = [f"{t['subject']} ({t['subject_type']})"]
    if t.get("subject_description"):
        parts.append(f"- subject: {t['subject_description']}")
    parts.append(f"--[{t['relationship']}]--> {t['object']} ({t['object_type']})")
    if t.get("object_description"):
        parts.append(f"- object: {t['object_description']}")
    return "\n".join(parts)


def build_context(chunk_hits: list[dict], graph_hits: list[dict]) -> str:
    if not chunk_hits and not graph_hits:
        return "No relevant context was retrieved."
    blocks = [f"[{i + 1}] {h['text']}\n(source: {h['document']})" for i, h in enumerate(chunk_hits)]
    blocks += [f"[G{i + 1}] {triplet_to_text(t)}\n(source: knowledge graph)" for i, t in enumerate(graph_hits)]
    return "\n\n".join(blocks)


def call_llm(prompt: str) -> tuple[str, int]:
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"num_predict": 420, "temperature": 0.1},
    }
    data = _http("POST", OLLAMA_CLOUD_URL, payload, headers={"Authorization": f"Bearer {OLLAMA_API_KEY}"}, timeout=150)
    answer = ((data.get("message") or {}).get("content") or "").strip()
    if not answer:
        raise ValueError("empty model response")
    answer = answer.replace("\u2011", "-").replace("\u202f", " ").replace("\u00a0", " ")
    answer = answer.replace("\u3010", "[").replace("\u3011", "]").replace("\uff3b", "[").replace("\uff3d", "]")
    answer = re.sub(r"\[(G?\d+)[\u2020\u2021][^\]]*\]", r"[\1]", answer)
    tokens = int(data.get("prompt_eval_count") or 0) + int(data.get("eval_count") or 0)
    return answer, tokens


def _public_hit(h: dict, rank: int) -> dict:
    out = {"rank": rank, "score": round(float(h.get("score") or 0.0), 4), "document": h.get("document"), "page": h.get("page"), "text": h.get("text", "")}
    if "chunk_id" in h:
        out["chunk_id"] = h["chunk_id"]
    return out


def answer_question(query: str, strategy: str = "hybrid", top_k: int | None = None) -> dict:
    started = time.time()
    top_k = max(1, min(int(top_k or TOP_K), 12))
    strategy = strategy if strategy in {"hybrid", "semantic", "keyword", "graph"} else "hybrid"
    timings: dict[str, float] = {}
    vector_hits: list[dict] = []
    bm25_hits: list[dict] = []
    graph_hits: list[dict] = []
    fused_hits: list[dict] = []
    graph_error = bm25_error = None

    t0 = time.time()
    if strategy in {"hybrid", "semantic"}:
        try:
            vector_hits = vector_leg(query, LEG_DEPTH)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=503, detail=f"Vector retrieval unavailable: {exc}") from exc
    timings["vector_ms"] = round((time.time() - t0) * 1000)
    if strategy in {"hybrid", "keyword"}:
        t0 = time.time()
        try:
            bm25_hits = bm25_leg(query, LEG_DEPTH)
        except Exception as exc:  # noqa: BLE001
            bm25_error = str(exc)
        timings["bm25_ms"] = round((time.time() - t0) * 1000)
    if strategy in {"hybrid", "graph"}:
        t0 = time.time()
        try:
            graph_hits = graph_leg(query, top_k)
        except Exception as exc:  # noqa: BLE001
            graph_error = str(exc)
        timings["graph_ms"] = round((time.time() - t0) * 1000)

    if strategy == "hybrid":
        fused_hits = rrf_fuse(vector_hits, bm25_hits)[:top_k]
        graph_hits = graph_hits[:top_k]
    elif strategy == "semantic":
        fused_hits = [{**h, "vector_score": h["score"], "bm25_score": None,
                       "rrf_score": 1.0 / (60 + i + 1), "contributed_by": ["vector"]}
                      for i, h in enumerate(vector_hits[:top_k])]
    elif strategy == "keyword":
        fused_hits = [{**h, "vector_score": None, "bm25_score": h["score"],
                       "rrf_score": 1.0 / (60 + i + 1), "contributed_by": ["bm25"]}
                      for i, h in enumerate(bm25_hits[:top_k])]
    else:
        graph_hits = graph_hits[:top_k]

    best_score = max((h["score"] for h in vector_hits), default=None)
    has_other = bool(bm25_hits or graph_hits)
    decision = gate_check(best_score, has_other)

    citations = []
    seen = set()
    for h in vector_hits + bm25_hits:
        if h["document"] not in seen:
            seen.add(h["document"])
            citations.append({"document": h["document"], "page": h.get("page")})

    base = {
        "query": query, "strategy": strategy, "model": LLM_MODEL, "embed_model": EMBED_MODEL,
        "threshold": THRESHOLD, "best_score": round(best_score, 4) if best_score is not None else None,
        "gate": decision, "citations": citations,
        "vector_hits": [_public_hit(h, i + 1) for i, h in enumerate(vector_hits)],
        "bm25_hits": [_public_hit(h, i + 1) for i, h in enumerate(bm25_hits)],
        "fused_hits": [{
            "rank": i + 1, "chunk_id": h["chunk_id"], "text": h["text"], "document": h["document"], "page": h.get("page"),
            "rrf_score": round(h["rrf_score"], 5),
            "vector_score": round(h["vector_score"], 4) if h.get("vector_score") is not None else None,
            "bm25_score": round(h["bm25_score"], 3) if h.get("bm25_score") is not None else None,
            "contributed_by": h["contributed_by"],
        } for i, h in enumerate(fused_hits)],
        "graph_hits": [{**{k: t[k] for k in ("subject", "subject_type", "relationship", "object", "object_type", "subject_description", "object_description", "edge_text")},
                        "score": round(float(t.get("score") or 0.0), 3)} for t in graph_hits],
        "graph_error": graph_error, "bm25_error": bm25_error,
    }

    if not decision["allowed"]:
        timings["total_ms"] = round((time.time() - started) * 1000)
        return {**base, "answer": REFUSAL_MESSAGE, "refused": True, "refusal_reason": decision["reason"],
                "context": "", "tokens": 0, "timings": timings}

    chunk_hits = fused_hits or vector_hits
    if not chunk_hits and bm25_hits:
        chunk_hits = bm25_hits[:top_k]
    if strategy == "graph":
        chunk_hits = []
    context = build_context(chunk_hits, graph_hits)
    prompt = (
        f"{GROUNDED_PROMPT}\n\n"
        f"=== ENTERPRISE KNOWLEDGE CONTEXT ===\n{context}\n"
        f"=== END CONTEXT ===\n\n"
        f"Question: {query}\n"
        f"Answer (cite sources as [1], [2] ... where supported):"
    )
    t0 = time.time()
    try:
        answer, tokens = call_llm(prompt)
    except Exception as exc:  # noqa: BLE001
        timings["llm_ms"] = round((time.time() - t0) * 1000)
        timings["total_ms"] = round((time.time() - started) * 1000)
        raise HTTPException(status_code=502, detail=f"LLM generation failed: {exc}") from exc
    timings["llm_ms"] = round((time.time() - t0) * 1000)
    timings["total_ms"] = round((time.time() - started) * 1000)
    return {**base, "answer": answer, "refused": False, "refusal_reason": None,
            "context": context, "tokens": tokens, "timings": timings}


@app.get("/")
def index():
    return FileResponse(BASE / "index.html")


@app.get("/health")
def health():
    qdrant_ok = False
    points = 0
    try:
        info = _http("GET", f"{QDRANT_URL}/collections/{COLLECTION}", timeout=5)
        points = int(info.get("result", {}).get("points_count") or 0)
        qdrant_ok = points > 0
    except Exception:
        qdrant_ok = False
    embed_ok = False
    try:
        tags = _http("GET", f"{OLLAMA_LOCAL_URL}/api/tags", timeout=5)
        names = [m.get("name", "") for m in tags.get("models", [])]
        embed_ok = any(n == EMBED_MODEL or n.startswith(EMBED_MODEL + ":") for n in names)
    except Exception:
        embed_ok = False
    return {
        "status": "ok" if qdrant_ok and embed_ok else "degraded",
        "qdrant": qdrant_ok, "points": points,
        "embeddings": embed_ok, "embed_model": EMBED_MODEL,
        "llm_configured": bool(OLLAMA_API_KEY), "llm_model": LLM_MODEL,
        "graph_nodes": len(GRAPH["nodes"]), "graph_links": len(GRAPH["links"]),
        "threshold": THRESHOLD, "top_k": TOP_K,
    }


@app.get("/meta")
def meta():
    return {
        "documents": DOCUMENTS,
        "stats": {"documents": len(DOCUMENTS), "chunks": len(CHUNKS), "graph_nodes": len(GRAPH["nodes"]),
                  "graph_links": len(GRAPH["links"]), "vector_size": len(CHUNKS[0]["vector"]) if CHUNKS else 0,
                  "threshold": THRESHOLD, "top_k": TOP_K, "embed_model": EMBED_MODEL, "model": LLM_MODEL},
        "examples": EXAMPLES,
        "strategies": ["hybrid", "semantic", "keyword", "graph"],
    }


@app.get("/graph")
def graph():
    return GRAPH


from fastapi import Request  # noqa: E402


@app.post("/ask")
async def ask(request: Request):
    try:
        body = await request.json()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="invalid JSON body") from exc
    query = str((body or {}).get("query") or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="query is required")
    if len(query) > 500:
        raise HTTPException(status_code=400, detail="query is too long (max 500 chars)")
    strategy = str((body or {}).get("strategy") or "hybrid").lower()
    top_k = (body or {}).get("top_k")
    try:
        return JSONResponse(answer_question(query, strategy, top_k))
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}") from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
