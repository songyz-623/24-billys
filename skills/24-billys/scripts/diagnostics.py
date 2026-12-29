"""Read-only diagnostics. Do not upgrade a database just to inspect its compatibility."""

from __future__ import annotations

import ast
import json
import re
import shutil
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import scope
import store
from version import VERSION


def inspect(ctx=None, host=None):
    package = Path(__file__).resolve().parent
    result = dict(
        version=VERSION,
        runtime=str(package / "billy_cli.py"),
        python=sys.version.split()[0],
        cli=shutil.which("billy"),
        host=ctx.host if ctx else scope.host_id(host),
        hooks="unknown",
        sqlite=sqlite3.sqlite_version,
        project=ctx.project if ctx else None,
    )
    result["sid_detected"] = bool(scope.detect_sid(result["host"]))
    candidates = [
        package,
        Path.home() / ".codex/skills/24-billys/scripts",
        Path.home() / ".agents/skills/24-billys/scripts",
        Path.home() / ".claude/skills/24-billys/scripts",
    ]
    if ctx:
        candidates.extend(
            [ctx.directory / "runtime/scripts", Path(ctx.project) / ".agents/skills/24-billys/scripts"]
        )
    entries = {}
    # Read our own launcher as text. Never execute an unknown program discovered on PATH.
    if result["cli"]:
        try:
            launcher = Path(result["cli"]).resolve()
            candidates.append(launcher.parent / "skills/24-billys/scripts")
            with launcher.open("rb") as script:
                prefix = script.read(2048).decode("utf8")
            match = re.search(r"sys.path.insert\(0, (.+)\)", prefix)
            if match:
                value = ast.literal_eval(match.group(1))
                if isinstance(value, str):
                    candidates.append(Path(value))
        except (ValueError, SyntaxError, OSError):
            pass
    manifests = [package.parents[2] / name / "plugin.json" for name in (".codex-plugin", ".claude-plugin")]
    for folder in (".codex", ".claude"):
        manifests.extend((Path.home() / folder / "plugins/cache").glob("*/24-billys/*/.*-plugin/plugin.json"))
    for path in candidates:
        if not (path / "billy_cli.py").is_file():
            continue
        ver = path / "version.py"
        try:
            match = (
                re.search(r'(?m)^VERSION\s*=\s*["\x27]([^"\x27]+)', ver.read_text(encoding="utf8"))
                if ver.is_file()
                else None
            )
            entries[str(path)] = match.group(1) if match else "unknown"
        except (OSError, ValueError):
            entries[str(path)] = "unreadable"
    for path in manifests:
        if path.is_file():
            try:
                entries[str(path)] = json.loads(path.read_text(encoding="utf8")).get("version", "unknown")
            except (OSError, ValueError, AttributeError):
                entries[str(path)] = "invalid"
    result.update(entries=entries, check_versions=[k for k, v in entries.items() if v != VERSION])
    if ctx:
        result["lang"] = scope.load_config(ctx)["lang"]
        result["database"] = info = store.preflight(ctx)
        if info["integrity"] == "ok" and info["supported"] and not info["needs_migration"]:
            with closing(sqlite3.connect(ctx.db_path.as_uri() + "?mode=ro", uri=True)) as db:
                hooks = db.execute(
                    "SELECT 1 FROM settings WHERE key=?", ("events:" + ctx.project,)
                ).fetchone()
                result["hooks"] = "observed" if hooks else "not_observed"
                result["attention"] = [
                    dict(id=i, status=s, activity=a)
                    for i, s, a in db.execute(
                        """SELECT id,status,activity FROM tasks WHERE project=? AND
                    (status IN ('blocked','failed','paused') OR activity='unknown')""",
                        (ctx.project,),
                    )
                ]
                result["pending_card_writes"] = db.execute(
                    "SELECT count(*) FROM pending_learning"
                ).fetchone()[0]
    if result["hooks"] != "observed" and result["host"] not in ("codex", "claude-code"):
        result["hooks"] = "unsupported"
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            "CREATE TABLE settings(key,value); CREATE TABLE memories(conclusion,conditions,tags);"
        )
        result["search_mode"] = store.search_mode(db)
    return result
