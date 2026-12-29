<div align="center">

# AI / ML エンジニアリング・ポートフォリオ

エージェント AI、マルチエージェント・オーケストレーション、A2A 相互運用性、RAG、ナレッジエンジニアリング、AI セーフティ、ドキュメントインテリジェンス、生成 BI、コンピュータビジョン、音声 AI、Agent オブザーバビリティ、古典的な NLP/ML を扱う、実践的な AI/ML プロジェクト 21 件のコレクションです。

![Projects](https://img.shields.io/badge/Projects-21-007a5a)
![Areas](https://img.shields.io/badge/Areas-7-007a5a)
![Ollama Cloud](https://img.shields.io/badge/Ollama%20Cloud-007a5a?logo=ollama&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-f55036)
![LiteLLM](https://img.shields.io/badge/LiteLLM-202a33)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)

[English](./README-FULL.md) | 日本語

</div>

## ポートフォリオ・マップ

7 領域 · 21 プロジェクト

| 領域 | プロジェクト数 | 主な技術 |
|---|---:|---|
| [エージェント AI & マルチエージェントシステム](./01-Agentic-AI/) | 7 | Google ADK, LangGraph, MCP, Agno, LangChain LCEL, a2a-sdk |
| [RAG & ナレッジエンジニアリング](./02-RAG-Knowledge/) | 5 | LangGraph, LlamaIndex, ChromaDB, Qdrant, Neo4j |
| [AI セーフティ & 品質エンジニアリング](./03-AI-Safety-Quality/) | 2 | NeMo Guardrails, LLM ジャッジ, PII 検出 |
| [応用 AI (Applied AI)](./04-Applied-AI/) | 4 | OCR, ドキュメント AI, 音声 AI, コンピュータビジョン, FastAPI |
| [生成 BI (Generative BI)](./GenBI_for_Agents/) | 1 | WrenAI, MDL, DuckDB, Ollama Cloud, LiteLLM, Qdrant |
| [NLP & 機械学習](./05-NLP-Machine-Learning/) | 1 | scikit-learn, NLTK, spaCy |
| [Agent オブザーバビリティ & 評価](./04-Applied-AI/Agent-Evaluation-Labs/README.ja.md) | 1 | Arize Phoenix, OpenTelemetry, LLM-as-a-Judge |
| **合計** | **21** | |

```mermaid
flowchart LR
    ROOT["AI / ML エンジニアリング・ポートフォリオ: 21 プロジェクト"] --> N1["エージェント AI: 7"]
    ROOT --> N2["RAG & ナレッジ: 5"]
    ROOT --> N3["AI セーフティ: 2"]
    ROOT --> N4["応用 AI: 4"]
    ROOT --> N5["生成 BI: 1"]
    ROOT --> N6["NLP & ML: 1"]
    ROOT --> N7["オブザーバビリティ: 1"]
```

## 構築できること

- エージェント AI / マルチエージェントワークフロー
- LLM 工具と MCP オーケストレーション
- 本番指向の RAG・ナレッジシステム
- LLM/RAG 評価と品質エンジニアリング
- AI セーフティとプロンプトインジェクション防御
- ドキュメントインテリジェンスと検証ワークフロー
- 生成 BI — セマンティックレイヤー上のガバナンス付き text-to-SQL (WrenAI)
- 音声・マルチモーダル AI パイプライン
- 古典的 NLP・機械学習システム

## 注目プロジェクト

| プロジェクト | デモ内容 |
|---|---|
| [AgentFlow — 動的マルチエージェントワークフロー & スキルオーケストレーター](./01-Agentic-AI/AgentFlow-Orchestrator/README.ja.md) | 動的マルチエージェントオーケストレーション |
| [エージェント AI MCP ツールオーケストレーションプラットフォーム](./01-Agentic-AI/MCP-Tool-Orchestration/README.ja.md) | MCP とツールオーケストレーション |
| [エージェント AI マルチエージェント・マインドマップオーケストレーター](./01-Agentic-AI/MultiAgent-Mindmap/README.ja.md) | 反復型マルチエージェントレビューループ |
| [本番 RAG ドキュメントアシスタント](./02-RAG-Knowledge/Production-RAG/README.ja.md) | 検索エンジニアリング |
| [LLM ガードレール & AI セーフティ防御ラボ](./03-AI-Safety-Quality/LLM-Guardrails/README.ja.md) | AI セーフティ |
| [RAG 評価 & LLM 品質エンジニアリングハーネス](./02-RAG-Knowledge/RAG-Evaluation-Harness/README.ja.md) | AI 品質・評価 |

## カテゴリ別プロジェクト

### エージェント AI & マルチエージェントシステム

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [AgentFlow オーケストレーター](./01-Agentic-AI/AgentFlow-Orchestrator/README.ja.md) | 動的マルチエージェントワークフロー/DAG 生成 | Google ADK, FastAPI, React |
| [MCP ツールオーケストレーション](./01-Agentic-AI/MCP-Tool-Orchestration/README.ja.md) | MCP ツールエコシステムとツール呼び出し | MCP, Agno, Streamlit |
| [E コマース・マルチエージェント](./01-Agentic-AI/MultiAgent-Ecommerce/README.ja.md) | 階層型専門エージェント | Google ADK, LiteLLM |
| [注文返品 & 不正防止エージェント](./01-Agentic-AI/OrderReturns-Fraud-Agent/README.ja.md) | ステートフル業務ワークフロー + HITL | LangGraph, FastAPI, SQLite |
| [病院予約エージェント](./01-Agentic-AI/Hospital-Appointment-Agent/README.ja.md) | LLM 抽出 + 決定論的カレンダー | LangChain LCEL, Twilio SMS |
| [マルチエージェント・マインドマップ](./01-Agentic-AI/MultiAgent-Mindmap/README.ja.md) | 3 エージェント反復レビュー/改善 | Streamlit, Ollama, markmap.js |
| [Agent2Agent (A2A) エクスプローラー](./01-Agentic-AI/Agent2Agent-Explorer/README.ja.md) | リモート A2A エージェントの探索・検証・委譲 | a2a-sdk, Streamlit, FastAPI, SQLite |

### RAG & ナレッジエンジニアリング

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [本番 RAG アシスタント](./02-RAG-Knowledge/Production-RAG/README.ja.md) | 検索エンジニアリング + 回帰評価 | LangGraph, ChromaDB, BM25 |
| [エンタープライズ・ナレッジアシスタント](./02-RAG-Knowledge/Enterprise-Knowledge-Assistant/README.ja.md) | ハイブリッド (ベクトル + BM25 + グラフ) 検索 | LlamaIndex, Qdrant, Cognee |
| [RAG 評価ハーネス](./02-RAG-Knowledge/RAG-Evaluation-Harness/README.ja.md) | RAG/LLM 品質測定 | RAGAS, pytest, LLM ジャッジ |
| [LLM Wiki](./02-RAG-Knowledge/LLM-Wiki/README.ja.md) | ドキュメントからナレッジベース生成 | FastAPI, React, D3 |
| [ナレッジグラフビルダー](./02-RAG-Knowledge/Knowledge-Graph-Builder/README.ja.md) | グラフネイティブな構築と照会 | Google ADK, Neo4j, SSE |

### AI セーフティ & 品質エンジニアリング

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [LLM ガードレール防御ラボ](./03-AI-Safety-Quality/LLM-Guardrails/README.ja.md) | 専用 AI セーフティ制御 | NeMo Guardrails, Colang, Groq |
| [AI セーフ・サポートチケット分類器](./03-AI-Safety-Quality/Safe-Support-Ticket/README.ja.md) | AI ワークフロー内のセキュリティ制御 | LangGraph, PII マスキング, ジャッジ LLM |

### 応用 AI (Applied AI)

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [DocFlow ドキュメントインテリジェンス](./04-Applied-AI/DocFlow-Document-Intelligence/README.ja.md) | 請求書は AI が読み取り、決定論的ポリシーが判定 | FastAPI, Streamlit, PyMuPDF, Tesseract OCR |
| [リサーチ音声エージェント](./04-Applied-AI/Research-Voice-Agent/README.ja.md) | エージェントが計画し、ツールが動いてポッドキャスト化 | Google ADK, Ollama gpt-oss:120b, edge-tts, faster-whisper |
| [MaintAI 意思決定プラットフォーム](./04-Applied-AI/DecisionModelDemo/README.ja.md) | 決定モデルが分類し、ポリシーが判定し、LLM が説明 | Streamlit, SQLite, Ollama TEV1, scikit-learn |
| [VisionFlow 動画分析](./04-Applied-AI/VisionFlow/README.ja.md) | YOLO11 検出 + 追跡 + カウント規律 | Ultralytics YOLO11, ByteTrack/BoT-SORT, OpenCV |

### 生成 BI (Generative BI)

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [GenBI for Agents](./GenBI_for_Agents/) | ガバナンス付き text-to-SQL: セマンティックレイヤーが計画し、LLM が推論し、エンジンが実行 | WrenAI, DuckDB, Ollama Cloud gpt-oss:120b, LiteLLM, Qdrant |

### NLP & 機械学習

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [感情分析パイプライン](./05-NLP-Machine-Learning/Sentiment-Analysis/README.ja.md) | 古典的 NLP/ML | scikit-learn, TF-IDF, NLTK, spaCy |

### Agent オブザーバビリティ & 評価

| プロジェクト | AI 機能 | 技術 |
|---|---|---|
| [Agent Evaluation Labs](./04-Applied-AI/Agent-Evaluation-Labs/README.ja.md) | LLM エージェントのオブザーバビリティと評価 (トレーシング + LLM ジャッジ) | Arize Phoenix, OpenTelemetry, Streamlit, DuckDB |

## 技術カバレッジ

| 領域 | 技術 |
|---|---|
| LLM / AI | Ollama · Ollama Cloud · Groq · LiteLLM |
| エージェント AI | Google ADK · LangGraph · LangChain · Agno · MCP · a2a-sdk |
| RAG / ナレッジ | ChromaDB · Qdrant · Neo4j · LlamaIndex · Cognee · BM25 · RRF |
| 評価 | RAGAS · LLM-as-a-Judge · pytest · ゴールデンデータセット · Arize Phoenix · OpenTelemetry |
| AI セーフティ | NeMo Guardrails · Colang · プロンプトインジェクション · PII 検出 |
| 応用 AI (Applied AI) | OCR · ドキュメントインテリジェンス · STT · TTS · 音声 AI · コンピュータビジョン (YOLO11, ByteTrack) |
| アプリケーション | FastAPI · Streamlit · React · SQLite |

## AI エンジニアリング横断要素

| 領域 | 実践内容 |
|---|---|
| 評価 | RAGAS · LLM-as-a-judge · ゴールデンデータセット · 回帰テスト |
| セーフティ | プロンプトインジェクション検出 · PII 検出 · ジェイルブレイク検出 |
| 信頼性 | 決定論的検証 · Human-in-the-loop · エビデンスゲーティング · チェックポイント |

## プロジェクト選びのガイド

| 探している内容 | プロジェクト |
|---|---|
| エージェント AI | [AgentFlow オーケストレーター](./01-Agentic-AI/AgentFlow-Orchestrator/README.ja.md) · [MCP ツールオーケストレーション](./01-Agentic-AI/MCP-Tool-Orchestration/README.ja.md) · [E コマース・マルチエージェント](./01-Agentic-AI/MultiAgent-Ecommerce/README.ja.md) · [注文返品 & 不正防止](./01-Agentic-AI/OrderReturns-Fraud-Agent/README.ja.md) · [病院予約](./01-Agentic-AI/Hospital-Appointment-Agent/README.ja.md) · [マルチエージェント・マインドマップ](./01-Agentic-AI/MultiAgent-Mindmap/README.ja.md) · [A2A エクスプローラー](./01-Agentic-AI/Agent2Agent-Explorer/README.ja.md) |
| RAG / ナレッジエンジニアリング | [本番 RAG](./02-RAG-Knowledge/Production-RAG/README.ja.md) · [エンタープライズ・ナレッジアシスタント](./02-RAG-Knowledge/Enterprise-Knowledge-Assistant/README.ja.md) · [RAG 評価ハーネス](./02-RAG-Knowledge/RAG-Evaluation-Harness/README.ja.md) · [LLM Wiki](./02-RAG-Knowledge/LLM-Wiki/README.ja.md) · [ナレッジグラフビルダー](./02-RAG-Knowledge/Knowledge-Graph-Builder/README.ja.md) |
| AI セーフティ | [LLM ガードレール](./03-AI-Safety-Quality/LLM-Guardrails/README.ja.md) · [AI セーフ・サポートチケット](./03-AI-Safety-Quality/Safe-Support-Ticket/README.ja.md) |
| 応用 AI | [DocFlow ドキュメントインテリジェンス](./04-Applied-AI/DocFlow-Document-Intelligence/README.ja.md) · [リサーチ音声エージェント](./04-Applied-AI/Research-Voice-Agent/README.ja.md) · [MaintAI](./04-Applied-AI/DecisionModelDemo/README.ja.md) · [VisionFlow](./04-Applied-AI/VisionFlow/README.ja.md) |
| 生成 BI / Text-to-SQL | [GenBI for Agents](./GenBI_for_Agents/) |
| 古典的 NLP/ML | [感情分析](./05-NLP-Machine-Learning/Sentiment-Analysis/README.ja.md) |
| Agent オブザーバビリティと評価 | [Agent Evaluation Labs](./04-Applied-AI/Agent-Evaluation-Labs/README.ja.md) |

## ナビゲーション

| ドキュメント | 目的 |
|---|---|
| **README-FULL_ja.md** (このファイル) | 日本語ポートフォリオ概要とナビゲーション |
| [README-FULL.md](./README-FULL.md) | 英語版ポートフォリオ概要 |
| [README.md](./README.md) | サイトのランディングページ |
| [PORTFOLIO_INDEX.md](./PORTFOLIO_INDEX.md) | 詳細カタログ — 全プロジェクトのアーキテクチャ・差別化ポイント・リンク |
| [welcome.html](./welcome.html) | インタラクティブなウェルカムページ |
| [ライブポートフォリオ](https://git4rajmohan.github.io/AI_Projects/) | 公開ポートフォリオサイト |
| **各プロジェクトの README** | 実装の詳細 |

## AI 支援開発

本ポートフォリオは、VS Code を用いた AI 支援コーディングワークフローで開発しました。AI ツールで実装を加速しつつ、アーキテクチャ、統合、テスト、デバッグ、検証は開発中にレビュー・改良しています。

### 日本語版のご案内 / 日本語ポートフォリオ

- **[GitHub ポートフォリオ](https://github.com/git4rajmohan/AI_Projects/blob/main/README.ja.md)** - 日本語版・プロジェクト一覧
- **[LinkedIn](https://www.linkedin.com/in/seevaram-rajmohan-04a4a04a/)**

---

*詳細カタログ: [PORTFOLIO_INDEX.md](./PORTFOLIO_INDEX.md) · ライブページ: [git4rajmohan.github.io/AI_Projects](https://git4rajmohan.github.io/AI_Projects/)*
