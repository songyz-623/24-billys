# 24 Billys v2 全主流 Agent 宿主兼容性矩阵

24 Billys v2 采用 **「单核无依赖 CLI + 统一 `.billy/` 项目库 + 声明式宿主适配器」** 架构。
同一项目在不同宿主之间切换时，**共享同一套角色卡、总结性记忆、交接单与项目技能**，仅在会话溯源表记录来源宿主（`host`）与真实对话 ID（`sid`）。

| 宿主应用 | 安装器参数 (`--agents`) | 项目级自动入口 | 全局级入口 (`--global-hosts`) | 上下文隔离模式 |
| :--- | :--- | :--- | :--- | :--- |
| **Google Antigravity** | `antigravity` | `.agents/skills/24-billys/SKILL.md` + `AGENTS.md` | `~/.gemini/config/skills/24-billys/SKILL.md` | **硬隔离**（原生 Subagent） |
| **Claude Code** | `claude-code` | `.claude/skills/24-billys/SKILL.md` + `CLAUDE.md` | `~/.claude/skills/24-billys/SKILL.md` | **硬隔离**（原生 Subagent） |
| **OpenAI Codex** | `codex` | `.agents/skills/24-billys/SKILL.md` + `AGENTS.md`（+ 可选原生插件 Hooks） | `~/.codex/skills/24-billys/SKILL.md` | **硬隔离**（原生 Subagent） |
| **OpenCode** | `opencode` | `.agents/skills/24-billys/SKILL.md` + `AGENTS.md` | `~/.agents/skills/24-billys/SKILL.md` | 自适应（优先 Subagent） |
| **Trae** | `trae` | `.trae/skills/24-billys/SKILL.md` + `.trae/rules/24-billys.md` | `~/.trae/skills/24-billys/SKILL.md` | 软隔离 + 结构化交接单 |
| **Hermes Agent** | `hermes` | `.agents/skills/24-billys/SKILL.md` + `AGENTS.md` | `~/.hermes/skills/24-billys/SKILL.md` | 渐进式 Skill + 交接单 |
| **Kimi Code CLI** | `kimi` | `.kimi/skills/24-billys/SKILL.md` + `AGENTS.md` | `~/.kimi/skills/24-billys/SKILL.md` | 渐进式 Skill + 交接单 |
| **Cursor** | `cursor` | `.agents/skills/24-billys/SKILL.md` + `.cursor/rules/24-billys.mdc` + `AGENTS.md` | `~/.agents/skills/24-billys/SKILL.md` | 自适应 |
| **Gemini CLI** | `gemini` | `.agents/skills/24-billys/SKILL.md` + `GEMINI.md` | `~/.gemini/config/skills/24-billys/SKILL.md` | 自适应 |
| **GitHub Copilot** | `copilot` | `.agents/skills/24-billys/SKILL.md` + `.github/copilot-instructions.md` | — | 软隔离 + 交接单 |
| **独立 CLI / 其他工具** | `cli` | 直接调用 `billy` 或 `python3 .billy/runtime/scripts/billy_cli.py` | `--install-cli` 安装到 `~/.local/bin/billy` | 全功能直操 |

---

## 跨宿主技能扫描目录（`billy skill scan`）

扫描角色可绑定的本地技能时，自动覆盖以下所有目录（自动去重并排除 `24-billys` 自身与 `_drafts`）：

* **项目目录**：`.billy/skills`、`.agents/skills`、`.claude/skills`、`.codex/skills`、`.trae/skills`、`.kimi/skills`
* **用户全局目录**：`~/.agents/skills`、`~/.config/agents/skills`、`~/.claude/skills`、`~/.codex/skills`、`~/.trae/skills`、`~/.kimi/skills`、`~/.hermes/skills`、`~/.gemini/config/skills`
* **自定义环境变量**：`BILLY_SKILL_PATH`（多个目录以系统路径分隔符连接）
