# OpenAI Function Calling デモ

OpenAI の Function Calling 機能を使って、ユーザーの会話からツールの使用を自動判断するチャットアプリです。  
Streamlit で UI を構築しています。

---

## 機能

- チャット形式のUI（会話履歴の保持）
- GPT がユーザーの意図を判断して自動でツールを呼び出す
- ツール実行時に引数・結果をリアルタイムで画面に表示
- サイドバーにツール呼び出し履歴を表示

---

## 使えるツール

| ツール | 説明 | 入力例 |
|--------|------|--------|
| `get_weather` | 指定都市の天気を返す（モックデータ） | 「東京の天気は？」 |
| `calculate` | 数式を計算する | 「123 × 456 は？」 |
| `get_current_time` | 指定タイムゾーンの現在時刻を返す | 「今何時？」「東京の現在時刻は？」 |

---

## セットアップ

### 1. リポジトリをクローン（またはダウンロード）

```bash
git clone <repository-url>
cd OpenAI-api-functioncalling
```

### 2. 仮想環境を作成してパッケージをインストール

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 3. APIキーを設定

`.env` ファイルを編集し、OpenAI APIキーを設定します。

```
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxx
```

> APIキーは [OpenAI Platform](https://platform.openai.com/api-keys) から取得できます。

### 4. アプリを起動

```bash
.venv/bin/streamlit run app.py
```

ブラウザで `http://localhost:8501` が自動で開きます。

---

## ファイル構成

```
OpenAI-api-functioncalling/
├── app.py            # Streamlit メインアプリ
├── tools.py          # ツール定義・実行ロジック
├── requirements.txt  # 依存パッケージ
├── .env              # APIキー（Gitで管理しない）
└── .gitignore
```

---

## Function Calling の仕組み

```
ユーザー入力
  ↓
OpenAI API（tool_choice="auto"）
  ↓
GPT がツール呼び出しを判断
  ├─ ツールあり → 引数を生成 → ツール実行 → 結果をAPIに返す → 最終回答
  └─ ツールなし → そのまま回答
```

GPT はユーザーの発言を解析し、どのツールをどんな引数で呼ぶかを自動で決定します。  
アプリ側はその指示に従ってツールを実行し、結果を GPT に渡して最終的な回答を生成します。

---

## 動作環境

- Python 3.10 以上
- OpenAI API キー（gpt-4o-mini を使用）
