<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys Banner" width="100%" />

# 24 Billys

**あらゆる AI コーディングエージェントを、コンテキストが分離された自律進化型の専門家チームへ——外部サーバー不要・依存ゼロ・追加 API キー不要。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/依存ゼロ-Python標準ライブラリ%20%2B%20SQLite-2ea44f.svg)](#なぜ-24-billys-なのか)
[![Tests: 72 Passing](https://img.shields.io/badge/テスト-72%20件全合格-2ea44f.svg)](#互換性とテスト)
[![Agents](https://img.shields.io/badge/対応エージェント-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | **日本語** | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

『24人のビリー・ミリガン』に着想を得た **24 Billys** は、プロジェクトごとに司令塔ペルソナ **「Billy（ビリー）」** を配置します。実務の要求に応じて専門ロール（デザイナー、PM、アーキテクト、フロントエンド、バックエンド、QA、セールス/グロース、セキュリティ監査など）を動的に「分裂」させ、各専門家を独立した **サブエージェントのコンテキスト（「スポットライト / The Spot」）** で実行し、**構造化ハンドオフ・要約メモリ（SQLite）・自己生成スキル**でチームを進化させます。

> **UI の美意識、DB マイグレーション、QA チェックリスト、営業コピーを 1 つの肥大化したチャットに詰め込むのはもう終わりにしましょう。**
> 1 プロジェクトに 1 つの進化するチーム。専門家ごとにクリーンなコンテキスト。主要エージェント間でシームレスに共有。


---

## ライブスポットライトビジュアライザー（`billy ui`）

Python 標準ライブラリのみ（npm・React・CDN 不要）で「ザ・スポット」上の人格、ハンドオフ、RBAC 記憶隔離をリアルタイム可視化。

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## 30 秒クイックスタート＆アップデート

**動作環境:** macOS / Linux / Windows、**Python 3.9+**（`pip install`・Docker・MCP サーバー・追加 API キーすべて不要）。

### 1. ユニバーサル Agent Skill（推奨・1行で主要エージェント全対応）
**Google Antigravity、Claude Code、OpenAI Codex、OpenCode、Cursor、Trae、Kimi Code CLI、Hermes Agent、Gemini CLI** などでそのまま動作します：

```sh
# プロジェクトへインストール（-g でグローバル導入）
npx skills add songyz-623/24-billys

# 導入前の確認
npx skills add songyz-623/24-billys --list

# インプレース更新（.billy/ 内のロール・記憶・ハンドオフは一切消えません）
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

## 動作メカニズム（「スポットライト」アーキテクチャ）

```mermaid
flowchart TD
    U[ユーザーからの依頼] --> B["Billy (メインセッションのルーター / 門番)"]
    B -->|"1. billy route"| CLI["billy CLI (依存ゼロのローカルエンジン)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"軽微な雑務"| DIRECT[Billy が直接処理]
    B -->|"専門タスク: billy brief"| SUB["独立した新規サブエージェント ('スポットライト')\nロールカード + 担当境界 + 専用スキル\n+ 関連要約メモリ + 引き継ぎ書"]
    SUB -->|"並列またはリレー実行"| OUT[設計書 / プロトタイプ / コード / テスト / GTM案]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"ハンドオフ + 要約メモリ + 会話IDを原子的保存"| DB
    SUB -->|"簡潔な結果報告"| B
    B -->|"統合レポート / 次の担当へ引き継ぎ"| U
```

### 実戦ワークフロー例
1. ユーザー：*「カレンダー予定リマインダーを作りたい。シンプルな設計とプロトタイプを出して。」*
2. **Billy** が `route` を実行し、**「デザイナー」**（背景・能力・担当/非担当境界・美意識付き）の分裂を提案。クリーンな指示書を作成して独立サブエージェントを起動します。
3. 進行中に追加依頼：*「初期段階から製品を深く理解させたいので、優秀なセールス担当も入れて。」*
4. **Billy** は即座に **「セールス」** を分裂させ、デザイナーとセールスそれぞれに**並列のスポットライト指示書**を組み立てて同時実行——デザイナーは営業トークに邪魔されず UX に集中し、セールスは設計書から訴求ポイントと初期獲得戦略を逆算します。
5. 各ロールは完了時に `billy finish` を呼び出し、**構造化ハンドオフ**、**要約メモリ**、**実セッション ID**を原子的に保存します。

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
| **運用コスト** | MCP / Docker / ベクトル DB 必須 | **ゼロ。** Python 3.9+ 標準ライブラリ＋SQLite 単一ファイルのみ。 |

---

## 主なハイライト

* **人間が読めるロールカード + 堅牢な DB**：各ロールは編集可能な `.billy/roles/<ロール>.md`、動的メモリ・ハンドオフ・履歴は `.billy/billy.db`（WAL + FTS5）に保存。
* **マルチホスト共通ブレイン**：朝は Antigravity、昼は Claude Code、夜は Trae や Cursor へ切り替えても、同じチーム・同じ記憶・同じハンドオフを引き継ぎます。
* **職業名ガード**：一時的なタスク名ロールの乱立を防ぎ、持続的な職種名へ整理（ID 維持リネーム対応）。
* **ロール統合＆別プロジェクト持ち出し**：`persona merge` で重複ロールを統合。`persona export/import` で機密を含まない汎用嗜好のみを次プロジェクトへ移植可能。
* **自己生成プロジェクトスキル**：反復ワークフローを `skill draft` で起草し、確認後に `skill promote` で正式化・ロールへバインド。
* **スタンドアロン HTML ダッシュボード**：`billy dashboard --out-html .billy/dashboard.html` でチーム全体を一望。
* **v1 からの非破壊自動移行**：旧 `.billy/skills/24-billys/` や `.billy/hosts/*` を `init` / `install.py` 時に自動移行。

---

## コマンドリファレンス

全コマンドで `--json` を利用でき、ロールは名前または ID（`role_...`）で指定可能です。JSON 仕様は [commands.md](../../skills/24-billys/references/commands.md) を参照してください。

### コアワークフロー
| コマンド | 説明 |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | プロジェクト初期化（v1 データ自動移行対応） |
| `billy status` / `billy config [...]` | ステータス確認・設定変更 |
| `billy route --task "<タスク>"` | 既存ロールのスコアリングと新規分裂の提案 |
| `billy brief <ロール> --task "<タスク>" [--handoff <ID>] [--budget 2500]` | トークン予算制御付きの 6 セクション指示書を生成 |
| `billy finish <ロール> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <ID>] [--sid ...] [--turn ...]` | 引き継ぎ・要約記憶・セッション ID を一括保存 |
| `billy dashboard [--out-md <path>] [--out-html <path>]` / `billy migrate-v1` | チーム看板出力 / 手動 v1 移行 |

<details>
<summary><strong>ロール管理コマンド（<code>billy persona ...</code> 全 13 種）</strong></summary>

* `list` / `show <ロール>` / `create <職業> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <ロール> [...]` / `personality <ロール> "..."` / `rename <ロール> <新職業>` / `learn <ロール> "<手法>"`
* `sleep <ロール>` / `wake <ロール>` / `merge <元> <先>` / `delete-preview <ロール>` / `delete <ロール> [--keep-shared ID]`
* `export <ロール> [--dest ...]` / `import <名前またはパス> [--as ...]`

</details>

<details>
<summary><strong>メモリ・ハンドオフ・スキル・セッション（全 26 種）</strong></summary>

* **メモリ（`memory`）**：`add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **ハンドオフ（`handoff`）**：`list` / `show` / `create` / `accept` / `done` / `cancel`
* **スキル（`skill`）**：`scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **セッション（`session`）**：`skip <sid> <turn>` / `show <sid>` / `joint <ロール1> <ロール2>`

</details>

---

## プロジェクト構成（`.billy/`）

```text
.billy/
├── billy.db                 # 統合 SQLite DB（WAL + FTS5：記憶・ハンドオフ・セッション・イベント）
├── config.json              # プロジェクト設定（split_mode / style / brief_budget_tokens / max_active_roles）
├── roles/                   # 編集可能な Markdown ロールカード
├── skills/                  # 自己生成プロジェクトスキル（_drafts/ は未承認ドラフト）
├── skill-data/              # SHA256 検証済み外部スキルスナップショットと試用証跡
└── runtime/                 # install.py で配置される依存ゼロローカルランタイム
```

---

## 互換性とテスト

対応ホスト一覧は [docs/compatibility.md](../compatibility.md) をご覧ください。全 56 件の自動テスト実行：
```sh
python3 -m unittest discover -s tests -v
```

気に入っていただけたら **Star** ⭐ をお願いします！ライセンス：[MIT](../../LICENSE)。

---

## コミュニティ

* **Discord に参加**：[![Join Discord](https://img.shields.io/badge/Discord-コミュニティに参加-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
