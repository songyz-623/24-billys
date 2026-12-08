<div align="center">

# 24 Billys · 24個比利

**將任意 AI Coding Agent 升級為可持續進化、上下文嚴格隔離的多角色專家團隊——零外部服務、零第三方依賴、零額外 API Key。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/零依賴-Python標準庫%20%2B%20SQLite-2ea44f.svg)](#為什麼選擇-24-billys)
[![Tests: 56 Passing](https://img.shields.io/badge/測試-56%20項全通過-2ea44f.svg)](#相容性與測試)
[![Agents](https://img.shields.io/badge/全主流宿主-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | **繁體中文** | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

靈感來自《24個比利》（*The Minds of Billy Milligan*）：**24 Billys** 為每個專案配置預設統籌人格 **「比利（Billy）」**，依真實任務需求動態「分裂」出專業角色（設計師、產品經理、架構師、前後端工程師、QA、業務/成長、資安稽核員或任意自訂職業），讓最合適的專家站上 **「聚光燈」（獨立 Subagent 上下文）** 專注執行，並透過**結構化交接單、分級總結記憶與自生成 Skill**持續成長。

---

## 30 秒快速安裝與升級

**系統需求：** macOS / Linux / Windows，**Python 3.9+**（無需 `pip install`、無 Docker、無 MCP 服務、無額外 API Key）。

```sh
# 通用 Skill 一鍵安裝（支援 Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes 等）
npx skills add songyz-623/24-billys

# 原地無損升級（絕不覆蓋 .billy/ 內的角色卡、記憶與交接單）
npx skills update 24-billys -p      # 專案範圍
npx skills update 24-billys -g      # 全域範圍

# Claude Code / Codex 插件市場（解鎖自動會話 Hooks）
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# 或使用 install.py 部署常駐規則與獨立 CLI (~/.local/bin/billy)
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## 為什麼選擇 24 Billys？

| 比較項目 | 傳統靜態 Prompt / 單一 Agent | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **團隊形成** | 一開始硬塞 15 個固定角色 | 從 **比利** 開始，依專案需求動態提議並分裂專家（`ask` / `auto` 模式） |
| **上下文隔離** | 設計、程式、報錯、行銷全混在單一視窗 | **Subagent 真隔離** + Token 預算控制 6 段式 `brief` + **結構化交接單** |
| **記憶管理** | 保存冗長對話或純文字檔 | 單檔 **SQLite (WAL + FTS5)**：精煉總結 + 宿主 `session_id` 指標 + 多詞加權排序 |
| **隱私與防汙染** | 彼此無隔離、過時結論反覆干擾 | 三層權限（`private` / 點對點 `shared` / `public`）+ `BILLY_READER` 硬攔截 + `supersede` 替代鏈 + `consolidate` 壓縮 + `session skip` 事務回滾 |
| **性格演進** | 浮誇固定口頭禪 | **循證演進**：記錄真實分歧與讓步（`decisions`），依據證據透過 `role.reflect` 沉澱專業品味 |
| **技能生態** | 手動複製貼上 | **全宿主掃描** + 開源授權與 SHA256 快照校驗 + 雙軌試用驗收 + **專案自生成 Skill（`draft` → `promote`）** |
| **跨宿主互通** | 換 IDE 就失憶 | 同一專案共用同一套 `.billy/` 團隊、記憶庫與交接單 |
| **基礎設施成本** | 需架設 MCP / Docker / 向量資料庫 | **零外部服務、零依賴。** 純 Python 標準庫 + 單檔 SQLite。 |

---

## 完整指令速查

所有指令均支援 `--json`，角色參數可傳角色名稱或 ID（`role_...`）。完整 JSON 協議見 [commands.md](../../skills/24-billys/references/commands.md)。

* **核心三步循環**：`billy init`、`billy status`、`billy config`、`billy route --task "..."`、`billy brief <角色> --task "..."`、`billy finish <角色> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`、`billy dashboard --out-html .billy/dashboard.html`、`billy migrate-v1`
* **角色生命週期（`persona`）**：`list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge`（人格融合） / `delete-preview` / `delete` / `export` / `import`（跨專案帶走成熟角色）
* **總結記憶（`memory`）**：`add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **交接、技能與會話**：`handoff list|show|create|accept|done|cancel`、`skill scan|search|acquire|bind|unbind|draft|drafts|promote`、`session skip|show|joint`

---

## 相容性與測試

完整宿主相容矩陣請見 [docs/compatibility.md](../compatibility.md)。執行全部 56 項自動化測試：
```sh
python3 -m unittest discover -s tests -v
```

若本專案對你有幫助，歡迎給個 **Star** ⭐！授權條款：[MIT](../../LICENSE)。
