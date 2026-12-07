"""Stage skill packages, verify a real task output, then bind that version to a role."""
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
from scope import Error, atomic

DATA_LIMIT = 1024 * 1024


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def save(path, data):
    atomic(path, encoded(data))


def named(root, token, length):
    if not isinstance(token, str) or not re.fullmatch("[0-9a-f]{" + str(length) + "}", token):
        raise Error("invalid_identifier")
    return root / token


def search(ctx, query, source="local", repo=None):
    results, errors = skill_sources.discover(ctx, query, source, repo)
    folder = skill_cards.directory(ctx) / "candidates"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    candidates = []
    for details in results:
        key = digest(encoded(details).encode())
        save(folder / key, details)
        candidates.append(dict(details, candidate=key))
    return {"candidates": candidates, "errors": errors}


def file_index(files):
    return {name: [digest(raw), executable] for name, (raw, executable) in files.items()}


def acquire(ctx, candidate):
    root = skill_cards.directory(ctx)
    details = json.loads(named(root / "candidates", candidate, 64).read_text())
    details = skill_sources.resolve_candidate(details)
    files, meta, license_id = skill_sources.contents(details)
    index = file_index(files)
    source = details.get("directory") or ("https://github.com/" + details["repo"] + "/tree/"
                                           + details["revision"] + "/" + details["folder"])
    info = dict(name=meta["name"], description=meta.get("description", ""), license=license_id,
                source=source, version=details.get("revision") or digest(encoded(index).encode()))
    manifest = dict(info=info, files=index)
    key = digest(encoded(manifest).encode())
    packages = root / "packages"
    packages.mkdir(mode=0o700, exist_ok=True)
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


def verify_package(path, package):
    manifest = json.loads((path / "manifest.json").read_text())
    if digest(encoded(manifest).encode()) != package:
        raise Error("package_changed")
    actual_files, _ = skill_sources.disk_files(dict(directory=str(path / "files"), boundary=str(path / "files")))
    if file_index(actual_files) != manifest["files"]:
        raise Error("package_changed")
    return manifest["info"]


def describe(path, package, info):
    result = dict(info, package=package, entry=str(path / "files/SKILL.md"))
    catalog = path / "catalog.json"
    if catalog.is_file():
        result["catalog"] = json.loads(catalog.read_text())
    return result


def package_info(ctx, package):
    path = named(skill_cards.directory(ctx) / "packages", package, 64)
    return describe(path, package, verify_package(path, package))


def trial_dir(ctx, id, trial):
    if not re.fullmatch(r"role_(?:billy|[0-9a-f]{32})", id):
        raise Error("invalid_role_id")
    return named(skill_cards.directory(ctx) / "trials" / id, trial, 32)


def start(ctx, id, package, task, sample, expected):
    roles.show(ctx, id)
    info = package_info(ctx, package)
    if not isinstance(task, str) or not task.strip() or len(task) > 512:
        raise Error("invalid_trial_task")
    for value in (sample, expected):
        if len(encoded(value).encode()) > DATA_LIMIT:
            raise Error("trial_too_large")
    trial = uuid4().hex
    directory = trial_dir(ctx, id, trial)
    directory.mkdir(parents=True, mode=0o700)
    save(directory / "input.json", sample)
    save(directory / "trial.json", dict(package=package, task=task, input_hash=digest(encoded(sample).encode()),
                                        expected_hash=digest(encoded(expected).encode())))
    return dict(trial=trial, entry=info["entry"], input=str(directory / "input.json"),
                output=str(directory / "output.json"))


def finish(ctx, id, trial):
    card = roles.show(ctx, id)
    directory = trial_dir(ctx, id, trial)
    spec = json.loads((directory / "trial.json").read_text())
    info = package_info(ctx, spec["package"])
    sample = directory / "input.json"
    if (sample.is_symlink() or not sample.is_file() or sample.stat().st_size > DATA_LIMIT
            or digest(sample.read_bytes()) != spec["input_hash"]):
        raise Error("trial_input_changed")
    evidence = directory / "verified.json"
    if evidence.exists():
        proof = json.loads(evidence.read_text())
        proof["entry"] = info["entry"]
    else:
        if (directory / "failed.json").exists():
            return {"passed": False}
        output = directory / "output.json"
        if output.is_symlink() or not output.is_file() or output.stat().st_size > DATA_LIMIT:
            raise Error("invalid_trial_output")
        actual = json.loads(output.read_text())
        actual_hash = digest(encoded(actual).encode())
        if actual_hash != spec["expected_hash"]:
            save(directory / "failed.json", {"output_hash": actual_hash})
            return {"passed": False}
        proof = dict(info, trial=trial, task=spec["task"], input_hash=spec["input_hash"], output_hash=actual_hash)
        save(evidence, proof)
    skill_cards.attach(ctx, card, proof)
    return dict(passed=True, skill=proof)


def open_skill(ctx, id, package):
    card = roles.show(ctx, id)
    if not any(item["package"] == package for item in card["skills"]):
        raise Error("skill_not_bound")
    return package_info(ctx, package)


def delete_trials(ctx, id):
    if not re.fullmatch(r"role_(?:billy|[0-9a-f]{32})", id):
        raise Error("invalid_role_id")
    for folder in (ctx.directory / "skill-data").glob("*/trials/" + id):
        shutil.rmtree(folder)


COMMANDS = {"skill.trial.start": start, "skill.trial.finish": finish, "skill.open": open_skill}
