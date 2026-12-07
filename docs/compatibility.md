# 24 Billys 与 Agent 应用的兼容性

项目安装器核对日期为 2026-12-07。下表区分比利的实际交付与厂商提供的接入能力。“可适配”表示已查到接口，仍需实现并验收。一个应用的 CLI、桌面和云端可能支持不同的扩展机制。

| 宿主 | 可采用的接入方式 | 当前核验 |
|---|---|---|
| Codex 本机 | `AGENTS.md`（已有 `AGENTS.override.md` 时也更新它）；可另装原生插件 | 安装器提供项目内 CLI。原生插件另提供 skill、会话事件和历史回查；事件需要用户信任 Hooks。[项目指令](https://developers.openai.com/codex/guides/agents-md/) |
| Claude Code | `CLAUDE.md` | 安装器写入项目指令，首次使用初始化此宿主自己的比利。会话原文回查保留给宿主。[项目记忆](https://code.claude.com/docs/en/memory) |
| OpenCode | `AGENTS.md` | 安装器写入项目指令，脚本以 `BILLY_HOST=opencode` 读写专属数据。项目级指令需在宿主设置中启用。[项目指令](https://opencode.ai/docs/instructions/) |
| Gemini CLI | `GEMINI.md` | 安装器已覆盖入口和本地 CLI；实际聊天仍取决于宿主安装和工具权限。[项目上下文](https://geminicli.com/docs/cli/gemini-md/) |
| Cursor | `AGENTS.md` | 通过 `--agents cursor` 安装，使用项目 CLI。本机未做客户端聊天验收。[项目规则](https://cursor.com/docs/context/rules) |
| GitHub Copilot | `.github/copilot-instructions.md` | 通过 `--agents copilot` 安装，适用于可读取工作区并能运行本地脚本的代理模式。本机未做客户端聊天验收。[仓库指令](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions) |
| Google Antigravity、Kiro、Windsurf/Devin Local | 各自支持工作区 skill 和全局 skill | 已查到宿主发现路径；IDE 产品名和版本需随发布核验。[Antigravity](https://antigravity.google/docs/skills) · [Kiro](https://kiro.dev/docs/skills/) · [Windsurf / Devin Local](https://docs.windsurf.com/windsurf/cascade/skills) |
| Kimi Code CLI、Qwen Code、Qoder、WorkBuddy Code CLI | 各自的项目或用户级 skill | 已查到对应 CLI 的官方入口；消费端 Kimi、通义等应用需单列。[Kimi Code](https://moonshotai.github.io/kimi-cli/en/customization/skills.html) · [Qwen Code](https://qwenlm.github.io/qwen-code-docs/en/users/features/skills/) · [Qoder](https://docs.qoder.com/cli/Skills) · [WorkBuddy Code](https://www.codebuddy.cn/docs/cli/skills) |
| OpenClaw、Hermes Agent | 工作区或个人 skill | 已查到官方技能机制；工作区或 profile 决定加载位置。[OpenClaw](https://docs.openclaw.ai/skills) · [Hermes Agent](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills) |
| Claude Desktop、Zed、JetBrains Junie | 可把本机比利作为标准 MCP 工具连接 | 需实现本地服务端并分别验证工具发现与调用。[Claude Desktop](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop) · [Zed](https://zed.dev/docs/ai/mcp) · [Junie](https://junie.jetbrains.com/docs/junie-cli-mcp-configuration.html) |
| ChatGPT 网页、Claude 网页等云端助手 | 支持连接器的产品形态可对接可达的远程 MCP | 本地 stdio 服务无法直接作为网页端的远程服务地址；需要单独设计登录、授权、部署和数据驻留。外部服务部署和公开本机库均未执行。[OpenAI](https://developers.openai.com/plugins/deploy/connect-chatgpt) · [Anthropic](https://support.claude.com/en/articles/11725091-when-to-use-desktop-and-web-connectors) |

每种接入分别验证五件事：宿主能否发现比利、能否执行角色与记忆操作、能否绑定真实会话、能否自动观察、能否按需回查原文。产品名、同名模型和安装在同一台电脑都不足以推断这五项能力。
