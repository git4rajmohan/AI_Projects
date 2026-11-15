# GenBI for Agents — WrenAI + Ollama Cloud によるガバナンス付き Text-to-SQL BI

Languages: [English](./README.md) | **日本語**

[Ollama Cloud](https://ollama.com) 上で [WrenAI](https://github.com/Canner/WrenAI) の本番スタックをフル稼働させ、GraphQL API 経由で全機能をライブ検証した生成 BI (GenBI) ワークスペースです。ビジネスの質問を自然言語で投げると、セマンティックモデル (MDL) を経由したガバナンス付き SQL が生成・検証・修正され、自身のエンジン上で実行され、表 + チャート + 説明文として返されます。ビジネスルールのインストラクションや質問/SQL ペアのメモリが毎回のプロンプトを制御します。

**最重要ルール:** LLM はデータベースに直接アクセスしません。セマンティックモデルに対して SQL を計画し、その計画が検証・修正ループで正されるだけでなく、最終クエリを実行するのはエンジンだけです。

- 📖 **詳細ガイド:** [WrenAI_Userguide.html](./WrenAI_Userguide.html) — エレベーターピッチ、非技術者向け/技術者向けガイド、用語集、GraphQL 検証ログ(リプレイ可能)
- 🎬 **デモ動画:** `render_demo_video.py` で `wrenai_demo.mp4`(14 シーン、1920×1080)を PIL + ffmpeg で再生成できます
- 🗃️ **サンプルデータ:** 4 テーブルの EC サイトデータ(顧客 20 件・商品 18 件・注文 352 件・注文明細 874 件)。`wrenai_init_sql.sql`(DuckDB 初期化 SQL)と `sample_ecommerce.sqlite`(SQLite 版)を同梱

## 構成

| パス | 内容 |
|---|---|
| `WrenAI/` | WrenAI ソースのベンダー版(上流 `main` + レガシー製品スタック: `docker/`, `wren-ui`, `wren-ai-service`, `wren-engine`, `wren-launcher`)。Ollama Cloud 向けの設定済み config を同梱 |
| `WrenAI/docker/config.yaml` | 動作確認済みの LiteLLM 設定: チャット → Ollama Cloud `gpt-oss:120b`、Embedding → ローカル `nomic-embed-text` |
| `WrenAI/docker/.env.example` | Compose 用環境変数テンプレート(`OLLAMA_API_KEY` を記入。実キーの `.env` はコミットしない) |
| `WrenAI/check_setup.py` | スモークテスト: Ollama Cloud チャット往復 + `wren_langchain` インポート確認 |
| `create_sample_db.py` | サンプルデータの決定論的ジェネレーター。`--verify` で SQLite と DuckDB を相互検証 |
| `wrenai_init_sql.sql` | UI の init SQL(または bootstrap)に貼り付けてエンジンへサンプルデータを投入 |
| `sample_ecommerce.sqlite` | 同じサンプルデータの SQLite 版(WrenAI 外のローカル分析用) |
| `render_demo_video.py` | 機能デモ MP4 のスライドレンダラー(ASCIIのみ、ナレーション帯はアンバー色) |
| `WrenAI_Userguide.html` | 単一ファイルのユーザーガイド — 10 機能をライブ検証、GraphQL コールはリプレイ可能 |

## スタックの仕組み

1 つのブリッジネットワーク上の 5 コンテナ:

```
質問(自然言語)を入力
   └─ wren-ui :3000          Next.js アプリ + GraphQL API /api/graphql
        └─ wren-ai-service :5555   LLM パイプライン: UNDERSTANDING → SEARCHING → PLANNING
                                   → GENERATING → (CORRECTING) → FINISHED
             ├─ gpt-oss:120b @ https://ollama.com/v1   (チャット、あなたのAPIキー)
             ├─ nomic-embed-text @ localhost:11434     (Embedding、ローカルOllama)
             └─ Qdrant :6333      スキーマ/インストラクション/SQLペアのメモリ
        └─ wren-engine :8080       Apache DataFusion MDL プランナー → DuckDB 実行
        └─ ibis-server :8000       22+ ウェアハウスコネクタ
出力: ガバナンス付き SQL + 表 + チャート + 説明文。全ステップが検査可能
```

主要な設計判断:

- **チャットはクラウド、Embedding はローカル** — ollama.com はチャットモデルのみ提供(`/v1/embeddings` は 404)。そのため推論は Ollama Cloud の課金キー 1 本で、768 次元の Embedder はローカル Ollama で無料稼働。
- **`api_key_name` 間接参照** — `config.yaml` はシークレットではなく環境変数の名前を持つだけ。キーは `docker/.env`(git 無視)にのみ存在。
- **製品はレガシー v1、エンジン/SDK は main** — text-to-SQL パイプラインは上流 `legacy/v1` ブランチ(docker イメージ 0.29〜0.32)、`main` は組み込み LLM なしのエージェント向けセマンティックエンジンへ進化。このチェックアウトは両方を保持。
- **GraphQL を検証サーフェスに** — UI は 1 つの API のクライアントにすぎず、検証済みの全機能は JSON POST 1 回で再生可能。

## ライブ検証結果(2026-11)

稼働中のスタックに対し 10/10 機能がグリーン — すべて `POST http://localhost:3000/api/graphql` で再現可能:

| 機能 | Mutation/Query | 結果 |
|---|---|---|
| Text-to-SQL asking task | `createAskingTask` / `askingTask` | 3/3 FINISHED、ガバナンス付き SQL |
| SQL 修正リトライ | 内蔵パイプライン | 不適切な表現 → 実行可能な SQL に修正 |
| 実行 + 行取得 | `previewData` | エンジンから実際の行を返却 |
| スレッド + 説明文 | `createThread`, `threadResponse` | Markdown 形式の説明 + SQL |
| チャート生成 | チャートパイプライン | BAR チャートシーン |
| チャート調整 | チャートパイプライン (`adjustment: true`) | BAR → PIE |
| ビジネスインストラクション | `createInstruction` | 永続化、Qdrant インデックス化 |
| SQL ペアメモリ | `createSqlPair` | 永続化、few-shot リコール |
| リレーション | `createRelation` | `MANY_TO_ONE orders→customers`、MDL join 登録 |
| 計算フィールド | `createCalculatedField` | エンジン検証済み (`id=105`)、デプロイ SUCCESS |

さらに: ダッシュボードアイテムとレイアウトの永続化、プロジェクトレベル 6 件 + スレッドレベル 2 件の推奨質問の生成 FINISHED。

## クイックスタート

```bash
# 0) 前提: Docker、Python 3.10+、nomic-embed-text 取り込み済みのローカル Ollama、
#    Ollama Cloud の API キー (https://ollama.com)

# 1) キーを設定(このファイルは絶対にコミットしない)
cd GenBI_for_Agents/WrenAI/docker
cp .env.example .env            # OLLAMA_API_KEY を記入

# 2) スタック起動(初回は約 2 GB のイメージを取得)
docker compose --env-file .env up -d

# 3) Embedding 用にローカル Ollama を起動
#    http://localhost:11434 で nomic-embed-text を取得済みにする

# 4) UI を開いてサインアップ
#    http://localhost:3000

# 5) DuckDB 接続 → wrenai_init_sql.sql を init SQL に貼る →
#    4 テーブルを選択 → モデルをデプロイ → 最初の質問を投入
```

Python 側(セマンティックレイヤーに対する CLI/SDK):

```powershell
.venv\Scripts\activate
python -m pip install -e WrenAI\core\wren
python -m pip install WrenAI\sdk\wren-langchain
python WrenAI\check_setup.py          # ollama cloud チャット + インポートのスモークテスト
python create_sample_db.py --verify   # サンプルデータ再生成 + 相互検証
```

エージェント側クライアント(OpenAI 互換 SDK):

```python
from dotenv import load_dotenv; load_dotenv()
from openai import OpenAI
client = OpenAI(base_url=os.environ["OLLAMA_BASE_URL"] + "/v1",
                api_key=os.environ["OLLAMA_API_KEY"])
# モデル: OLLAMA_MODEL (デフォルト gpt-oss:120b)
```

## 質問例(サンプルデータセット)

- "Which are the top 3 cities with the highest number of orders?" → ウィンドウ関数クエリ → サンパウロ・リオ・ベロオリゾンテ
- "Top 5 product categories by shipping cost" → 5 段 CTE クエリ → チャートシーン + 説明文
- "Show invalid columns" → 意図的に不正な表現 → エラーではなく無害なプレースホルダー付きの実行可能 SQL に修正

## セキュリティに関する注意

- **`.env` は絶対にコミットしない** — 実キーは git 無視対象の `.env`(ルート、`WrenAI/.env`、`WrenAI/docker/.env`)にのみ保持。コミットされるのはプレースホルダー入りテンプレート `*.env.example` のみ。
- ルート `.gitignore` は `.env`、`*.sqlite`、仮想環境、生成物を除外。
- 上流 docker 環境変数サンプルの PostHog API キーは、上流が同梱する公開クライアント側アナリティクストークンです(`TELEMETRY_ENABLED=false` で無効化済み)。
- デモ動画(`.mp4`)はコミットしていません。必要なら `render_demo_video.py` で再生成してください。

## 上流とライセンス

WrenAI は [Canner/WrenAI](https://github.com/Canner/WrenAI) からベンダーされています(AGPL-3.0 / Apache-2.0 / CC-BY-4.0 の三重ライセンス — `WrenAI/LICENSE*` 参照)。[AI/ML Engineering Portfolio](../../README-FULL.md) の一部です。
