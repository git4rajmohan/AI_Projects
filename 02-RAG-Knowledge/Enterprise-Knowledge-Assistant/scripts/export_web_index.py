"""Export the hosted web demo index from the local Qdrant + graph snapshot.

Run once on the authoring machine with local Qdrant up:
    python scripts/export_web_index.py

Writes:
    web_ui/knowledge_index.json  (131 chunks with 768-d vectors, doc + page)
    web_ui/graph.json            (knowledge-graph entities + relationships)

The hosted container seeds its own Qdrant from these files on first start, so
deployment no longer depends on the authoring machine.
"""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QDRANT = "http://localhost:6333"
COLLECTION = "DocumentChunk_text"
ALNUM = re.compile(r"[a-z0-9]+")


def norm(text: str) -> str:
    return " ".join(ALNUM.findall(text.lower()))


def load_corpus() -> list[dict]:
    """Parse data/eval/corpus_dump.txt -> [{name, pages:[text], policy_id, title}]."""
    raw = (ROOT / "data" / "eval" / "corpus_dump.txt").read_text(encoding="utf-8", errors="replace")
    docs: list[dict] = []
    current = None
    page_no = 0
    buf: list[str] = []
    for line in raw.splitlines():
        m = re.match(r"^===== (.+?) \((\d+) pages\) =====$", line.strip())
        if m:
            if current:
                current["pages"].append(" ".join(buf))
                docs.append(current)
            current = {"name": m.group(1), "pages": [], "policy_id": "", "title": m.group(1)}
            buf = []
            page_no = 0
            continue
        pm = re.match(r"^--- page (\d+) ---$", line.strip())
        if pm and current is not None:
            if page_no:
                current["pages"].append(" ".join(buf))
            buf = []
            page_no = int(pm.group(1))
            continue
        if current is not None:
            buf.append(line)
    if current:
        current["pages"].append(" ".join(buf))
        docs.append(current)
    for d in docs:
        head = "\n".join(d["pages"][:1])
        pid = re.search(r"Policy ID:\s*([A-Z0-9-]+)", head)
        d["policy_id"] = pid.group(1) if pid else ""
        # Title: second non-empty "Acme Corp - ..." line if present
        title = re.search(r"Acme Corp\s*[-–]\s*(.+)", head)
        d["title"] = title.group(1).strip() if title else d["name"].replace(".pdf", "")
    return docs


def scroll_all() -> list[dict]:
    points: list[dict] = []
    offset = None
    while True:
        body = {"limit": 256, "with_payload": True, "with_vector": True}
        if offset is not None:
            body["offset"] = offset
        req = urllib.request.Request(
            f"{QDRANT}/collections/{COLLECTION}/points/scroll",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)["result"]
        points.extend(data["points"])
        offset = data.get("next_page_offset")
        if offset is None:
            break
    return points


def map_chunk(text: str, docs_norm: list[tuple[dict, str, list[tuple[int, int]]]]) -> tuple[str, int | None, float]:
    """Locate the chunk in the corpus -> (document, page, match quality)."""
    cn = norm(text)
    if not cn:
        return "unknown (provenance not resolvable)", None, 0.0
    probe = cn[:160] if len(cn) >= 160 else cn
    best = ("unknown (provenance not resolvable)", None, 0.0)
    for doc, full_norm, page_spans in docs_norm:
        pos = full_norm.find(probe)
        if pos >= 0:
            page = None
            for pno, start in page_spans:
                if start <= pos:
                    page = pno
            return doc["name"], page, 1.0
    # fallback: token overlap against each page
    ctok = set(cn.split())
    for doc, full_norm, page_spans in docs_norm:
        for idx, (pno, start) in enumerate(page_spans):
            end = page_spans[idx + 1][1] if idx + 1 < len(page_spans) else len(full_norm)
            ptok = set(full_norm[start:end].split())
            if not ptok:
                continue
            overlap = len(ctok & ptok) / max(1, len(ctok))
            if overlap > best[2]:
                best = (doc["name"], pno, overlap)
    return best


def extract_graph() -> dict:
    path = ROOT / "data" / "graph_visualization.html"
    if not path.exists():
        path = ROOT / "app" / "static" / "graph_visualization.html"
    s = path.read_text(encoding="utf-8", errors="replace")
    dec = json.JSONDecoder()

    def grab(var: str):
        m = re.search(r"\bvar\s+" + var + r"\s*=\s*", s)
        obj, _ = dec.raw_decode(s, m.end())
        return obj

    nodes = grab("nodes")
    links = grab("links")
    by_id = {n["id"]: n for n in nodes}
    entities = []
    for n in nodes:
        if n.get("type") != "Entity":
            continue
        entities.append({
            "id": n["id"],
            "name": str(n.get("name", "")),
            "type": "Entity",
            "description": str(n.get("description", "") or "")[:400],
            "degree": int(n.get("degree") or 0),
        })
    ent_ids = {e["id"] for e in entities}
    edges = []
    for l in links:
        if l.get("source") not in ent_ids or l.get("target") not in ent_ids:
            continue
        info = l.get("edge_info") or {}
        edges.append({
            "source": l["source"],
            "target": l["target"],
            "relation": str(l.get("relation") or info.get("relationship_name") or "related_to"),
            "text": str(info.get("edge_text") or "")[:400],
        })
    return {"nodes": entities, "links": edges}


def main() -> None:
    docs = load_corpus()
    docs_norm = []
    for d in docs:
        full_parts = [norm(p) for p in d["pages"]]
        spans = []
        pos = 0
        for i, part in enumerate(full_parts, start=1):
            spans.append((i, pos))
            pos += len(part) + 1
        docs_norm.append((d, " ".join(full_parts), spans))

    points = scroll_all()
    chunks = []
    unmatched = 0
    for p in points:
        payload = p.get("payload") or {}
        text = payload.get("text", "") or ""
        if not text:
            continue
        vec = p["vector"]["text"] if isinstance(p["vector"], dict) else p["vector"]
        doc, page, quality = map_chunk(text, docs_norm)
        if doc.startswith("unknown"):
            unmatched += 1
            print("UNMATCHED chunk", p["id"], repr(text[:120]))
        chunks.append({
            "id": str(p["id"]),
            "text": text,
            "vector": [round(float(x), 6) for x in vec],
            "document": doc,
            "page": page,
        })
    graph = extract_graph()
    out = ROOT / "web_ui"
    out.mkdir(parents=True, exist_ok=True)
    index = {
        "documents": [
            {"name": d["name"], "title": d["title"], "policy_id": d["policy_id"], "pages": len(d["pages"])}
            for d in docs
        ],
        "chunks": chunks,
    }
    (out / "knowledge_index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"chunks={len(chunks)} unmatched={unmatched} docs={len(docs)} graph_nodes={len(graph['nodes'])} graph_links={len(graph['links'])}")
    print("sizes:", (out / "knowledge_index.json").stat().st_size, (out / "graph.json").stat().st_size)


if __name__ == "__main__":
    main()
