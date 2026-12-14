#!/usr/bin/env python3
"""Install 24 Billys v2 across all mainstream AI coding agents and standalone CLI using only Python stdlib."""
from __future__ import annotations

import argparse
import codecs
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
SKILL_ROOT = REPO_ROOT / "skills" / "24-billys"
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import adapters
import i18n
import lifecycle
import roles
import scope
import store

RUNTIME = Path(".billy/runtime")
MANIFEST = RUNTIME / ".install.json"
CLI = RUNTIME / "scripts/billy_cli.py"
BEGIN = "<!-- BEGIN 24-billys -->"
END = "<!-- END 24-billys -->"


def instructions(host_ids: list[str]) -> str:
    names = " / ".join(adapters.ADAPTERS[h].display_name for h in host_ids)
    return "\n".join([
        "## 24 Billys · 比利 (v2)",
        "",
        f"本段适用于：{names}。本项目共用同一套 `.billy/` 角色团队、记忆库与交接单（跨宿主互通）。",
        "",
        "你默认从主人格「比利」接手。请遵循极简三步主循环：",
        f"1. **路由判断**：轻量杂活直接完成；复杂任务先运行 `python3 {CLI} route --task \"<任务>\"`。",
        "   - 命中已有角色 → 唤醒该角色；需要新专业领域时，按 `split_mode`（默认先向用户简短提议，确认后再用 `persona create` 填齐 `--background`、`--ability`、`--do`、`--dont`、`--personality`）分裂新角色。",
        f"2. **聚光灯执行（上下文隔离）**：运行 `python3 {CLI} brief <角色名> --task \"<任务>\"` 获取干净简报。",
        "   - 若当前宿主支持 Subagent，请把简报派发给**全新 Subagent 窗口**独立执行，避免污染主会话与其他角色。",
        "   - 角色只能读取自己的私有记忆与共享记忆（读取底层记忆时可加 `BILLY_READER=<角色ID>`）。",
        f"3. **退场交接与沉淀**：完成后运行 `python3 {CLI} finish <角色名> --task \"...\" --outcome \"...\" [--to <下一角色>] [--remember \"...\"] [--sid \"<真实对话ID>\"]`。",
        "   - 仅保存精炼总结记忆与真实对话 ID，绝不编造会话 ID；用户说「这段别记」时跳过持久化（有 sid/turn 时调用 `session skip`）。",
        "",
        "完整行为指引见 `.billy/runtime/skills/24-billys/SKILL.md`，命令速查见 `.billy/runtime/skills/24-billys/references/commands.md`。",
    ])


def cursor_mdc_rule(host_ids: list[str]) -> bytes:
    content = (
        "---\n"
        "description: 24 Billys v2 项目级多角色调度、上下文隔离交接与总结性记忆管理\n"
        "alwaysApply: true\n"
        "---\n\n"
        + instructions(host_ids)
        + "\n"
    )
    return content.encode("utf8")


def trae_rule(host_ids: list[str]) -> bytes:
    return (instructions(host_ids) + "\n").encode("utf8")


def project_skill_stub(rel_cli: str, rel_guide: str) -> bytes:
    template_raw = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf8")
    pointer = (
        f"\n<!-- billy-runtime-cli: {rel_cli} -->\n"
        f"<!-- billy-runtime-guide: {rel_guide} -->\n"
    )
    return (template_raw.rstrip() + "\n" + pointer).encode("utf8")


def merge_block(path: Path, raw: bytes | None, host_ids: list[str]) -> bytes:
    raw = raw or b""
    bom = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    original = raw[len(bom):].decode("utf8")
    newline = "\r\n" if "\r\n" in original else "\n"
    block = newline.join([BEGIN, *instructions(host_ids).splitlines(), END])
    reserved = re.findall(r"<!--\s*(?:BEGIN|END)\s+24-billys\b", original, re.I)
    if reserved:
        match = re.search(r"(?ms)^" + re.escape(BEGIN) + r"\r?\n.*?^" + re.escape(END) + r"(?=\r?$)", original)
        if len(reserved) != 2 or not match:
            raise ValueError(f"{path}: incomplete or duplicate 24-billys markers")
        original = original[:match.start()] + block + original[match.end():]
    else:
        frontmatter = re.match(r"\A---\r?\n.*?\r?\n(?:---|\.\.\.)(?:\r?\n|\Z)", original, re.S)
        start = frontmatter.end() if frontmatter else 0
        prefix = original[:start]
        if prefix and not prefix.endswith("\n"):
            prefix += newline
        original = prefix + block + newline + (newline if original[start:] else "") + original[start:]
    return bom + original.encode("utf8")


def snapshot(root: Path, rel: Path):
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
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        return source.read(), stat.S_IMODE(os.fstat(source.fileno()).st_mode)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def shipped_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for p in sorted((SKILL_ROOT / "scripts").glob("*.py")):
        files["scripts/" + p.name] = p.read_bytes()
    for p in sorted(SKILL_ROOT.rglob("*.md")):
        rel = p.relative_to(SKILL_ROOT).as_posix()
        files["skills/24-billys/" + rel] = p.read_bytes()
    required = {
        "scripts/billy_cli.py",
        "scripts/scope.py",
        "scripts/workflow.py",
        "skills/24-billys/SKILL.md",
        "skills/24-billys/references/commands.md",
    }
    if not required.issubset(files):
        raise ValueError(f"Incomplete 24 Billys package: {SKILL_ROOT}")
    return files


def load_manifest(raw: bytes | None) -> tuple[list[str], dict[str, str]]:
    if raw is None:
        return [], {}
    data = json.loads(raw.decode("utf8"))
    if not isinstance(data, dict) or data.get("version") not in (1, 2):
        raise ValueError("Unrecognized .billy/runtime/.install.json")
    hosts = [h for h in data.get("agents", []) if isinstance(h, str) and h in adapters.ADAPTERS]
    files = data.get("files", {})
    if not isinstance(files, dict):
        raise ValueError("Invalid runtime manifest")
    return hosts, files


def ignore_private_data(raw: bytes | None) -> bytes:
    raw = raw or b""
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    entries = (
        b"billy.db-wal",
        b"billy.db-shm",
        b".billy.lock",
        b"/skill-data/candidates/",
        b"/skill-data/trials/",
        b"/hosts/",
        b"__pycache__/",
    )
    existing = set(raw.splitlines())
    missing = [line for line in entries if line not in existing]
    if not missing:
        return raw
    return raw + (newline if raw and not raw.endswith(b"\n") else b"") + newline.join(missing) + newline


def stage_file(path: Path, content: bytes, mode: int) -> Path:
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".24-billys-", delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.flush()
            try:
                os.fchmod(tmp.fileno(), mode)
            except (AttributeError, OSError):
                pass
        except BaseException:
            Path(tmp.name).unlink(missing_ok=True)
            raise
        return Path(tmp.name)


def apply_changes(root: Path, changes: dict[Path, tuple[bytes | None, int | None, bytes | None]]) -> None:
    staged: dict[Path, Path] = {}
    published: list[Path] = []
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
            path = root / rel
            if after is None:
                path.unlink()
            elif before is None:
                os.link(staged[rel], path)
            else:
                os.replace(staged[rel], path)
            published.append(rel)
    except BaseException:
        for rel in reversed(published):
            before, mode, after = changes[rel]
            path = root / rel
            if snapshot(root, rel)[0] != after:
                continue
            if before is None:
                path.unlink(missing_ok=True)
            else:
                backup = stage_file(path, before, mode or 0o644)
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


def install_project(
    project: Path,
    selected: list[str],
    *,
    split_mode: str = "ask",
    lang: str | None = None,
    init_db: bool = True,
) -> dict:
    if project.is_symlink():
        raise ValueError(f"{project}: project root must be a directory, not a link")
    root = project.resolve(strict=True)
    if (root / ".billy").is_symlink() or ((root / ".billy").exists() and not (root / ".billy").is_dir()):
        raise ValueError(f"{root / '.billy'}: expected a directory, refusing links")
    if "all" in selected:
        selected = list(adapters.ALL_HOSTS)

    # Lock project root directory on POSIX so no file is created inside untrusted paths before validation
    root_fd = None
    if scope.fcntl is not None and hasattr(os, "O_DIRECTORY"):
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        scope.fcntl.flock(root_fd, scope.fcntl.LOCK_EX)
    try:
        old, mode = snapshot(root, MANIFEST)
        previous_hosts, previous_files = load_manifest(old)
        hosts = [name for name in adapters.ALL_HOSTS if name in previous_hosts or name in selected]

        guides: dict[Path, list[str]] = {}
        dedicated_rules: dict[Path, list[str]] = {}
        skill_dirs: set[Path] = set()

        for h in hosts:
            ad = adapters.ADAPTERS[h]
            if ad.instruction_file:
                guides.setdefault(Path(ad.instruction_file), []).append(h)
            if ad.dedicated_rule_file:
                dedicated_rules.setdefault(Path(ad.dedicated_rule_file), []).append(h)
            if ad.project_skill_dir:
                skill_dirs.add(Path(ad.project_skill_dir))

        override = Path("AGENTS.override.md")
        if "codex" in hosts and os.path.lexists(root / override):
            guides[override] = ["codex"]

        changes: dict[Path, tuple[bytes | None, int | None, bytes | None]] = {}
        files = shipped_files()
        for name in sorted(set(previous_files) | set(files)):
            rel = RUNTIME / name
            before, permissions = snapshot(root, rel)
            after = files.get(name)
            if before is not None and before != after and digest(before) != previous_files.get(name):
                raise ValueError(f"{rel}: runtime file has local changes")
            changes[rel] = (before, permissions, after)

        for rel, file_hosts in guides.items():
            before, permissions = snapshot(root, rel)
            changes[rel] = (before, permissions, merge_block(rel, before, file_hosts))

        for rel, file_hosts in dedicated_rules.items():
            before, permissions = snapshot(root, rel)
            after = cursor_mdc_rule(file_hosts) if rel.suffix == ".mdc" else trae_rule(file_hosts)
            changes[rel] = (before, permissions, after)

        stub_bytes = project_skill_stub(str(CLI), str(RUNTIME / "skills/24-billys/SKILL.md"))
        for sdir in sorted(skill_dirs):
            rel = sdir / "SKILL.md"
            before, permissions = snapshot(root, rel)
            changes[rel] = (before, permissions, stub_bytes)

        ignore = Path(".billy/.gitignore")
        before, permissions = snapshot(root, ignore)
        changes[ignore] = (before, permissions, ignore_private_data(before))

        manifest = {
            "version": 2,
            "agents": hosts,
            "files": {name: digest(content) for name, content in files.items()},
        }
        changes[MANIFEST] = (old, mode, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf8"))
        apply_changes(root, changes)
    finally:
        if root_fd is not None:
            os.close(root_fd)

    migration = None
    if init_db:
        ctx = scope.enable(mode="project", root=root, split_mode=split_mode, lang=lang)
        with scope.locked(ctx.directory):
            scope.materialize(ctx)
            roles.master(ctx)
            with store.database(ctx.directory) as db:
                migration = lifecycle.migrate_v1(ctx, db)

    return {
        "project": str(root),
        "hosts": hosts,
        "instructions": [str(p) for p in guides] + [str(p) for p in dedicated_rules],
        "skill_entries": [str(p / "SKILL.md") for p in sorted(skill_dirs)],
        "migration": migration,
    }


def strip_block(path: Path, raw: bytes) -> bytes | None:
    """Remove only the 24-billys managed marker block; return None if file becomes empty."""
    bom = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    original = raw[len(bom):].decode("utf8")
    pattern = re.compile(r"(?ms)^" + re.escape(BEGIN) + r"\r?\n.*?^" + re.escape(END) + r"(?:\r?\n){0,2}")
    if not pattern.search(original):
        return raw
    cleaned = pattern.sub("", original, count=1)
    # Trim leading blank lines left behind if block was at top of file
    cleaned = re.sub(r"\A(?:\r?\n)+", "", cleaned)
    if not cleaned.strip():
        return None
    return bom + cleaned.encode("utf8")


def _prune_empty_dirs(root: Path, start: Path) -> None:
    cur = start
    while cur != root and cur.is_dir():
        try:
            cur.rmdir()
        except OSError:
            break
        cur = cur.parent


def uninstall_project(project: Path, *, purge_data: bool = False) -> dict:
    """Safely remove 24 Billys host bindings and runtime without touching user code or rules."""
    if project.is_symlink():
        raise ValueError(f"{project}: project root must be a directory, not a link")
    root = project.resolve(strict=True)
    if (root / ".billy").is_symlink():
        raise ValueError(f"{root / '.billy'}: refusing to uninstall through symlink")

    removed_files: list[str] = []
    cleaned_guides: list[str] = []

    root_fd = None
    if scope.fcntl is not None and hasattr(os, "O_DIRECTORY"):
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        scope.fcntl.flock(root_fd, scope.fcntl.LOCK_EX)
    try:
        guide_paths: set[Path] = {Path("AGENTS.override.md")}
        dedicated_paths: set[Path] = set()
        skill_paths: set[Path] = set()
        for ad in adapters.ADAPTERS.values():
            if ad.instruction_file:
                guide_paths.add(Path(ad.instruction_file))
            if ad.dedicated_rule_file:
                dedicated_paths.add(Path(ad.dedicated_rule_file))
            if ad.project_skill_dir:
                skill_paths.add(Path(ad.project_skill_dir) / "SKILL.md")

        # 1. Strip ONLY our marker block from shared instruction files
        for rel in sorted(guide_paths):
            full = root / rel
            if not full.exists() or full.is_symlink() or not full.is_file():
                continue
            raw = full.read_bytes()
            after = strip_block(rel, raw)
            if after == raw:
                continue
            if after is None:
                full.unlink()
                _prune_empty_dirs(root, full.parent)
                removed_files.append(str(rel))
            else:
                scope.atomic(full, after.decode("utf8"))
                cleaned_guides.append(str(rel))

        # 2. Remove dedicated 24-billys rule files and project skill stubs
        for rel in sorted(dedicated_paths | skill_paths):
            full = root / rel
            if full.exists() and not full.is_symlink() and full.is_file():
                full.unlink()
                _prune_empty_dirs(root, full.parent)
                removed_files.append(str(rel))

        # 3. Remove .billy/runtime/ (and full .billy/ when --purge-data is passed)
        runtime_dir = root / RUNTIME
        if runtime_dir.is_dir() and not runtime_dir.is_symlink():
            shutil.rmtree(runtime_dir)
            removed_files.append(str(RUNTIME))

        purged_dir = False
        billy_dir = root / ".billy"
        if purge_data and billy_dir.is_dir() and not billy_dir.is_symlink():
            shutil.rmtree(billy_dir)
            purged_dir = True
            with scope.locked(scope.billy_home()):
                reg = scope.registry()
                reg["projects"] = [p for p in reg["projects"] if p != str(root)]
                reg["roots"] = [p for p in reg["roots"] if p != str(root)]
                scope.save_registry(reg)
    finally:
        if root_fd is not None:
            os.close(root_fd)

    return {
        "project": str(root),
        "cleaned_guides": cleaned_guides,
        "removed_files": removed_files,
        "purged_data": purged_dir,
    }


def uninstall_global_skills(host_ids: list[str]) -> list[str]:
    if "all" in host_ids:
        host_ids = [h for h, ad in adapters.ADAPTERS.items() if ad.global_skill_dir]
    removed = []
    seen: set[Path] = set()
    for h in host_ids:
        ad = adapters.ADAPTERS[h]
        if not ad.global_skill_dir:
            continue
        target_dir = Path(ad.global_skill_dir).expanduser().resolve()
        if target_dir in seen or not target_dir.is_dir() or target_dir.is_symlink():
            continue
        seen.add(target_dir)
        shutil.rmtree(target_dir)
        removed.append(str(target_dir))
    return removed


def uninstall_cli_launcher(bin_dir: Path) -> str | None:
    launcher = bin_dir.expanduser().resolve() / "billy"
    if launcher.is_file() and not launcher.is_symlink():
        launcher.unlink()
        return str(launcher)
    return None


install = install_project


def install_global_skills(host_ids: list[str]) -> list[str]:
    if "all" in host_ids:
        host_ids = [h for h, ad in adapters.ADAPTERS.items() if ad.global_skill_dir]
    installed = []
    seen: set[Path] = set()
    files = shipped_files()
    for h in host_ids:
        ad = adapters.ADAPTERS[h]
        if not ad.global_skill_dir:
            continue
        target_dir = Path(ad.global_skill_dir).expanduser().resolve()
        if target_dir in seen:
            continue
        seen.add(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        # Copy self-contained scripts/ and references/ so global skill works even if source repo moves
        for rel_name, content in files.items():
            if rel_name.startswith("scripts/"):
                dest = target_dir / rel_name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
            elif rel_name.startswith("skills/24-billys/references/"):
                rel_ref = Path(rel_name).relative_to("skills/24-billys")
                dest = target_dir / rel_ref
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
        cli_abs = str(target_dir / "scripts/billy_cli.py")
        guide_abs = str(target_dir / "SKILL.md")
        stub = project_skill_stub(cli_abs, guide_abs).decode("utf8")
        scope.atomic(target_dir / "SKILL.md", stub)
        installed.append(str(target_dir / "SKILL.md"))
    return installed


def install_cli_launcher(bin_dir: Path) -> str:
    bin_dir = bin_dir.expanduser().resolve()
    bin_dir.mkdir(parents=True, exist_ok=True)
    launcher = bin_dir / "billy"
    script = (
        "#!/usr/bin/env python3\n"
        "import os, sys\n"
        f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})\n"
        "import billy_cli\n"
        "sys.exit(billy_cli.main())\n"
    )
    scope.atomic(launcher, script)
    launcher.chmod(0o755)
    return str(launcher)


def main(argv: list[str] | None = None) -> int:
    choices = list(adapters.ALL_HOSTS) + ["all"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=None, help="要安装 24 Billys 的目标项目目录")
    parser.add_argument(
        "--agents", nargs="+", choices=choices, default=list(adapters.DEFAULT_PROJECT_HOSTS),
        help="要启用的项目宿主（支持 all 或指定宿主，默认覆盖 antigravity/claude-code/codex/opencode/trae/kimi/gemini）",
    )
    parser.add_argument("--split-mode", choices=("ask", "auto"), default="ask", help="默认角色分裂策略")
    parser.add_argument(
        "--lang", choices=("auto", *i18n.SUPPORTED_LANGS), default=None,
        help="界面与项目默认语言（不传时交互终端会提示选择，非交互自动检测系统语言）",
    )
    parser.add_argument(
        "--global-hosts", nargs="+", choices=choices, default=[],
        help="安装到用户全局 Skill 目录（如 hermes / antigravity / claude-code / trae / kimi / all）",
    )
    parser.add_argument(
        "--install-cli", nargs="?", const="~/.local/bin", default=None,
        help="安装全局独立命令行 billy（默认 ~/.local/bin/billy）",
    )
    parser.add_argument(
        "--uninstall", action="store_true",
        help="安全卸载 24 Billys 宿主规则与运行时（保留用户原有规则与 .billy/ 记忆数据）",
    )
    parser.add_argument(
        "--purge-data", action="store_true",
        help="配合 --uninstall 使用：连同项目内 .billy/ 数据目录一并彻底清空",
    )
    args = parser.parse_args(argv)

    if args.project is None and not args.global_hosts and not args.install_cli:
        args.project = Path.cwd()

    if args.uninstall:
        try:
            if args.project is not None:
                res = uninstall_project(args.project.expanduser(), purge_data=args.purge_data)
                print(f"24 Billys uninstalled from {res['project']}.")
                if res["cleaned_guides"]:
                    print("Cleaned user guides (preserved your rules): " + ", ".join(res["cleaned_guides"]))
                if res["removed_files"]:
                    print("Removed files: " + ", ".join(res["removed_files"]))
                if res["purged_data"]:
                    print("Purged .billy/ project data completely.")
                else:
                    print("Kept .billy/ roles & SQLite data intact (pass --purge-data to delete it too).")
            if args.global_hosts:
                removed = uninstall_global_skills(args.global_hosts)
                print("Removed global skills: " + (", ".join(removed) if removed else "none"))
            if args.install_cli:
                removed_cli = uninstall_cli_launcher(Path(args.install_cli))
                print("Removed CLI launcher: " + (removed_cli or "not found"))
        except (OSError, ValueError) as error:
            parser.exit(1, f"24 Billys: {error}\n")
        return 0

    chosen_lang = args.lang
    if chosen_lang is None and args.project is not None and sys.stdin.isatty() and sys.stdout.isatty():
        print("\nSelect default language for 24 Billys (press Enter for auto-detect):")
        for idx, code in enumerate(i18n.SUPPORTED_LANGS, 1):
            print(f"  {idx}. {i18n.LANG_LABELS[code]} ({code})")
        try:
            raw_choice = input("Language [1-9 / code / Enter=auto]: ").strip()
        except (EOFError, KeyboardInterrupt):
            raw_choice = ""
        if raw_choice.isdigit() and 1 <= int(raw_choice) <= len(i18n.SUPPORTED_LANGS):
            chosen_lang = i18n.SUPPORTED_LANGS[int(raw_choice) - 1]
        elif raw_choice:
            chosen_lang = i18n.normalize_lang(raw_choice) or "auto"
        else:
            chosen_lang = "auto"

    try:
        if args.project is not None:
            res = install_project(
                args.project.expanduser(),
                args.agents,
                split_mode=args.split_mode,
                lang=chosen_lang,
            )
            print(f"24 Billys v2 installed in {res['project']} for {', '.join(res['hosts'])}.")
            if res["instructions"]:
                print("Project instructions: " + ", ".join(res["instructions"]))
            if res["skill_entries"]:
                print("Project skills: " + ", ".join(res["skill_entries"]))
            if res["migration"] and res["migration"].get("migrated"):
                print(
                    f"Migrated v1 data: {res['migration']['imported_roles']} roles, "
                    f"{res['migration']['imported_memories']} memories."
                )
        if args.global_hosts:
            paths = install_global_skills(args.global_hosts)
            print("Global skills installed: " + ", ".join(paths))
        if args.install_cli:
            launcher = install_cli_launcher(Path(args.install_cli))
            print(f"Standalone CLI installed: {launcher}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"24 Billys: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
