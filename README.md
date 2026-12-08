# 24 Billys (v2)

灵感来自《24个比利》的项目级多角色 Agent 管理插件：**零外部服务、零第三方依赖（纯 Python 3.9+ 标准库 + 单文件 SQLite）**，支持所有主流 AI Coding Agent 应用与独立 CLI。

你的 AI 助手默认从主人格 **「比利（Billy）」** 启动，根据项目任务**自动分析唤醒已有角色或提议分裂新角色**（也支持你随时指定、调教、休眠、融合、跨项目带走）。每个角色拥有独立的 Markdown 角色卡（背景、能力、边界、性格、专属技能）、精准隔离的总结性记忆与结构化交接单，并在支持 Subagent 的宿主中以**全新干净上下文**执行，彻底告别上下文污染。

---

## 核心特性

* **极轻量化 & 健壮**：纯 Python 标准库 + SQLite WAL + FTS5，无 MCP 服务、无向量库守护进程、无额外 API Key；所有文件改写均支持原子替换、跨平台文件锁与崩溃恢复。
* **同一项目跨宿主共享**：你在 **Antigravity、Claude Code、Codex、OpenCode、Trae、Hermes、Kimi、Cursor、Gemini CLI、Copilot 或独立终端 CLI** 之间切换开发同一个项目，面对的是**同一支 `.billy/` 角色团队、同一份记忆库与交接单**（仅记录来源宿主与真实对话 ID 用于溯源）。
* **真上下文隔离 + 交接单**：三步极简工作流 `route` → `brief`（按 Token 预算装包派发给 Subagent）→ `finish`（一键写入结构化交接单、总结记忆与对话 ID）。
* **可进化的总结性记忆**：不存冗长对话原文，只存精炼总结 + 宿主对话 ID 指针；支持私有 / 指定同事共享 / 全局公开三层权限、`BILLY_READER` 硬隔离、多词加权排序、旧记忆替代链（`supersede`）、定期压缩（`consolidate`）以及“这段别记”事务级回滚。
* **循证性格演化**：角色在真实分歧与让步中形成决策记忆，并基于真实证据通过 `role.reflect` 长出自己的判断品味。
* **技能外购 + 自生成闭环**：自动扫描全主流宿主已安装技能；支持外部开源技能许可证校验与双轨试用验收；更支持角色在项目内**自生成专属 Skill**（`skill draft` 草稿 → 用户确认 → `skill promote` 转正并绑定）。

---

## 快速安装（任选一种公共方式）

环境要求：macOS / Linux / Windows，Python 3.9+（无需 `pip install`、无外部服务）。

### 方式 1：公共 Skill 一键安装（推荐，支持 Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes 等）
```sh
npx skills add songyz-623/24-billys
```
> 仓库采用标准的单目录自包含结构（`skills/24-billys/` 内置 `SKILL.md` + `references/` + 全部零依赖 `scripts/`），拉取后无需额外配置即可直接运行。

### 方式 2：Claude Code / Codex 插件市场安装（含会话 Hooks）
* **Claude Code**：
  ```sh
  claude plugin marketplace add songyz-623/24-billys
  claude plugin install 24-billys
  ```
* **OpenAI Codex**：
  ```sh
  codex plugin marketplace add songyz-623/24-billys
  codex plugin add 24-billys@billy-local
  ```

### 方式 3：通过 `install.py` 给项目 / 本机全局 / 独立 CLI 一键部署
```sh
# 克隆后给指定项目安装（默认覆盖 Antigravity/Claude Code/Codex/OpenCode/Trae/Kimi/Gemini，--agents all 覆盖全部）
python3 install.py --project "/path/to/your-project" --agents all

# 同时安装到本机所有主流 Agent 的全局 Skill 目录 + 安装独立命令行 ~/.local/bin/billy
python3 install.py --global-hosts all --install-cli
```
> 若项目已有旧版 v1 数据（`.billy/skills/24-billys/` 或 `.billy/hosts/*`），安装与 `init` 会自动无损迁移进统一的 `.billy/billy.db` 和 `.billy/roles/`。

---

## 日常使用速览（CLI & Agent 通用）

```sh
# 1. 初始化项目（默认分裂模式为 ask：先提议、确认后再建）
billy init --split-mode ask

# 2. 路由分析：看看该唤醒谁或是否需要分裂新角色
billy route --task "重构登录页的视觉布局和配色体系"

# 3. 创建（分裂）一个带职责边界与性格的角色
billy persona create "设计师" \
  --do "负责交互视觉、组件排版与设计规范" \
  --dont "不直接修改后端接口或数据库结构" \
  --personality "偏克制极简，重视信息层级，反感花哨装饰"

# 4. 为角色组装干净、控预算的 Subagent 聚光灯简报
billy brief 设计师 --task "设计新的登录页视觉稿"

# 5. 角色退场收尾：交接给下一棒 + 沉淀总结记忆 + 记录来源对话 ID
billy finish 设计师 \
  --task "登录页视觉稿" \
  --outcome "已完成极简双栏布局与色板规范" \
  --to 前端 \
  --deliverable "docs/login-design.md" \
  --next-action "按规范实现响应式表单组件" \
  --remember "用户明确偏好浅灰中性色，反感大面积紫色渐变" \
  --sid "conv_real_id_123"

# 6. 角色自生成项目专属 Skill（草稿 -> 转正并绑定）
billy skill draft design-audit \
  --description "检查页面间距、对比度与组件一致性" \
  --body "# Design Audit\n1. 检查字号层级\n2. 检查按钮对比度" \
  --by 设计师
billy skill promote design-audit --bind 设计师

# 7. 人格融合 & 跨项目带走成熟角色
billy persona merge UI工程师 设计师
billy persona export 设计师
# 在新项目中召回老搭档：
billy persona import 设计师

# 8. 生成项目团队可视化看板
billy dashboard --out-html .billy/dashboard.html
```

---

## 项目数据目录（`.billy/`）

```text
.billy/
├── billy.db                 # 统一 SQLite 数据库（WAL + FTS5：记忆、交接单、会话溯源、演化日志）
├── config.json              # 项目配置（split_mode: ask|auto, style, brief_budget_tokens）
├── roles/                   # 人类可读可手改的 Markdown 角色卡（比利.md、设计师.md...）
├── skills/                  # 项目角色自生成的专属 Skill（_drafts/ 放待转正草稿）
├── skill-data/              # 外部获取并锁定哈希的开源 Skill 快照与试用记录
└── runtime/                 # 零依赖本地运行时脚本与 SKILL.md
```

各宿主适配详情见 [docs/compatibility.md](docs/compatibility.md)，完整命令参数见 [skills/24-billys/references/commands.md](skills/24-billys/references/commands.md)。
