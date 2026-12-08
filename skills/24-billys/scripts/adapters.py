"""Declarative adapter registry for all mainstream AI coding agents and standalone CLI."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HostAdapter:
    id: str
    display_name: str
    instruction_file: str | None     # Merged via <!-- BEGIN/END 24-billys --> markers
    dedicated_rule_file: str | None  # Dedicated rule file owned by 24-billys (e.g. .trae/rules/24-billys.md)
    project_skill_dir: str | None    # Project-local SKILL.md directory
    global_skill_dir: str | None     # Optional user-home skill directory (e.g. ~/.hermes/skills/24-billys)
    isolation_tier: str              # "hard_subagent" | "adaptive" | "soft_handoff"
    notes: str


ADAPTERS: dict[str, HostAdapter] = {
    "antigravity": HostAdapter(
        id="antigravity",
        display_name="Google Antigravity",
        instruction_file="AGENTS.md",
        dedicated_rule_file=None,
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir="~/.gemini/config/skills/24-billys",
        isolation_tier="hard_subagent",
        notes="原生支持 .agents/skills 与 Subagent 硬上下文隔离。",
    ),
    "claude-code": HostAdapter(
        id="claude-code",
        display_name="Claude Code",
        instruction_file="CLAUDE.md",
        dedicated_rule_file=None,
        project_skill_dir=".claude/skills/24-billys",
        global_skill_dir="~/.claude/skills/24-billys",
        isolation_tier="hard_subagent",
        notes="支持 CLAUDE.md、.claude/skills 与原生 Subagent 派发。",
    ),
    "codex": HostAdapter(
        id="codex",
        display_name="OpenAI Codex",
        instruction_file="AGENTS.md",
        dedicated_rule_file=None,
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir="~/.codex/skills/24-billys",
        isolation_tier="hard_subagent",
        notes="支持 AGENTS.md、.agents/skills、原生插件市场与会话 Hooks。",
    ),
    "opencode": HostAdapter(
        id="opencode",
        display_name="OpenCode",
        instruction_file="AGENTS.md",
        dedicated_rule_file=None,
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir="~/.agents/skills/24-billys",
        isolation_tier="adaptive",
        notes="读取 AGENTS.md 与开放标准 .agents/skills。",
    ),
    "trae": HostAdapter(
        id="trae",
        display_name="Trae",
        instruction_file=None,
        dedicated_rule_file=".trae/rules/24-billys.md",
        project_skill_dir=".trae/skills/24-billys",
        global_skill_dir="~/.trae/skills/24-billys",
        isolation_tier="soft_handoff",
        notes="原生支持 .trae/rules 与 .trae/skills 按需加载。",
    ),
    "hermes": HostAdapter(
        id="hermes",
        display_name="Hermes Agent",
        instruction_file="AGENTS.md",
        dedicated_rule_file=None,
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir="~/.hermes/skills/24-billys",
        isolation_tier="adaptive",
        notes="优先从 ~/.hermes/skills 发现开放标准 SKILL.md，项目内配合 AGENTS.md。",
    ),
    "kimi": HostAdapter(
        id="kimi",
        display_name="Kimi Code CLI",
        instruction_file="AGENTS.md",
        dedicated_rule_file=None,
        project_skill_dir=".kimi/skills/24-billys",
        global_skill_dir="~/.kimi/skills/24-billys",
        isolation_tier="adaptive",
        notes="支持 .kimi/skills 与 .agents/skills 分层发现。",
    ),
    "cursor": HostAdapter(
        id="cursor",
        display_name="Cursor",
        instruction_file="AGENTS.md",
        dedicated_rule_file=".cursor/rules/24-billys.mdc",
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir="~/.agents/skills/24-billys",
        isolation_tier="adaptive",
        notes="同时支持 AGENTS.md 与 .cursor/rules/*.mdc 项目规则。",
    ),
    "gemini": HostAdapter(
        id="gemini",
        display_name="Gemini CLI",
        instruction_file="GEMINI.md",
        dedicated_rule_file=None,
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir="~/.gemini/config/skills/24-billys",
        isolation_tier="adaptive",
        notes="读取 GEMINI.md 与 .agents/skills。",
    ),
    "copilot": HostAdapter(
        id="copilot",
        display_name="GitHub Copilot",
        instruction_file=".github/copilot-instructions.md",
        dedicated_rule_file=None,
        project_skill_dir=".agents/skills/24-billys",
        global_skill_dir=None,
        isolation_tier="soft_handoff",
        notes="通过仓库级 copilot-instructions.md 与本地命令行代理模式运行。",
    ),
    "cli": HostAdapter(
        id="cli",
        display_name="Standalone CLI",
        instruction_file=None,
        dedicated_rule_file=None,
        project_skill_dir=None,
        global_skill_dir=None,
        isolation_tier="hard_subagent",
        notes="直接通过终端命令 billy 或 python3 .billy/runtime/scripts/billy_cli.py 运行。",
    ),
}

DEFAULT_PROJECT_HOSTS = ("antigravity", "claude-code", "codex", "opencode", "trae", "kimi", "gemini")
ALL_HOSTS = tuple(ADAPTERS.keys())
