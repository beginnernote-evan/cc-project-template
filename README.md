# cc-project-template

『ハーネス＆ループで自走するAI駆動開発』（技術評論社、2026年）のサンプルコードリポジトリです。
要件定義から設計・実装・コードレビュー・テストまでを一貫して進めるための、Claude Code 用プロジェクトテンプレートです（cc は Claude Code の略です）。

> 本リポジトリは書籍のサンプルであり、Anthropic の公式プロジェクトではありません。

## 書籍情報

| 項目 | 内容 |
|---|---|
| 書名 | 『ハーネス＆ループで自走するAI駆動開発』 |
| ISBN | 978-4-297-16043-2 |
| 出版社 | 技術評論社 |
| 書籍ページ | <https://gihyo.jp/book/2026/978-4-297-16043-2> |

テンプレートの仕組みと使い方は、書籍の第5章「プロジェクトテンプレートの説明」で解説しています。

## 前提条件

- Claude Code
- Docker と VS Code（Dev Containers 拡張機能）… `.devcontainer/` の隔離コンテナで動かす場合（コンテナは GitHub Copilot 用で、Claude Code は含まれません）

## クイックスタート

```bash
git clone https://github.com/noriyukitakei/cc-project-template.git
cd cc-project-template
claude
```

Claude Code が起動したら、次のコマンドを実行します。

```text
/initial-project   … アイデア検討 → 要件定義 → 基本設計 → 詳細設計（最初に一度）
/feature           … 機能の追加（実装・コードレビュー・テストまで）
```

> 初回の起動時に、`.mcp.json` の Playwright MCP サーバーを使うか確認されるので、承認してください。

## GitHub Copilot で使う場合に必要なファイル

VS Code の GitHub Copilot では、`.github/` のファイルを使います。対象は、RTOS 上の組み込み C++ アプリケーションと、開発用の Python ツールです。別のリポジトリで使う場合は、次のファイルを**同じ配置のまま**コピーしてください。

### 必須

`/initial-project` と `/feature` を最後まで動かすために必要です。

| ファイル | 役割 |
|---|---|
| `.github/copilot-instructions.md` | 工程の順序、成果物の置き場所、共通ルール |
| `.github/harness-config.yaml` | RTOS、マイコン、ビルド環境、準拠規格、実機テストの設定。未定の項目は `TBD` のままでよい |

**スキル**（`.github/skills/<名前>/`。`SKILL.md` と、同じフォルダのテンプレートをまとめてコピー）

| 名前 | 役割 |
|---|---|
| `initial-project` | 入口。設計書一式の作成 |
| `feature` | 入口。機能の追加 |
| `requirements-definition`、`basic-design`、`detailed-design` | 設計書の作成 |
| `unit-testing`、`integration-testing`、`system-testing` | テスト仕様書の作成 |
| `code-review-loop`、`code-review-conventions` | コードレビューの進め方と共通の基準 |
| `test-loop` | テストの生成、実行、修正の進め方 |
| `googletest-conventions` | C++ のテストの書き方（C++ を使う場合） |
| `pytest-conventions` | Python のテストの書き方（Python を使う場合） |

**エージェント**（`.github/agents/<名前>.agent.md`）

| 名前 | 役割 |
|---|---|
| `reviewer-security`、`reviewer-correctness`、`reviewer-performance`、`reviewer-maintainability` | 4つの観点でのコードレビュー |
| `testspec-writer` | テスト仕様書の作成 |
| `test-to-code` | テストコードの作成と修正 |
| `test-runner` | テストの実行と、失敗原因の分類 |

### 任意（推奨）

| ファイル | 役割 | ない場合 |
|---|---|---|
| `.github/hooks/lint.json`、`.github/hooks/scripts/lint_edited_file.py` | ファイルの編集後に自動で検査 | 自動の検査が行われない |
| `.clang-format` | C++ の書式。プロジェクトの規約に合わせて変更する | フックを使う場合、C++ の書式を正しく検査できない |
| `.github/hooks/tests/` | フック自体のテスト | 動作に影響しない |

### Copilot では不要

`CLAUDE.md`、`.claude/`、`.mcp.json` は Claude Code 用です。

> `.claude/settings.json` にフックを登録すると、Copilot もそれを読み込みます。`.github/hooks/` と同じ処理を登録しないでください。

### 必要なツール

| ツール | 用途 |
|---|---|
| VS Code と GitHub Copilot | ハーネスの実行 |
| Python 3 | フックの実行、Python ツールの開発 |
| pytest | Python のテスト |
| C++17 以上に対応したコンパイラ、CMake、GoogleTest | PC 上での C++ のテスト |
| ruff、clang-format | フックによる検査 |

`.devcontainer/` の開発コンテナを使う場合は、Python 以下のツールがすべて入っています。初回に `bash .devcontainer/verify.sh` をコンテナ内で実行し、環境を確認してください。対象マイコン用のコンパイラは含まれません。

### 使い始める手順

1. 上記のファイルを配置し、VS Code でフォルダを開いて信頼する（信頼していないフォルダではフックが動かない）
2. 決まっている値を `.github/harness-config.yaml` に記入する
3. Copilot Chat で `/initial-project` を実行し、設計書を作る
4. `/feature` を実行し、機能を追加する

## 書籍との対応

| やりたいこと | 書籍の解説 |
|---|---|
| 全体像とディレクトリ構成をつかむ | 5-1 ディレクトリ構成と全体像 |
| まず一周試す | 5-2 まず使ってみる ― ToDo アプリで一周する |
| 設計書を作る（`/initial-project`） | 5-3 初期化のドキュメント作成 |
| 機能を追加する（`/feature`） | 5-4 実装とコードレビュー |
| テスト仕様書を作る | 5-5 テスト仕様書の作成 |
| テストコードを作って実行する | 5-6 テストコードの作成と実行 |
| 隔離コンテナ・権限設定・フック | 5-7 開発環境と強制の層 |

工程の順序や成果物の置き場所の正本は [`CLAUDE.md`](./CLAUDE.md) です。

## ライセンス

本リポジトリのサンプルコードは [MIT License](./LICENSE) のもとで公開しています。

## お問い合わせ

本書に関するお問い合わせについては、[技術評論社の書籍ページ](https://gihyo.jp/book/2026/978-4-297-16043-2)のフォームをご使用ください。
