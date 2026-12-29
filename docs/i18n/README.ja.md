<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · **日本語** · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys はプロジェクトの AI チームを手元の Markdown と SQLite に保存します。開発ツールを替えても、担当者、ファイル、判断の理由、残った作業を確認できます。

> 昨日、フロントエンド担当が決済画面を仕上げました。今日は別のエディターで同じプロジェクトを開き、「あのボタン、もう少し青くして」と頼みます。

ビリーは前回の担当者とファイルを探し、完了した仕事に今回の変更を紐づけます。履歴がなければ小さな変更は自分で処理します。返信がない場合、評価は未確認のままです。

[Skill](#skill) · [プロジェクトルール](#project) · [CLI](#terminal) · [ネイティブプラグイン](#plugins) · [更新と削除](#upgrade) · [ピクセルステージ](#stage) · [コマンド早見表](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## 使い方に合わせて選ぶ

入口は一つで十分です。必要なときだけ呼ぶなら Skill、ツールに作業ルールを読ませるならプロジェクトへのインストールを選べます。端末だけでも使えます。

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**更新前に旧版を停止し、`.billy/` ディレクトリ全体をバックアップしてください。自動バックアップの対象は SQLite のみです。旧版は新しいデータベースに書き込めません。** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

Node.js があれば対象プロジェクトで次を実行し、ツールを選びます。手動で導入する場合は [skills/24-billys/](../../skills/24-billys/) フォルダーごとツールのスキルディレクトリにコピーします。

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

グローバルに導入する場合は `-g` を追加します。

<a id="project"></a>

### プロジェクトルール

このリポジトリで実行します。対象を絞るには `all` を表の引数に置き換えます。複数指定はスペースで区切ります。パスは対象プロジェクトからの相対パスです。

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| ツール | install.py | ルールファイル | Skill / CLI |
| --- | --- | --- | --- |
| Claude Code | `--agents claude-code` | `CLAUDE.md` | `.claude/skills` |
| Cursor | `--agents cursor` | `AGENTS.md` / `.cursor/rules/24-billys.mdc` | `.agents/skills` |
| Gemini CLI | `--agents gemini` | `GEMINI.md` | `.agents/skills` |
| GitHub Copilot | `--agents copilot` | `.github/copilot-instructions.md` | `.agents/skills` |
| Google Antigravity | `--agents antigravity` | `AGENTS.md` | `.agents/skills` |
| Hermes Agent | `--agents hermes` | `AGENTS.md` | `.agents/skills` |
| Kimi Code CLI | `--agents kimi` | `AGENTS.md` | `.kimi/skills` |
| OpenAI Codex | `--agents codex` | `AGENTS.md` | `.agents/skills` |
| OpenCode | `--agents opencode` | `AGENTS.md` | `.agents/skills` |
| Trae | `--agents trae` | `.trae/rules/24-billys.md` | `.trae/skills` |
| CLI | `--agents cli` | — | `.billy/runtime/scripts/billy_cli.py` |

[compatibility.md](../compatibility.md) · [SKILL.md](../../skills/24-billys/SKILL.md) · [install.py](../../install.py)

以下はソースディレクトリで実行します。複数のツールは一つの `--agents` にまとめて指定します。

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · デモを試す

SQLite 対応の Python 3.9 以降を使います。このリポジトリでデモを試し、Ctrl+C で終了して対象のディレクトリに移動します。外部パッケージ、アカウント、追加の API キーは不要です。

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang ja &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>グローバル Skill と CLI</strong></summary>

`--global-hosts` はグローバルなスキルディレクトリがあるツール向けです。ランチャーはこのリポジトリを参照するので、削除せず `~/.local/bin` を PATH に追加します。

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### ネイティブプラグイン

利用するツールのマーケットプレイスを選びます。再起動後、新しいセッションで `billy doctor` を実行し、Hook が実際に発火したか確認してください。

| ツール | インストール | 更新 |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### 更新と削除

`install.py` の場合はリポジトリを更新して同じコマンドを再実行します。ルールを削除してもチームのデータは残ります。グローバル Skill の更新は `-p` を `-g` に変更します。

新しいセッションで `billy doctor` を実行します。元に戻す場合は、旧プラグインと更新前のデータを一緒に復元してください。

| ツール | 更新 | 削除 |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| プロジェクトルール | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| グローバル Skill と CLI | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## ピクセルステージ · `billy ui`

| ピクセルステージ | セッションとサブエージェント |
| --- | --- |
| ![ピクセルステージ](../../assets/spotlight-ui.png) | ![セッションとサブエージェント](../../assets/spotlight-subagents.png) |
| キャラクターをクリックして担当を確認し、タスクを開くと検証結果や引き継ぎ、再開コマンドが表示されます。消灯中でも承認待ちの場合があります。 | ツール、役割、ファイル、セッション ID で検索できます。ローカルの出所を確認できる場合は原文や子セッションも表示します。オフライン HTML に非公開メモが含まれる場合があります。 |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[開発チーム](../TEAM.md) · [役割カード](../../.billy/roles/)

<a id="workflow"></a>

## Billy の分担方法

名前の由来は『24人のビリー・ミリガン』です。最初は Billy 一人で、同じ種類の仕事が増えると、担当範囲、作業方法、記憶を持つ専門家の追加を提案します。

**導入後、対象のプロジェクトで Billy に頼んでみましょう**

> 決済画面の前回の担当者、変更したファイル、未確認の項目を調べて。新しい役割が必要なら作成前に提案して。

`billy scan` で提案を確認し、必要な役割を選びます。名前を変えても ID は変わりません。別のプロジェクトに持ち出す手法と設定はエクスポート前に確認できます。

カレンダーの試作では、デザイナーには操作上の制約を、広報担当には想定利用者と製品方針を伝えます。引き継ぎには試作品のファイル、未決の通知方法、次の確認事項を残せます。

```mermaid
flowchart TD
    U["依頼"] --> B["Billy · route"]
    B --> D["直接対応"]
    B --> O["元の担当者"]
    B --> P["役割を提案"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["検証と引き継ぎ · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

中断した作業は同じ ID で再開します。納品後の修正は元のタスクに関連付けます。検証必須の作業には根拠が必要です。納品、承認、評価は別々に記録します。

判断を本人限定（`private`）、指定メンバー（`shared`）、チーム全体（`public`）で共有できます。修正前に出所を確認し、繰り返し役立った方法は Skill の下書きにしてレビュー後に割り当てます。

## 引き継げるもの

小さな作業には短い指示を使い、対応ツールでは独立セッションも使えます。プロジェクトの記録は共有されます。元の会話の閲覧はツールに依存します。スナップショットや役割カードは共有前に確認してください。

<a id="commands"></a>

## コマンド早見表

例の `billy` は端末用のコマンドです。Skill やプラグインのみの場合は、同梱スクリプトの実行を AI に依頼できます。プロジェクトに導入した場合はローカルのスクリプトも使えます。

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### 基本の六つのコマンド

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | ビリーで始めるか、既存のチームを確認。 |
| `billy scan` | 技術構成と候補を確認してから変更を適用。 |
| `billy status` | チーム、記憶、ホスト、検索方式を確認。 |
| `billy resume` | 未完了の作業、障害、決定、最近の成果を確認。 |
| `billy ui` | ピクセルの舞台で担当者、タスク、セッション、記憶、引き継ぎを表示。 |
| `billy doctor` | 実行パス、バージョン、フックを診断。 |

`--help` · `--json` · [CLI / JSON](../../skills/24-billys/references/commands.md) · [WALKTHROUGH.md](../WALKTHROUGH.md)

<details>
<summary><strong>route · brief · finish · resume</strong></summary>

```text
billy route --task "<task>" --file <path>
billy brief <role> --task "<task>" --mode light
billy finish <role> --execution-id <execution_id> --task "<task>" --outcome "<result>" --to <next_role>
billy brief <next_role> --handoff <handoff_id> --task "<next_task>"
billy resume --task <task_id>
billy task list
billy task show <task_id>
billy task update <task_id> --criteria "<criteria>"
billy brief <role> --task-id <paused_task_id> --task "<task>"
billy brief <role> --related-id <delivered_task_id> --kind change --task "<change>"
billy abort <role> --execution-id <execution_id> --reason "<reason>"
```

</details>

<details>
<summary><strong>billy persona</strong></summary>

* `list` / `show <ロール>` / `create <職業> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <ロール> [...]` / `personality <ロール> "..."` / `rename <ロール> <新職業>` / `learn <ロール> "<手法>"`
* `sleep <ロール>` / `wake <ロール>` / `merge <元> <先>` / `delete-preview <ロール>` / `delete <ロール> [--keep-shared ID]`
* `export <ロール> [--preview] [--include-memory ID] [--dest ...]` / `import <名前またはパス> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **メモリ（`memory`）**：`add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **ハンドオフ（`handoff`）**：`list` / `show` / `create` / `accept` / `done` / `cancel`
* **スキル（`skill`）**：`scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **セッション（`session`）**：`list` / `skip <sid> <turn>` / `show <sid>` / `joint <ロール1> <ロール2>`

</details>

<details>
<summary><strong>config · dashboard · backup</strong></summary>

```text
billy config --split-mode ask --budget 2500 --spotlight-timeout 30
billy scan --apply --only <role>
billy dashboard --out-md .billy/team.md --out-html .billy/dashboard.html
billy persona export <role> --preview
billy preflight
billy backup
billy restore <snapshot>
billy migrate-v1
```

</details>

## プロジェクトのファイル

```text
.billy/
├── billy.db                 # 統合 SQLite DB（WAL + FTS5：記憶・ハンドオフ・セッション・イベント）
├── config.json              # プロジェクト設定（split_mode / style / brief_budget_tokens / max_active_roles）
├── roles/                   # 編集可能な Markdown ロールカード
├── skills/                  # 自己生成プロジェクトスキル（_drafts/ は未承認ドラフト）
├── skill-data/              # SHA256 検証済み外部スキルスナップショットと試用証跡
├── backups/                 # SQLite
└── runtime/                 # install.py で配置される依存ゼロローカルランタイム
```

## 検証と制限

ベンチマークには合成履歴を使用しています。小さな修正では文脈が増える場合があります。実際の料金や継続率は未検証です。

<details>
<summary><strong>テスト</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · ツール](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[実例](../../docs/WALKTHROUGH.md) · [コマンド](../../skills/24-billys/references/commands.md) · [移行とプライバシー](../../docs/DATA.md) · [互換性](../../docs/compatibility.md) · [検証結果](../../docs/ACCEPTANCE.md) · [ロードマップ](../../docs/ROADMAP.md) · [貢献](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
