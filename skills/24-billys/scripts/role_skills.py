"""Skill lifecycle: multi-host scan, verified external packages, dual-track trials,
and project self-generated skill loop (draft -> promote -> bind)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from uuid import uuid4

import roles
import skill_cards
import skill_sources
from scope import Error, Scope, atomic, now_iso

DATA_LIMIT = 1024 * 1024
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def encoded(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def save(path: Path, data) -> None:
    atomic(path, encoded(data))


def named(root: Path, token: str, length: int) -> Path:
    if not isinstance(token, str) or not re.fullmatch("[0-9a-f]{" + str(length) + "}", token):
        raise Error("invalid_identifier")
    return root / token


def scan(ctx: Scope, query: str = "") -> dict:
    return skill_sources.scan_local(ctx, query=query)


def search(ctx: Scope, query: str, source: str = "local", repo: str | None = None) -> dict:
    results, errors = skill_sources.discover(ctx, query, source, repo)
    folder = skill_cards.directory(ctx) / "candidates"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    candidates = []
    for details in results:
        key = digest(encoded(details).encode("utf8"))
        save(folder / key, details)
        candidates.append(dict(details, candidate=key))
    return {"candidates": candidates, "errors": errors}


def file_index(files: dict) -> dict:
    return {name: [digest(raw), executable] for name, (raw, executable) in files.items()}


def acquire(ctx: Scope, candidate: str) -> dict:
    root = skill_cards.directory(ctx)
    details = json.loads(named(root / "candidates", candidate, 64).read_text(encoding="utf8"))
    details = skill_sources.resolve_candidate(details)
    files, meta, license_id = skill_sources.contents(details)
    index = file_index(files)
    source = details.get("directory") or (
        "https://github.com/" + details["repo"] + "/tree/" + details["revision"] + "/" + details["folder"]
    )
    info = {
        "name": meta["name"],
        "description": meta.get("description", ""),
        "license": license_id,
        "source": source,
        "version": details.get("revision") or digest(encoded(index).encode("utf8")),
    }
    manifest = {"info": info, "files": index}
    key = digest(encoded(manifest).encode("utf8"))
    packages = root / "packages"
    packages.mkdir(mode=0o700, parents=True, exist_ok=True)
    dest = packages / key
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=packages) as temp:
            stage = Path(temp) / "snapshot"
            for name, (raw, executable) in files.items():
                target = stage / "files" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                target.chmod(0o700 if executable else 0o600)
            save(stage / "manifest.json", manifest)
            verify_package(stage, key)
            os.rename(stage, dest)
    else:
        verify_package(dest, key)
    if "catalog" in details:
        save(dest / "catalog.json", details["catalog"])
    return describe(dest, key, info)


def verify_package(path: Path, package: str) -> dict:
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf8"))
    if digest(encoded(manifest).encode("utf8")) != package:
        raise Error("package_changed")
    actual_files, _ = skill_sources.disk_files({"directory": str(path / "files"), "boundary": str(path / "files")})
    if file_index(actual_files) != manifest["files"]:
        raise Error("package_changed")
    return manifest["info"]


def describe(path: Path, package: str, info: dict) -> dict:
    result = dict(info, package=package, entry=str(path / "files" / "SKILL.md"))
    catalog = path / "catalog.json"
    if catalog.is_file():
        result["catalog"] = json.loads(catalog.read_text(encoding="utf8"))
    return result


def package_info(ctx: Scope, package: str) -> dict:
    path = named(skill_cards.directory(ctx) / "packages", package, 64)
    return describe(path, package, verify_package(path, package))


def trial_dir(ctx: Scope, role_id: str, trial: str) -> Path:
    if not re.fullmatch(r"role_(?:billy|[0-9a-f]{32})", role_id):
        raise Error("invalid_role_id")
    return named(skill_cards.directory(ctx) / "trials" / role_id, trial, 32)


def start(
    ctx: Scope,
    id: str,
    package: str,
    task: str,
    sample=None,
    expected=None,
    mode: str = "strict",
    checklist: list[str] = (),
) -> dict:
    """Start a skill verification trial.
    mode='strict': deterministic JSON input/expected hash comparison (v1 compatible).
    mode='checklist': workflow/aesthetic/review skill verification via checklist criteria.
    """
    card = roles.show(ctx, id)
    role_id = card["id"]
    info = package_info(ctx, package)
    if not isinstance(task, str) or not task.strip() or len(task) > 512:
        raise Error("invalid_trial_task")
    if mode not in ("strict", "checklist"):
        raise Error("invalid_trial_mode")
    if mode == "strict":
        for value in (sample, expected):
            if len(encoded(value).encode("utf8")) > DATA_LIMIT:
                raise Error("trial_too_large")
    elif not checklist:
        raise Error("checklist_required")

    trial = uuid4().hex
    directory = trial_dir(ctx, role_id, trial)
    directory.mkdir(parents=True, mode=0o700)
    save(directory / "input.json", sample if sample is not None else {"task": task, "checklist": list(checklist)})
    spec = {
        "package": package,
        "task": task,
        "mode": mode,
        "checklist": list(checklist),
        "input_hash": digest(encoded(sample if sample is not None else {"task": task, "checklist": list(checklist)}).encode("utf8")),
        "expected_hash": digest(encoded(expected).encode("utf8")) if mode == "strict" else "",
    }
    save(directory / "trial.json", spec)
    return {
        "trial": trial,
        "mode": mode,
        "entry": info["entry"],
        "input": str(directory / "input.json"),
        "output": str(directory / "output.json"),
    }


def finish(ctx: Scope, id: str, trial: str, verdict: bool | None = None, notes: str = "") -> dict:
    card = roles.show(ctx, id)
    role_id = card["id"]
    directory = trial_dir(ctx, role_id, trial)
    spec = json.loads((directory / "trial.json").read_text(encoding="utf8"))
    info = package_info(ctx, spec["package"])
    sample = directory / "input.json"
    if (
        sample.is_symlink()
        or not sample.is_file()
        or sample.stat().st_size > DATA_LIMIT
        or digest(sample.read_bytes()) != spec["input_hash"]
    ):
        raise Error("trial_input_changed")

    evidence = directory / "verified.json"
    if evidence.exists():
        proof = json.loads(evidence.read_text(encoding="utf8"))
        proof["entry"] = info["entry"]
    else:
        if (directory / "failed.json").exists():
            return {"passed": False}
        mode = spec.get("mode", "strict")
        if mode == "strict":
            output = directory / "output.json"
            if output.is_symlink() or not output.is_file() or output.stat().st_size > DATA_LIMIT:
                raise Error("invalid_trial_output")
            actual = json.loads(output.read_text(encoding="utf8"))
            actual_hash = digest(encoded(actual).encode("utf8"))
            if actual_hash != spec["expected_hash"]:
                save(directory / "failed.json", {"output_hash": actual_hash})
                return {"passed": False}
            proof = dict(
                info, kind="verified_package", mode="strict", trial=trial, task=spec["task"],
                input_hash=spec["input_hash"], output_hash=actual_hash, verified_at=now_iso(),
            )
        else:
            if verdict is not True:
                save(directory / "failed.json", {"verdict": bool(verdict), "notes": notes})
                return {"passed": False}
            proof = dict(
                info, kind="verified_package", mode="checklist", trial=trial, task=spec["task"],
                checklist=spec.get("checklist", []), notes=notes, verified_at=now_iso(),
            )
        save(evidence, proof)
    skill_cards.attach(ctx, card, proof)
    return {"passed": True, "skill": proof}


def open_skill(ctx: Scope, id: str, package: str) -> dict:
    card = roles.show(ctx, id)
    match = next(
        (item for item in card["skills"] if item.get("package") == package or item.get("name") == package),
        None,
    )
    if match is None:
        raise Error("skill_not_bound")
    if match.get("kind") in ("project_generated", "local_bound"):
        return match
    return package_info(ctx, match["package"])


def bind_local(ctx: Scope, id: str, entry: str) -> dict:
    """Bind an already-installed local or project SKILL.md directly to a role."""
    card = roles.show(ctx, id)
    path = Path(entry).expanduser().resolve()
    if path.is_dir():
        path = path / "SKILL.md"
    if not path.is_file() or path.name != "SKILL.md":
        raise Error("skill_not_found")
    meta = skill_sources.header(path.read_bytes()[:65536])
    is_project_gen = path.is_relative_to(ctx.skills_dir.resolve()) and not path.is_relative_to(ctx.drafts_dir.resolve())
    proof = {
        "kind": "project_generated" if is_project_gen else "local_bound",
        "name": meta["name"],
        "slug": path.parent.name,
        "description": meta.get("description", ""),
        "entry": str(path),
        "package": ("project:" + path.parent.name) if is_project_gen else ("local:" + str(path)),
    }
    skill_cards.attach(ctx, card, proof)
    return {"bound": True, "role_id": card["id"], "skill": proof}


def unbind(ctx: Scope, id: str, name: str) -> dict:
    card = roles.show(ctx, id)
    removed = skill_cards.detach(ctx, card, name)
    return {"unbound": removed, "role_id": card["id"], "name": name}


def draft(
    ctx: Scope,
    slug: str,
    description: str,
    body: str,
    created_by: str = "role_billy",
    role_bind_hint: str | None = None,
) -> dict:
    """Create or update a self-generated project skill draft in .billy/skills/_drafts/<slug>/SKILL.md."""
    if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug.strip()):
        raise Error("invalid_skill_slug")
    slug = slug.strip()
    if not isinstance(description, str) or not description.strip():
        raise Error("invalid_skill_description")
    if not isinstance(body, str) or not body.strip():
        raise Error("invalid_skill_body")
    author = roles.show(ctx, created_by)
    target_dir = ctx.drafts_dir / slug
    target_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    skill_md = (
        f"---\n"
        f"name: {slug}\n"
        f"description: {description.strip()}\n"
        f"---\n\n"
        f"{body.strip()}\n"
    )
    atomic(target_dir / "SKILL.md", skill_md)
    meta = {
        "slug": slug,
        "description": description.strip(),
        "created_by": author["id"],
        "created_by_name": author["name"],
        "bind_hint": role_bind_hint or author["id"],
        "updated_at": now_iso(),
        "status": "draft",
    }
    save(target_dir / ".draft.json", meta)
    return {"drafted": True, "slug": slug, "entry": str(target_dir / "SKILL.md"), "meta": meta}


def list_drafts(ctx: Scope) -> dict:
    drafts = []
    if ctx.drafts_dir.is_dir():
        for md in sorted(ctx.drafts_dir.glob("*/SKILL.md")):
            meta_file = md.parent / ".draft.json"
            if md.is_symlink() or md.parent.is_symlink() or meta_file.is_symlink():
                continue
            meta = json.loads(meta_file.read_text(encoding="utf8")) if meta_file.is_file() else {}
            drafts.append({
                "slug": md.parent.name,
                "entry": str(md),
                "description": meta.get("description", ""),
                "created_by": meta.get("created_by", ""),
                "created_by_name": meta.get("created_by_name", ""),
                "bind_hint": meta.get("bind_hint", ""),
                "updated_at": meta.get("updated_at", ""),
            })
    return {"drafts": drafts}


def promote_draft(ctx: Scope, slug: str, bind_roles: list[str] | None = None) -> dict:
    """Promote a reviewed draft skill to .billy/skills/<slug>/SKILL.md and bind it to target roles."""
    if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug.strip()):
        raise Error("invalid_skill_slug")
    slug = slug.strip()
    src_dir = ctx.drafts_dir / slug
    if not (src_dir / "SKILL.md").is_file():
        raise Error("draft_not_found")
    if src_dir.is_symlink() or any(p.is_symlink() for p in src_dir.rglob("*")):
        raise Error("invalid_skill_draft")
    meta_file = src_dir / ".draft.json"
    meta = json.loads(meta_file.read_text(encoding="utf8")) if meta_file.is_file() else {}
    header_info = skill_sources.header((src_dir / "SKILL.md").read_bytes()[:65536])

    dst_dir = ctx.skills_dir / slug
    if dst_dir.exists():
        raise Error("skill_already_exists")
    targets = bind_roles if bind_roles is not None else ([meta["bind_hint"]] if meta.get("bind_hint") else [])
    cards = [roles.show(ctx, ref) for ref in targets]
    shutil.copytree(src_dir, dst_dir, ignore=shutil.ignore_patterns(".draft.json"))
    bound_ids = []
    proof = {
        "kind": "project_generated",
        "name": header_info["name"],
        "slug": slug,
        "description": header_info.get("description", ""),
        "entry": str(dst_dir / "SKILL.md"),
        "package": "project:" + slug,
    }
    for card in cards:
        skill_cards.attach(ctx, card, proof)
        bound_ids.append(card["id"])
    shutil.rmtree(src_dir)

    return {"promoted": True, "slug": slug, "entry": str(dst_dir / "SKILL.md"), "bound_roles": bound_ids}


def delete_trials(ctx: Scope, role_id: str) -> None:
    if not re.fullmatch(r"role_(?:billy|[0-9a-f]{32})", role_id):
        raise Error("invalid_role_id")
    for folder in (ctx.skill_data_dir / "trials" / role_id,):
        if folder.exists():
            shutil.rmtree(folder)


COMMANDS = {
    "skill.scan": scan,
    "skill.search": search,
    "skill.acquire": acquire,
    "skill.trial.start": start,
    "skill.trial.finish": finish,
    "skill.open": open_skill,
    "skill.bind": bind_local,
    "skill.unbind": unbind,
    "skill.draft": draft,
    "skill.drafts": list_drafts,
    "skill.promote": promote_draft,
}
