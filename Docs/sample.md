# RAG MCP サーバー ドキュメント

## 概要
RAG (Retrieval-Augmented Generation) は、文書検索とテキスト生成を組み合わせた手法です。
このプロジェクトでは、ローカル文書をベクトル化して保存し、類似検索を行う MCP サーバーを提供します。

## アーキテクチャ

### コンポーネント
- **文書ローダー**: 様々な形式の文書を読み込みます
- **チャンク分割**: 文書を小さな断片に分割します
- **埋め込みモデル**: テキストをベクトルに変換します (sentence-transformers)
- **ベクトルストア**: 埋め込みベクトルを保存・検索します (ChromaDB)
- **MCP サーバー**: LLM からのリクエストを処理します

### 対応形式
- プレーンテキスト (.txt)
- Markdown (.md)
- CSV (.csv)
- JSON (.json)
- YAML (.yaml, .yml)
- PDF (.pdf)

## セットアップ手順

1. Python 3.10 以上をインストール
2. uv をインストール: `pip install uv`
3. 依存関係をインストール: `uv sync`
4. Docs フォルダに文書を配置
5. サーバー起動: `uv run python -m rag_mcp.server`

## 使用方法

### search_docs
文書から関連コンテンツを検索します。

パラメータ:
- query: 検索クエリ (必須)
- top_k: 返却する結果数 (デフォルト: 5)

### reindex
すべての文書を再インデックスします。

### list_sources
インデックス済みのソース一覧を表示します。
