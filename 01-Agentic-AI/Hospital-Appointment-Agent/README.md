<div align="center">

<img src="docs/logo.svg" width="72" height="72" alt="Clinic check-in logo">

# Hospital Appointment Scheduler & Confirmation Bot

A deterministic appointment service for clinics: **LangChain (LCEL)** extracts intent and **FastAPI + Pydantic** run the booking logic, with a single-file check-in console in front.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-green)](https://python.langchain.com/)
[![Ollama](https://img.shields.io/badge/LLM-Ollama%20Cloud-white?logo=ollama)](https://ollama.com/)
[![Twilio](https://img.shields.io/badge/SMS-Twilio-red?logo=twilio&logoColor=white)](https://www.twilio.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md)

</div>

> Part of the [AI_Projects](../README.md) showcase — a curated collection of AI/ML projects.

The LLM turns free-form text into structured intent. Python code makes every appointment decision — calendar checks, slot selection, and confirmations — so the AI never decides the booking itself.

## Screenshots

| Book a visit | Choose a time |
|:---:|:---:|
| ![Chat console with a confirmed queue ticket](docs/screenshots/01-chat.png) | ![Week availability calendar](docs/screenshots/02-calendar.png) |
| **My bookings** | **Messages** |
| ![Bookings table with masked phone numbers](docs/screenshots/03-bookings.png) | ![SMS message history](docs/screenshots/04-sms-history.png) |

## Demo Video

<p align="center">
  <a href="https://youtu.be/sgDtnwn00KU">
    <img src="https://img.youtube.com/vi/sgDtnwn00KU/maxresdefault.jpg" width="720" alt="Hospital Appointment Scheduler demo video">
  </a>
</p>

## Features

### Conversational Chat Bot
- Natural-language booking: *"I want to book a cardiology appointment for John Doe next Monday at 2pm"*
- LLM-powered intent extraction → structured appointment fields via LangChain LCEL + Pydantic
- Booking confirmation cards with patient, department, scheduled time, masked phone, and SMS SID
- Quick-action chips (Book / Reschedule / Cancel / Inquiry) and session-aware multi-turn chat

### Admin Console
- **Calendar — Week View**: 7-day × 8-slot availability grid with color-coded status rails
- **Booking History**: searchable table with masked phone numbers (click-to-reveal), SMS SIDs
- **SMS History**: full audit trail of sent messages with mode badges (twilio / mock / seed / error)
- Live health status pill in the app bar (model + SMS mode at a glance)

### Check-in Console UI
- Top-bar layout with four tabs: Book a visit, Choose a time, My bookings, Messages
- Four-step progress tracker (Who → Where → When → Confirm) above the chat
- Confirmed bookings render as a queue ticket with masked phone number and SMS SID
- Live status pill in the header showing service status, model, and SMS mode
- Light "clinic check-in" theme using Archivo and Public Sans fonts, dot-grid backdrop, and inline SVG icons
- Custom SVG favicon, keyboard focus rings, reduced-motion support, responsive down to mobile

## What It Does

1. **Parses** raw natural-language input (text/email/SMS)
2. **Extracts** structured appointment variables (intent, date/time, department, contact info) via LLM
3. **Checks** a mock Calendar API for availability
4. **Sends** an SMS confirmation via Twilio (or mock equivalent)
5. **Returns** a structured JSON execution summary

## How It Works

```mermaid
flowchart TD
    A["Raw text: chat, email, SMS"] --> B["LLM extraction: LangChain LCEL + Pydantic parser"]
    B --> C["ExtractedAppointment fields"]
    C --> D{"Slot available?"}
    D -->|Yes| E["Book slot"]
    D -->|No| F["Suggest next available slot"]
    E --> G["Send SMS confirmation: Twilio or mock"]
    F --> G
    G --> H["ExecutionSummary"]
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM Orchestration | LangChain (LCEL) — `langchain`, `langchain-core`, `langchain-openai` |
| LLM Provider | Ollama Cloud (`gpt-oss:120b`) via local OpenAI-format proxy |
| API Framework | FastAPI + Uvicorn |
| Data Validation | Pydantic v2 |
| Testing | pytest + pytest-asyncio |
| SMS | Twilio (mock by default) |
| Container | Docker (proxy + API in one image via `start.sh`) |

## Web Console

The UI is served at `http://127.0.0.1:8000/` — a single-file `app/static/index.html` (no Node, no build step).

| Endpoint | Purpose |
|----------|---------|
| `GET /` | Check-in web console (chat + admin views) |
| `GET /api/health` | Service health (status, model, SMS mode) |
| `POST /api/chat` | Conversational booking (session-aware) |
| `POST /api/chat/reset` | Reset a chat session |
| `GET /api/calendar/week` | 7-day availability grid |
| `GET /api/calendar/bookings` | All bookings |
| `GET /api/sms/history` | SMS audit trail |
| `POST /api/appointment` | Direct scheduling API (JSON in/out) |

## Setup

### 1. Create virtual environment & install dependencies

```powershell
cd 01-Agentic-AI\Hospital-Appointment-Agent   # from the repository root
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in your Ollama Cloud API key:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:
```
OLLAMA_API_KEY=your_real_key_from_ollama_com
```

Get your key from: https://ollama.com/settings/keys

### 3. Start the Ollama Cloud Proxy

**This must be running before you start the app or run integration tests.**

```powershell
.\.venv\Scripts\python.exe ollama_cloud_proxy.py
```

The proxy listens on `http://127.0.0.1:11435/v1` and translates OpenAI-format requests to Ollama Cloud native format.

### 4. Run the API server

In a new terminal:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

API docs: http://127.0.0.1:8000/docs

### 5. Run tests

```powershell
.\.venv\Scripts\Activate.ps1
pytest tests/ -v
```

> Unit tests mock the LLM chain — no proxy or Ollama Cloud needed.

### 6. Run with Docker

The image starts the Ollama Cloud proxy and the FastAPI app on port 8000. `.env` is not baked into the image; pass it at runtime.

```powershell
docker build -t hospital-appointment-agent .
docker run --rm -p 8000:8000 --env-file .env hospital-appointment-agent
```

## Project Structure

<details>
<summary>Show file tree</summary>

```text
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI entry point + web UI serving
│   ├── schemas.py           # Pydantic schemas (input/output/extraction)
│   ├── chain.py             # LangChain LCEL pipeline + orchestrator
│   ├── services.py          # Mock Calendar & SMS services
│   ├── config.py            # Environment configuration (pydantic-settings)
│   └── static/
│       └── index.html       # Single-file check-in console (no build step)
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Shared fixtures
│   ├── test_chain.py        # Extraction & orchestrator tests
│   └── test_api.py          # FastAPI endpoint tests
├── docs/
│   ├── logo.svg             # Project logo
│   └── screenshots/         # UI screenshots for README
├── data/
│   └── appointments.db      # SQLite store (bookings, SMS records)
├── ollama_cloud_proxy.py    # OpenAI→Ollama format translator
├── Dockerfile               # Container image (proxy + API)
├── .dockerignore
├── start.sh                 # Starts proxy, then uvicorn
├── .env                     # API keys (gitignored)
├── .env.example             # Template for .env
├── .gitignore
├── requirements.txt
├── pytest.ini
├── Instruction.md           # Original spec
├── README.md
└── README.ja.md             # Japanese README
```

</details>

## API Usage

<details>
<summary>Show request and response examples</summary>

### POST /api/appointment

```bash
curl -X POST http://127.0.0.1:8000/api/appointment \
  -H "Content-Type: application/json" \
  -d '{
    "raw_text": "I need to book a cardiology appointment for John Doe on 2026-09-07 at 14:00. My phone is +15551234567.",
    "channel": "web"
  }'
```

**Response:**
```json
{
  "status": "confirmed",
  "extracted": {
    "intent": "schedule",
    "patient_name": "John Doe",
    "department": "cardiology",
    "preferred_datetime": "2026-09-07T14:00:00",
    "contact_phone": "+15551234567",
    "contact_email": null,
    "notes": null
  },
  "scheduled_datetime": "2026-09-07T14:00:00",
  "confirmation_message_sid": "MOCK_SID_abc123",
  "message": "Appointment confirmed for 2026-09-07 at 14:00. SMS sent (SID: MOCK_SID_abc123)."
}
```

### GET /api/health

```bash
curl http://127.0.0.1:8000/api/health
```

</details>

## Configuration

<details>
<summary>Show environment variables</summary>

| Env Var | Description | Default |
|---------|-------------|---------|
| `OLLAMA_API_KEY` | Ollama Cloud API key | (required) |
| `OPENAI_API_KEY` | Dummy key for langchain-openai | `ollama-cloud-proxy` |
| `OPENAI_API_BASE` | Proxy endpoint | `http://127.0.0.1:11435/v1` |
| `OLLAMA_MODEL` | Ollama model with `openai/` prefix | `openai/gpt-oss:120b` |
| `TWILIO_ACCOUNT_SID` | Twilio SID (`mock` = mock mode) | `mock` |
| `TWILIO_AUTH_TOKEN` | Twilio token | `mock` |
| `TWILIO_FROM_NUMBER` | Twilio sender number | `+10000000000` |
| `APP_HOST` | API host | `127.0.0.1` |
| `APP_PORT` | API port | `8000` |

</details>

## Available Ollama Cloud Models

<details>
<summary>Show models</summary>

- `gpt-oss:120b` (default)
- `gpt-oss:20b`
- `glm-5.2`
- `kimi-k2.6`
- `deepseek-v4-flash`

To change the model, edit `OLLAMA_MODEL` in `.env`.

</details>

## Notes

- **No LangGraph / no vector retrievers** — strictly linear LCEL pipeline per spec.
- **Mock services** — Calendar and SMS are mock by default. Set real Twilio creds in `.env` to enable actual SMS.
- **Proxy required** — The Ollama Cloud proxy must be running before the app can make LLM calls.
