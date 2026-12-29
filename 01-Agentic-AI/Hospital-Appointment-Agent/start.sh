#!/bin/sh
# start ollama cloud proxy in background, then the fastapi app in foreground
python ollama_cloud_proxy.py &
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
