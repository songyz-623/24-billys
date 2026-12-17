<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys · 24個比利" width="100%" />

# 24 Billys · 24個比利

**將任意 AI Coding Agent 升級為可持續進化、上下文嚴格隔離的多角色專家團隊——零外部服務、零第三方依賴、零額外 API Key。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/零依賴-Python標準庫%20%2B%20SQLite-2ea44f.svg)](#為什麼選擇-24-billys)
[![Tests: 72 Passing](https://img.shields.io/badge/測試-72%20項全通過-2ea44f.svg)](#相容性與測試)
[![Agents](https://img.shields.io/badge/全主流宿主-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | **繁體中文** | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

靈感來自《24個比利》（*The Minds of Billy Milligan*）：**24 Billys** 為每個專案賦予預設統籌人格——**「比利（Billy）」**。它會隨真實任務需求動態「分裂」出專業角色（設計師、產品經理、架構師、前端、後端、測試、業務/成長、資安稽核員，或任意自訂職業），把最合適的專家推上 **「聚光燈」（獨立 Subagent 上下文）** 專心執行，並透過**結構化交接單、分級總結記憶與自生成 Skill**持續進化。

> **別再把 UI 審美討論、資料庫遷移、測試案例和推廣文案全塞進同一個越寫越鈍的聊天視窗了。**
> 一個專案，一支會成長的團隊；每位專家獨立上下文，全主流 Agent 工具無縫互通。


---

## 「聚光燈」即時視覺化看板（`billy ui`）

純 Python 標準庫驅動（零 npm、零 React、零外部 CDN），即時查看聚光燈人格、跨宿主交接光束與 RBAC 記憶隔離。

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## 30 秒快速上手（安裝與升級）

**環境需求：** macOS / Linux / Windows，**Python 3.9+**（無需 `pip install`、無 Docker、無 MCP 服務、無需額外 API Key）。

### 1. 通用 Skill 一鍵安裝（推薦，一行指令全主流 Agent 通吃）
原生支援 **Google Antigravity、Claude Code、OpenAI Codex、OpenCode、Cursor、Trae、Kimi Code CLI、Hermes Agent、Gemini CLI** 等：

```sh
# 安裝到目前專案（加 -g 為全域安裝）
npx skills add songyz-623/24-billys

# 安裝前預覽技能清單
npx skills add songyz-623/24-billys --list

# 後續原地無損升級（只更新技能程式碼，絕不動 .billy/ 內的角色與記憶！）
npx skills update 24-billys -p      # 僅更新目前專案
npx skills update 24-billys -g      # 僅更新全域安裝

# 移除技能
npx skills remove 24-billys
```

### 2. Claude Code / Codex 插件市場（解鎖自動會話 Hooks）
* **Claude Code：**
  ```sh
  claude plugin marketplace add songyz-623/24-billys
  claude plugin install 24-billys
  claude plugin update 24-billys
  ```
* **OpenAI Codex：**
  ```sh
  codex plugin marketplace add songyz-623/24-billys
  codex plugin add 24-billys@billy-local
  ```

### 3. 透過 `install.py` 部署常駐規則與獨立 CLI
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

# 一次為目標專案啟用全部主流宿主（重複執行即安全冪等升級）
python3 install.py --project "/path/to/your-project" --agents all

# 安裝全宿主全域 Skill 與獨立指令 ~/.local/bin/billy
python3 install.py --global-hosts all --install-cli
```

---

## 運行機制（「聚光燈」架構）

```mermaid
flowchart TD
    U[使用者下達需求] --> B["比利 Billy (主會話入口 / 聚光燈守門人)"]
    B -->|"1. billy route"| CLI["billy CLI (零依賴本地引擎)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"輕量雜務"| DIRECT[比利直接完成]
    B -->|"專業任務: billy brief"| SUB["全新獨立 Subagent ('聚光燈')\n角色卡 + 職責邊界 + 專屬技能\n+ 相關總結記憶 + 上一棒交接單"]
    SUB -->|"支援多角色並行或接力"| OUT[設計稿 / 原型 / 程式碼 / 測試 / 推廣方案]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"原子寫入交接單 + 總結記憶 + 真實對話ID"| DB
    SUB -->|"回傳精簡結果"| B
    B -->|"彙整驗收 / 派發下一棒"| U
```

### 真實實戰場景
1. 你下達任務：*「我想做一個行事曆記事提醒系統，給出簡單的設計和原型。」*
2. **比利** 執行 `route`，提議分裂出 **「設計師」**（含背景、能力、負責/不負責邊界與審美品味），組裝乾淨簡報後拉起獨立 Subagent 執行。
3. 中途你追加需求：*「再給我一位業務天才幫我推廣，產品還沒雛形就讓他從頭吃透。」*
4. **比利** 立刻分裂 **「銷售」**，為設計師與銷售**並行組裝兩份互不干擾的聚光燈簡報**同步推進——設計師專注互動體驗不被行銷話術污染；銷售依據設計文件倒推賣點與冷啟動轉化，不被 CSS 細節打擾。
5. 每個角色退場前執行 `billy finish`，原子寫入**交接單**、**精煉總結記憶**與**宿主對話 ID 溯源指標**。

---

## 為什麼選擇 24 Billys？

| 比較項目 | 傳統靜態 Prompt / 單一 Agent | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **團隊形成** | 一開始硬塞 15 個固定角色 | 從 **比利** 開始，依專案真實需要動態提議並分裂專家（`ask` / `auto` 模式） |
| **上下文隔離** | 設計、程式、報錯、行銷全混在單一視窗 | **Subagent 真隔離** + Token 預算控制 6 段式 `brief` + **結構化交接單** |
| **記憶架構** | 保存冗長對話或純文字檔 | 單檔 **SQLite (WAL + FTS5)**：精煉總結 + 宿主 `session_id` 指標 + 多詞加權排序 |
| **隱私與防汙染** | 彼此無隔離、過時結論反覆干擾 | 三層權限（`private` / 點對點 `shared` / `public`）+ `BILLY_READER` 硬攔截 + `supersede` 替代鏈 + `consolidate` 壓縮 + `session skip` 事務回滾 |
| **性格演進** | 浮誇固定口頭禪 | **循證演進**：記錄真實分歧與讓步（`decisions`），依據證據透過 `role.reflect` 沉澱專業品味 |
| **技能生態** | 手動複製貼上 | **全宿主掃描** + 開源授權與 SHA256 快照校驗 + 雙軌試用驗收 + **專案自生成 Skill（`draft` → `promote`）** |
| **跨宿主互通** | 換 IDE 就失憶 | **同一專案共用同一套 `.billy/` 團隊**、記憶庫與交接單 |
| **基礎設施成本** | 需架設 MCP / Docker / 向量資料庫 | **零外部服務、零依賴。** 純 Python 3.9+ 標準庫 + 單檔 SQLite。 |

---

## 核心亮點

* **人類可讀角色卡 + 穩健本地資料庫**：角色檔案為可隨時手改的 `.billy/roles/<角色>.md`，動態記憶、交接單與會話溯源統一存入 `.billy/billy.db`（SQLite WAL + FTS5）。
* **跨宿主共用專案大腦**：在 Antigravity、Claude Code、Codex、Cursor、Trae、OpenCode、Kimi、Hermes 與 CLI 間自由切換，永遠面對同一支團隊。
* **職業命名守衛**：攔截「生成原型」「報價單」等一次性任務名偽角色，穩定落回職業名稱，並支援保 ID 更名。
* **人格融合 & 跨專案帶走成熟角色**：`persona merge` 無損融合重疊角色；`persona export/import` 只帶走 `portable` 通用品味記憶，絕不外洩專案機密。
* **自生成專案專屬 Skill**：專家可將反覆使用的專案流程寫成標準 `SKILL.md` 草稿（`skill draft`），確認後 `skill promote` 轉正並綁定角色。
* **內建視覺化團隊看板**：一句 `billy dashboard --out-html .billy/dashboard.html` 生成零依賴獨立 HTML 看板。
* **舊版 v1 無損遷移**：`init` 與 `install.py` 自動將舊版 `.billy/skills/24-billys/` 與 `.billy/hosts/*` 遷入統一 v2 資料庫。

---

## 完整指令速查

所有指令均支援 `--json`，`<角色>` 可傳角色名稱或 ID（`role_...`）。完整 JSON 協議見 [commands.md](../../skills/24-billys/references/commands.md)。

### 核心工作流
| 指令 | 說明 |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | 初始化 `.billy/`（預設自動遷移 v1 資料） |
| `billy status` / `billy config [...]` | 檢視團隊狀態 / 修改專案設定 |
| `billy route --task "<任務>"` | 零成本本地預路由：評估現有角色與分裂建議 |
| `billy brief <角色> --task "<任務>" [--handoff <ID>] [--budget 2500]` | 按預算組裝 6 段式乾淨 Subagent 簡報 |
| `billy finish <角色> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <ID>] [--sid ...] [--turn ...]` | 退場一鍵原子收尾：寫交接單、沉澱總結記憶與真實對話 ID |
| `billy dashboard [--out-md <路徑>] [--out-html <路徑>]` / `billy migrate-v1` | 匯出團隊看板（Markdown / HTML） / 手動遷移 v1 |

<details>
<summary><strong>角色生命週期指令（<code>billy persona ...</code> 共 13 條）</strong></summary>

* `list` / `show <角色>` / `create <職業> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <角色> [...]` / `personality <角色> "<性格>"` / `rename <角色> <新職業>` / `learn <角色> "<方法>"`
* `sleep <角色>` / `wake <角色>` / `merge <源角色> <目標角色>` / `delete-preview <角色>` / `delete <角色> [--keep-shared ID]`
* `export <角色> [--dest ...]` / `import <名稱或路徑> [--as ...]`

</details>

<details>
<summary><strong>總結記憶、交接、技能與會話指令（共 26 條）</strong></summary>

* **記憶（`memory`）**：`add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **交接（`handoff`）**：`list` / `show` / `create` / `accept` / `done` / `cancel`
* **技能（`skill`）**：`scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **會話（`session`）**：`skip <sid> <turn>` / `show <sid>` / `joint <角色1> <角色2>`

</details>

---

## 專案目錄結構（`.billy/`）

```text
.billy/
├── billy.db                 # 統一 SQLite 資料庫（WAL + FTS5：記憶、交接單、會話溯源、事件日誌）
├── config.json              # 專案設定（split_mode、style、brief_budget_tokens、max_active_roles）
├── roles/                   # 人類可讀可手改的 Markdown 角色卡
├── skills/                  # 專案自生成專屬 Skill（_drafts/ 放待轉正草稿）
├── skill-data/              # SHA256 鎖定的外部開源 Skill 快照與試用驗證紀錄
└── runtime/                 # install.py 可選部署的零依賴本地運行時
```

---

## 相容性與測試

完整宿主相容矩陣請見 [docs/compatibility.md](../compatibility.md)。執行全部 56 項自動化測試：
```sh
python3 -m unittest discover -s tests -v
```

若本專案對你有幫助，歡迎點一顆 **Star** ⭐！授權條款：[MIT](../../LICENSE)。

---

## 社群交流

* **加入 Discord 社群**：[![Join Discord](https://img.shields.io/badge/Discord-加入社群-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
