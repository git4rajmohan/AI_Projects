言語 / Languages: [English](README.md) | **日本語**

---

# DocFlow — AI 文書解析・請求書承認プラットフォーム

**AI が読み取り、コードが判断し、人間がリスクを担う**請求書承認ワークフローです。請求書 PDF（画像のみのスキャンでも）は LLM がフィールドごとの信頼度付きで読み取りますが、金銭に関する判断はすべて決定論的な検証と順序付きポリシールールが行い、本当にリスクの高い請求書だけが、証拠一式と並べて提示された状態で人間のレビュアーに届きます。

> FastAPI · Ledger Room UI（単一 HTML/CSS/JS）· SQLite · PyMuPDF · Tesseract OCR · Ollama (live or mock) · pytest

## デモ

同梱の **DocFlow Ledger Room** UI（`ui/index.html`）のスクリーンショットです。API と同じ FastAPI アプリが `/` で配信します — プラム色のサイドバーに Review inbox / All invoices / Upload invoice、KPI ストリップ、クリックできる請求書台帳、根拠優先のケースファイルを備えています。承認・却下の前にサイドバーでレビュアー名を入力してください。Upload ダイアログから同梱サンプル PDF をワンクリックで再生できます。

**概要** — Review inbox のランディングページ（KPI ストリップと空状態）：

![DocFlow Ledger Room 概要](docs/screenshots/00_overview.png)

**All invoices** — 全シナリオの最終ステータスを 1 つの台帳で確認、ステータス絞り込みチップ付き：

![All invoices 台帳](docs/screenshots/ui_allinvoices.png)

**判断スタンプ + ワークフローストリップ** — 請求書 d2（請求 150、PO は 100）でポリシー判断 `EXCEPTION · R004-mismatch`、理由、パイプライン/人間ループのストリップを表示：

![数量不一致のケースファイル](docs/screenshots/ui_review_banner.png)

**根拠ファーストのケースファイル** — 原本プレビュー、フィールドごとの信頼度付き抽出結果、検証・マッチングチェック：

![抽出フィールドとチェックの証拠パネル](docs/screenshots/ui_review_evidence.png)

**請求書 vs PO — 明細単位** — 不一致箇所を並べて表示：Product A は 150 vs 100、Product B は一致：

![請求書 vs PO の明細比較テーブル](docs/screenshots/ui_review_mismatch_table.png)

**PO が見つからない例外（d5）** — ポリシー判断 `EXCEPTION · R003-missing-po` でレビュー待ち。アクションカードから Request info を実行：

![PO が見つからない例外の詳細](docs/screenshots/ui_review_missing_po_banner.png)

**重複ブロック（d3）** — R001 が重複請求書を登録前に却下し、アップロードダイアログに結果だけを表示：

![アップロードダイアログで却下された重複請求書](docs/screenshots/ui_duplicate_blocked.png)

- **Review inbox** には人間の対応待ちの例外だけが表示されます — 安全な少額請求書は現れません
- **Upload invoice** モーダルは任意の PDF を受け付け、同梱サンプルをワンクリックで再生できます
- **監査証跡** はステージごとにタイムスタンプ付きイベントを 1 件表示し、ペイロードを展開可能。数か月後でも再生できます

**完全ガイド：** [`userguide.html`](./userguide.html) — 新しい UI のスクリーンショット付き 4 タブ構成ウォークスルー（ピッチ、非技術者向け、技術者向け、用語集）。**シナリオのウォークスルー：** [`demo_script.md`](./demo_script.md)。段階的なテストマトリクス：[`howtotest.md`](./howtotest.md)。

## サンプルドキュメント（data/invoices/、10 シナリオ）

| sample | scenario | expected decision |
|---|---|---|
| `d1_normal` | normal ¥850k invoice, PO-12345 | MANAGER_REVIEW (R007 band) |
| `d2_qty_mismatch` | billed 150, PO says 100 | EXCEPTION (R004) |
| `d3_duplicate` | invoice number already paid | REJECT (R001), blocked pre-insert |
| `d4_bank_change` | bank account ≠ vendor master | HUMAN_REVIEW (R002) |
| `d5_missing_po` | PO-99999 not in the PO system | EXCEPTION (R003) |
| `d6_low_confidence` | degraded scan, confidence capped | HUMAN_REVIEW (R005) |
| `d7_high_value` | ¥1.2M invoice | FINANCE_REVIEW (R006) |
| `d8_currency_mismatch` | USD invoice vs JPY PO | EXCEPTION (R004) |
| `d9_small` | ¥60k, everything green | AUTO_APPROVE (R008) |
| `d10_scanned` | image-only scan (zero text layer) | MANAGER_REVIEW via OCR (HUMAN_REVIEW without Tesseract) |

サンプルは `tools/make_sample_invoices.py` で決定論的に再生成できます。各サンプルにはモック抽出と評価ハーネスが使う `*_ground_truth.json` が付属します。

## 実行方法

```bash
py -3.11 -m venv .venv
.venv/Scripts/pip install -r requirements.txt
copy .env.example .env    # then paste your Ollama key (or keep EXTRACTION_MODE=mock for offline)

# eval harness: 10 scenarios through the real pipeline → evaluation/report.md + results.json
.venv/Scripts/python.exe -m evaluation.run_eval

# API + Ledger Room UI（単一サーバー）— data/docflow.db が無い場合は先にシード
.venv/Scripts/python.exe -c "import app.db; app.db.seed('data/docflow.db')"
.venv/Scripts/python.exe -m uvicorn app.api.main:app --port 8000
#    → http://localhost:8000 を開く · サイドバーでレビュアー名を入力

# 旧 Streamlit レビュアー（任意・別ターミナル）
.venv/Scripts/python.exe -m streamlit run ui/reviewer.py

# tests
.venv/Scripts/python.exe -m pytest tests/ -q
```

各シナリオのセットアップと検証手順は [`howtotest.md`](./howtotest.md) にあります。プロジェクトは Windows 上の **Python 3.11/3.12** で開発されました。

## API ルート（app/api/main.py）

`GET /health` · `POST /invoices/upload` · `GET /invoices[?status=]` · `GET /invoices/{id}`
（監査イベントから組み立て） · `GET /invoices/{id}/audit` · `GET /invoices/{id}/document` ·
`POST /invoices/{id}/review` · `DELETE /invoices/{id}`（再テスト用削除、シード済みフィクスチャは拒否） · `GET /exceptions`

## テスト / 評価

```bash
.venv/Scripts/python.exe -m pytest tests/ -q          # 101 passed, 1 skipped (live LLM)
.venv/Scripts/python.exe -m evaluation.run_eval       # 6-level harness → report.md
```

評価ハーネスは 10 シナリオすべてを新しい DB で実パイプラインに通し、フィールド精度（クリティカルフィールド `total_amount` / `bank_account` / `vendor` は ×5 で重み付け）、マッチング精度、例外の検出率、誤承認、レイテンシ（平均 + p95）、削減されたレビュー時間の推定値を報告します。最新の同梱結果は [`evaluation/report.md`](./evaluation/report.md) にあります。サンプル評価セットでの結果は、**判断精度 1.0、マッチング精度 1.0、例外検出率 1.0、誤承認 0** です。これらは **10 のシード済みシナリオに対するサンプル/プロジェクト評価の結果**であり、一般的な本番性能の主張ではありません。

## 主要な AI エンジニアリングの概念

- フィールドごとの信頼度スコアリングと OCR フォールバックを備えたドキュメント AI
- 純粋関数としての決定論的ポリシーエンジン（判断パスに LLM を含まない）
- 証拠ファースト UI による Human-in-the-loop レビュー
- UI の状態機械を駆動する追記専用の監査証跡
- Mock ファーストの LLM テスト（オフラインで再生可能なデモとテストスイート）

## 安全性 / 信頼性

- 重複ガードは**挿入前**（孤立行なしの冪等性）
- 金額計算は常にコード側で再計算 — LLM が明記した合計金額は決して信用しません
- すべてのチェックは毎回の実行で必ず出力されます（チェックの欠落自体が不審です）
- OCR の優雅な劣化：Tesseract バイナリがなければ、画像のみのページは低品質として読み込まれ → 人間レビューへ。500 エラーにはなりません
- 修正は検証チェーン全体を再実行します（信頼度のすり替えなし）

## プロジェクト構成

```text
app/           ingest, extraction, validation, matching, policy, workflow, audit, api
ui/            Ledger Room UI（index.html、/ で配信）+ 旧 Streamlit reviewer.py（任意）
data/          sample invoices + ground truth (DB & uploads are gitignored, created at runtime)
evaluation/    6-level eval harness → report.md + results.json
tests/         pytest per phase (conftest regenerates samples)
tools/         make_sample_invoices.py, build_userguide.py, capture_screens.py
```

## このプロジェクトが他と違う点

LLM を*読み取り*に限定したドキュメント AI です。決定論的で順序付きのポリシーエンジンが金銭に関する判断をすべて行い、リスクの高い少数派は人間が担い、追記専用の監査証跡がすべての判断を再生可能にします。chat-with-PDF 型のデモとは異なり、ここでの AI コンポーネントは意図的に「信頼しない」対象であり、価値はその周囲にあります。

## AI 支援による開発

このプロジェクトは AI 支援のコーディングワークフローを用いて開発されました。アーキテクチャ、実装判断、テスト、デバッグ、検証は開発中に見直しと改善が行われました。
