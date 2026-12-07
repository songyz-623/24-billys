#!/usr/bin/env python3
"""Install 24 Billys into a project using only Python's standard library."""
import argparse
import codecs
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


PLUGIN = Path(__file__).resolve().parent / "plugins/24-billys"
RUNTIME = Path(".billy/runtime")
MANIFEST = RUNTIME / ".install.json"
CLI = RUNTIME / "scripts/billy_cli.py"
HOSTS = {
    "codex": ("Codex", "AGENTS.md"),
    "opencode": ("OpenCode", "AGENTS.md"),
    "claude-code": ("Claude Code", "CLAUDE.md"),
    "gemini": ("Gemini CLI", "GEMINI.md"),
    "cursor": ("Cursor", "AGENTS.md"),
    "copilot": ("GitHub Copilot", ".github/copilot-instructions.md"),
}
DEFAULT = ("codex", "opencode", "claude-code", "gemini")
BEGIN = "<!-- BEGIN 24-billys -->"
END = "<!-- END 24-billys -->"


def instructions(hosts):
    commands = []
    for host in hosts:
        prefix = f"BILLY_HOST={host}"
        commands.append(f"- {HOSTS[host][0]} 首次运行 `printf '%s\\n' '{{\"mode\":\"project\",\"root\":\".\"}}' | "
                        f"{prefix} python3 {CLI} scope.enable`，以后每次调用都加 `{prefix}`。")
    return "\n".join([
        "## 24 Billys · 比利", "",
        "本段仅适用于下方列出的应用。按当前实际宿主选择唯一对应的命令；其他应用跳过整段。"
        "从安装比利的项目根目录执行命令，参数通过标准输入传入 JSON 对象。",
        "", *commands, "",
        "你从主人格「比利」接手。先听清对方在意什么，意见不同时把分歧讲清楚，再拿主意。"
        "用 role.show 读取 role_billy 的当前性格和用户设定。简单工作自己做，复杂工作先用 role.list 按职责和能力选主责。"
        "用户点名优先复用。新的可复用职责确实出现或用户明确指定新职能时，用 role.ensure 的 occupation 填入长期负责这类工作的职业。"
        "例如「生成交互原型」由「设计师」接手。为新角色写下初始性格，已有角色学到方法用 role.learn。",
        "",
        "角色接手先用 role.show 读卡，并以其 ID 设置 BILLY_READER 检索 memory.search 或 memory.get。"
        "仅保存值得复用的结论与适用条件，默认私有。只有宿主提供真实会话与轮次时才能用 session.record 关联工作；用户说“这段别记”时跳过本轮持久化。",
        "",
        "首次接手先阅读 `.billy/runtime/skills/24-billys/SKILL.md`，并遵循 scope.enable 返回的 skill_dir 里 SKILL.md 的项目偏好。"
        "命令参数见 `.billy/runtime/skills/24-billys/references/commands.md`。",
    ])


def merge_block(path, raw, hosts):
    raw = raw or b""
    bom = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    original = raw[len(bom):].decode("utf8")
    newline = "\r\n" if "\r\n" in original else "\n"
    block = newline.join([BEGIN, *instructions(hosts).splitlines(), END])
    # Accept exactly one complete, ordered pair of full-line markers.
    reserved = re.findall(r"<!--\s*(?:BEGIN|END)\s+24-billys\b", original, re.I)
    if reserved:
        match = re.search(r"(?ms)^" + re.escape(BEGIN) + r"\r?\n.*?^" + re.escape(END) + r"(?=\r?$)", original)
        if len(reserved) != 2 or not match:
            raise ValueError(f"{path}: incomplete or duplicate 24-billys markers")
        original = original[:match.start()] + block + original[match.end():]
    else:
        # Keep frontmatter at byte zero for hosts that use it; otherwise put the rules
        # near the top so long existing instructions do not exhaust the context limit.
        frontmatter = re.match(r"\A---\r?\n.*?\r?\n(?:---|\.\.\.)(?:\r?\n|\Z)", original, re.S)
        start = frontmatter.end() if frontmatter else 0
        prefix = original[:start]
        if prefix and not prefix.endswith("\n"):
            prefix += newline
        original = prefix + block + newline + (newline if original[start:] else "") + original[start:]
    return bom + original.encode("utf8")


def snapshot(root, rel):
    path = root
    for part in rel.parent.parts:
        path = path / part
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"{path}: expected a directory, refusing links")
    path = root / rel
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None, None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"{path}: expected a regular file, refusing links")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as source:
        return source.read(), stat.S_IMODE(os.fstat(source.fileno()).st_mode)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def shipped_files():
    paths = list((PLUGIN / "scripts").glob("*.py"))
    paths.extend((PLUGIN / "skills/24-billys").rglob("*.md"))
    files = {p.relative_to(PLUGIN).as_posix(): p.read_bytes() for p in sorted(paths)}
    required = {"scripts/billy_cli.py", "scripts/scope.py", "skills/24-billys/SKILL.md",
                "skills/24-billys/references/commands.md"}
    if not required.issubset(files):
        raise ValueError(f"Incomplete 24 Billys package: {PLUGIN}")
    return files


def load_manifest(raw):
    if raw is None:
        return [], {}
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Unrecognized .billy/runtime/.install.json")
    hosts, files = data.get("agents"), data.get("files")
    if not isinstance(hosts, list) or not all(isinstance(h, str) and h in HOSTS for h in hosts):
        raise ValueError("Invalid installed agents")
    if not isinstance(files, dict):
        raise ValueError("Invalid runtime manifest")
    for name, checksum in files.items():
        parts = Path(name).parts
        script = len(parts) == 2 and parts[0] == "scripts" and name.endswith(".py")
        guide = parts[:2] == ("skills", "24-billys") and name.endswith(".md")
        if (not (script or guide) or ".." in parts or Path(name).as_posix() != name
                or not isinstance(checksum, str) or not re.fullmatch(r"[a-f0-9]{64}", checksum)):
            raise ValueError(f"Invalid runtime manifest entry: {name}")
    return hosts, files


def ignore_private_data(raw):
    raw = raw or b""
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    missing = [line for line in (b"/skills/", b"/hosts/", b"__pycache__/") if line not in raw.splitlines()]
    if not missing:
        return raw
    return raw + (newline if raw and not raw.endswith(b"\n") else b"") + newline.join(missing) + newline


def stage_file(path, content, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".24-billys-", delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.flush()
            os.fchmod(tmp.fileno(), mode)
        except BaseException:
            Path(tmp.name).unlink()
            raise
        return Path(tmp.name)


def apply_changes(root, changes):
    # All files are validated and staged before publishing changes. Use same-directory
    # temporary files for atomic replacement even on a mounted project subdirectory.
    staged = {}
    published = []
    try:
        for rel, (before, mode, after) in changes.items():
            if after == before or after is None:
                continue
            parent = (root / rel).parent
            parent.mkdir(parents=True, exist_ok=True)
            staged[rel] = stage_file(root / rel, after, 0o644 if mode is None else mode)
        for rel, (before, mode, after) in changes.items():
            if snapshot(root, rel) != (before, mode):
                raise ValueError(f"{rel}: changed during installation; retry")
        for rel, (before, mode, after) in changes.items():
            if after == before:
                continue
            if snapshot(root, rel) != (before, mode):
                raise ValueError(f"{rel}: changed during installation; retry")
            path = root / rel
            if after is None:
                path.unlink()
            elif before is None:
                # Publish only if another process has not created the file.
                os.link(staged[rel], path)
            else:
                os.replace(staged[rel], path)
            published.append(rel)
    except BaseException:
        # Undo this run's writes. If a user edited one after publication, keep their edit.
        for rel in reversed(published):
            before, mode, after = changes[rel]
            path = root / rel
            if snapshot(root, rel)[0] != after:
                continue
            if before is None:
                path.unlink(missing_ok=True)
            else:
                backup = stage_file(path, before, mode)
                try:
                    if after is None:
                        os.link(backup, path)
                    else:
                        os.replace(backup, path)
                finally:
                    backup.unlink(missing_ok=True)
        raise
    finally:
        for path in staged.values():
            path.unlink(missing_ok=True)


def install(project, selected):
    if project.is_symlink():
        raise ValueError(f"{project}: project root must be a directory, not a link")
    root = project.resolve(strict=True)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        # Directory lock serializes installers and survives atomic file replacement.
        fcntl.flock(fd, fcntl.LOCK_EX)
        old, mode = snapshot(root, MANIFEST)
        previous_hosts, previous_files = load_manifest(old)
        hosts = [name for name in HOSTS if name in previous_hosts or name in selected]
        guides = {}
        for host in hosts:
            guides.setdefault(Path(HOSTS[host][1]), []).append(host)
        override = Path("AGENTS.override.md")
        if "codex" in hosts and os.path.lexists(root / override):
            guides[override] = ["codex"]

        changes = {}
        files = shipped_files()
        for name in sorted(set(previous_files) | set(files)):
            rel = RUNTIME / name
            before, permissions = snapshot(root, rel)
            after = files.get(name)
            if before is not None and before != after and digest(before) != previous_files.get(name):
                raise ValueError(f"{rel}: runtime file has local changes")
            changes[rel] = before, permissions, after
        for rel, file_hosts in guides.items():
            before, permissions = snapshot(root, rel)
            changes[rel] = before, permissions, merge_block(rel, before, file_hosts)
        ignore = Path(".billy/.gitignore")
        before, permissions = snapshot(root, ignore)
        changes[ignore] = before, permissions, ignore_private_data(before)
        manifest = {"version": 1, "agents": hosts, "files": {name: digest(content) for name, content in files.items()}}
        changes[MANIFEST] = old, mode, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        apply_changes(root, changes)
        print(f"24 Billys installed in {root} for {', '.join(hosts)}.")
        print("Project instructions: " + ", ".join(str(p) for p in guides))
        print("Open a new agent session in this project to initialize its Billy.")
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="existing target project directory (default: cwd)")
    parser.add_argument("--agents", nargs="+", choices=HOSTS, default=DEFAULT,
                        help="agents to enable in addition to existing ones (default: %(default)s)")
    args = parser.parse_args()
    try:
        install(args.project.expanduser(), args.agents)
    except (OSError, ValueError) as error:
        parser.exit(1, f"24 Billys: {error}\n")


if __name__ == "__main__":
    main()
