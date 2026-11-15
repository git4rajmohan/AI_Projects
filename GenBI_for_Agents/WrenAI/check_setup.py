"""Smoke-check: Ollama Cloud chat + wren CLI import. Run: python -m check_setup or python check_setup.py"""
import os
from pathlib import Path

from dotenv import load_dotenv


def main() -> int:
    load_dotenv(Path(__file__).with_name(".env"))
    base = os.environ["OLLAMA_BASE_URL"].rstrip("/")
    key = os.environ["OLLAMA_API_KEY"]
    model = os.environ.get("OLLAMA_MODEL", "gpt-oss:120b")

    import requests

    r = requests.post(
        f"{base}/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "messages": [{"role": "user", "content": "Reply with the single word OK"}], "max_tokens": 200},
        timeout=120,
    )
    r.raise_for_status()
    reply = r.json()["choices"][0]["message"]["content"]
    assert "OK" in reply.upper(), f"unexpected reply: {reply!r}"
    print(f"ollama cloud chat OK ({model}): {reply.strip() or '<reasoning-only>'}")

    from wren_langchain import WrenToolkit

    print("wren_langchain import OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
