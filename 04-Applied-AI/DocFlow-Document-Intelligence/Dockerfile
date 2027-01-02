FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir fastapi "uvicorn[standard]" pydantic pydantic-settings pymupdf openai requests python-multipart

COPY app ./app
COPY ui ./ui
COPY data/invoices ./data/invoices

RUN mkdir -p data/uploads

EXPOSE 8000

# Seed vendor/PO fixtures once, then serve FastAPI (API + Ticket Triage-style Ledger Room UI on /).
CMD ["sh", "-c", "python -c \"import app.db; app.db.seed()\" && uvicorn app.api.main:app --host 0.0.0.0 --port 8000"]
