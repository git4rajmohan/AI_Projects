"""Offline self-check for the Evidence Atlas backend (no network services needed)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QDRANT_COLLECTION", "EvidenceAtlas_selftest")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import server  # noqa: E402


def test_index_integrity():
    assert len(server.CHUNKS) == 131
    assert len(server.DOCUMENTS) == 11
    assert all(len(c["vector"]) == 768 for c in server.CHUNKS)
    assert all(not c["document"].startswith("unknown") for c in server.CHUNKS)
    assert all(c["page"] is not None for c in server.CHUNKS)
    assert len(server.GRAPH["nodes"]) == 440
    assert len(server.GRAPH["links"]) == 622
    assert len(server.TRIPLETS) == 622


def test_gate():
    assert server.gate_check(0.70, False)["allowed"] is True
    assert server.gate_check(0.55, False)["allowed"] is True
    low = server.gate_check(0.482, True)
    assert low["allowed"] is False and "below" in low["reason"]
    assert server.gate_check(None, True)["allowed"] is True
    assert server.gate_check(None, False)["allowed"] is False


def test_rrf_prefers_agreement():
    vec = [{"chunk_id": "a", "text": "A", "document": "d.pdf", "page": 1, "score": 0.7},
           {"chunk_id": "b", "text": "B", "document": "d.pdf", "page": 2, "score": 0.6}]
    bm = [{"chunk_id": "b", "text": "B", "document": "d.pdf", "page": 2, "score": 9.0},
          {"chunk_id": "c", "text": "C", "document": "d.pdf", "page": 3, "score": 5.0}]
    fused = server.rrf_fuse(vec, bm)
    assert fused[0]["chunk_id"] == "b"
    assert set(fused[0]["contributed_by"]) == {"vector", "bm25"}
    assert abs(fused[0]["rrf_score"] - (1 / 62 + 1 / 61)) < 1e-9


def test_keyword_and_graph_legs():
    bm = server.bm25_leg("What does policy ACME-IT-001 say about VPN usage?", 12)
    assert bm and any("information-security-policy" in h["document"] or "remote-work" in h["document"] for h in bm)
    gh = server.graph_leg("Who do employees report to?", 8)
    assert gh and all({"subject", "relationship", "object"} <= set(t) for t in gh)


def test_context_blocks():
    vh = server.vector_leg.__doc__  # ensure module loaded
    chunks = [{"text": "PTO text", "document": "pto-and-leave-policy.pdf", "page": 2}]
    trips = [{"subject": "employee", "subject_type": "Entity", "relationship": "reports_to",
              "object": "manager", "object_type": "Entity", "subject_description": "", "object_description": ""}]
    ctx = server.build_context(chunks, trips)
    assert "[1] PTO text" in ctx and "(source: pto-and-leave-policy.pdf)" in ctx
    assert "[G1]" in ctx and "--[reports_to]-->" in ctx and "(source: knowledge graph)" in ctx


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all self-checks passed")
