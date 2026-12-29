<div align="center">

<img src="assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**English** · [简体中文](docs/i18n/README.zh-CN.md) · [繁體中文](docs/i18n/README.zh-TW.md) · [日本語](docs/i18n/README.ja.md) · [한국어](docs/i18n/README.ko.md) · [Español](docs/i18n/README.es.md) · [Türkçe](docs/i18n/README.tr.md) · [Русский](docs/i18n/README.ru.md) · [Tiếng Việt](docs/i18n/README.vi.md)

</div>

24 Billys keeps a project's AI team in local Markdown and SQLite. Switch coding tools and pick up the owner, files, decisions and open work where you left them.

> Yesterday, a frontend engineer delivered the checkout page in Claude Code. Today, in Codex, you say “Make that button a little bluer.”

Billy looks for the original owner and file. A delivered task stays closed and the change links back to it. Without relevant history, Billy can do the small edit directly. Silence leaves feedback unknown.

[![Spotlight](assets/spotlight-demo.gif)](docs/SPOTLIGHT.md)

## Try it in a project

Use Python 3.9+ with SQLite. From this checkout, start the isolated demo or try the CLI in your target directory. Stop the demo with Ctrl+C. The core needs no third-party package, account or additional API key.

```sh
python3 billy ui --demo
```

**Upgrading? Stop older runtimes and back up the entire `.billy/` directory first. The automatic pre-migration snapshot covers SQLite only. Older writers reject the new database.** [↗](docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang en &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## Start with six commands

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Start with Billy or review an existing team. |
| `billy scan` | Preview stack and role changes. Apply selected proposals only after review. |
| `billy status` | Check the team, memory, host and search mode. |
| `billy resume` | Recover open work, blockers, decisions and recent deliveries. |
| `billy ui` | Inspect the pixel stage, tasks, sessions, memories and handoffs. |
| `billy doctor` | Find runtime paths, version conflicts and hook evidence. |

## Connect your coding agent

Run from this checkout to install project guidance for the chosen hosts. The second command removes managed guidance and keeps project data. The Skill can also be installed separately.

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](skills/24-billys/SKILL.md) · [Codex](.codex-plugin/plugin.json) · [Claude Code](.claude-plugin/plugin.json) · [CLI](install.py)

### Codex plugin

First install from GitHub. If `billy-local` points to a local folder, [switch its source](docs/DATA.md#codex) first.

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

For later updates, stop older processes and back up the full project data first.

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

Open a new session and run `billy doctor`. To roll back, restore the matching plugin and pre-upgrade data together.

### A handoff you can inspect

Run `billy resume` in the same project after changing tools. Look for the previous delivery, owner and changed files. For a follow-up, the agent can link a new task to the previous delivery and keep the original outcome intact. If the previous work was paused, the agent can continue the same task. [Run the example in an isolated project](docs/WALKTHROUGH.md).

Use `billy ui --stop` to stop the background dashboard. A standalone HTML export can contain private notes, even when they are hidden from a particular role on screen.

## What travels with you

A role can receive a short brief or work in a separate session when the host supports it. Billy carries project records across tools. Native chat history and raw transcripts depend on the host. Local visibility rules guide context selection. Review snapshots and role cards before sharing.

## Read the evidence

The benchmarks use synthetic histories. Small changes can cost more context than a direct edit. We have yet to measure actual API costs or long-term retention.

[Spotlight](docs/SPOTLIGHT.md) · [Benchmark](benchmarks/RESULTS.md) · [Scale](benchmarks/SCALE.md) · [Changelog](CHANGELOG.md)

[Walkthrough](docs/WALKTHROUGH.md) · [Commands](skills/24-billys/references/commands.md) · [Migration and privacy](docs/DATA.md) · [Host matrix](docs/compatibility.md) · [Acceptance](docs/ACCEPTANCE.md) · [Roadmap](docs/ROADMAP.md) · [Contribute](CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](LICENSE)
