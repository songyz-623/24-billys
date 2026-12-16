"""Unified project/global scope, cross-platform locking, atomic writes, and configuration."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows fallback
    fcntl = None

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX
    msvcrt = None

PLUGIN = Path(__file__).resolve().parents[1]
SKILL_NAME = "24-billys"
TEMPLATE = (PLUGIN / "SKILL.md") if (PLUGIN / "SKILL.md").is_file() else (PLUGIN / "skills" / SKILL_NAME / "SKILL.md")
HOST_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

DEFAULT_CONFIG = {
    "version": 2,
    "lang": "auto",                # "auto" or one of 9 supported languages (en/zh-CN/zh-TW/ja/ko/es/tr/ru/vi)
    "split_mode": "ask",           # "ask" (confirm before splitting) | "auto" (split directly)
    "style": "balanced",           # "pragmatic" | "balanced" | "immersive"
    "brief_budget_tokens": 2500,   # soft token budget for Subagent briefing assembly
    "max_active_roles": 0,         # 0 = unlimited active personas
    "consolidate_threshold": 50,
    "spotlight_timeout_minutes": 30,  # auto-dim stale on-duty spotlight in UI after N minutes (0 = off)
}


class Error(ValueError):
    """Domain error surfaced cleanly as CLI error output."""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, encoding="utf8", prefix=".billy-tmp-", delete=False
    ) as file:
        file.write(text)
        file.flush()
        temp = Path(file.name)
    os.replace(temp, path)


@contextmanager
def locked(directory: Path):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock_path = directory / ".billy.lock"
    with lock_path.open("a+b") as file:
        if fcntl is not None:
            fcntl.flock(file.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(file.fileno(), fcntl.LOCK_UN)
        elif msvcrt is not None:  # pragma: no cover - Windows
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
        else:  # pragma: no cover
            yield


def detect_host() -> str:
    """Auto-detect current host for provenance tagging only (never splits project data)."""
    explicit = os.environ.get("BILLY_HOST")
    if explicit:
        return host_id(explicit)
    checks = (
        ("ANTIGRAVITY_CONVERSATION_ID", "antigravity"),
        ("ANTIGRAVITY_HOME", "antigravity"),
        ("CLAUDECODE", "claude-code"),
        ("CLAUDE_CODE_ENTRYPOINT", "claude-code"),
        ("CODEX_THREAD_ID", "codex"),
        ("CODEX_CI", "codex"),
        ("OPENCODE", "opencode"),
        ("TRAE_IDE", "trae"),
        ("HERMES_HOME", "hermes"),
        ("KIMI_CODE", "kimi"),
        ("CURSOR_TRACE_ID", "cursor"),
        ("GEMINI_CLI", "gemini"),
    )
    for env_key, name in checks:
        if os.environ.get(env_key):
            return name
    return "cli"


def detect_sid() -> str:
    """Auto-detect current host or Subagent session ID from environment when available (never fabricated)."""
    for env_key in (
        "BILLY_SID",
        "ANTIGRAVITY_CONVERSATION_ID",
        "CODEX_THREAD_ID",
        "CLAUDE_SESSION_ID",
        "CLAUDE_CODE_SESSION_ID",
        "OPENCODE_SESSION_ID",
        "GEMINI_SESSION_ID",
        "CURSOR_SESSION_ID",
    ):
        val = (os.environ.get(env_key) or "").strip()
        if val and not any(ch.isspace() for ch in val) and len(val) <= 128:
            return val
    return ""


def host_id(host: str | None = None) -> str:
    name = detect_host() if host is None else host.strip().lower()
    if not HOST_PATTERN.fullmatch(name):
        raise Error("invalid_host")
    return name


def billy_home() -> Path:
    return Path(os.environ.get("BILLY_HOME", "~/.billy")).expanduser().resolve()


def library_dir() -> Path:
    path = billy_home() / "library"
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def registry_path() -> Path:
    return billy_home() / "scopes.json"


def registry() -> dict:
    path = registry_path()
    if not path.exists():
        return {"projects": [], "global": False, "roots": []}
    data = json.loads(path.read_text(encoding="utf8"))
    return {
        "projects": list(data.get("projects", [])),
        "global": bool(data.get("global", False)),
        "roots": list(data.get("roots", [])),
    }


def save_registry(data: dict) -> None:
    billy_home().mkdir(parents=True, exist_ok=True, mode=0o700)
    atomic(registry_path(), json.dumps(data, ensure_ascii=False, indent=2) + "\n")


@dataclass(frozen=True)
class Scope:
    directory: Path      # Active data directory: <project>/.billy or ~/.billy/global
    project: str         # Resolved project root string (or '*' for shared global)
    global_roles: bool   # True when running in global mode
    host: str = "cli"    # Host provenance label only

    @property
    def db_path(self) -> Path:
        return self.directory / "billy.db"

    @property
    def roles_dir(self) -> Path:
        return self.directory / "roles"

    @property
    def skills_dir(self) -> Path:
        return self.directory / "skills"

    @property
    def drafts_dir(self) -> Path:
        return self.skills_dir / "_drafts"

    @property
    def config_path(self) -> Path:
        return self.directory / "config.json"

    @property
    def skill_data_dir(self) -> Path:
        if self.global_roles:
            key = hashlib.sha256(self.project.encode("utf8")).hexdigest()
            return self.directory / "skill-data" / key
        return self.directory / "skill-data"


def global_scope(project: str = "*", *, host: str | None = None) -> Scope:
    return Scope(billy_home() / "global", project, True, host_id(host))


def find_project_root(cwd: Path) -> Path | None:
    """Locate an initialized .billy directory walking up from cwd."""
    for root in (cwd, *cwd.parents):
        billy_dir = root / ".billy"
        if billy_dir.is_dir() and (
            (billy_dir / "billy.db").exists()
            or (billy_dir / "config.json").exists()
            or (billy_dir / "roles").is_dir()
            or (billy_dir / "skills" / SKILL_NAME).is_dir()
            or (billy_dir / "hosts").is_dir()
        ):
            return root
    return None


def resolve(cwd: str | Path | None = None, *, host: str | None = None) -> Scope:
    resolved_host = host_id(host)
    current = Path(cwd or Path.cwd()).resolve()

    # 1. Direct project detection via .billy/ marker (works across all hosts automatically)
    found = find_project_root(current)
    if found is not None:
        return Scope(found / ".billy", str(found), False, resolved_host)

    # 2. Registry lookup for registered projects
    reg = registry()
    for root in (current, *current.parents):
        if str(root) in reg["projects"]:
            return Scope(root / ".billy", str(root), False, resolved_host)

    # 3. Optional global mode fallback
    if not reg["global"]:
        raise Error("scope_disabled")
    for root in (current, *current.parents):
        if (root / ".git").exists() or str(root) in reg["roots"]:
            return global_scope(str(root), host=resolved_host)
    return global_scope(str(current), host=resolved_host)


def load_config(ctx: Scope) -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if ctx.config_path.is_file():
        try:
            loaded = json.loads(ctx.config_path.read_text(encoding="utf8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except ValueError:
            pass
    return cfg


def save_config(ctx: Scope, updates: dict) -> dict:
    import i18n

    cfg = load_config(ctx)
    if "lang" in updates:
        raw_lang = updates["lang"]
        if raw_lang != "auto":
            norm = i18n.normalize_lang(raw_lang)
            if not norm:
                raise Error("invalid_lang")
            updates = dict(updates, lang=norm)
    if "split_mode" in updates and updates["split_mode"] not in ("ask", "auto"):
        raise Error("invalid_split_mode")
    if "style" in updates and updates["style"] not in ("pragmatic", "balanced", "immersive"):
        raise Error("invalid_style")
    if "brief_budget_tokens" in updates:
        val = int(updates["brief_budget_tokens"])
        if val < 400 or val > 32000:
            raise Error("invalid_brief_budget")
        updates = dict(updates, brief_budget_tokens=val)
    if "max_active_roles" in updates:
        val = int(updates["max_active_roles"])
        if val < 0 or val > 500:
            raise Error("invalid_max_active_roles")
        updates = dict(updates, max_active_roles=val)
    if "consolidate_threshold" in updates:
        val = int(updates["consolidate_threshold"])
        if val < 5 or val > 1000:
            raise Error("invalid_consolidate_threshold")
        updates = dict(updates, consolidate_threshold=val)
    if "spotlight_timeout_minutes" in updates:
        val = int(updates["spotlight_timeout_minutes"])
        if val < 0 or val > 1440:
            raise Error("invalid_spotlight_timeout")
        updates = dict(updates, spotlight_timeout_minutes=val)
    cfg.update(updates)
    cfg["version"] = 2
    atomic(ctx.config_path, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    return cfg


def materialize(ctx: Scope) -> None:
    """Ensure unified .billy/ directory structure and config exist cleanly."""
    ctx.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    ctx.roles_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    ctx.skills_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    ctx.drafts_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not ctx.config_path.exists():
        atomic(ctx.config_path, json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2) + "\n")


def enable(mode: str = "project", root: str | Path | None = None, *, host: str | None = None,
           split_mode: str | None = None, style: str | None = None, lang: str | None = None) -> Scope:
    resolved_host = host_id(host)
    target = Path(root or Path.cwd()).resolve()
    if mode not in ("global", "project") or not target.is_dir():
        raise Error("invalid_scope")
    with locked(billy_home()):
        reg = registry()
        key = "projects" if mode == "project" else "roots"
        if str(target) not in reg[key]:
            reg[key] = sorted(set(reg[key] + [str(target)]))
        if mode == "global":
            reg["global"] = True
        save_registry(reg)
    ctx = Scope(target / ".billy", str(target), False, resolved_host) if mode == "project" else global_scope(str(target), host=resolved_host)
    with locked(ctx.directory):
        materialize(ctx)
        updates = {}
        if split_mode is not None:
            updates["split_mode"] = split_mode
        if style is not None:
            updates["style"] = style
        if lang is not None:
            updates["lang"] = lang
        if updates:
            save_config(ctx, updates)
    return ctx
