"""Verified skill references belong to the role card, with trial evidence in the project."""
import hashlib
import json
import re
from pathlib import Path

from scope import atomic

REF = re.compile(r"^- \[[^\]\n]+\]\(<\.\./skill-data/([0-9a-f]{64})/trials/"
                 r"(role_(?:billy|[0-9a-f]{32}))/([0-9a-f]{32})/verified\.json>\)$", re.M)


GLOBAL_INDEX = "此角色按项目验证专业技能。使用 role.show 查看当前项目的清单。"
GLOBAL_REF = re.compile(r"^- \[[^\]\n]+\]\(<\./([0-9a-f]{32})/verified\.json>\)$", re.M)


def directory(ctx):
    key = hashlib.sha256(ctx.project.encode()).hexdigest()
    return ctx.directory / "skill-data" / key


def bindings(ctx, section, role_id):
    if ctx is None:
        return []
    root = directory(ctx)
    if not re.fullmatch(r"role_(?:billy|[0-9a-f]{32})", role_id):
        return []
    folder = root / "trials" / role_id
    if ctx.global_roles:
        index = folder / "skills.md"
        if GLOBAL_INDEX not in section or not index.is_file():
            return []
        trials = GLOBAL_REF.findall(index.read_text())
    else:
        trials = [trial for key, owner, trial in REF.findall(section) if key == root.name and owner == role_id]
    result = []
    for trial in trials:
        evidence = folder / trial / "verified.json"
        try:
            proof = json.loads(evidence.read_text())
        except (OSError, ValueError):
            continue
        if (isinstance(proof, dict) and proof.get("trial") == trial
                and isinstance(proof.get("name"), str) and isinstance(proof.get("package"), str)
                and re.fullmatch(r"[0-9a-f]{64}", proof["package"])):
            proof["entry"] = str(root / "packages" / proof["package"] / "files/SKILL.md")
            result.append(proof)
    return result


def attach(ctx, card, proof):
    if any(binding["package"] == proof["package"] for binding in card["skills"]):
        return
    root = directory(ctx)
    if ctx.global_roles:
        index = root / "trials" / card["id"] / "skills.md"
        contents = index.read_text() if index.is_file() else "# 项目专业技能\n\n"
        link = f'- [{proof["name"]}](<./{proof["trial"]}/verified.json>)'
        if link not in contents.splitlines():
            atomic(index, contents + link + "\n")
        ref = GLOBAL_INDEX
    else:
        ref = f'- [{proof["name"]}](<../skill-data/{root.name}/trials/{card["id"]}/{proof["trial"]}/verified.json>)'
    path = Path(card["path"])
    raw = path.read_text()
    if ref in raw.splitlines():
        return
    heading = "## 专业技能\n"
    match = re.search(r"(?m)^## 专业技能[ \t]*\n", raw)
    if match:
        raw = raw[:match.end()] + ref + "\n" + raw[match.end():]
    else:
        insertion = re.search(r"(?m)^## (性格|记忆索引)\s*$", raw)
        at = insertion.start() if insertion else len(raw)
        raw = raw[:at].rstrip() + "\n\n" + heading + ref + "\n\n" + raw[at:]
    atomic(path, raw)
