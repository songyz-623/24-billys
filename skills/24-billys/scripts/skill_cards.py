"""Read and attach verified external skills, local skills, and project self-generated skills on role cards."""
from __future__ import annotations

import json
import re
from pathlib import Path

import skill_sources
from scope import Scope, atomic

TRIAL_REF = re.compile(
    r"^- \[([^\]\n]+)\]\(<\.\./skill-data/(?:([0-9a-f]{64})/)?trials/"
    r"(role_(?:billy|[0-9a-f]{32}))/([0-9a-f]{32})/verified\.json>\)$",
    re.M,
)
LOCAL_SKILL_REF = re.compile(r"^- \[([^\]\n]+)\]\(<\.\./skills/([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md>\)$", re.M)
EXTERNAL_PATH_REF = re.compile(r"^- \[([^\]\n]+)\]\(<([^>\n]+/SKILL\.md)>\)$", re.M)

GLOBAL_INDEX = "此角色按项目验证专业技能。使用 role.show 查看当前项目的清单。"
GLOBAL_REF = re.compile(r"^- \[[^\]\n]+\]\(<\./([0-9a-f]{32})/verified\.json>\)$", re.M)


def directory(ctx: Scope) -> Path:
    return ctx.skill_data_dir


def bindings(ctx: Scope | None, section: str, role_id: str) -> list[dict]:
    if ctx is None or not section.strip():
        return []
    if not re.fullmatch(r"role_(?:billy|[0-9a-f]{32})", role_id):
        return []

    root = directory(ctx)
    result = []
    seen_keys = set()

    # 1. Verified external trial packages
    folder = root / "trials" / role_id
    if ctx.global_roles:
        index = folder / "skills.md"
        trials = GLOBAL_REF.findall(index.read_text(encoding="utf8")) if (GLOBAL_INDEX in section and index.is_file()) else []
    else:
        trials = []
        for _, proj_hash, owner, trial in TRIAL_REF.findall(section):
            if owner == role_id and (not proj_hash or proj_hash == root.name):
                trials.append(trial)
    for trial in trials:
        evidence = folder / trial / "verified.json"
        try:
            proof = json.loads(evidence.read_text(encoding="utf8"))
        except (OSError, ValueError):
            continue
        if (
            isinstance(proof, dict)
            and proof.get("trial") == trial
            and isinstance(proof.get("name"), str)
            and isinstance(proof.get("package"), str)
            and re.fullmatch(r"[0-9a-f]{64}", proof["package"])
        ):
            proof["entry"] = str(root / "packages" / proof["package"] / "files" / "SKILL.md")
            proof.setdefault("kind", "verified_package")
            if proof["package"] not in seen_keys:
                seen_keys.add(proof["package"])
                result.append(proof)

    # 2. Project self-generated skills (.billy/skills/<slug>/SKILL.md)
    for label, slug in LOCAL_SKILL_REF.findall(section):
        entry = (ctx.skills_dir / slug / "SKILL.md").resolve()
        if not entry.is_file():
            continue
        try:
            meta = skill_sources.header(entry.read_bytes()[:65536])
        except (OSError, ValueError):
            meta = {"name": slug, "description": ""}
        key = "project:" + slug
        if key not in seen_keys:
            seen_keys.add(key)
            result.append({
                "kind": "project_generated",
                "name": meta.get("name", label),
                "slug": slug,
                "description": meta.get("description", ""),
                "entry": str(entry),
                "package": key,
            })

    # 3. Direct local/host bound skills (e.g. ~/.agents/skills/foo/SKILL.md)
    for label, raw_path in EXTERNAL_PATH_REF.findall(section):
        if raw_path.startswith("../skills/"):
            continue
        entry = Path(raw_path).expanduser().resolve()
        if not entry.is_file():
            continue
        try:
            meta = skill_sources.header(entry.read_bytes()[:65536])
        except (OSError, ValueError):
            meta = {"name": label, "description": ""}
        key = "local:" + str(entry)
        if key not in seen_keys:
            seen_keys.add(key)
            result.append({
                "kind": "local_bound",
                "name": meta.get("name", label),
                "description": meta.get("description", ""),
                "entry": str(entry),
                "package": key,
            })

    return result


def _insert_ref(card: dict, ref: str) -> None:
    path = Path(card["path"])
    raw = path.read_text(encoding="utf8")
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


def attach(ctx: Scope, card: dict, proof: dict) -> None:
    if any(b.get("package") == proof.get("package") or b.get("entry") == proof.get("entry") for b in card["skills"]):
        return
    kind = proof.get("kind", "verified_package")
    if kind == "project_generated":
        slug = proof["slug"]
        _insert_ref(card, f'- [{proof["name"]}](<../skills/{slug}/SKILL.md>)')
        return
    if kind == "local_bound":
        _insert_ref(card, f'- [{proof["name"]}](<{proof["entry"]}>)')
        return

    root = directory(ctx)
    if ctx.global_roles:
        index = root / "trials" / card["id"] / "skills.md"
        index.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        contents = index.read_text(encoding="utf8") if index.is_file() else "# 项目专业技能\n\n"
        link = f'- [{proof["name"]}](<./{proof["trial"]}/verified.json>)'
        if link not in contents.splitlines():
            atomic(index, contents + link + "\n")
        ref = GLOBAL_INDEX
    else:
        ref = f'- [{proof["name"]}](<../skill-data/trials/{card["id"]}/{proof["trial"]}/verified.json>)'
    _insert_ref(card, ref)


def detach(ctx: Scope, card: dict, skill_name_or_slug: str) -> bool:
    path = Path(card["path"])
    raw = path.read_text(encoding="utf8")
    needle = skill_name_or_slug.strip().casefold()
    new_lines = []
    removed = False
    for line in raw.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith("- [") and (
            f"[{skill_name_or_slug}]" in stripped
            or f"/{needle}/SKILL.md" in stripped.casefold()
            or f"[{needle}]" in stripped.casefold()
        ):
            removed = True
            continue
        new_lines.append(line)
    if removed:
        atomic(path, "".join(new_lines))
    return removed
