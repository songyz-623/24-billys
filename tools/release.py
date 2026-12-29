"""Synchronize manifests or verify a release tree without importing or starting a host."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = runpy.run_path(str(ROOT / "skills/24-billys/scripts/version.py"))["VERSION"]
MANIFESTS = (".codex-plugin/plugin.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json")


def check(sync=False, tag=None):
    errors = []
    for file in MANIFESTS:
        path = ROOT / file
        data = json.loads(path.read_text(encoding="utf8"))
        entry = data["plugins"][0] if "plugins" in data else data
        if entry["version"] != VERSION:
            if sync:
                entry["version"] = VERSION
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            else:
                errors.append(file + " version mismatch")
    if tag and tag != "v" + VERSION:
        errors.append("Expected tag v" + VERSION)
    if sync:
        return errors
    if "## " + VERSION not in (ROOT / "CHANGELOG.md").read_text(encoding="utf8"):
        errors.append("Missing release notes")
    readmes = [ROOT / "README.md", *sorted((ROOT / "docs/i18n").glob("README.*.md"))]
    if len(readmes) != 9:
        errors.append("Missing translation")
    for path in readmes + [
        *sorted((ROOT / "docs").glob("*.md")),
        ROOT / "CONTRIBUTING.md",
        ROOT / "skills/24-billys/SKILL.md",
    ]:
        text = path.read_text(encoding="utf8")
        if path in readmes:
            for token in [
                "Switch your AI. Keep your team.",
                "ci.yml",
                "init",
                "scan",
                "resume",
                "ui",
                "status",
                "doctor",
                "compatibility.md",
                "DATA.md",
            ]:
                if token not in text:
                    errors.append(f"{path.name} missing {token}")
        for link in re.findall(r"\]\(([^) ]+)\)", text):
            if link.startswith(("#", "https://", "http://", "mailto:")):
                continue
            if not (path.parent / link.partition("#")[0]).exists():
                errors.append(f"{path.name} broken link {link}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="Update bundled manifest versions")
    parser.add_argument("--tag")
    problems = check(**vars(parser.parse_args()))
    if problems:
        sys.exit("\n".join(problems))
    print("24 Billys", VERSION)
