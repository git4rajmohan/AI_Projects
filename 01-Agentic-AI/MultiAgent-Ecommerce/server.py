"""Serve the ecommerce ADK pipeline under one port: ADK's API + our custom chat UI.

Wraps google.adk.cli.fast_api.get_fast_api_app WITHOUT touching agent sources.
ADK endpoints stay at their default paths (/run_sse, /apps/..., /health).
The chat UI is mounted at / .
"""
import logging
import os

from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles

from google.adk.cli.fast_api import get_fast_api_app

logging.basicConfig(level=logging.INFO)

_AGENTS_DIR = os.path.dirname(os.path.abspath(__file__))
_UI_FILE = os.path.join(_AGENTS_DIR, "shop_ui.html")

app = get_fast_api_app(
    agents_dir=_AGENTS_DIR,
    session_service_uri=f"sqlite:///{os.path.join(_AGENTS_DIR, 'shop_sessions.db')}",
    allow_origins=["*"],
    web=False,
)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(_UI_FILE)


app.mount(
    "/ui",
    StaticFiles(directory=_AGENTS_DIR, html=False),
    name="ui",
)


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
