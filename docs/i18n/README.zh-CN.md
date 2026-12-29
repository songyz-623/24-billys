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

> 昨天，前端工程师在 Claude Code 里交付了结算页。今天打开 Codex，你只说了一句“那个按钮，再蓝一点。”

比利先找上次的负责人和文件。原任务已交付，这次修改会关联前作。新项目里没有相关历史，同样的小改由比利直接做。用户没有回复，反馈就保持未知。

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## 在自己的项目里试试

准备带 SQLite 的 Python 3.9 或更新版本。在本仓库运行独立演示，按 Ctrl+C 退出。也可以进入目标项目，用下面的命令接管。核心功能无需第三方包、账户或额外模型密钥。

```sh
python3 billy ui --demo
```

**升级前先停掉旧运行时，完整备份 `.billy/` 目录。迁移前自动快照只包含 SQLite，旧版无法继续写入新库。** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang zh-CN &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## 六个常用入口

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | 空项目只建比利，老项目先诊断已有团队。 |
| `billy scan` | 查看技术栈、候选角色和冲突。确认后再选择性应用。 |
| `billy status` | 核对宿主、团队、记忆和检索方式。 |
| `billy resume` | 找回未完事项、阻塞原因、决定和最近交付。 |
| `billy ui` | 在像素舞台查看角色、任务、会话、记忆和交接。 |
| `billy doctor` | 检查实际入口、版本冲突和 Hook 触发证据。 |

## 接入编程工具

在本仓库中运行第一条命令，为指定宿主安装项目规则。第二条用于卸载，保留团队数据。也可以单独安装 Skill。

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Codex 插件

首次从 GitHub 安装。如果 `billy-local` 指向本地目录，先[切换来源](../DATA.md#codex)。

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

后续更新前，先停旧进程并完整备份项目数据。

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

新开会话运行 `billy doctor`。回退时同时恢复旧插件和升级前的数据。

### 自己验一次交接

打开同一个项目，运行 `billy resume` 看能否找到昨天的负责人、改动文件和当时的决定。原任务还在暂停时，沿用同一任务 ID。已经交付的工作则另建修改任务，保留原结果。[在临时项目里复现一次](../WALKTHROUGH.md)。

用 `billy ui --stop` 停止后台看板。导出的独立 HTML 可能包含当前角色在界面中看不到的私人记忆，请勿直接公开。

## 换工具时，哪些东西跟着走

小改用精简简报。复杂任务可在宿主支持时交给独立子会话。跨工具延续的是项目记录，原生聊天和原文查看取决于宿主能力。角色可见性控制简报内容，本机文件权限需另行管理。分享快照和角色卡前请检查内容。

## 实测与边界

基准使用合成历史。小任务也可能比直接修改消耗更多上下文。实际账单和长期留存还没有结论。

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[隔日续做演示](../../docs/WALKTHROUGH.md) · [命令参考](../../skills/24-billys/references/commands.md) · [迁移与隐私](../../docs/DATA.md) · [宿主兼容性](../../docs/compatibility.md) · [验收报告](../../docs/ACCEPTANCE.md) · [开发规划](../../docs/ROADMAP.md) · [参与贡献](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
