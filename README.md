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

> Yesterday the frontend developer shipped checkout. Today you open the same project in another editor and ask, “Can you make that button a little bluer?”

Billy looks for the original owner and file. A delivered task stays closed and the change links back to it. Without relevant history, Billy can do the small edit directly. Silence leaves feedback unknown.

[Skill](#skill) · [Project rules](#project) · [CLI](#terminal) · [Native plugins](#plugins) · [Update or remove](#upgrade) · [Pixel stage](#stage) · [Command reference](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](assets/spotlight-demo.gif)](docs/SPOTLIGHT.md)

<a id="start"></a>

## Choose how to start

You only need one entry point. A Skill lets you call Billy on demand. Project rules tell your agent when to use Billy. You can also work entirely in a terminal.

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**Upgrading? Stop older runtimes and back up the entire `.billy/` directory first. The automatic pre-migration snapshot covers SQLite only. Older writers reject the new database.** [↗](docs/DATA.md)

<a id="skill"></a>

### Agent Skills

With Node.js, run this in the target project and choose your tools. For a manual install, copy the entire [skills/24-billys/](skills/24-billys/) directory into the tool’s skills folder.

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

For a user-wide Skill, add `-g`.

<a id="project"></a>

### Project rules

Run the installer from this checkout. Replace `all` with one or more names from the table to limit which tools receive rules. Paths are relative to the target project.

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| Tool | install.py | Project rules | Skill / CLI |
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

[compatibility.md](docs/compatibility.md) · [SKILL.md](skills/24-billys/SKILL.md) · [install.py](install.py)

Run the examples from a checkout. If you use several tools, list them after one `--agents` flag.

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · Try the demo

Use Python 3.9+ with SQLite. From this checkout, start the isolated demo or try the CLI in your target directory. Stop the demo with Ctrl+C. The core needs no third-party package, account or additional API key.

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang en &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>Global Skill and terminal launcher</strong></summary>

Use `--global-hosts` for tools with a global Skill directory. The launcher points into this checkout. Keep it in place and add `~/.local/bin` to PATH.

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### Native plugins

Use the marketplace for your tool. Restart the tool and run `billy doctor` in a new session to check for Hook events. An installed plugin alone does not confirm that hooks ran.

| Tool | Install | Update |
| --- | --- | --- |
| [Claude Code](.claude-plugin/marketplace.json)<br>[24-billys](.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](.agents/plugins/marketplace.json)<br>[billy-local](docs/DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### Update or remove

If you installed with `install.py`, update the checkout and rerun your original install command. Uninstalling project rules keeps team data. Use `-g` instead of `-p` for a global Skill update.

For a rollback, restore the previous runtime and the matching pre-upgrade data together.

| Tool | Update | Remove |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| Project rules | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| Global Skill and terminal launcher | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## Pixel stage · `billy ui`

| Pixel stage | Sessions and subagents |
| --- | --- |
| ![Pixel stage](assets/spotlight-ui.png) | ![Sessions and subagents](assets/spotlight-subagents.png) |
| Click a character to see their assignment. Open a task for evidence and handoffs, or copy its resume command. An idle spotlight says nothing about whether the task was accepted. | Search by tool, role, file or session ID. Local transcripts and child sessions appear when their source can be verified. Offline HTML can contain private notes. |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](docs/SPOTLIGHT.md)

[Our own team](docs/TEAM.md) · [Role cards](.billy/roles/)

<a id="workflow"></a>

## How Billy works

The name comes from *The Minds of Billy Milligan*. Each project starts with Billy. As work repeats, Billy can propose specialists with their own responsibilities, methods and memories.

**After installation, open the target project and try asking Billy**

> Look at this project and tell me who worked on checkout, what they changed and what still needs checking. Show me any proposed roles before creating them.

Preview the team with `billy scan`. Apply only the roles you want. A renamed role keeps its ID. You can preview which methods and preferences will travel to another project before exporting.

A calendar prototype needs design and launch copy. Billy can give the designer the interaction rules and the writer the product decisions. Each gets a short brief. The designer can pass a file, an open question and the next action to the writer.

```mermaid
flowchart TD
    U["Request"] --> B["Billy · route"]
    B --> D["Direct edit"]
    B --> O["Existing owner"]
    B --> P["Propose a role"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["Check and hand off · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

Continue paused work with the same task ID. For a change after delivery, link a new task to the original. A required check must have evidence. Delivery, approval and feedback are separate.

Record a decision as `private`, share it with selected roles using `shared` or make it `public`. Review where a memory came from before correcting it. A repeatable method can become a Skill draft for review and binding.

## What travels with you

A role can receive a short brief or work in a separate session when the host supports it. Billy carries project records across tools. Native chat history and raw transcripts depend on the host. Local visibility rules guide context selection. Review snapshots and role cards before sharing.

In a new project, ask for a small edit and Billy can handle it directly. In an existing project, run `billy resume` to find the last owner and their files. If work stopped halfway, resume the same task. A later change keeps a link to the previous delivery.

[Follow a handoff in an isolated project](docs/WALKTHROUGH.md)

<a id="commands"></a>

## Command reference

In the examples, `billy` means the standalone launcher. With only a Skill or plugin, use its bundled script or ask your agent to run it. The project installer provides a local script too.

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### Start with six commands

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Start with Billy or review an existing team. |
| `billy scan` | Preview stack and role changes. Apply selected proposals only after review. |
| `billy status` | Check the team, memory, host and search mode. |
| `billy resume` | Recover open work, blockers, decisions and recent deliveries. |
| `billy ui` | Inspect the pixel stage, tasks, sessions, memories and handoffs. |
| `billy doctor` | Find runtime paths, version conflicts and hook evidence. |

`--help` · `--json` · [CLI / JSON](skills/24-billys/references/commands.md) · [WALKTHROUGH.md](docs/WALKTHROUGH.md)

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

| Command | Description |
| :--- | :--- |
| `billy persona list` | List all active and dormant roles with bound skills |
| `billy persona show <role>` | Inspect full persona card (background, abilities, boundaries, personality, bound skills) |
| `billy persona create <occupation> [--background "..."] [--ability "..."] [--do "..."] [--dont "..."] [--personality "..."] [--trigger "..."] [--model-hint inherit\|fast\|strong] [--origin-sid "..."]` | Create or reuse a role and describe its responsibilities and skills |
| `billy persona edit <role> [--background "..."] [--do "..."] [--dont "..."] [--trigger "..."] [--model-hint ...]` | Tune background, Do/Don't boundaries, triggers, or model hint |
| `billy persona personality <role> "<text>"` | Directly update a persona's personality/working taste |
| `billy persona rename <role> <new_occupation>` | Rename profession while preserving stable ID, memories, skills, and history |
| `billy persona learn <role> "<method>" [--sid "..."]` | Append a reusable working method to the persona card |
| `billy persona sleep <role>` / `billy persona wake <role>` | Put a persona into dormancy or wake it back up |
| `billy persona merge <source_role> <target_role>` | Fuse overlapping personas: migrate abilities, triggers, skills, memories, grants, handoffs, and history |
| `billy persona delete-preview <role>` | Preview private memory count and shared memory IDs before deletion |
| `billy persona delete <role> [--keep-shared <mem_id>]` | Safely delete a role while optionally transferring selected shared memories to Billy |
| `billy persona export <role> [--preview] [--include-memory ID] [--dest <path>]` | Preview or export eligible methods and preferences to `~/.billy/library/` |
| `billy persona import <name_or_path> [--as <occupation>]` | Import a saved persona bundle into the current project |

</details>

<details>
<summary><strong>billy memory</strong></summary>

Use `BILLY_READER=<role_id>` to limit recall to the selected role. Local files still require protection.

| Command | Description |
| :--- | :--- |
| `billy memory add <owner> "<conclusion>" [--conditions "..."] [--tag "..."] [--visibility private\|shared\|public] [--category preference\|decision\|pitfall\|fact\|pattern] [--portability project\|portable] [--importance 1-5] [--sid "..."] [--supersedes <old_id>]` | Store a distilled summary memory with optional session pointer and supersede link |
| `billy memory search <reader> "<query>" [--limit 10] [--category ...] [--include-inactive]` | Multi-term weighted search (relevance + importance + recency) respecting RBAC visibility |
| `billy memory list <reader> [--scope all\|private\|shared] [--limit 30]` | List active memories visible to a role |
| `billy memory share <mem_id> [colleague1 colleague2 ...]` | Grant point-to-point access to a private memory for specific peers |
| `billy memory supersede <old_id> <new_id>` | Mark an outdated memory as superseded by a newer one while preserving the evolution chain |
| `billy memory consolidate <owner> [--replace <id> ... --summary "..." --importance 4]` | Inspect consolidation candidates or compact multiple notes into one crisp memory |
| `billy memory forget <mem_id>` | Permanently delete a memory and cascade-clean orphaned derived personality traits |

`billy memory explain <reader> --id <id>` · `correct` · `freeze` · `adopt` · `candidates`

</details>

<details>
<summary><strong>billy handoff · skill · session</strong></summary>

| Command | Description |
| :--- | :--- |
| `billy handoff list [--to <role>] [--from <role>] [--status pending\|accepted\|done\|cancelled]` | List cross-role handoff packets |
| `billy handoff show <id>` | Inspect full handoff deliverables, decisions, risks, and next action |
| `billy handoff create --from <A> --to <B> --task "..." --summary "..." [--deliverable ...] [--decision ...] [--risk ...] [--next-action "..."] [--sid "..."]` | Manually create a structured handoff packet |
| `billy handoff accept\|done\|cancel <id>` | Advance handoff status |
| `billy skill scan [--query "..."]` | Find installed `SKILL.md` files in supported directories and `.billy/skills/` |
| `billy skill search "<query>" [--source local\|marketplace\|skills.sh\|github] [--repo owner/name]` | Discover external open-source skills |
| `billy skill acquire <candidate_hash>` | Verify SPDX/MIT/Apache-2.0 license and lock a SHA256 immutable snapshot |
| `billy skill bind <role> <path_to_SKILL.md>` / `billy skill unbind <role> <name>` | Attach or detach a local/project skill to a specific persona |
| `billy skill draft <slug> --description "..." --body "..." [--by <role>] [--bind-hint <role>]` | Author a self-generated project skill draft in `.billy/skills/_drafts/<slug>/SKILL.md` |
| `billy skill drafts` | List pending draft skills awaiting promotion |
| `billy skill promote <slug> [--bind <role>]` | Promote a reviewed draft to `.billy/skills/<slug>/SKILL.md` and bind it to target roles |
| `billy session skip <sid> <turn>` | Skip and transactionally roll back a turn ("don't record this") |
| `billy session show <sid>` | Inspect role actions and memory links recorded in a session |
| `billy session joint <role1> <role2> ...` | Find sessions where multiple specific roles genuinely collaborated |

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

## Project files

```text
.billy/
├── billy.db                 # Unified SQLite DB (WAL + FTS5: memories, handoffs, sessions, events)
├── config.json              # Project settings (split_mode, style, brief_budget_tokens, max_active_roles)
├── roles/                   # Human-readable Markdown role cards (Billy.md, Designer.md, ...)
├── skills/                  # Self-generated project skills (_drafts/ for unpromoted drafts)
├── skill-data/              # SHA256-locked external skill snapshots & verification trials
├── backups/                 # SQLite
└── runtime/                 # Optional project-local stdlib runtime installed by install.py
```

## Read the evidence

The benchmarks use synthetic histories. Small changes can cost more context than a direct edit. We have yet to measure actual API costs or long-term retention.

<details>
<summary><strong>Run the tests</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · Tool](tests/test_portability_v3.py) · [Claude Code](.claude-plugin/marketplace.json) · [Codex CLI](tools/check_codex_upgrade.py)

</details>

[Spotlight](docs/SPOTLIGHT.md) · [Benchmark](benchmarks/RESULTS.md) · [Scale](benchmarks/SCALE.md) · [Changelog](CHANGELOG.md)

[Walkthrough](docs/WALKTHROUGH.md) · [Commands](skills/24-billys/references/commands.md) · [Migration and privacy](docs/DATA.md) · [Host matrix](docs/compatibility.md) · [Acceptance](docs/ACCEPTANCE.md) · [Roadmap](docs/ROADMAP.md) · [Contribute](CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](LICENSE)
