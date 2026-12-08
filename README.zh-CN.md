<div align="center">

# 24 Billys · 24个比利

**把任意 AI Coding Agent 变成一支会进化、上下文严格隔离的多角色专家团队——零外部服务、零第三方依赖、零额外 API Key。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/零依赖-Python标准库%20%2B%20SQLite-2ea44f.svg)](#为什么选择-24-billys)
[![Works With](https://img.shields.io/badge/全主流宿主-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](docs/compatibility.md)

[English](./README.md) · **简体中文** · [日本語](./README.ja.md)

</div>

---

灵感来自《24个比利》（*The Minds of Billy Milligan*）：**24 Billys** 为每个项目赋予一个默认统筹人格——**「比利（Billy）」**。它会随着真实任务需求动态“分裂”出专业角色（设计师、产品经理、架构师、前端、后端、测试、销售/增长、安全审计员，或任意自定义职业），把最合适的专家推上 **“聚光灯”（独立 Subagent 上下文）** 专心干活，并通过**结构化交接单、分级总结记忆与自生成 Skill**持续进化。

> **别再把 UI 审美讨论、数据库迁移、测试用例和推广文案全糊进同一个越写越笨的聊天窗口了。**
> 一个项目，一支会成长的团队；每个专家独立上下文，全主流 Agent 工具无缝互通。

---

## 快速安装与升级

**环境要求：** macOS / Linux / Windows，**Python 3.9+**（无需 `pip install`、不启 Docker、不挂 MCP 服务、无需另配 LLM API Key）。

### 方式 1：通用 Skill 一键安装（推荐，一行命令全主流 Agent 通吃）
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

> 仓库内 `skills/24-billys/` 采用 100% 单目录自包含结构（内置 `SKILL.md`、`references/commands.md` 与全部零依赖 Python 脚本），升级时代码与项目数据完全隔离。

### 方式 2：Claude Code / Codex 插件市场安装（解锁自动会话 Hooks）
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

### 方式 3：通过 `install.py` 一键铺设常驻项目规则与独立 CLI
适合希望一进项目就由比利默认接手（写入 `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` / `.trae/rules/` / `.cursor/rules/` / `.github/copilot-instructions.md`），同时装好全局终端命令 `billy`：

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

# 给目标项目一次性启用全部主流宿主（重复执行即安全幂等升级）
python3 install.py --project "/path/to/your-project" --agents all

# 只启用指定宿主
python3 install.py --project "/path/to/your-project" --agents antigravity claude-code trae kimi

# 安装到本机所有宿主的全局 Skill 目录 + 安装独立命令 ~/.local/bin/billy
python3 install.py --global-hosts all --install-cli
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
2. **比利** 执行 `route`，提议分裂出 **「设计师」**（自带背景、能力、负责/不负责边界与审美品味），按预算组装干净简报后拉起独立 Subagent 干活。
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

## 核心亮点一览

* **人类可读角色卡 + 工业级本地数据库**：角色档案以直观 Markdown 保存在 `.billy/roles/<角色>.md`（随时能打开看、直接手改），动态记忆、交接单、会话溯源与演化日志统一由 SQLite WAL + FTS5 事务管理。
* **多宿主共享同一个项目大脑**：上午用 Antigravity、下午切 Claude Code、晚上换 Trae 或 Cursor，面对的是**完全相同的角色花名册、记忆库与交接单**，仅标记来源宿主与对话 ID。
* **职业命名守卫**：自动拦截模型捏出“生成原型”“报价单”这类一次性伪角色，约束为长期稳定职业，同时支持任意自定义职能与保 ID 重命名。
* **人格融合 & 跨项目带走老搭档**：重叠角色用 `persona merge` 无损融合；成熟角色用 `persona export` 打包导出到 `~/.billy/library/`（只带走 `portable` 通用品味记忆，绝不泄露本项目机密），新项目 `persona import` 一键召回。
* **角色自生成项目 Skill**：专家把项目里反复用到的规范写成标准 `SKILL.md` 草稿（`skill draft`），你确认后 `skill promote` 转正并自动挂载到该角色名下。
* **内置零依赖可视化团队看板**：一句 `billy dashboard --out-html .billy/dashboard.html` 即可生成独立 HTML 看板，一屏看完所有角色卡片、记忆统计、技能草稿与交接链路。
* **旧版 v1 无损迁移**：`init` 与 `install.py` 自动检测旧版 `.billy/skills/24-billys/` 和 `.billy/hosts/*`，非破坏性迁入统一 v2 数据库。

---

## 完整命令大全

所有命令均可通过 **`billy <子命令>`**（装好独立 CLI 后）、**`python3 skills/24-billys/scripts/billy_cli.py <子命令>`** 或 **`python3 .billy/runtime/scripts/billy_cli.py <子命令>`** 执行。

* 在命令任意位置加 **`--json`** 即可输出标准 JSON。
* 所有 `<角色>` 参数均支持直接传**角色名**（如 `设计师`）或**稳定角色 ID**（`role_...`）。
* **双模式协议**：除下方命令行参数外，所有底层操作也支持通过 `stdin` 传 JSON（如 `printf '{"occupation":"设计师"}' | python3 billy_cli.py role.ensure`），详见 [skills/24-billys/references/commands.md](skills/24-billys/references/commands.md)。

### 1. 初始化、路由与核心三步循环

| 命令 | 说明 |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | 在当前项目初始化 `.billy/`（默认自动无损迁移 v1 旧数据） |
| `billy status` | 查看项目路径、活跃/休眠角色数、有效记忆数、待办交接、技能草稿与检索模式 |
| `billy config [--split-mode ask\|auto] [--style ...] [--budget 2500] [--max-roles 24]` | 查看或修改 `.billy/config.json` 配置 |
| `billy route --task "<任务>"` | 零成本本地预路由：给现有角色打分、检查待办交接并给出唤醒/分裂建议 |
| `billy brief <角色> --task "<任务>" [--handoff <ID>] [--budget 2500]` | 按 Token 预算组装 6 段式干净 Subagent 聚光灯简报（严格隔离私有记忆） |
| `billy finish <角色> --task "<任务>" --outcome "<结果摘要>" [--to <下一角色>] [--deliverable "..."] [--decision "..."] [--risk "..."] [--next-action "..."] [--remember "..."] [--remember-shared "..."] [--learn "..."] [--complete-handoff <ID>] [--sid "<对话ID>"] [--turn "<轮次ID>"]` | 退场一键原子收尾：关闭入站交接、发出下一棒交接、沉淀私有/共享总结记忆、记录新方法与真实对话 ID |
| `billy dashboard [--out-md <路径>] [--out-html <路径>]` | 生成项目团队概览（终端输出 / Markdown / 独立 HTML 看板） |
| `billy migrate-v1` | 手动触发将旧版 v1 数据无损迁移到统一 v2 库 |

### 2. 角色全生命周期（`persona`）

| 命令 | 说明 |
| :--- | :--- |
| `billy persona list` | 列出全部活跃与休眠角色及挂载技能 |
| `billy persona show <角色>` | 查看完整角色卡（背景、能力、边界、性格、绑定技能） |
| `billy persona create <职业> [--background "..."] [--ability "..."] [--do "..."] [--dont "..."] [--personality "..."] [--trigger "..."] [--model-hint inherit\|fast\|strong] [--origin-sid "..."]` | 创建或复用职业角色（漏传背景/能力时自动合理兜底，绝不留白） |
| `billy persona edit <角色> [--background "..."] [--do "..."] [--dont "..."] [--trigger "..."] [--model-hint ...]` | 调教角色背景、负责/不负责边界、触发词或模型建议 |
| `billy persona personality <角色> "<性格>"` | 直接修改角色性格与工作品味 |
| `billy persona rename <角色> <新职业名>` | 保 ID 重命名职业（保留全部记忆、技能与历史关联） |
| `billy persona learn <角色> "<新方法>" [--sid "..."]` | 给角色卡追加一条通用工作方法 |
| `billy persona sleep <角色>` / `billy persona wake <角色>` | 休眠角色（保留记忆、暂不参与自动路由）或重新唤醒 |
| `billy persona merge <源角色> <目标角色>` | **人格融合**：无损合并能力、触发词、技能、记忆、授权、交接单与历史 |
| `billy persona delete-preview <角色>` | 预览删除影响（查看私有记忆条数与可保留的共享记忆 ID） |
| `billy persona delete <角色> [--keep-shared <记忆ID>]` | 安全删除角色，可将选中的共享成果转交比利保留 |
| `billy persona export <角色> [--dest <路径>]` | 导出成熟角色及 `portable` 通用品味记忆到 `~/.billy/library/`（不含项目机密） |
| `billy persona import <角色名或路径> [--as <新职业>]` | 将全局库中的成熟角色一键导入当前项目 |

### 3. 总结性记忆管理（`memory`）

设置环境变量 `BILLY_READER=<角色ID>` 可在 CLI 入口强制执行记忆防越权隔离。

| 命令 | 说明 |
| :--- | :--- |
| `billy memory add <归属角色> "<精炼结论>" [--conditions "..."] [--tag "..."] [--visibility private\|shared\|public] [--category preference\|decision\|pitfall\|fact\|pattern] [--portability project\|portable] [--importance 1-5] [--sid "..."] [--supersedes <旧记忆ID>]` | 写入一条总结性记忆，支持溯源对话 ID 与直接替代旧结论 |
| `billy memory search <读者角色> "<多词查询>" [--limit 10] [--category ...] [--include-inactive]` | 多词拆分 + 相关性/重要度/时效综合加权检索（严格遵守可见权限） |
| `billy memory list <读者角色> [--scope all\|private\|shared] [--limit 30]` | 列出该角色可见的有效记忆 |
| `billy memory share <记忆ID> [同事1 同事2 ...]` | 将私有记忆点对点授权给指定同事（不传读者则收回为私有） |
| `billy memory supersede <旧ID> <新ID>` | 标记旧记忆已被新结论取代（默认检索自动过滤，演化链完整保留） |
| `billy memory consolidate <角色> [--replace <ID> ... --summary "..." --importance 4]` | 不带 `--replace` 查看低优整理候选；带参数将多条碎片记忆合并压缩为一条 |
| `billy memory forget <记忆ID>` | 彻底遗忘记忆，并级联清理失去来源支撑的衍生性格特征 |

### 4. 交接单（`handoff`）、技能生态（`skill`）与会话（`session`）

| 命令 | 说明 |
| :--- | :--- |
| `billy handoff list [--to <角色>] [--from <角色>] [--status pending\|accepted\|done\|cancelled]` | 查看交接单列表 |
| `billy handoff show <ID>` | 查看交接单完整交付物、决策、风险与下一步建议 |
| `billy handoff create --from <A> --to <B> --task "..." --summary "..." [--deliverable ...] [--decision ...] [--risk ...] [--next-action "..."] [--sid "..."]` | 手动创建结构化交接单 |
| `billy handoff accept\|done\|cancel <ID>` | 推进交接单状态（接手 / 完成 / 取消） |
| `billy skill scan [--query "..."]` | 自动扫描全主流宿主与 `.billy/skills/` 中已安装的 `SKILL.md` |
| `billy skill search "<关键词>" [--source local\|marketplace\|skills.sh\|github] [--repo owner/name]` | 搜索外部开源候选技能 |
| `billy skill acquire <candidate_hash>` | 校验 SPDX/MIT/Apache-2.0 开源协议并固化 SHA256 不可变快照 |
| `billy skill bind <角色> <SKILL.md路径>` / `billy skill unbind <角色> <技能名>` | 给指定角色绑定或解绑本机/项目技能 |
| `billy skill draft <slug> --description "..." --body "..." [--by <角色>] [--bind-hint <角色>]` | 角色自生成项目专属技能草稿（`.billy/skills/_drafts/<slug>/SKILL.md`） |
| `billy skill drafts` | 列出待确认转正的草稿技能 |
| `billy skill promote <slug> [--bind <角色>]` | 将审核通过的草稿转正至 `.billy/skills/<slug>/SKILL.md` 并绑定角色 |
| `billy session skip <sid> <turn>` | 用户说“这段别记”时跳过并事务级回滚本轮修订 |
| `billy session show <sid>` | 查看某次对话中各角色的实际分工与记忆链接 |
| `billy session joint <角色1> <角色2> ...` | 查询多角色共同协作过的真实会话 |

---

## 项目目录结构（`.billy/`）

```text
.billy/
├── billy.db                 # 统一 SQLite 数据库（WAL + FTS5：记忆、交接单、会话溯源、事件日志）
├── config.json              # 项目配置（split_mode、style、brief_budget_tokens、max_active_roles）
├── roles/                   # 人类可读可手改的 Markdown 角色卡（比利.md、设计师.md...）
├── skills/                  # 项目角色自生成的专属 Skill（_drafts/ 放待转正草稿）
├── skill-data/              # SHA256 锁定快照的外部开源 Skill 与试用验证记录
└── runtime/                 # install.py 可选部署的零依赖本地运行时
```

---

## 兼容性与测试

全宿主适配矩阵见 [docs/compatibility.md](docs/compatibility.md)。

一键运行全套零依赖自动化测试（56 项）：
```sh
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
