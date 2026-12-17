<div align="center">

<img src="./assets/banner.jpg" alt="24 Billys — Context-Isolated Multi-Persona AI Agent Team" width="100%" />

# 24 Billys

**Turn any AI coding agent into a self-evolving, context-isolated team of specialists — with zero servers, zero dependencies, and zero extra API keys.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#why-24-billys)
[![Tests: 72 Passing](https://img.shields.io/badge/Tests-72%20Passing-2ea44f.svg)](#compatibility--testing)
[![Agents](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](docs/compatibility.md)

**English** | [简体中文](./docs/i18n/README.zh-CN.md) | [繁體中文](./docs/i18n/README.zh-TW.md) | [日本語](./docs/i18n/README.ja.md) | [한국어](./docs/i18n/README.ko.md) | [Español](./docs/i18n/README.es.md) | [Türkçe](./docs/i18n/README.tr.md) | [Русский](./docs/i18n/README.ru.md) | [Tiếng Việt](./docs/i18n/README.vi.md)

</div>

---

Inspired by *The Minds of Billy Milligan*, **24 Billys** gives every project a default orchestrator persona — **Billy** — who dynamically splits specialist personas (Designer, Product Manager, Architect, Backend, QA, Sales/Growth, Security Auditor, or any custom profession) as real work demands, places each specialist into **"The Spot"** inside an **isolated Subagent context**, and coordinates them through **structured handoffs, ranked summary memory, and self-generated skills**.

> **Stop cramming UI aesthetics, database migrations, QA checklists, and growth copy into one polluted chat window.**
> One project. One evolving team. Clean context for every specialist. Works across every major AI coding agent.

---

## Live Spotlight Visualizer (`billy ui`)

Watch your project's pixel-art specialist team step into **The Spot** — an **expanding central spotlight** that scales smoothly from 1 hero to multi-row parallel teams so every active persona stays illuminated — follow live handoffs with flying 8-bit envelopes, and inspect **exclusive persona memories** via FTS5. Powered purely by Python's built-in `http.server` (**zero npm, zero React, zero CDN, single-port `9871/<project>` Hub, 9-language UI, 46,000+ modular pixel character combinations**).

* **Clean, Interactive Stage**: Only active (`pending` / `accepted`) handoff beams animate on stage — finished handoffs clear automatically (with a one-click **History Lines** toggle). Hover any beam for a live summary tooltip, click a beam to jump straight to its Handoff card, or click **Done / Close All Open** and **active ↔ dormant** toggles right from the dashboard.
* **Agent App Badges & Subagent Transcript Viewer**: Every persona, memory, handoff, and activity event shows its originating **Agent App badge** (`Antigravity`, `Claude Code`, `Codex`, `Cursor`, `Gemini CLI`, etc.) and clickable **Session ID**. Click any session to open a rich modal showing **Billy Records** (turns, actions, RBAC-isolated memories, handoffs) plus **local Agent & spawned Subagent transcripts** — automatically discovering child Subagents across **Antigravity**, **Claude Code**, and **Codex** with task prompts, collapsible thinking, tool-call traces, and coordinator reports!

<p align="center">
  <img src="./assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer — Claude Code, Codex, and Antigravity collaborating via .billy/" width="100%" />
</p>

<table>
  <tr>
    <td width="50%"><img src="./assets/spotlight-ui.png" alt="Expanding parallel spotlight stage with clean handoff beams & Agent provenance" width="100%" /><br/><sub><b>Parallel Spotlight Stage & Agent Provenance</b> — clean active handoff beams, zero clutter, click-to-inspect</sub></td>
    <td width="50%"><img src="./assets/spotlight-subagents.png" alt="Interactive Subagent Session Detail Modal with task prompt, thinking & tool calls" width="100%" /><br/><sub><b>Subagent Execution Trace Modal</b> — auto-discovers spawned Subagents with prompts, thinking, tool calls & reports</sub></td>
  </tr>
</table>

```sh
# Try an isolated interactive multi-host demo right now (never touches your repo):
./billy ui --demo

# Launch single-port multi-project Hub (http://127.0.0.1:9871/<project>, 1.5s live sync):
billy ui

# Stop the background Hub cleanly when done:
billy ui --stop
```

> **Built with 24 Billys:** This repository dogfoods its own specialist team ([`.billy/roles/`](.billy/roles/) · [live team roster](docs/TEAM.md)) — local SQLite DB stays gitignored while clean role cards stay inspectable.

---

## 30-Second Quick Start

**Requirements:** macOS / Linux / Windows with **Python 3.9+** (zero `pip install`, zero Docker, zero MCP servers, zero extra LLM API keys).

### 1. Universal Agent Skill (Recommended — One Line for All Agents)
Works out-of-the-box with **Google Antigravity, Claude Code, OpenAI Codex, OpenCode, Cursor, Trae, Kimi Code CLI, Hermes Agent, Gemini CLI**, and more:

```sh
# Install into your project (add -g for global install)
npx skills add songyz-623/24-billys

# Inspect available skills before installing
npx skills add songyz-623/24-billys --list

# Update in-place later (preserves all .billy/ roles, memories & handoffs!)
npx skills update 24-billys -p      # project scope
npx skills update 24-billys -g      # global scope

# Remove skill if needed
npx skills remove 24-billys
```

> `skills/24-billys/` is 100% self-contained (`SKILL.md` + `references/commands.md` + all stdlib Python scripts). Upgrading never touches your project's `.billy/` data.

### 2. Native Plugin Marketplaces (Adds Automatic Session Hooks)
* **Claude Code:**
  ```sh
  claude plugin marketplace add songyz-623/24-billys
  claude plugin install 24-billys
  claude plugin update 24-billys
  ```
* **OpenAI Codex:**
  ```sh
  codex plugin marketplace add songyz-623/24-billys
  codex plugin add 24-billys@billy-local
  ```

### 3. Project Installer & Standalone CLI (`install.py`)
For persistent host instruction blocks (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.trae/rules/`, `.cursor/rules/`, `.github/copilot-instructions.md`) plus a standalone `billy` CLI:

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

# Install for all supported agents in a target project (re-run anytime to upgrade safely)
python3 install.py --project "/path/to/your-project" --agents all

# Install self-contained global skills across all hosts + standalone CLI (~/.local/bin/billy)
python3 install.py --global-hosts all --install-cli

# Cleanly uninstall from a project (preserves your own rules & .billy/ data; add --purge-data to remove .billy/ too)
python3 install.py --project "/path/to/your-project" --uninstall
python3 install.py --project "/path/to/your-project" --uninstall --purge-data
```

---

## How It Works ("The Spot" Architecture)

```mermaid
flowchart TD
    U[Your Request] --> B["Billy (Main Session Router / Gatekeeper)"]
    B -->|"1. billy route"| CLI["billy CLI (Zero-Dependency Local Engine)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"Quick chore"| DIRECT[Billy handles directly]
    B -->|"Specialist work: billy brief"| SUB["Fresh Isolated Subagent ('The Spot')\nRole Card + Boundaries + Bound Skills\n+ Relevant Memories + Incoming Handoff"]
    SUB -->|"Parallel or sequential execution"| OUT[Design / Code / Tests / GTM Plan]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"Atomic Handoff + Distilled Memory + Session ID"| DB
    SUB -->|"Concise result"| B
    B -->|"Synthesized report / next relay"| U
```

### Real-World Example
1. You say: *"Build a calendar reminder app — give me a clean design and interactive prototype."*
2. **Billy** runs `route`, proposes splitting a **Designer** (with background, abilities, explicit `Do`/`Don't` boundaries, and taste), briefs it cleanly, and dispatches an isolated Subagent.
3. Mid-flight, you say: *"Bring in a growth-minded Sales genius early so they understand the product from day one."*
4. **Billy** splits **Sales**, prepares **parallel Spotlight Briefs** for both **Designer** and **Sales**, and runs them concurrently in separate contexts — Designer stays laser-focused on UX without marketing noise; Sales reads the design doc and challenges positioning without CSS clutter.
5. Each persona exits with `billy finish`, writing a structured **Handoff Packet** and distilled **Summary Memories** tagged with the real host conversation ID.

---

## Why 24 Billys?

| Capability | Static Prompt Packs / Single Agent | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **Team Formation** | Dumps 15 fixed roles on day 1 | Starts with **Billy**; organically proposes & splits specialists as your project grows (`ask` / `auto` mode) |
| **Context Pollution** | Everything piles into one decaying chat window | **Subagent Hard Isolation** + token-budgeted 6-part `brief` + structured **Handoff Packets** |
| **Memory Architecture** | Raw chat logs or flat Markdown files | Single-file **SQLite (WAL + FTS5)**: distilled summaries + host `session_id` pointers + multi-term weighted ranking |
| **Memory Privacy & Hygiene** | Everyone sees everything; stale rules linger | 3-tier RBAC (`private` / peer `shared` / `public`) + `BILLY_READER` enforcement + `supersede` chains + `consolidate` + **"don't record this" (`session skip`) rollback** |
| **Personality** | Cringey static catchphrases | **Evidence-backed evolution**: records real disagreements & trade-offs (`decisions`) and grows traits via `role.reflect` |
| **Skills Ecosystem** | Manual copy-paste | **Multi-host scan** + open-license & SHA256 snapshot verification + dual-track trials (`strict` JSON / `checklist`) + **self-generated project skills (`draft` → `promote`)** |
| **Cross-Agent Portability** | Siloed per IDE or tied to one vendor | **One shared `.billy/` team** across Antigravity, Claude Code, Codex, OpenCode, Trae, Hermes, Kimi, Cursor, Gemini CLI, Copilot & CLI |
| **Infrastructure Overhead** | MCP server, Docker, Vector DB, extra API keys | **Zero.** Pure Python 3.9+ stdlib + one `.db` file. Atomic writes & crash recovery built in. |

---

## Key Highlights

* **Human-Readable Cards + Rock-Solid Database** — Every persona lives as an editable Markdown file in `.billy/roles/<Role>.md`, while memories, handoffs, session traces, and audit events live in `.billy/billy.db` (SQLite WAL + FTS5).
* **Cross-Host Shared Project Brain** — Switch between Antigravity in the morning, Claude Code at noon, and Trae or Cursor at night on the same repository: every agent shares the **exact same Billy team, memories, and handoffs**, tagging only provenance `(host, session_id)`.
* **Occupation Naming Guard** — Prevents LLMs from creating throwaway task-named personas like `"Generate Prototype"` or `"Quarterly Report"`; maps cleanly to durable professions while supporting custom titles and ID-preserving `rename`.
* **Persona Fusion & Cross-Project Portability** — Fuse overlapping specialists with `persona merge` (zero memory loss), or `persona export` a battle-tested specialist (carrying only `portable` taste/method memories — zero project secrets!) and `persona import` them into your next repo.
* **Self-Generated Project Skills** — When a specialist discovers a repeatable project workflow, they draft a standard `SKILL.md` (`skill draft`), let you review, and `skill promote` it straight into `.billy/skills/` bound to their role.
* **Built-In Visual Team Dashboard** — Run `billy dashboard --out-html .billy/dashboard.html` to generate a standalone, zero-dependency HTML board showing all persona cards, memory stats, skill drafts, and handoff timelines.
* **Non-Destructive v1 Migration** — Existing v1 users automatically migrate old `.billy/skills/24-billys/` and `.billy/hosts/*` data into the unified v2 database on `init` or `install.py`.

---

## Complete Command Reference

All commands work via **`billy <command>`**, **`python3 skills/24-billys/scripts/billy_cli.py <command>`**, or **`python3 .billy/runtime/scripts/billy_cli.py <command>`**. Pass **`--json`** anywhere for JSON output; role arguments accept either a **role name** or **role ID** (`role_...`). Full JSON-stdin schema: [skills/24-billys/references/commands.md](skills/24-billys/references/commands.md).

### Core Workflow
| Command | Description |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--lang auto\|en\|zh-CN\|...] [--no-migrate]` | Initialize `.billy/` in the current project with optional language preference (auto-migrates v1 data) |
| `billy scan [--apply] [--only Role1,Role2] [--max 4]` | **Project Scan**: zero-LLM-cost static analysis proposing a tailored specialist team & shared stack memory (`--apply` creates idempotently) |
| `billy status` | Show project summary, role counts, active memories, pending handoffs, skill drafts, and FTS mode |
| `billy config [--split-mode ask\|auto] [--style ...] [--lang ...] [--budget 2500] [--max-roles 0] [--spotlight-timeout 30]` | Inspect or update `.billy/config.json` (`--max-roles 0` = unlimited, `--spotlight-timeout 30` = auto-dim stale spotlights after N mins) |
| `billy route --task "<task>"` | Zero-LLM-cost local routing: scores existing roles, checks pending handoffs, and suggests summoning or splitting |
| `billy brief <role> --task "<task>" [--handoff <id>] [--budget 2500]` | Assemble a clean, token-budgeted 6-part Subagent Briefing Packet with strict private-memory isolation (auto-accepts incoming pending handoff) |
| `billy finish <role> --task "<task>" --outcome "<summary>" [--to <next_role>] [--deliverable "..."] [--decision "..."] [--risk "..."] [--next-action "..."] [--remember "..."] [--remember-shared "..."] [--learn "..."] [--complete-handoff <id>] [--sid "<conv_id>"] [--turn "<turn_id>"]` | Atomic exit: auto-closes accepted/briefed handoffs, emits next handoff, persists distilled private/shared memories, learns new methods, and auto-captures real host/Subagent session IDs |
| `billy abort <role> [--reason "..."]` | Cleanly cancel/dismiss an interrupted or aborted parallel spotlight task without polluting memories or handoffs |
| `billy ui [--port 9871] [--demo] [--no-open] [--stop]` | Launch the single-port multi-project Spotlight Live UI (`http://127.0.0.1:9871/<project>`, `--stop` to shut down background hub, `--demo` for isolated walkthrough) |
| `billy dashboard [--out-md <path>] [--out-html <path>]` | Export team overview to terminal, Markdown, or offline interactive Spotlight HTML snapshot |
| `billy migrate-v1` | Manually trigger non-destructive migration from legacy v1 `.billy/` directories |

<details>
<summary><strong>Persona Lifecycle Commands (<code>billy persona ...</code> — 13 commands)</strong></summary>

| Command | Description |
| :--- | :--- |
| `billy persona list` | List all active and dormant roles with bound skills |
| `billy persona show <role>` | Inspect full persona card (background, abilities, boundaries, personality, bound skills) |
| `billy persona create <occupation> [--background "..."] [--ability "..."] [--do "..."] [--dont "..."] [--personality "..."] [--trigger "..."] [--model-hint inherit\|fast\|strong] [--origin-sid "..."]` | Create or reuse a durable profession role (auto-populates sensible background/abilities if omitted) |
| `billy persona edit <role> [--background "..."] [--do "..."] [--dont "..."] [--trigger "..."] [--model-hint ...]` | Tune background, Do/Don't boundaries, triggers, or model hint |
| `billy persona personality <role> "<text>"` | Directly update a persona's personality/working taste |
| `billy persona rename <role> <new_occupation>` | Rename profession while preserving stable ID, memories, skills, and history |
| `billy persona learn <role> "<method>" [--sid "..."]` | Append a reusable working method to the persona card |
| `billy persona sleep <role>` / `billy persona wake <role>` | Put a persona into dormancy or wake it back up |
| `billy persona merge <source_role> <target_role>` | Fuse overlapping personas: migrate abilities, triggers, skills, memories, grants, handoffs, and history |
| `billy persona delete-preview <role>` | Preview private memory count and shared memory IDs before deletion |
| `billy persona delete <role> [--keep-shared <mem_id>]` | Safely delete a role while optionally transferring selected shared memories to Billy |
| `billy persona export <role> [--dest <path>]` | Export mature persona + `portable` preference memories to `~/.billy/library/` |
| `billy persona import <name_or_path> [--as <occupation>]` | Import a saved persona bundle into the current project |

</details>

<details>
<summary><strong>Summary Memory Commands (<code>billy memory ...</code> — 7 commands)</strong></summary>

Set `BILLY_READER=<role_id>` to enforce hard CLI-level RBAC isolation during reads.

| Command | Description |
| :--- | :--- |
| `billy memory add <owner> "<conclusion>" [--conditions "..."] [--tag "..."] [--visibility private\|shared\|public] [--category preference\|decision\|pitfall\|fact\|pattern] [--portability project\|portable] [--importance 1-5] [--sid "..."] [--supersedes <old_id>]` | Store a distilled summary memory with optional session pointer and supersede link |
| `billy memory search <reader> "<query>" [--limit 10] [--category ...] [--include-inactive]` | Multi-term weighted search (relevance + importance + recency) respecting RBAC visibility |
| `billy memory list <reader> [--scope all\|private\|shared] [--limit 30]` | List active memories visible to a role |
| `billy memory share <mem_id> [colleague1 colleague2 ...]` | Grant point-to-point access to a private memory for specific peers |
| `billy memory supersede <old_id> <new_id>` | Mark an outdated memory as superseded by a newer one while preserving the evolution chain |
| `billy memory consolidate <owner> [--replace <id> ... --summary "..." --importance 4]` | Inspect consolidation candidates or compact multiple notes into one crisp memory |
| `billy memory forget <mem_id>` | Permanently delete a memory and cascade-clean orphaned derived personality traits |

</details>

<details>
<summary><strong>Handoffs, Skills & Sessions Commands (<code>handoff</code> / <code>skill</code> / <code>session</code> — 19 commands)</strong></summary>

| Command | Description |
| :--- | :--- |
| `billy handoff list [--to <role>] [--from <role>] [--status pending\|accepted\|done\|cancelled]` | List cross-role handoff packets |
| `billy handoff show <id>` | Inspect full handoff deliverables, decisions, risks, and next action |
| `billy handoff create --from <A> --to <B> --task "..." --summary "..." [--deliverable ...] [--decision ...] [--risk ...] [--next-action "..."] [--sid "..."]` | Manually create a structured handoff packet |
| `billy handoff accept\|done\|cancel <id>` | Advance handoff status |
| `billy skill scan [--query "..."]` | Auto-discover installed `SKILL.md` packages across all mainstream host directories and `.billy/skills/` |
| `billy skill search "<query>" [--source local\|marketplace\|skills.sh\|github] [--repo owner/name]` | Discover external open-source skills |
| `billy skill acquire <candidate_hash>` | Verify SPDX/MIT/Apache-2.0 license and lock a SHA256 immutable snapshot |
| `billy skill bind <role> <path_to_SKILL.md>` / `billy skill unbind <role> <name>` | Attach or detach a local/project skill to a specific persona |
| `billy skill draft <slug> --description "..." --body "..." [--by <role>] [--bind-hint <role>]` | Author a self-generated project skill draft in `.billy/skills/_drafts/<slug>/SKILL.md` |
| `billy skill drafts` | List pending draft skills awaiting promotion |
| `billy skill promote <slug> [--bind <role>]` | Promote a reviewed draft to `.billy/skills/<slug>/SKILL.md` and bind it to target roles |
| `billy session skip <sid> <turn>` | Skip and transactionally roll back a turn ("don't record this") |
| `billy session show <sid>` | Inspect role actions and memory links recorded in a session |
| `billy session joint <role1> <role2> ...` | Find sessions where multiple specific roles genuinely collaborated |

</details>

---

## Project Layout (`.billy/`)

```text
.billy/
├── billy.db                 # Unified SQLite DB (WAL + FTS5: memories, handoffs, sessions, events)
├── config.json              # Project settings (split_mode, style, brief_budget_tokens, max_active_roles)
├── roles/                   # Human-readable Markdown role cards (Billy.md, Designer.md, ...)
├── skills/                  # Self-generated project skills (_drafts/ for unpromoted drafts)
├── skill-data/              # SHA256-locked external skill snapshots & verification trials
└── runtime/                 # Optional project-local stdlib runtime installed by install.py
```

---

## Compatibility & Testing

See the complete host compatibility matrix in [docs/compatibility.md](docs/compatibility.md).

Run the full zero-dependency automated test suite (72 tests):
```sh
python3 -m unittest discover -s tests -v
```

---

## Community, Contributing & License

* **Discord Community**: [![Join Discord](https://img.shields.io/badge/Discord-Join%20Community-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
* Issues, PRs, new host adapters, and translation improvements are warmly welcome! If **24 Billys** keeps your AI coding sessions sharper and cleaner, consider giving the repo a **Star** ⭐.

Licensed under the [MIT License](LICENSE).
