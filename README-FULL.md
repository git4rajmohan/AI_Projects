<div align="center">

# AI / ML Engineering Portfolio

Practical AI/ML projects covering agentic AI, multi-agent orchestration, A2A interoperability, RAG, knowledge engineering, AI safety, document intelligence, generative BI, vision, voice AI, agent observability, and classical NLP/ML.

![Projects](https://img.shields.io/badge/Projects-21-007a5a)
![Areas](https://img.shields.io/badge/Areas-7-007a5a)
![Ollama Cloud](https://img.shields.io/badge/Ollama%20Cloud-007a5a?logo=ollama&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-f55036)
![LiteLLM](https://img.shields.io/badge/LiteLLM-202a33)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)

[English](README-FULL.md) | [日本語](https://github.com/git4rajmohan/AI_Projects/blob/main/README-FULL_ja.md)

</div>

## Portfolio Map

21 projects across 7 areas.

| Area | Projects | Key Technologies |
|---|---:|---|
| [Agentic AI & Multi-Agent Systems](./01-Agentic-AI/) | 7 | Google ADK, LangGraph, MCP, Agno, LangChain LCEL, a2a-sdk |
| [RAG & Knowledge Engineering](./02-RAG-Knowledge/) | 5 | LangGraph, LlamaIndex, ChromaDB, Qdrant, Neo4j |
| [AI Safety & Quality Engineering](./03-AI-Safety-Quality/) | 2 | NeMo Guardrails, LLM Judges, PII Detection |
| [Applied AI](./04-Applied-AI/) | 4 | OCR, Document AI, Voice AI, Vision, FastAPI |
| [Generative BI](./GenBI_for_Agents/) | 1 | WrenAI, MDL, DuckDB, Ollama Cloud, LiteLLM, Qdrant |
| [NLP & Machine Learning](./05-NLP-Machine-Learning/) | 1 | scikit-learn, NLTK, spaCy |
| [Agent Observability & Evaluation](./04-Applied-AI/Agent-Evaluation-Labs/) | 1 | Arize Phoenix, OpenTelemetry, LLM-as-a-Judge |
| **Total** | **21** | |

```mermaid
flowchart TD
    ROOT["AI / ML Engineering Portfolio - 21 projects"] --> N1["Agentic AI and Multi-Agent Systems - 7 projects"]
    ROOT --> N2["RAG and Knowledge Engineering - 5 projects"]
    ROOT --> N3["AI Safety and Quality Engineering - 2 projects"]
    ROOT --> N4["Applied AI - 4 projects"]
    ROOT --> N5["Generative BI - 1 project"]
    ROOT --> N6["NLP and Machine Learning - 1 project"]
    ROOT --> N7["Agent Observability and Evaluation - 1 project"]
```

## What I Build

- Agentic AI and multi-agent workflows
- LLM tool and MCP orchestration
- Production-oriented RAG and knowledge systems
- LLM/RAG evaluation and quality engineering
- AI safety and prompt-injection defenses
- Document intelligence and validation workflows
- Generative BI — governed text-to-SQL over a semantic layer (WrenAI)
- Voice and multimodal AI pipelines
- Classical NLP and machine-learning systems

## Featured Projects

| Project | Demonstrates |
|---|---|
| [AgentFlow — Dynamic Multi-Agent Workflow & Skill Orchestrator](./01-Agentic-AI/AgentFlow-Orchestrator/) | Dynamic multi-agent orchestration |
| [Agentic AI MCP Tool Orchestration Platform](./01-Agentic-AI/MCP-Tool-Orchestration/) | MCP & tool orchestration |
| [Agentic AI Multi-Agent Mindmap Orchestrator](./01-Agentic-AI/MultiAgent-Mindmap/) | Iterative multi-agent review loop |
| [Production RAG Documentation Assistant](./02-RAG-Knowledge/Production-RAG/) | Retrieval engineering |
| [LLM Guardrails & AI Safety Defense Lab](./03-AI-Safety-Quality/LLM-Guardrails/) | AI safety |
| [RAG Evaluation & LLM Quality Engineering Harness](./02-RAG-Knowledge/RAG-Evaluation-Harness/) | AI quality/evaluation |

## Projects by Category

### Agentic AI & Multi-Agent Systems

| Project | AI Capability | Technology |
|---|---|---|
| [AgentFlow Orchestrator](./01-Agentic-AI/AgentFlow-Orchestrator/) | Dynamic multi-agent workflow/DAG generation | Google ADK, FastAPI, React |
| [MCP Tool Orchestration](./01-Agentic-AI/MCP-Tool-Orchestration/) | MCP tool ecosystem & tool calling | MCP, Agno, Streamlit |
| [E-Commerce Multi-Agent](./01-Agentic-AI/MultiAgent-Ecommerce/) | Hierarchical specialized agents | Google ADK, LiteLLM |
| [Order Returns & Fraud Agent](./01-Agentic-AI/OrderReturns-Fraud-Agent/) | Stateful business workflow + HITL | LangGraph, FastAPI, SQLite |
| [Hospital Appointment Agent](./01-Agentic-AI/Hospital-Appointment-Agent/) | LLM extraction + deterministic calendar | LangChain LCEL, Twilio SMS |
| [Multi-Agent Mindmap](./01-Agentic-AI/MultiAgent-Mindmap/) | 3-agent iterative review/refinement | Streamlit, Ollama, markmap.js |
| [Agent2Agent (A2A) Explorer](./01-Agentic-AI/Agent2Agent-Explorer/) | Remote A2A agent discovery, validation & delegation | a2a-sdk, Streamlit, FastAPI, SQLite |

### RAG & Knowledge Engineering

| Project | AI Capability | Technology |
|---|---|---|
| [Production RAG Assistant](./02-RAG-Knowledge/Production-RAG/) | Retrieval engineering + regression evaluation | LangGraph, ChromaDB, BM25 |
| [Enterprise Knowledge Assistant](./02-RAG-Knowledge/Enterprise-Knowledge-Assistant/) | Hybrid vector + BM25 + graph retrieval | LlamaIndex, Qdrant, Cognee |
| [RAG Evaluation Harness](./02-RAG-Knowledge/RAG-Evaluation-Harness/) | RAG/LLM quality measurement | RAGAS, pytest, LLM judge |
| [LLM Wiki](./02-RAG-Knowledge/LLM-Wiki/) | Document-to-knowledge-base generation | FastAPI, React, D3 |
| [Knowledge Graph Builder](./02-RAG-Knowledge/Knowledge-Graph-Builder/) | Graph-native construction & querying | Google ADK, Neo4j, SSE |

### AI Safety & Quality Engineering

| Project | AI Capability | Technology |
|---|---|---|
| [LLM Guardrails Defense Lab](./03-AI-Safety-Quality/LLM-Guardrails/) | Dedicated AI safety controls | NeMo Guardrails, Colang, Groq |
| [AI-Safe Support Ticket Classifier](./03-AI-Safety-Quality/Safe-Support-Ticket/) | Security controls in AI workflow | LangGraph, PII redaction, judge LLM |

### Applied AI

| Project | AI Capability | Technology |
|---|---|---|
| [DocFlow Document Intelligence](./04-Applied-AI/DocFlow-Document-Intelligence/) | Invoice AI reads, deterministic policy decides | FastAPI, Streamlit, PyMuPDF, Tesseract OCR |
| [Research Voice Agent](./04-Applied-AI/Research-Voice-Agent/) | Agents plan, tools act → finished podcast | Google ADK, Ollama gpt-oss:120b, edge-tts, faster-whisper |
| [MaintAI Decision Platform](./04-Applied-AI/DecisionModelDemo/) | Decision models classify, policy decides, LLM explains | Streamlit, SQLite, Ollama TEV1, scikit-learn |
| [VisionFlow Video Analytics](./04-Applied-AI/VisionFlow/) | YOLO11 detection + tracking + counting discipline | Ultralytics YOLO11, ByteTrack/BoT-SORT, OpenCV |

### Generative BI

| Project | AI Capability | Technology |
|---|---|---|
| [GenBI for Agents](./GenBI_for_Agents/) | Governed text-to-SQL: semantic layer plans, LLM reasons, engine executes | WrenAI, DuckDB, Ollama Cloud gpt-oss:120b, LiteLLM, Qdrant |

### NLP & Machine Learning

| Project | AI Capability | Technology |
|---|---|---|
| [Sentiment Analysis Pipeline](./05-NLP-Machine-Learning/Sentiment-Analysis/) | Classical NLP/ML | scikit-learn, TF-IDF, NLTK, spaCy |

### Agent Observability & Evaluation

| Project | AI Capability | Technology |
|---|---|---|
| [Agent Evaluation Labs](./04-Applied-AI/Agent-Evaluation-Labs/) | LLM agent observability & evaluation (tracing + LLM judge) | Arize Phoenix, OpenTelemetry, Streamlit, DuckDB |

## Technical Coverage

| Area | Technologies |
|---|---|
| LLM / AI | Ollama · Ollama Cloud · Groq · LiteLLM |
| Agentic AI | Google ADK · LangGraph · LangChain · Agno · MCP · a2a-sdk |
| RAG / Knowledge | ChromaDB · Qdrant · Neo4j · LlamaIndex · Cognee · BM25 · RRF |
| Evaluation | RAGAS · LLM-as-a-Judge · pytest · Golden Datasets · Arize Phoenix · OpenTelemetry |
| AI Safety | NeMo Guardrails · Colang · Prompt Injection · PII Detection |
| Applied AI | OCR · Document Intelligence · STT · TTS · Voice AI · Computer Vision (YOLO11, ByteTrack) |
| Application | FastAPI · Streamlit · React · SQLite |

## Cross-Cutting AI Engineering

| Focus | Practices |
|---|---|
| Evaluation | RAGAS · LLM-as-a-judge · Golden datasets · Regression testing |
| Safety | Prompt injection detection · PII detection · Jailbreak detection |
| Reliability | Deterministic validation · Human-in-the-loop · Evidence gating · Checkpointing |

## Project Selection Guide

| Looking for | Projects |
|---|---|
| Agentic AI | [AgentFlow Orchestrator](./01-Agentic-AI/AgentFlow-Orchestrator/) · [MCP Tool Orchestration](./01-Agentic-AI/MCP-Tool-Orchestration/) · [E-Commerce Multi-Agent](./01-Agentic-AI/MultiAgent-Ecommerce/) · [Order Returns & Fraud](./01-Agentic-AI/OrderReturns-Fraud-Agent/) · [Hospital Appointment](./01-Agentic-AI/Hospital-Appointment-Agent/) · [Multi-Agent Mindmap](./01-Agentic-AI/MultiAgent-Mindmap/) · [A2A Explorer](./01-Agentic-AI/Agent2Agent-Explorer/) |
| RAG / Knowledge Engineering | [Production RAG](./02-RAG-Knowledge/Production-RAG/) · [Enterprise Knowledge Assistant](./02-RAG-Knowledge/Enterprise-Knowledge-Assistant/) · [RAG Evaluation Harness](./02-RAG-Knowledge/RAG-Evaluation-Harness/) · [LLM Wiki](./02-RAG-Knowledge/LLM-Wiki/) · [Knowledge Graph Builder](./02-RAG-Knowledge/Knowledge-Graph-Builder/) |
| AI Safety | [LLM Guardrails](./03-AI-Safety-Quality/LLM-Guardrails/) · [AI-Safe Support Ticket](./03-AI-Safety-Quality/Safe-Support-Ticket/) |
| Applied AI | [DocFlow Document Intelligence](./04-Applied-AI/DocFlow-Document-Intelligence/) · [Research Voice Agent](./04-Applied-AI/Research-Voice-Agent/) · [MaintAI Decision Platform](./04-Applied-AI/DecisionModelDemo/) · [VisionFlow Video Analytics](./04-Applied-AI/VisionFlow/) |
| Generative BI / Text-to-SQL | [GenBI for Agents](./GenBI_for_Agents/) |
| Classical NLP/ML | [Sentiment Analysis](./05-NLP-Machine-Learning/Sentiment-Analysis/) |
| Agent Observability & Evaluation | [Agent Evaluation Labs](./04-Applied-AI/Agent-Evaluation-Labs/) |

## How to Navigate

| Document | Purpose |
|---|---|
| **README-FULL.md** (this file) | Portfolio overview and navigation |
| [README-FULL_ja.md](./README-FULL_ja.md) | Japanese version of this page |
| [README.md](./README.md) | Site landing page with entry options |
| [PORTFOLIO_INDEX.md](./PORTFOLIO_INDEX.md) | Detailed catalog with architecture, differentiation, and links |
| [welcome.html](./welcome.html) | Interactive welcome page |
| [Live portfolio site](https://git4rajmohan.github.io/AI_Projects/) | Published portfolio site |
| **Project READMEs** | Implementation details per project |

## AI-Assisted Development

This portfolio was developed using AI-assisted coding workflows with VS Code. AI tools were used to accelerate implementation, while architecture, integration, testing, debugging and validation were reviewed and refined during development.
