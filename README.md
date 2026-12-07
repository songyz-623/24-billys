# 24 Billys

「24」来自《24个比利》。你的 AI 助手从主人格「比利」开始，可以在工作中形成新的职能角色，也可以由你直接指定。角色可以多于 24 个。

比如，你可以让「销售」复核报价，让「测试」判断一个版本能否发布。每个角色都有自己的 Markdown 角色卡，记录性格、能力和技能。工作经验保存在 SQLite 中，可以留给角色自己，也可以分享给指定的同事。

## 给已有项目安装

在 macOS 或 Linux 上准备 Python 3.9 或更高版本。将本仓库克隆到本地，在仓库根目录运行安装器，把参数换成要使用比利的项目目录。

```sh
python3 install.py --project "/path/to/your-project"
```

默认覆盖 Codex、OpenCode、Claude Code 和 Gemini CLI。安装器分别维护 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md` 中带有 `24-billys` 标记的段落，并将运行所需的脚本和指引放入项目的 `.billy/runtime/`。已有的项目说明会保留。只用 Claude Code 时可以指定以下参数。

```sh
python3 install.py --project "/path/to/your-project" --agents claude-code
```

在目标项目里新开聊天。应用读取项目指令后，以「比利」接手，首次运行时初始化自己的项目库。可以直接说「给这个日历做一个可点击的原型」：需要独立角色时，应该创建或复用「设计师」，把「交互原型」记为产出。能力足够的角色可以直接完成工作。

各宿主独立保存自己的角色、记忆与会话关联。需要同时给 Cursor 或 GitHub Copilot 安装时，可用 `--agents cursor copilot` 追加对应入口。更新源码后，对同一项目重复运行安装器即可。宿主支持情况见[兼容性说明](docs/compatibility.md)。

## 安装 Codex 插件

需要 Codex 原生技能选择器和会话 Hooks 时，在 `24-billys` 仓库根目录运行以下命令。

```sh
codex plugin marketplace add .
codex plugin add 24-billys@billy-local
```

在 Codex 的技能列表选择 `24-billys`，或者在聊天里输入 `$24-billys:24-billys 在这个项目启用比利，创建一个销售`。其他 Agent 应用的接入进度见[兼容性说明](docs/compatibility.md)。

从 0.3.0 升级时，装好新版后运行 `codex plugin remove billy@billy-local` 以移除旧入口。下次在已启用的项目中使用时，角色卡和记忆库会一起迁入 `skills/24-billys/`。

## 项目目录

```text
24-billys/
├── install.py                         # 为目标项目安装 Agent 指令与本地运行工具
├── .agents/plugins/marketplace.json    # 本地插件市场清单，指向 plugins/24-billys/
├── plugins/24-billys/
│   ├── .codex-plugin/plugin.json       # 插件名称、版本、skill 和 hooks 入口
│   ├── skills/24-billys/
│   │   ├── SKILL.md                    # 比利如何选角色、积累经验和按需学习技能
│   │   └── references/commands.md      # 本地命令及参数
│   ├── hooks/                          # Codex 会话事件配置与处理脚本
│   └── scripts/                        # Python 实现，统一入口为 billy_cli.py
├── docs/
│   ├── compatibility.md               # 各 Agent 应用的支持情况
│   └── superpowers/
│       ├── specs/                      # 功能设计
│       └── plans/                      # 实施计划
└── tests/                              # 角色、记忆、技能和插件集成测试
```

开发时，角色卡的读写见 [roles.py](plugins/24-billys/scripts/roles.py)，SQLite 表结构见 [store.py](plugins/24-billys/scripts/store.py)，记忆的检索和共享见 [memory.py](plugins/24-billys/scripts/memory.py)。

### 角色和记忆存在哪里？

在目标项目中，Codex 的数据位于 `.billy/skills/24-billys/`，其他宿主的数据位于 `.billy/hosts/<宿主>/skills/24-billys/`。全局模式默认为 `~/.local/share/billy/<宿主>/skills/24-billys/`。可以在各自的数据目录中找到以下内容。

| 路径 | 用途 |
|---|---|
| `SKILL.md` | 当前工作范围的行为指引，可以补充自己的偏好。 |
| `roles/` | 每个角色一份 Markdown 文件。例如，创建「销售」后，可打开 `roles/销售.md` 查看它的背景、能力和性格。 |
| `memory.sqlite3` | 保存提炼的经验、共享权限、会话摘要和角色分工。对话原文保存在宿主应用中。 |
| `skill-data/` | 按需创建，按项目保存搜索到的候选技能、已获取的技能包和角色的试用记录。 |
