"""Discover Agent Skills across all mainstream host paths, marketplaces, skills.sh, and GitHub."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import stat
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from scope import Error, Scope

LIMIT = 24 * 1024 * 1024
MAX_FILES = 512
IGNORE = {".git", "__pycache__", ".DS_Store"}
LICENSE = re.compile(r"^(licen[sc]e|copying)(?:\.(?:md|txt|rst))?$", re.I)
NOTICE = re.compile(r"^notice(?:\.(?:md|txt|rst))?$", re.I)
SUPPORTED = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0",
    "GPL-2.0-only", "GPL-3.0-only", "LGPL-3.0-only", "AGPL-3.0-only", "0BSD",
}
REPO = re.compile(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+")
SHA = re.compile(r"[0-9a-f]{40}")

PROJECT_SKILL_DIRS = (
    ".billy/skills",
    ".agents/skills",
    ".claude/skills",
    ".codex/skills",
    ".trae/skills",
    ".kimi/skills",
)
HOME_SKILL_DIRS = (
    ".agents/skills",
    ".config/agents/skills",
    ".claude/skills",
    ".codex/skills",
    ".trae/skills",
    ".kimi/skills",
    ".hermes/skills",
    ".gemini/config/skills",
)


def header(raw: bytes) -> dict:
    lines = raw.decode("utf8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise Error("invalid_skill_header")
    fields = {}
    for line in lines[1:lines.index("---", 1)]:
        key, sep, val = line.partition(":")
        if sep and key in ("name", "description", "license"):
            fields[key] = val.strip().strip("'\"")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", fields.get("name", "")):
        raise Error("invalid_skill_name")
    return fields


def licenses(raw: bytes) -> str:
    text = raw.decode("utf8").strip()
    spdx = re.fullmatch(r"SPDX-License-Identifier:[ \t]*([A-Za-z0-9.-]+)", text)
    if spdx and spdx[1] in SUPPORTED:
        return spdx[1]
    terms = text.lower()
    start = terms.find("permission is hereby granted")
    if start >= 0:
        preamble = [line.strip() for line in terms[:start].splitlines() if line.strip()]
        if all(line == "mit license" or re.fullmatch(r"(?:copyright|©) .+", line) for line in preamble):
            terms = terms[start:]
    fingerprint = hashlib.sha256(" ".join(terms.split()).encode("utf8")).hexdigest()
    if fingerprint == "56959050891f7b737ac4e803051170c7197f02df73d80bd9a78d968e305bf558":
        return "MIT"
    if fingerprint == "948703bcf1cb4a2dafd21676dd01e40a58fe21bd9b425c000b9070eccb441092":
        return "Apache-2.0"
    raise Error("open_license_unverified")


def request(url: str, limit: int = LIMIT) -> bytes:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "24-Billys-v3"})
        with urllib.request.urlopen(req, timeout=12) as response:
            raw = response.read(limit + 1)
    except (OSError, urllib.error.URLError) as exc:
        raise Error("source_unavailable: " + str(exc)) from exc
    if len(raw) > limit:
        raise Error("source_too_large")
    return raw


def github_api(endpoint: str):
    return json.loads(request("https://api.github.com/" + endpoint))


def valid_repo(name: str) -> bool:
    return bool(isinstance(name, str) and REPO.fullmatch(name) and name.split("/")[1] not in (".", ".."))


def public_market(query: str):
    params = urllib.parse.urlencode({"q": query, "limit": 12})
    rows = json.loads(request("https://skills.sh/api/search?" + params, limit=1024 * 1024))
    if not isinstance(rows, dict) or not isinstance(rows.get("skills"), list):
        raise Error("market_format_unavailable")
    results = []
    for row in rows["skills"]:
        repo, slug = row.get("source"), row.get("skillId")
        if not valid_repo(repo) or not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        results.append({
            "source": "skills.sh",
            "name": row.get("name") or slug,
            "repo": repo,
            "slug": slug,
            "installs": row.get("installs"),
            "catalog": f"https://skills.sh/{repo}/{slug}",
        })
    return results, []


def github(query: str, repo: str | None):
    if repo:
        repos = [{"full_name": repo}]
    else:
        q = urllib.parse.urlencode({"q": query + " skill archived:false", "per_page": 5})
        repos = github_api("search/repositories?" + q)["items"]
    items, errors = [], []
    for row in repos:
        name = row["full_name"]
        if not valid_repo(name):
            raise Error("invalid_github_repo")
        try:
            base = "repos/" + name
            head = github_api(base + "/commits/HEAD")
            commit, tree = head["sha"], head["commit"]["tree"]["sha"]
            if not SHA.fullmatch(commit) or not SHA.fullmatch(tree):
                raise Error("invalid_revision")
            listing = github_api(base + "/git/trees/" + tree + "?recursive=1")
            if listing.get("truncated"):
                errors.append(name + ": partial_tree")
            for file in listing["tree"]:
                path = PurePosixPath(file["path"])
                if path.name != "SKILL.md" or file["mode"] not in ("100644", "100755") or not safe_path(str(path)):
                    continue
                label = path.parent.name or name.split("/")[1]
                words = query.casefold().split()
                if path.parent != PurePosixPath(".") and not all(word in label.casefold() for word in words):
                    continue
                items.append({
                    "source": "github",
                    "name": label,
                    "repo": name,
                    "revision": commit,
                    "folder": str(path.parent),
                    "stars": row.get("stargazers_count"),
                    "updated": row.get("pushed_at"),
                })
        except (Error, KeyError) as exc:
            errors.append(name + ": " + str(exc))
    return items, errors


def safe_path(name: str) -> bool:
    return bool(
        name
        and not re.search(r"[\\:\x00-\x1f]", name)
        and all(part not in ("", ".", "..") for part in name.split("/"))
    )


def env_roots(env_key: str) -> list[Path]:
    return [Path(p).expanduser().resolve() for p in os.environ.get(env_key, "").split(os.pathsep) if p]


def local_roots(ctx: Scope, source: str):
    project = Path(ctx.project) if ctx.project != "*" else Path.cwd().resolve()
    if source == "local":
        dirs = list(env_roots("BILLY_SKILL_PATH"))
        dirs.extend(project / p for p in PROJECT_SKILL_DIRS)
        dirs.extend(Path.home() / p for p in HOME_SKILL_DIRS)
        for directory in dirs:
            if not directory.is_dir():
                continue
            for skill in sorted(directory.glob("*/SKILL.md")):
                if skill.parent.name.startswith("_"):
                    continue
                yield skill.parent, skill.parent
        return
    catalogs = env_roots("BILLY_MARKETPLACES")
    catalogs += [project / name / "marketplace.json" for name in (".agents/plugins", ".claude-plugin")]
    for catalog in catalogs:
        if not catalog.is_file():
            continue
        root = catalog.parent.parent
        if catalog.parent.name == "plugins" and root.name == ".agents":
            root = root.parent
        for plugin in json.loads(catalog.read_text(encoding="utf8")).get("plugins", []):
            item = plugin.get("source")
            path = item.get("path") if isinstance(item, dict) and item.get("source") == "local" else item
            if not isinstance(path, str) or not safe_path(path.removeprefix("./")):
                continue
            directory = (root / path).resolve()
            if not directory.is_relative_to(root):
                continue
            for entry in sorted((directory / "skills").glob("*/SKILL.md")):
                yield entry.parent, root


def scan_local(ctx: Scope, query: str = "") -> dict:
    """Scan all installed local/project/host skills across mainstream agent directories."""
    terms = [t.casefold() for t in re.split(r"[\s,，]+", query.strip()) if t.strip()]
    matches, errors = [], []
    seen = set()
    for directory, boundary in local_roots(ctx, "local"):
        resolved = directory.resolve()
        entry = resolved / "SKILL.md"
        if resolved in seen or not entry.resolve().is_relative_to(boundary.resolve()) or entry.is_symlink():
            continue
        seen.add(resolved)
        try:
            with entry.open("rb") as file:
                meta = header(file.read(65536))
        except (OSError, ValueError) as exc:
            errors.append(f"{resolved}: {exc}")
            continue
        if meta["name"] == "24-billys":
            continue
        haystack = (meta["name"] + " " + meta.get("description", "")).casefold()
        if terms and not any(t in haystack for t in terms):
            continue
        origin = "project_generated" if resolved.is_relative_to(ctx.skills_dir.resolve()) else "local"
        matches.append({
            "source": origin,
            "name": meta["name"],
            "description": meta.get("description", ""),
            "entry": str(entry),
            "directory": str(resolved),
            "boundary": str(boundary.resolve()),
        })
    return {"skills": matches, "errors": errors}


def discover(ctx: Scope, query: str, source: str = "local", repo: str | None = None):
    if not isinstance(query, str) or not query.strip() or len(query) > 160:
        raise Error("invalid_skill_query")
    query = query.strip()
    if source == "github":
        return github(query, repo)
    if source == "skills.sh" and repo is None:
        return public_market(query)
    if source not in ("local", "marketplace") or repo is not None:
        raise Error("invalid_skill_source")
    terms = [t.casefold() for t in re.split(r"[\s,，]+", query) if t.strip()]
    matches, errors = [], []
    seen = set()
    for directory, boundary in local_roots(ctx, source):
        entry = directory / "SKILL.md"
        if directory in seen or not entry.resolve().is_relative_to(boundary.resolve()) or entry.is_symlink():
            continue
        seen.add(directory)
        try:
            with entry.open("rb") as file:
                meta = header(file.read(65536))
        except (OSError, ValueError) as exc:
            errors.append(str(directory) + ": " + str(exc))
            continue
        haystack = (meta["name"] + " " + meta.get("description", "")).casefold()
        if any(t in haystack for t in terms):
            matches.append({
                "source": source,
                "name": meta["name"],
                "description": meta.get("description", ""),
                "directory": str(directory.resolve()),
                "boundary": str(boundary.resolve()),
            })
    return matches, errors


def disk_files(candidate: dict):
    directory = Path(candidate["directory"])
    root = Path(candidate["boundary"])
    if not directory.resolve().is_relative_to(root) or directory.resolve() != directory:
        raise Error("invalid_package_path")
    files = {}
    total = 0

    def collect(path: Path, name: str):
        nonlocal total
        if not safe_path(name) or path.is_symlink() or not path.is_file():
            raise Error("invalid_package_path")
        total += path.stat().st_size
        if len(files) >= MAX_FILES or total > LIMIT:
            raise Error("source_too_large")
        raw = path.read_bytes()
        files[name] = (raw, bool(path.stat().st_mode & stat.S_IXUSR))

    for current, dirs, names in os.walk(directory):
        parent = Path(current)
        dirs[:] = [d for d in dirs if d not in IGNORE]
        if any((parent / d).is_symlink() for d in dirs):
            raise Error("invalid_package_path")
        for name in names:
            if name not in IGNORE:
                file = parent / name
                collect(file, file.relative_to(directory).as_posix())
    inherited = []
    for parent in directory.parents:
        if not parent.is_relative_to(root):
            break
        layer = {}
        for path in parent.iterdir():
            if LICENSE.fullmatch(path.name) or NOTICE.fullmatch(path.name):
                key = ".billy-licenses/" + str(len(inherited)) + "/" + path.name
                collect(path, key)
                layer[path.name] = files[key][0]
        inherited.append(layer)
    return files, inherited


def github_files(candidate: dict):
    repo, rev = candidate["repo"], candidate["revision"]
    archive = request(f"https://codeload.github.com/{repo}/zip/{rev}")
    folder = PurePosixPath(candidate["folder"])
    files, layers = {}, [{} for _ in folder.parents]
    total = 0
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
            top = None
            for info in bundle.infolist():
                if not safe_path(info.filename.rstrip("/")):
                    raise Error("invalid_package_path")
                parts = PurePosixPath(info.filename).parts
                if top is None:
                    top = parts[0]
                if top != parts[0]:
                    raise Error("invalid_package_path")
                if info.is_dir():
                    continue
                path = PurePosixPath(*parts[1:])
                inherited = None
                if path.is_relative_to(folder):
                    relative = path.relative_to(folder)
                    if any(part in IGNORE for part in relative.parts):
                        continue
                    key = str(relative)
                elif path.parent in folder.parents and (LICENSE.fullmatch(path.name) or NOTICE.fullmatch(path.name)):
                    inherited = list(folder.parents).index(path.parent)
                    key = f".billy-licenses/{inherited}/{path.name}"
                else:
                    continue
                total += info.file_size
                if total > LIMIT or len(files) >= MAX_FILES:
                    raise Error("source_too_large")
                mode = info.external_attr >> 16
                if (
                    not safe_path(key)
                    or key in files
                    or stat.S_IFMT(mode) not in (0, stat.S_IFREG)
                    or (inherited is None and key.split("/")[0] == ".billy-licenses")
                ):
                    raise Error("invalid_package_path")
                raw = bundle.read(info)
                files[key] = (raw, bool(mode & stat.S_IXUSR))
                if inherited is not None:
                    layers[inherited][path.name] = raw
    except zipfile.BadZipFile as exc:
        raise Error("invalid_skill_archive") from exc
    return files, layers


def resolve_candidate(candidate: dict) -> dict:
    if candidate["source"] != "skills.sh":
        return candidate
    matches, errors = github(candidate["slug"], candidate["repo"])
    exact = [item for item in matches if item["name"] == candidate["slug"] or item["folder"] == "."]
    if len(exact) != 1:
        raise Error("market_source_unresolved" + (": " + ", ".join(errors) if errors else ""))
    return dict(exact[0], catalog=candidate["catalog"], slug=candidate["slug"])


def contents(candidate: dict):
    files, inherited = github_files(candidate) if candidate["source"] == "github" else disk_files(candidate)
    if "SKILL.md" not in files:
        raise Error("missing_entry")
    meta = header(files["SKILL.md"][0])
    if candidate["source"] in ("local", "marketplace") and candidate["name"] != meta["name"]:
        raise Error("candidate_skill_name_changed")
    if "slug" in candidate and meta["name"] != candidate["slug"]:
        raise Error("market_skill_name_changed")
    local = {name: data for name, (data, _) in files.items() if "/" not in name}
    ids = set()
    for layer in [local, *inherited]:
        ids = {licenses(data) for name, data in layer.items() if LICENSE.fullmatch(name)}
        if ids:
            break
    if len(ids) != 1:
        raise Error("open_license_unverified")
    license_id = ids.pop()
    for path, (data, _) in files.items():
        if not path.startswith(".billy-licenses/") and LICENSE.fullmatch(PurePosixPath(path).name):
            licenses(data)
    declared = meta.get("license", "")
    if declared and declared != license_id and not re.fullmatch(
        r"(?:see |complete terms in )?licen[sc]e(?:\.(?:txt|md))?\.?", declared, re.I
    ):
        raise Error("open_license_unverified")
    return files, meta, license_id
