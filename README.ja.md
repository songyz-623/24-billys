<div align="center">

# 24 Billys

**あらゆる AI コーディングエージェントを、コンテキストが分離された自律進化型の専門家チームへ——外部サーバー不要・依存ゼロ・追加 API キー不要。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/依存ゼロ-Python標準ライブラリ%20%2B%20SQLite-2ea44f.svg)](#なぜ-24-billys-なのか)
[![Works With](https://img.shields.io/badge/対応エージェント-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](docs/compatibility.md)

[English](./README.md) · [简体中文](./README.zh-CN.md) · **日本語**

</div>

---

『24人のビリー・ミリガン』に着想を得た **24 Billys** は、プロジェクトごとに司令塔ペルソナ **「Billy（ビリー）」** を配置します。タスクの内容に応じて必要な専門ロール（デザイナー、PM、アーキテクト、エンジニア、QA、セールス/グロースなど）を動的に「分裂」させ、独立した **サブエージェントのコンテキスト（スポットライト）** で作業を実行。**構造化ハンドオフ、要約メモリ（SQLite）、自己生成スキル**によってプロジェクトと共に成長します。

---

## クイックインストール＆アップデート

**動作環境:** macOS / Linux / Windows、**Python 3.9+**（`pip install`・Docker・MCP サーバー・追加 API キーすべて不要）。

### 1. ユニバーサル Agent Skill（推奨・1行で主要エージェント全対応）
**Google Antigravity、Claude Code、OpenAI Codex、OpenCode、Cursor、Trae、Kimi Code CLI、Hermes Agent、Gemini CLI** などでそのまま動作します：

```sh
# プロジェクトへインストール（-g でグローバル導入）
npx skills add songyz-623/24-billys

# 導入前の確認
npx skills add songyz-623/24-billys --list

# アップデート（.billy/ 内のロール・記憶・ハンドオフは一切消えません）
npx skills update 24-billys -p      # プロジェクト単位
npx skills update 24-billys -g      # グローバル単位

# アンインストール
npx skills remove 24-billys
```

### 2. プラグインマーケットプレイス（自動セッション Hooks 対応）
* **Claude Code:**
  ```sh
  claude plugin marketplace add songyz-623/24-billys
  claude plugin install 24-billys
  claude plugin update 24-billys
  ```
* **OpenAI Codex:**
  ```sh
  codex plugin marketplace add songyz-623/24-billys
  codex plugin add 24-billys@billy-local
  ```

### 3. `install.py` によるプロジェクト常駐導入＆スタンドアロン CLI
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

# すべての対応エージェント向けに導入（再実行で安全にアップデート可能）
python3 install.py --project "/path/to/your-project" --agents all

# 全ホストのグローバル Skill ＋ スタンドアロン CLI（~/.local/bin/billy）を導入
python3 install.py --global-hosts all --install-cli
```

---

## なぜ 24 Billys なのか？

* **真のコンテキスト分離＆構造化ハンドオフ**：`route` → `brief`（トークン予算制御付き 6 セクション指示書）→ `finish` の 3 ステップでサブエージェントを並列・リレー実行。UI の議論でバックエンドや QA の文脈を汚染しません。
* **ゼロ膨張の要約メモリ（SQLite WAL + FTS5）**：チャット全文は保存せず、要約とホストの `session_id` ポインタのみを保存。複数語重み付け検索、3 段階アクセス制御（`private` / 個別 `shared` / `public` ＋ `BILLY_READER` 制御）、`supersede` 上書き履歴、`consolidate` 圧縮、「記録しない（`session skip`）」ロールバックを搭載。
* **根拠に基づく性格の進化**：実際の意見対立や妥協（`decisions`）を記録し、検証可能な根拠に紐づけて `role.reflect` で判断基準・個性を成長させます。
* **外部スキル検証＋プロジェクト専用スキルの自己生成**：全主要ホストのスキルを横断スキャン。オープンソースライセンス検証＋SHA256 スナップショット＋二軌検証（厳密 JSON / チェックリスト）に加え、ロール自身が `skill draft` → `skill promote` でプロジェクト専用 `SKILL.md` を育てられます。
* **マルチホスト共通チーム**：同じプロジェクトなら Antigravity / Claude Code / Codex / Cursor / Trae / OpenCode / Kimi / Hermes を行き来しても、**同じ `.billy/` チームと記憶を共有**します。
* **ロール統合・別プロジェクトへの持ち出し・HTML ダッシュボード**：`persona merge`、`persona export/import`（機密を除いた汎用嗜好のみ移行）、`billy dashboard --out-html` を標準搭載。

---

## コマンドリファレンス

すべてのコマンドは **`--json`** 指定に対応し、ロールは**ロール名**または**ID**で指定できます。詳細な JSON 仕様は [skills/24-billys/references/commands.md](skills/24-billys/references/commands.md) を参照してください。

### コアワークフロー
* `billy init [--split-mode ask|auto] [--style pragmatic|balanced|immersive]` — プロジェクト初期化（旧 v1 データの自動移行対応）
* `billy status` / `billy config [...]` — ステータス確認・設定変更
* `billy route --task "<タスク>"` — 既存ロールのスコアリングと新規分裂の提案
* `billy brief <ロール> --task "<タスク>" [--handoff <ID>] [--budget 2500]` — サブエージェント向けクリーン指示書を生成
* `billy finish <ロール> --task "..." --outcome "..." [--to <次ロール>] [--deliverable ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--complete-handoff <ID>] [--sid ...] [--turn ...]` — 引き継ぎ・要約記憶・セッション ID を一括保存
* `billy dashboard [--out-md <path>] [--out-html <path>]` — チーム看板（Markdown / スタンドアロン HTML）を出力

### ロール管理（`persona`）
* `billy persona list` / `show <ロール>` / `create <職業> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...]`
* `billy persona edit <ロール> [...]` / `personality <ロール> "..."` / `rename <ロール> <新職業>` / `learn <ロール> "<手法>"`
* `billy persona sleep|wake <ロール>` / `merge <元> <先>` / `delete-preview <ロール>` / `delete <ロール> [--keep-shared <ID>]`
* `billy persona export <ロール>` / `import <名前またはパス>`

### メモリ・ハンドオフ・スキル・セッション
* **メモリ**：`billy memory add|search|list|share|supersede|consolidate|forget`
* **ハンドオフ**：`billy handoff list|show|create|accept|done|cancel`
* **スキル**：`billy skill scan|search|acquire|bind|unbind|draft|drafts|promote`
* **セッション**：`billy session skip|show|joint`

---

## テスト＆ライセンス

```sh
python3 -m unittest discover -s tests -v
```

対応ホスト一覧は [docs/compatibility.md](docs/compatibility.md) をご覧ください。ライセンス：[MIT](LICENSE)。
