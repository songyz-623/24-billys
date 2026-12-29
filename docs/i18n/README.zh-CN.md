<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys · 24个比利

**你的 AI 可以换，但你的团队不必重来。**

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · **简体中文** · [繁體中文](../../docs/i18n/README.zh-TW.md) · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys 把项目的 AI 团队保存在本地 Markdown 和 SQLite 中。换一个编程工具，也能找回负责人、改动过的文件、当时的决定和还没做完的事。

> 昨天前端工程师交付了结算页。今天你换了一个编辑器，打开同一个项目，随口说了一句“那个按钮，再蓝一点。”

比利先找上次的负责人和文件。原任务已交付，这次修改会关联前作。新项目里没有相关历史，同样的小改由比利直接做。用户没有回复，反馈就保持未知。

[Skill](#skill) · [项目规则](#project) · [CLI](#terminal) · [原生插件](#plugins) · [升级与卸载](#upgrade) · [聚光灯像素舞台](#stage) · [命令速查](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## 按你的习惯接入

选一种入口就能开始。想点名时再用，可以装 Skill。希望工具打开项目就能读到协作规则，可以用项目安装器。只用终端也能管理整支团队。

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**升级前先停掉旧运行时，完整备份 `.billy/` 目录。迁移前自动快照只包含 SQLite，旧版无法继续写入新库。** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

有 Node.js 时，在目标项目运行下面的命令，按提示选择工具。手动安装可以把整个 [skills/24-billys/](../../skills/24-billys/) 目录复制到工具的技能目录。

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

想让其他项目也能使用这个 Skill，安装时加 `-g`。

<a id="project"></a>

### 项目规则

在本仓库运行安装器。只想接入部分工具时，把 `all` 换成表中的一个或多个参数，用空格隔开。规则路径相对于你的目标项目。

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| 工具 | install.py | 写入的项目规则 | Skill / CLI |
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

以下示例在源码目录运行。多种工具可以共用一个 `--agents` 参数。

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · 先看演示

准备带 SQLite 的 Python 3.9 或更新版本。在本仓库运行独立演示，按 Ctrl+C 退出。也可以进入目标项目，用下面的命令接管。核心功能无需第三方包、账户或额外模型密钥。

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang zh-CN &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>全局 Skill 与终端命令</strong></summary>

`--global-hosts` 会为有全局技能目录的工具安装 Skill。终端启动器指向本仓库，请保留源码目录，并把 `~/.local/bin` 加入 PATH。

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### 原生插件

习惯插件市场的用户可以直接选下面对应的入口。重启工具，在新会话里用 `billy doctor` 检查 Hook 事件。安装成功后仍要核实宿主是否触发了事件。

| 工具 | 安装 | 升级 |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### 升级与卸载

如果用 `install.py` 安装，更新源码后按原来的参数重新运行。卸载项目规则会保留团队数据。

回退时同时恢复原版本和升级前的数据。全局模式还要另存 `~/.billy/global/`。

| 工具 | 升级 | 卸载 |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| 项目规则 | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| 全局 Skill 与终端命令 | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## 聚光灯像素舞台 · `billy ui`

| 聚光灯像素舞台 | 会话与子代理 |
| --- | --- |
| ![聚光灯像素舞台](../../assets/spotlight-ui.png) | ![会话与子代理](../../assets/spotlight-subagents.png) |
| 点像素人看他手上的工作，展开任务看验证证据和交接，也能直接复制续做命令。聚光灯熄灭只说明当前没有执行活动，任务可能仍在等验收。 | 按应用、角色、文件或会话 ID 搜索。宿主有可核实的本地记录时，可以查看原文并切换子会话。离线 HTML 可能包含私有记忆，分享前请检查。 |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[本仓库也在用这支团队](../TEAM.md) · [角色卡](../../.billy/roles/)

<a id="workflow"></a>

## 比利怎么分工

名字的灵感来自《24 个比利》。新项目从比利一人开始。某类工作反复出现时，比利可以提议增加专业角色，每个角色都有自己的职责边界、工作方法和记忆。

**接入后打开自己的项目，可以先这样问比利**

> 先看看这个老项目。上次结算页是谁做的？改了哪些文件，还有什么没验？如果需要新角色，先把建议列给我。

先用 `billy scan` 看建议，再选择需要的角色。角色改名后 ID 保持不变。想把一个角色带到新项目，可以先预览能带走的方法和偏好，再决定是否导出。

你在做日历原型，又想让负责推广的人早点参与。比利给设计师的简报可以只放交互约束，给推广角色的简报只放目标用户和产品决策。设计师交接时，留下原型文件、还没定的提醒方式和下一步要验证的问题。

```mermaid
flowchart TD
    U["用户需求"] --> B["Billy · route"]
    B --> D["直接处理"]
    B --> O["找回负责人"]
    B --> P["提议新角色"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["验证与交接 · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

暂停的工作沿用原任务 ID。交付之后再改，另建任务并关联前作。要求验证的工作需要留下证据。交付、用户批准和满意度分别记录，用户沉默时反馈仍为 `unknown`。

一次设计取舍可以只留给本人（`private`）、授权给指定成员（`shared`），也可以全队共享（`public`）。发现结论过期时先查来源，再纠正或替换。反复验证过的方法可以写成 Skill 草稿，审核后绑定给角色。

## 换工具时，哪些东西跟着走

小改用精简简报。复杂任务可在宿主支持时交给独立子会话。跨工具延续的是项目记录，原生聊天和原文查看取决于宿主能力。角色可见性控制简报内容，本机文件权限需另行管理。分享快照和角色卡前请检查内容。

第一次接手老项目时，可以让比利先扫目录、依赖和已有规则，列出建议与依据。若项目已经有团队，先用 `billy resume` 找最近的负责人、文件和未完成事项。短短一句“再蓝一点”，也能接回之前的工作。

[在临时项目里复现一次交接](../WALKTHROUGH.md)

<a id="commands"></a>

## 命令速查

下文用 `billy` 表示独立终端命令。只装了 Skill 或插件时，可以让 AI 调用随附的脚本。用项目安装器的，也可以直接运行项目内的脚本。

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### 六个常用入口

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | 空项目只建比利，老项目先诊断已有团队。 |
| `billy scan` | 查看技术栈、候选角色和冲突。确认后再选择性应用。 |
| `billy status` | 核对宿主、团队、记忆和检索方式。 |
| `billy resume` | 找回未完事项、阻塞原因、决定和最近交付。 |
| `billy ui` | 在像素舞台查看角色、任务、会话、记忆和交接。 |
| `billy doctor` | 检查实际入口、版本冲突和 Hook 触发证据。 |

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

| 命令 | 说明 |
| :--- | :--- |
| `billy persona list` / `show <角色>` | 列出全部角色 / 查看完整角色卡 |
| `billy persona create <职业> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]` | 创建或复用角色，指定职责与能力 |
| `billy persona edit <角色> [--background ...] [--do ...] [--dont ...] [--trigger ...] [--model-hint ...]` | 调整背景、负责/不负责边界、触发词或模型提示 |
| `billy persona personality <角色> "<性格>"` | 直接修改性格与工作品味 |
| `billy persona rename <角色> <新职业>` | 重命名角色，同时保留原 ID |
| `billy persona learn <角色> "<新方法>" [--sid ...]` | 追加通用工作方法 |
| `billy persona sleep <角色>` / `wake <角色>` | 休眠或唤醒角色 |
| `billy persona merge <源角色> <目标角色>` | **人格融合**：合并能力、技能、记忆、授权、交接与历史 |
| `billy persona delete-preview <角色>` / `delete <角色> [--keep-shared ID]` | 预览影响并安全删除（可选保留共享成果归比利） |
| `billy persona export <角色> [--preview] [--include-memory ID] [--dest ...]` / `import <名或路径> [--as ...]` | 预览、导出或导入符合条件的方法与偏好 |

</details>

<details>
<summary><strong>billy memory</strong></summary>

| 命令 | 说明 |
| :--- | :--- |
| `billy memory add <角色> "<结论>" [--conditions ...] [--tag ...] [--visibility private\|shared\|public] [--category ...] [--portability project\|portable] [--importance 1-5] [--sid ...] [--supersedes 旧ID]` | 写入精炼总结记忆与对话 ID 溯源 |
| `billy memory search <读者> "<多词查询>" [--limit 10] [--category ...] [--include-inactive]` | 多词加权排序检索（受 `BILLY_READER` 权限保护） |
| `billy memory list <读者> [--scope all\|private\|shared]` | 列出角色可见记忆 |
| `billy memory share <记忆ID> [同事1 同事2 ...]` | 点对点授权指定同事查看 |
| `billy memory supersede <旧ID> <新ID>` | 标记旧记忆被取代，保留演化链 |
| `billy memory consolidate <角色> [--replace ID --summary "..."]` | 检查低优候选或合并压缩多条记忆 |
| `billy memory forget <记忆ID>` | 彻底遗忘并级联清理无来源性格特征 |

`billy memory explain <reader> --id <id>` · `correct` · `freeze` · `adopt` · `candidates`

</details>

<details>
<summary><strong>billy handoff · skill · session</strong></summary>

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

`billy session list` · `billy --host <host> session show <sid>`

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

## 项目文件

```text
.billy/
├── billy.db                 # SQLite 工作记录、会话、交接、记忆和授权
├── config.json              # 项目偏好
├── roles/                   # 可编辑的 Markdown 角色卡
├── skills/                  # 项目技能与 _drafts/ 草稿
├── skill-data/              # 外部技能快照与试用记录
├── backups/                 # SQLite
└── runtime/                 # 项目安装器部署的运行时
```

## 实测与边界

基准使用合成历史。小任务也可能比直接修改消耗更多上下文。实际账单和长期留存还没有结论。

<details>
<summary><strong>复现测试</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · 工具](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[隔日续做演示](../../docs/WALKTHROUGH.md) · [命令参考](../../skills/24-billys/references/commands.md) · [迁移与隐私](../../docs/DATA.md) · [宿主兼容性](../../docs/compatibility.md) · [验收报告](../../docs/ACCEPTANCE.md) · [开发规划](../../docs/ROADMAP.md) · [参与贡献](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
