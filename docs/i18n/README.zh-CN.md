<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys · 24个比利" width="100%" />

# 24 Billys · 24个比利

**把任意 AI Coding Agent 变成一支会进化、上下文严格隔离的多角色专家团队——零外部服务、零第三方依赖、零额外 API Key。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/零依赖-Python标准库%20%2B%20SQLite-2ea44f.svg)](#为什么选择-24-billys)
[![Tests: 72 Passing](https://img.shields.io/badge/测试-72%20项全通过-2ea44f.svg)](#兼容性与测试)
[![Agents](https://img.shields.io/badge/全主流宿主-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | **简体中文** | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

灵感来自《24个比利》（*The Minds of Billy Milligan*）：**24 Billys** 为每个项目赋予一个默认统筹人格——**「比利（Billy）」**。它会随着真实任务需求动态“分裂”出专业角色（设计师、产品经理、架构师、前端、后端、测试、销售/增长、安全审计员，或任意自定义职业），把最合适的专家推上 **“聚光灯”（独立 Subagent 上下文）** 专心干活，并通过**结构化交接单、分级总结记忆与自生成 Skill**持续进化。

> **别再把 UI 审美讨论、数据库迁移、测试用例和推广文案全糊进同一个越写越笨的聊天窗口了。**
> 一个项目，一支会成长的团队；每个专家独立上下文，全主流 Agent 工具无缝互通。

---

## 「聚光灯」像素剧场可视化看板（`billy ui`）

直观看到当前哪些像素小人站在 **“聚光灯（The Spot）”** 下执勤（单人经典聚光灯，多人并行时中央光柱与光圈自适应扩大，4+ 人自动双排同站灯下）、8-bit 像素信封如何传递结构化交接单，以及 SQLite 里的**人格独家记忆**如何被严格隔离——**纯 Python 标准库驱动（零 npm、零 React、零外部 CDN、单端口 `9871/<项目名>` 多项目复用、内置 9 国语言切换与 46,000+ 像素形象拼装组合）**。

* **清爽舞台与全交互控制**：舞台默认只展示进行中（`pending` / `accepted`）的交接光束，干完活自动消失（右上角可随时切换「**历史连线**」）；无遮挡悬浮提示 + 点击连线直达交接单；支持在网页内直接点击「**完成 / 取消 / 全部完成**」、一键切换角色「**活跃 ↔ 休眠**」、点击 KPI / 标签 / 协作日志快速联动检索。
* **Agent 应用溯源 & Subagents 完整对话弹窗**：角色卡、记忆、交接单与日志全面展示来源 **Agent 应用彩色徽章**（`Antigravity` / `Claude Code` / `Codex` / `Cursor` / `Gemini CLI` 等）与可点击会话 ID；点开任意会话即可弹出详情窗口，同时查看 **Billy 记录**（轮次、动作、RBAC 隔离记忆、交接单）与 **本机原始对话**——自动发现主会话派生的所有 **Subagents**（支持 Antigravity / Claude Code / Codex），一键切换查看每个角色收到的任务简报、折叠思考过程、读写/命令工具调用明细与向主代理的完整汇报！

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys 聚光灯实时可视化看板演示" width="100%" />
</p>

<table>
  <tr>
    <td width="50%"><img src="../../assets/spotlight-ui.png" alt="双人并行聚光灯舞台、干净信封交接与 Agent 应用溯源角色卡" width="100%" /><br/><sub><b>并行聚光灯舞台 & Agent 应用溯源</b>：仅展示进行中交接、无遮挡、全元素可点击</sub></td>
    <td width="50%"><img src="../../assets/spotlight-subagents.png" alt="派生 Subagents 完整执行记录弹窗（任务简报、思考过程、工具调用与汇报正文）" width="100%" /><br/><sub><b>Subagents 完整执行记录弹窗</b>：自动发现派生子代理，查看任务简报、思考、工具调用与汇报</sub></td>
  </tr>
</table>

```sh
# 零风险一键体验跨宿主交互演练沙箱（不污染当前项目）：
./billy ui --demo

# 启动单端口多项目实时看板（默认 http://127.0.0.1:9871/<项目名>，后台常驻、每 1.5 秒自动同步）：
billy ui

# 一键停止后台看板服务：
billy ui --stop
```

> **Built with 24 Billys**：本仓库自身也使用 24 Billys 组建的专属角色团队协作迭代（角色卡见 [`.billy/roles/`](../../.billy/roles/) · [项目团队花名册](../TEAM.md)），本地 SQLite 数据库自动忽略，绝不影响外部安装。

---

## 30 秒快速上手（安装与升级）

**环境要求：** macOS / Linux / Windows，**Python 3.9+**（无需 `pip install`、不启 Docker、不挂 MCP 服务、无需另配 LLM API Key）。

### 1. 通用 Skill 一键安装（推荐，一行命令全主流 Agent 通吃）
原生支持 **Google Antigravity、Claude Code、OpenAI Codex、OpenCode、Cursor、Trae、Kimi Code CLI、Hermes Agent、Gemini CLI** 等：

```sh
# 安装到当前项目（加 -g 为全局安装）
npx skills add songyz-623/24-billys

# 安装前先预览包内技能清单
npx skills add songyz-623/24-billys --list

# 后续原地无损升级（只更新技能代码，绝不动 .billy/ 里的角色与记忆！）
npx skills update 24-billys -p      # 仅更新当前项目
npx skills update 24-billys -g      # 仅更新全局安装

# 卸载技能
npx skills remove 24-billys
```

> `skills/24-billys/` 采用 100% 单目录自包含结构，升级时代码与 `.billy/` 项目数据物理隔离。

### 2. Claude Code / Codex 插件市场安装（解锁自动会话 Hooks）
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

### 3. 通过 `install.py` 一键铺设常驻项目规则与独立 CLI
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

# 给目标项目一次性启用全部主流宿主（重复执行即安全幂等升级）
python3 install.py --project "/path/to/your-project" --agents all

# 安装到本机所有宿主的全局 Skill 目录 + 安装独立命令 ~/.local/bin/billy
python3 install.py --global-hosts all --install-cli

# 无痕卸载（仅清理 24 Billys 区块与运行时，绝不碰你原有规则与业务代码；加 --purge-data 可连同 .billy/ 一并清空）
python3 install.py --project "/path/to/your-project" --uninstall
python3 install.py --project "/path/to/your-project" --uninstall --purge-data
```

---

## 运行机制（“聚光灯”架构）

```mermaid
flowchart TD
    U[用户下达需求] --> B["比利 Billy (主会话入口 / 聚光灯守门人)"]
    B -->|"1. billy route"| CLI["billy CLI (零依赖本地引擎)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"轻量杂活"| DIRECT[比利直接顺手完成]
    B -->|"专业任务: billy brief"| SUB["全新独立 Subagent ('聚光灯')\n角色卡 + 职责边界 + 专属技能\n+ 相关总结记忆 + 上一棒交接单"]
    SUB -->|"支持多角色并行或接力"| OUT[设计稿 / 原型 / 代码 / 测试 / 推广方案]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"原子写入交接单 + 总结记忆 + 真实对话ID"| DB
    SUB -->|"返回精简结果"| B
    B -->|"汇总验收 / 派发下一棒"| U
```

### 真实实战场景
1. 你下达任务：*“我想做一个日历记事提醒系统，给出一个简单的设计和原型。”*
2. **比利** 执行 `route`，提议分裂出 **「设计师」**（自带背景、能力、负责/不负责边界与审美品味），组装干净简报后拉起独立 Subagent 干活。
3. 中途你追加需求：*“再给我一个销售天才帮我做推广，产品还没雏形就让他从头吃透。”*
4. **比利** 立刻分裂 **「销售」**，为设计师与销售**并行组装两份互不干扰的聚光灯简报**同时推进——设计师专注交互体验不被营销词污染；销售基于设计文档倒推卖点与冷启动转化，不被 CSS 细节打扰。
5. 每个角色退场前运行 `billy finish`，原子化留下**交接单**、**精炼总结记忆**与**宿主对话 ID 溯源指针**。

---

## 为什么选择 24 Billys？

| 维度 | 传统静态角色 Prompt / 单 Agent | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **角色组建** | 一上来硬塞 15 个固定岗位 | 默认只有 **比利**，按项目真实需要动态提议并分裂专家（支持 `ask` / `auto` 模式） |
| **上下文污染** | 需求、代码、报错、文案全糊在一个窗口 | **Subagent 真上下文隔离** + 控 Token 预算 6 段式 `brief` + **结构化交接单** |
| **记忆系统** | 复制巨量对话记录，或纯文本全量灌入 | 单文件 **SQLite (WAL + FTS5)**：只存精炼总结 + 真实 `session_id` 指针，多词加权排序召回 |
| **权限与防腐蚀** | 无隔离，旧结论反复污染模型 | 三层权限（`private` / 点对点 `shared` / `public`）+ `BILLY_READER` 硬拦截 + `supersede` 替代链 + `consolidate` 压缩 + **“这段别记”事务级回滚** |
| **性格养成** | 尬聊口头禅 | **循证性格演化**：记录真实分歧与让步（`decisions`），基于真实证据通过 `role.reflect` 沉淀判断品味 |
| **技能生态** | 手动复制粘贴 | **全宿主技能扫描** + 开源协议与 SHA256 快照校验 + 双轨试用验收（`strict` JSON / `checklist`）+ **项目专属 Skill 自生成闭环（草稿 → 转正）** |
| **跨宿主互通** | 换个 IDE 就失忆、各玩各的 | **同一项目共用同一支 `.billy/` 团队**，在 Antigravity / Claude Code / Codex / OpenCode / Trae / Hermes / Kimi / Cursor / Gemini CLI / Copilot / CLI 间无缝切换 |
| **部署成本** | 要起 MCP / Docker / 向量库 / 配 API Key | **零依赖、零服务、零额外费用。** 纯 Python 3.9+ 标准库 + 一个 `.db` 文件，内置原子写与崩溃恢复。 |

---

## 完整命令大全

所有命令均支持 **`--json`**，`<角色>` 可传角色名或角色 ID（`role_...`）。完整 JSON stdin 协议见 [commands.md](../../skills/24-billys/references/commands.md)。

### 核心工作流
| 命令 | 说明 |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | 初始化 `.billy/`（默认自动无损迁移旧版 v1 数据） |
| `billy scan [--apply] [--only 角色1,角色2] [--max 4]` | **项目扫描**：零 Token 扫描技术栈与目录，克制提议专属角色团队（`--apply` 幂等一键建队并写入技术栈共享记忆） |
| `billy status` | 查看角色数、有效记忆、待办交接、草稿技能与检索模式 |
| `billy config [--split-mode ask\|auto] [--style ...] [--lang ...] [--budget 2500] [--max-roles 0] [--spotlight-timeout 30]` | 查看或修改项目配置（`--max-roles 0` 不限人数，`--spotlight-timeout 30` 超时自动撤灯分钟数） |
| `billy route --task "<任务>"` | 零成本本地路由：评估角色匹配度与分裂建议 |
| `billy brief <角色> --task "<任务>" [--handoff <ID>] [--budget 2500]` | 按预算拼装 6 段式干净 Subagent 聚光灯简报（自动接单标记为 `accepted`） |
| `billy finish <角色> --task "..." --outcome "..." [--to <下一角色>] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <ID>] [--sid ...] [--turn ...]` | 退场一键收尾：自动闭环已接交接单、发新交接、写总结记忆，并自动捕获宿主/Subagent 真实对话 ID |
| `billy abort <角色> [--reason "..."]` | 撤灯/取消异常断流或中途取消的并行在岗任务（不污染记忆与交接单） |
| `billy ui [--port 9871] [--demo] [--no-open] [--stop]` | 启动单端口多项目「聚光灯（The Spot）」实时看板（默认 `http://127.0.0.1:9871/<项目名>` 后台常驻，`--stop` 关停，`--demo` 启动隔离演练沙箱） |
| `billy dashboard [--out-md <路径>] [--out-html <路径>]` | 生成终端 / Markdown / 可离线交互的聚光灯 HTML 快照 |
| `billy migrate-v1` | 手动无损迁移旧版 v1 数据 |

<details>
<summary><strong>角色全生命周期命令（<code>billy persona ...</code> 共 13 条）</strong></summary>

| 命令 | 说明 |
| :--- | :--- |
| `billy persona list` / `show <角色>` | 列出全部角色 / 查看完整角色卡 |
| `billy persona create <职业> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]` | 创建或复用职业角色（漏传背景/能力自动兜底） |
| `billy persona edit <角色> [--background ...] [--do ...] [--dont ...] [--trigger ...] [--model-hint ...]` | 调教背景、负责/不负责边界、触发词或模型提示 |
| `billy persona personality <角色> "<性格>"` | 直接修改性格与工作品味 |
| `billy persona rename <角色> <新职业>` | 保 ID 重命名职业 |
| `billy persona learn <角色> "<新方法>" [--sid ...]` | 追加通用工作方法 |
| `billy persona sleep <角色>` / `wake <角色>` | 休眠或唤醒角色 |
| `billy persona merge <源角色> <目标角色>` | **人格融合**：无损合并能力、技能、记忆、授权、交接与历史 |
| `billy persona delete-preview <角色>` / `delete <角色> [--keep-shared ID]` | 预览影响并安全删除（可选保留共享成果归比利） |
| `billy persona export <角色> [--dest ...]` / `import <名或路径> [--as ...]` | 跨项目带走/导入成熟角色及 `portable` 通用品味记忆 |

</details>

<details>
<summary><strong>总结性记忆命令（<code>billy memory ...</code> 共 7 条）</strong></summary>

| 命令 | 说明 |
| :--- | :--- |
| `billy memory add <角色> "<结论>" [--conditions ...] [--tag ...] [--visibility private\|shared\|public] [--category ...] [--portability project\|portable] [--importance 1-5] [--sid ...] [--supersedes 旧ID]` | 写入精炼总结记忆与对话 ID 溯源 |
| `billy memory search <读者> "<多词查询>" [--limit 10] [--category ...] [--include-inactive]` | 多词加权排序检索（受 `BILLY_READER` 权限保护） |
| `billy memory list <读者> [--scope all\|private\|shared]` | 列出角色可见记忆 |
| `billy memory share <记忆ID> [同事1 同事2 ...]` | 点对点授权指定同事查看 |
| `billy memory supersede <旧ID> <新ID>` | 标记旧记忆被取代，保留演化链 |
| `billy memory consolidate <角色> [--replace ID --summary "..."]` | 检查低优候选或合并压缩多条记忆 |
| `billy memory forget <记忆ID>` | 彻底遗忘并级联清理无来源性格特征 |

</details>

<details>
<summary><strong>交接单、技能与会话命令（<code>handoff</code> / <code>skill</code> / <code>session</code> 共 19 条）</strong></summary>

| 命令 | 说明 |
| :--- | :--- |
| `billy handoff list / show / create / accept / done / cancel` | 跨角色交接单全生命周期管理 |
| `billy skill scan [--query "..."]` | 扫描全主流宿主与本项目已安装技能 |
| `billy skill search "<词>" [--source local\|marketplace\|skills.sh\|github]` | 搜索外部开源候选技能 |
| `billy skill acquire <candidate_hash>` | 开源协议校验 + SHA256 不可变快照锁定 |
| `billy skill bind <角色> <SKILL.md路径>` / `unbind <角色> <名>` | 按角色绑定或解绑技能 |
| `billy skill draft <slug> --description "..." --body "..." [--by <角色>]` | 角色自生成项目技能草稿（`.billy/skills/_drafts/`） |
| `billy skill drafts` / `promote <slug> [--bind <角色>]` | 查看草稿 / 转正并绑定角色 |
| `billy session skip <sid> <turn>` / `show <sid>` / `joint <角色1> <角色2>` | “这段别记”事务回滚 / 查会话分工 / 查多角色协作会话 |

</details>

---

## 兼容性与测试

全宿主兼容矩阵见 [docs/compatibility.md](../compatibility.md)。运行全套 72 项零依赖测试：
```sh
python3 -m unittest discover -s tests -v
```

---

## 社区与交流

* **加入 Discord 交流群**：[![Join Discord](https://img.shields.io/badge/Discord-加入社区交流-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)

如果 **24 Billys** 让你的 AI 协作更清醒、更好用，欢迎点一颗 **Star** ⭐！许可证：[MIT](../../LICENSE)。
