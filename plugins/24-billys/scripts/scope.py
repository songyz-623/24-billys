"""Resolve the active working skill and serialize updates to user-owned files."""
import fcntl
import hashlib
import json
import os
import re
import tempfile
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SKILL_NAME = "24-billys"
TEMPLATE = PLUGIN / "skills" / SKILL_NAME / "SKILL.md"


class Error(ValueError):
    pass


def atomic(path, text):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf8", delete=False) as file:
        file.write(text)
        temp = Path(file.name)
    os.replace(temp, path)


@contextmanager
def locked(directory):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory / ".billy.lock").open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        yield


def host_id(host=None):
    name = os.environ.get("BILLY_HOST", "codex") if host is None else host
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise Error("invalid_host")
    return name


def home(host=None):
    return Path(os.environ.get("BILLY_HOME", "~/.local/share/billy")).expanduser().resolve() / host_id(host)


def settings(host=None):
    path = home(host) / "scopes.json"
    return json.loads(path.read_text()) if path.exists() else {"projects": [], "global": False}


@dataclass(frozen=True)
class Scope:
    directory: Path
    project: str
    global_roles: bool
    host: str = "codex"


def skill_directory(parent):
    current = parent / SKILL_NAME
    legacy = parent / "billy"
    if legacy.exists():
        with locked(parent):
            if legacy.exists():
                if os.path.lexists(current):
                    raise Error(f"Both skill directories exist: {legacy} and {current}")
                # The role database and the independent package writers use different locks.
                with locked(legacy), ExitStack() as package_locks:
                    for path in sorted((legacy / "skill-data").glob("*/.billy.lock")):
                        package_locks.enter_context(locked(path.parent))
                    legacy.rename(current)
    return current


def global_scope(project, *, host=None):
    host = host_id(host)
    return Scope(skill_directory(home(host) / "skills"), project, True, host)


def resolve(cwd=None, *, host=None):
    host = host_id(host)
    cwd = Path(cwd or Path.cwd()).resolve()
    config = settings(host)
    for root in (cwd, *cwd.parents):
        if str(root) in config["projects"]:
            parent = root / ".billy"
            if host != "codex":
                parent = parent / "hosts" / host
            return Scope(skill_directory(parent / "skills"), str(root), False, host)
    if not config["global"]:
        raise Error("scope_disabled")
    for root in (cwd, *cwd.parents):
        if (root / ".git").exists() or str(root) in config.get("roots", []):
            return global_scope(str(root), host=host)
    return global_scope(str(cwd), host=host)


def materialize(scope):
    cli_line = "<!-- billy-cli: " + str(PLUGIN / "scripts/billy_cli.py") + " -->"
    host_hint = f"调用此工作副本的 CLI 时设置 `BILLY_HOST={scope.host}`。\n" if scope.host != "codex" else ""
    guide_line = f"当前版本的行为指引见 [{TEMPLATE.name}](<{TEMPLATE}>)。工作副本中用户手写的偏好继续生效。"
    content = TEMPLATE.read_text() + "\n" + host_hint + cli_line + "\n"
    target = scope.directory / "SKILL.md"
    stamp = scope.directory / ".installed-skill-hash"
    previous = target.read_text() if target.exists() else None
    def digest(text):
        return hashlib.sha256(text.encode()).hexdigest()
    pristine = previous is None or (stamp.exists() and stamp.read_text() == digest(previous))
    if pristine and previous != content:
        atomic(target, content)
        previous = content
    if not pristine and previous != content:
        # Refresh only the generated pointers when a user maintains their own working instructions.
        header, sep, body = previous.partition("\n---\n")
        if sep and header.startswith("---\n"):
            header = re.sub(r"(?m)^name: billy[ \t]*$", "name: " + SKILL_NAME, header)
        updated = re.sub(r"(?m)^<!-- billy-cli: .*? -->$", lambda _: cli_line, header + sep + body)
        if cli_line not in updated:
            updated = updated.rstrip() + "\n\n" + cli_line + "\n"
        if host_hint and host_hint not in updated:
            updated = updated.rstrip() + "\n\n" + host_hint
        marker = "<!-- billy-current-guide -->"
        if marker in updated:
            updated = re.sub(r"(?m)^<!-- billy-current-guide -->\n[^\n]*", lambda _: marker + "\n" + guide_line, updated)
        else:
            updated = updated.rstrip() + "\n\n" + marker + "\n" + guide_line + "\n"
        if updated != previous:
            atomic(target, updated)
    if previous == content and (not stamp.exists() or stamp.read_text() != digest(content)):
        atomic(stamp, digest(content))
    (scope.directory / "roles").mkdir(exist_ok=True, mode=0o700)


def enable(mode, root):
    host = host_id()
    if mode not in ("global", "project") or not Path(root).is_dir():
        raise Error("invalid_scope")
    root = Path(root).resolve()
    with locked(home(host)):
        config = settings(host)
        key = "projects" if mode == "project" else "roots"
        config[key] = sorted(set(config.get(key, []) + [str(root)]))
        if mode == "global":
            config["global"] = True
        atomic(home(host) / "scopes.json", json.dumps(config, ensure_ascii=False))
    return resolve(root, host=host) if mode == "project" else global_scope(str(root), host=host)
