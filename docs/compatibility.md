# 24 Billys 3.0.0 宿主兼容性

2026-12-29 在 macOS 27.0.1 arm64、Python 3.9.6、SQLite 3.54.0 上验证。测试使用临时项目、隔离的 HOME 和合成日志。另在当前 Codex 桌面会话中，用宿主真实提供的环境变量在临时项目验证了 SID 采集。安装的命令行版本为 codex-cli 0.174.0 和 Claude Code 2.1.358，未据此推断桌面应用版本。下面的结论只覆盖这次运行。

## 验证范围

**实测**表示在本机实际运行安装器或 CLI。**模拟**表示通过指定宿主标记、传入测试事件或写入合成日志，验证 Billy 一侧的处理。**未验**表示尚未取得该项证据。**无**表示本版本没有对应适配器或原生能力。

| 宿主及参数 | 项目安装 | Skill 工作流 | Hook | 独立子会话 | 真实 SID 来源 | 原文 | 工作恢复 |
|---|---|---|---|---|---|---|---|
| Antigravity `antigravity` | 实测 | 模拟 | 未验 | 模拟 | 模拟 | 模拟 | 模拟 |
| Claude Code `claude-code` | 实测 | 模拟 | 模拟 | 模拟 | 模拟 | 模拟 | 模拟 |
| Codex `codex` | 实测 | 模拟 | 模拟 | 模拟 | 实测 | 模拟 | 模拟 |
| OpenCode `opencode` | 实测 | 模拟 | 未验 | 未验 | 模拟 | 无 | 模拟 |
| Trae `trae` | 实测 | 模拟 | 未验 | 未验 | 模拟 | 无 | 模拟 |
| Hermes Agent `hermes` | 实测 | 模拟 | 未验 | 未验 | 模拟 | 无 | 模拟 |
| Kimi Code `kimi` | 实测 | 模拟 | 未验 | 未验 | 模拟 | 无 | 模拟 |
| Cursor `cursor` | 实测 | 模拟 | 未验 | 未验 | 模拟 | 无 | 模拟 |
| Gemini CLI `gemini` | 实测 | 模拟 | 未验 | 无 | 模拟 | 模拟 | 模拟 |
| GitHub Copilot `copilot` | 实测 | 模拟 | 未验 | 未验 | 未验 | 无 | 模拟 |
| 独立 CLI `cli` | 实测 | 实测 | 无 | 无 | 显式传入 | 无 | 实测 |

- 项目安装验证了 `install.py --agents all` 写入项目规则、Skill 入口和运行时。工作流验证通过已安装脚本调用建角、简报、收尾和查询。实际应用能否自动发现、激活 Skill，仍需在对应版本中验证。
- Hook 验证了 Claude Code 和 Codex 格式的事件进入 `hooks/observe.py`，包括父会话、原生轮次和停止事件。实际触发可在目标项目运行 `billy doctor` 检查。`observed` 只表示该项目收过事件。
- 独立子会话验证了日志中的父子关系和展示切换。是否创建独立上下文取决于宿主。没有独立子会话时，可传递精简简报并显式交接。
- 恢复验证了 `billy resume` 能从本地数据库找回任务和交接。自动重开第三方原生线程或重启代理均未验证。
- Codex 的 `brief → finish → resume` 核对了环境 SID 与宿主名完全一致，未读取原文，报告未保留 ID。其余应用 SID 使用模拟变量。无法确定时保留为空，可继续离线处理任务。

## 配置入口

项目 Skill 列是相对项目根目录的路径。全局 Skill 列是对应 `--global-hosts` 的目录。在两列列出的父目录后追加 `/24-billys/SKILL.md` 即可找到对应入口。

| 参数 | 项目规则 | 项目 Skill 父目录 | 全局 Skill 父目录 | 模拟输入 |
|---|---|---|---|---|
| `antigravity` | `AGENTS.md` | `.agents/skills` | `~/.gemini/config/skills` | `ANTIGRAVITY_CONVERSATION_ID` |
| `claude-code` | `CLAUDE.md` | `.claude/skills` | `~/.claude/skills` | `CLAUDE_SESSION_ID` 或 `CLAUDE_CODE_SESSION_ID` |
| `codex` | `AGENTS.md` | `.agents/skills` | `~/.codex/skills` | `CODEX_THREAD_ID` |
| `opencode` | `AGENTS.md` | `.agents/skills` | `~/.agents/skills` | `OPENCODE_SESSION_ID` |
| `trae` | `.trae/rules/24-billys.md` | `.trae/skills` | `~/.trae/skills` | `TRAE_SESSION_ID` |
| `hermes` | `AGENTS.md` | `.agents/skills` | `~/.hermes/skills` | `HERMES_SESSION_ID` |
| `kimi` | `AGENTS.md` | `.kimi/skills` | `~/.kimi/skills` | `KIMI_SESSION_ID` |
| `cursor` | `AGENTS.md` 与 `.cursor/rules/24-billys.mdc` | `.agents/skills` | `~/.agents/skills` | `CURSOR_SESSION_ID` |
| `gemini` | `GEMINI.md` | `.agents/skills` | `~/.gemini/config/skills` | `GEMINI_SESSION_ID` |
| `copilot` | `.github/copilot-instructions.md` | `.agents/skills` | 无 | 手动绑定 |
| `cli` | `.billy/runtime/scripts/billy_cli.py` | 无 | `--install-cli` 安装启动器 | 手动绑定 |

直接指定宿主时将 `--host` 放在子命令前面。也可成对设置 `BILLY_HOST` 和 `BILLY_SID`。多宿主证据相互冲突时，请使用目标应用实际提供的 ID，避免把主会话当作独立子会话。

```sh
billy --host codex session list --limit 20 --offset 0
billy --host codex session show "$SID"
billy --host codex brief "测试" --task "复核导入结果" --sid "$SID" --turn "$TURN"
```

## 原文与验证限制

本地解析器需要原文元数据能证明应用、完整 SID 和项目工作目录。Codex 使用 `session_meta`，Claude Code 使用 `sessionId` 和子会话的 `agentId`，Antigravity 使用 `conversationId`，Gemini 使用 `sessionId`。日志缺少工作目录、来源不能唯一对应、目录已变更或该场会话有跳过标记时，文件原文可能不可用。此时仍可查询现有 Billy 记录。子会话没有独立记录时，该页显示空列表。

日志访问有大小和发现数量限制，超长会话可能只显示末尾，目录中较早的子会话可能未被发现。Codex 可尝试本机 app-server，测试以假服务验证了项目范围、归档、原文和翻页。设置 `BILLY_TRANSCRIPT_DISABLE=1` 可停用会话查看器的原文读取，`BILLY_CODEX_RPC_DISABLE=1` 可停用查看器的 Codex RPC 回退。

验证依据包括[安装与跨版本演练](../tests/test_portability_v3.py)、[身份与隔离](../tests/test_storage_v3.py)、[合成日志与实时 HTTP](../tests/test_ui.py) 和 [Codex 模拟服务](../tests/test_history.py)。见[迁移与复现步骤](DATA.md)。适配器配置见 [adapters.py](../skills/24-billys/scripts/adapters.py)，本地 Skill 扫描可额外通过 `BILLY_SKILL_PATH` 指定目录。
