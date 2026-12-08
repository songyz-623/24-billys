<div align="center">

# 24 Billys

**あらゆる AI コーディングエージェントを、コンテキストが分離された自律進化型の専門家チームへ——外部サーバー不要・依存ゼロ・追加 API キー不要。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/依存ゼロ-Python標準ライブラリ%20%2B%20SQLite-2ea44f.svg)](#なぜ-24-billys-なのか)
[![Tests: 56 Passing](https://img.shields.io/badge/テスト-56%20件全合格-2ea44f.svg)](#互換性とテスト)
[![Agents](https://img.shields.io/badge/対応エージェント-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | **日本語** | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

『24人のビリー・ミリガン』に着想を得た **24 Billys** は、プロジェクトごとに司令塔ペルソナ **「Billy（ビリー）」** を配置します。タスクの内容に応じて必要な専門ロール（デザイナー、PM、アーキテクト、エンジニア、QA、セールス/グロース、セキュリティ監査など）を動的に「分裂」させ、独立した **サブエージェントのコンテキスト（スポットライト）** で作業を実行。**構造化ハンドオフ、要約メモリ（SQLite）、自己生成スキル**によってプロジェクトと共に成長します。

---

## 30 秒クイックスタート＆アップデート

**動作環境:** macOS / Linux / Windows、**Python 3.9+**（`pip install`・Docker・MCP サーバー・追加 API キーすべて不要）。

```sh
# ユニバーサル Agent Skill（Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes 全対応）
npx skills add songyz-623/24-billys

# インプレース更新（.billy/ 内のロール・記憶・ハンドオフは完全に保持されます）
npx skills update 24-billys -p      # プロジェクト単位
npx skills update 24-billys -g      # グローバル単位

# Claude Code / Codex プラグインマーケットプレイス（自動 Hooks 対応）
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# プロジェクト常駐ルール＆スタンドアロン CLI（~/.local/bin/billy）導入
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## なぜ 24 Billys なのか？

| 機能 | 従来の静的プロンプト / 単一エージェント | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **チーム編成** | 初日から固定ロールを大量注入 | **Billy** から開始し、実務に応じて専門ロールを動的に提案・分裂（`ask` / `auto`） |
| **コンテキスト分離** | UI・DB・QA・営業が 1 つのチャットで混濁 | **サブエージェント完全分離**＋トークン予算制御付き `brief`＋**構造化ハンドオフ** |
| **メモリ設計** | 会話全文コピーや巨大 Markdown | 単一 **SQLite (WAL + FTS5)**：要約＋ホスト `session_id` ポインタ＋複数語重み付け検索 |
| **権限＆衛生管理** | 全員全閲覧・古い決定が残存 | 3 段階 RBAC（`private` / 個別 `shared` / `public`）＋`BILLY_READER`＋`supersede` 履歴＋`consolidate` 圧縮＋`session skip` ロールバック |
| **性格の進化** | 表面的な口癖のみ | **根拠ベース進化**：実際の対立と妥協（`decisions`）を記録し `role.reflect` で判断基準を成長 |
| **スキル循環** | 手動コピペ | **全ホスト横断スキャン**＋OSS ライセンス＆SHA256 検証＋二軌試用＋**自己生成スキル（`draft` → `promote`）** |
| **マルチホスト共有** | IDE を変えると記憶喪失 | 同一プロジェクトなら全主要エージェントで同じ `.billy/` チームと記憶を共有 |
| **運用コスト** | MCP / Docker / ベクトル DB 必須 | **ゼロ。** Python 標準ライブラリ＋SQLite 単一ファイルのみ。 |

---

## コマンドリファレンス

すべてのコマンドは `--json` に対応し、ロールは名前または ID（`role_...`）で指定可能です。JSON 仕様は [commands.md](../../skills/24-billys/references/commands.md) を参照してください。

* **コアワークフロー**：`billy init`、`billy status`、`billy config`、`billy route --task "..."`、`billy brief <ロール> --task "..."`、`billy finish <ロール> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`、`billy dashboard --out-html .billy/dashboard.html`、`billy migrate-v1`
* **ロール管理（`persona`）**：`list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge` / `delete-preview` / `delete` / `export` / `import`
* **要約メモリ（`memory`）**：`add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **ハンドオフ・スキル・セッション**：`handoff list|show|create|accept|done|cancel`、`skill scan|search|acquire|bind|unbind|draft|drafts|promote`、`session skip|show|joint`

---

## 互換性とテスト

対応ホスト一覧は [docs/compatibility.md](../compatibility.md) をご覧ください。全 56 件の自動テスト実行：
```sh
python3 -m unittest discover -s tests -v
```

気に入っていただけたら **Star** ⭐ をお願いします！ライセンス：[MIT](../../LICENSE)。
