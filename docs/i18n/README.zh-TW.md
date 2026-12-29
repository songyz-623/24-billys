<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys · 24個比利

**你的 AI 可以換，但你的團隊不必重來。**

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · **繁體中文** · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys 用本機 Markdown 和 SQLite 保存專案的 AI 團隊。換了開發工具，仍能找到負責人、檔案、決策和未完成的工作。

> 昨天前端工程師交付了結帳頁。今天你換了編輯器，開啟同一個專案，說「那個按鈕，再藍一點。」

比利先找原負責人和檔案。修改會連回已交付的任務。在沒有相關紀錄的新專案裡，比利可直接處理。使用者沒回覆時，意見仍是未知。

[Skill](#skill) · [專案規則](#project) · [CLI](#terminal) · [原生外掛程式](#plugins) · [更新與移除](#upgrade) · [聚光燈像素舞台](#stage) · [指令速查](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## 依照習慣選擇接入方式

選一種方式就能開始。想點名時再使用，可以安裝 Skill。希望工具讀取專案協作規則，可使用專案安裝程式。也可全程在終端機操作。

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**升級前請停止舊版並完整備份 `.billy/` 目錄。自動快照只包含 SQLite，舊版不能寫入新資料庫。** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

若有 Node.js，請在目標專案執行以下指令並選擇工具。手動安裝時，請複製整個 [skills/24-billys/](../../skills/24-billys/) 資料夾到工具的技能目錄。

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

若要全域安裝 Skill，請加上 `-g`。

<a id="project"></a>

### 專案規則

在本儲存庫執行安裝程式。可將 `all` 換成表中的一個或多個參數，以空格分隔。下列路徑皆相對於目標專案。

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| 工具 | install.py | 專案規則檔案 | Skill / CLI |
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

以下範例在原始碼目錄執行。多種工具可共用一個 `--agents` 參數。

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · 先看示範

請準備支援 SQLite 的 Python 3.9 以上版本。可在本儲存庫啟動獨立示範，按 Ctrl+C 離開，再切到目標專案試用。核心功能無須第三方套件、帳號或額外金鑰。

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang zh-TW &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>全域 Skill 與終端機指令</strong></summary>

`--global-hosts` 適用於提供全域技能目錄的工具。啟動器會指向本儲存庫，請保留原始碼並將 `~/.local/bin` 加入 PATH。

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### 原生外掛程式

選擇慣用的外掛程式市集。重新啟動工具後，在新工作階段執行 `billy doctor` 檢查 Hook 事件。安裝成功後仍須確認工具是否觸發事件。

| 工具 | 安裝 | 更新 |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### 更新與移除

若使用 `install.py`，請更新儲存庫後再次執行原安裝指令。移除專案規則會保留團隊資料。更新全域 Skill 時請將 `-p` 改為 `-g`。

另開工作階段執行 `billy doctor`。回復時一併還原舊版外掛程式與升級前的資料。

| 工具 | 更新 | 移除 |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| 專案規則 | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| 全域 Skill 與終端機指令 | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## 聚光燈像素舞台 · `billy ui`

| 聚光燈像素舞台 | 工作階段與子代理 |
| --- | --- |
| ![聚光燈像素舞台](../../assets/spotlight-ui.png) | ![工作階段與子代理](../../assets/spotlight-subagents.png) |
| 點選像素人物查看工作，展開任務查看驗證證據、交接和接續指令。聚光燈熄滅時，任務仍可能在等待驗收。 | 依應用程式、角色、檔案或工作階段 ID 搜尋。若能確認本機來源，還可閱讀原文並切換子工作階段。離線 HTML 可能包含私人筆記。 |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[本專案團隊](../TEAM.md) · [角色卡](../../.billy/roles/)

<a id="workflow"></a>

## 比利如何分工

名稱的靈感來自《24 個比利》。新專案從比利一人開始。當同類工作反覆出現，比利可以提議加入專業角色，各自有職責範圍、方法與記憶。

**接入後開啟自己的專案，可以先這樣問比利**

> 先看看這個專案。上次結帳頁由誰負責？改了哪些檔案？還有哪些項目待驗證？需要新角色時請先列出建議。

先用 `billy scan` 檢視建議，再選擇需要的角色。重新命名會保留 ID。匯出前可預覽能帶到新專案的方法和偏好。

製作行事曆原型時，設計師關心互動限制，行銷人員需要目標客群與產品決策。比利可分別發送簡報。設計師交接時留下原型檔案、未定的提醒方式和下一步。

```mermaid
flowchart TD
    U["需求"] --> B["Billy · route"]
    B --> D["直接處理"]
    B --> O["找回負責人"]
    B --> P["提議新角色"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["驗證與交接 · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

暫停後沿用原任務 ID。交付後的修改另建任務連回前作。要求驗證的工作須留下證據。交付、使用者核准和回饋分開記錄。

決策可設為私人（`private`）、指定成員共享（`shared`）或全隊可見（`public`）。修正記憶前先查來源。反覆驗證的方法可寫成 Skill 草稿，審核後綁定給角色。

## 哪些內容能帶走

小改用精簡簡報。工具支援時可另開獨立工作階段。跨工具保留專案紀錄，原生對話和原文取決於工具。角色權限控制簡報內容，分享快照和角色卡前請先檢查。

<a id="commands"></a>

## 指令速查

下文的 `billy` 是獨立終端機指令。只安裝 Skill 或外掛程式時，可請 AI 執行內附腳本。使用專案安裝程式也可直接執行專案內的腳本。

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### 六個常用指令

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | 空專案只建立比利，既有專案先檢查團隊。 |
| `billy scan` | 預覽技術與角色變動，確認後再套用。 |
| `billy status` | 檢查工具、團隊、記憶和搜尋模式。 |
| `billy resume` | 找回待辦、阻礙、決策與近期成果。 |
| `billy ui` | 查看像素舞台上的角色、任務、工作階段、記憶與交接。 |
| `billy doctor` | 檢查執行路徑、版本和 Hook 紀錄。 |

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

* `list` / `show <角色>` / `create <職業> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <角色> [...]` / `personality <角色> "<性格>"` / `rename <角色> <新職業>` / `learn <角色> "<方法>"`
* `sleep <角色>` / `wake <角色>` / `merge <源角色> <目標角色>` / `delete-preview <角色>` / `delete <角色> [--keep-shared ID]`
* `export <角色> [--preview] [--include-memory ID] [--dest ...]` / `import <名稱或路徑> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **記憶（`memory`）**：`add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **交接（`handoff`）**：`list` / `show` / `create` / `accept` / `done` / `cancel`
* **技能（`skill`）**：`scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **會話（`session`）**：`list` / `skip <sid> <turn>` / `show <sid>` / `joint <角色1> <角色2>`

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

## 專案檔案

```text
.billy/
├── billy.db                 # 統一 SQLite 資料庫（WAL + FTS5：記憶、交接單、會話溯源、事件日誌）
├── config.json              # 專案設定（split_mode、style、brief_budget_tokens、max_active_roles）
├── roles/                   # 人類可讀可手改的 Markdown 角色卡
├── skills/                  # 專案自生成專屬 Skill（_drafts/ 放待轉正草稿）
├── skill-data/              # SHA256 鎖定的外部開源 Skill 快照與試用驗證紀錄
├── backups/                 # SQLite
└── runtime/                 # install.py 可選部署的零依賴本地運行時
```

## 測試與限制

基準採用模擬資料。小任務可能需要更多上下文。實際費用與長期留存仍待驗證。

<details>
<summary><strong>執行測試</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · 工具](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[接續工作示範](../../docs/WALKTHROUGH.md) · [指令](../../skills/24-billys/references/commands.md) · [移轉與隱私](../../docs/DATA.md) · [相容性](../../docs/compatibility.md) · [驗收報告](../../docs/ACCEPTANCE.md) · [開發規劃](../../docs/ROADMAP.md) · [參與貢獻](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
