"""Summary memory store with RBAC visibility, multi-term BM25/importance/recency ranking,
supersede chains, and consolidation."""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from uuid import uuid4

import roles
from scope import Error, Scope, now_iso
from store import reindex, search_mode

VALID_CATEGORIES = ("preference", "decision", "pitfall", "fact", "pattern")
VALID_PORTABILITY = ("project", "portable")
VALID_VISIBILITY = ("private", "shared", "public")

VISIBLE_SQL = """project IN (?, '*') AND (owner=? OR visibility='public' OR
    (visibility='shared' AND EXISTS(SELECT 1 FROM memory_grants WHERE memory_id=m.id AND reader=?)))"""

COLUMNS = (
    "m.id, m.owner, m.conclusion, m.conditions, m.tags, m.category, m.portability, "
    "m.importance, m.visibility, m.status, m.superseded_by, m.source_host, m.source_sid, "
    "m.access_count, m.created_at, m.updated_at"
)


def required(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise Error("expected_nonempty_text")
    return value.strip()


VALID_SCOPES = ("project", "role", "task", "user")
ALIASES = (("登录", "login", "signin"), ("间距", "spacing", "gap"), ("表单", "form"),
           ("数据库", "database"), ("按钮", "button"), ("接口", "api"), ("测试", "test", "tests"),
           ("颜色", "color", "colour"), ("缓存", "cache"), ("部署", "deploy", "deployment"))
STOP = set("a an at and by for from in is it of on or the to with please help me fix update adjust".split())


def _tokenize_query(query: str) -> list[str]:
    text = re.sub(r"请帮我|帮我|调整|修改|一下|这个|那个|统一为|的|了|请", " ", query.casefold())
    tokens = {}
    for part in re.findall(r"[\u3400-\u9fff]+|[a-z0-9_]+|[^\W\d_]+", text):
        if part in STOP:
            continue
        if re.match(r"[\u3400-\u9fff]", part) and len(part) > 2:
            for n in (3, 2):
                for i in range(len(part) - n + 1):
                    tokens[part[i:i+n]] = None
        else:
            tokens[part] = None
    return list(tokens)[:40]


def _schema(db):
    # Do not use executescript here. It commits the caller's pending transaction.
    db.execute("""CREATE TABLE IF NOT EXISTS memory_meta_v1 (
        memory_id TEXT PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE,
        scope TEXT NOT NULL DEFAULT 'project', task_id TEXT NOT NULL DEFAULT '',
        expires_at TEXT NOT NULL DEFAULT '', frozen INTEGER NOT NULL DEFAULT 0)""")
    db.execute("""CREATE INDEX IF NOT EXISTS memory_pinned_v1 ON memories(project,owner)
                  WHERE importance=5 AND conditions='' AND status='active'""")
    db.execute("""CREATE TABLE IF NOT EXISTS memory_events_v1 (
        memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE, kind TEXT NOT NULL,
        reader TEXT NOT NULL, task_id TEXT NOT NULL, host TEXT NOT NULL, sid TEXT NOT NULL,
        created_at TEXT NOT NULL, UNIQUE(memory_id,kind,reader,task_id))""")


def _meta_exists(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory_meta_v1'").fetchone()


def details(ctx, db, ids):
    result = {mid: dict(scope="project", task_id="", frozen=False, expires_at="", adopted_count=0)
              for mid in ids}
    if not result or not _meta_exists(db):
        return result
    keys = list(result)
    for start in range(0, len(keys), 500):
        group = keys[start:start+500]
        marks = ",".join("?" for _ in group)
        rows = db.execute(f"""SELECT x.*,
             (SELECT count(*) FROM memory_events_v1 e WHERE e.memory_id=x.memory_id AND kind='adopted') AS adopted_count
             FROM memory_meta_v1 x JOIN memories m ON m.id=x.memory_id
             WHERE m.project IN (?, '*') AND m.id IN ({marks})""", (ctx.project, *group))
        for row in rows:
            info = dict(row)
            mid = info.pop("memory_id")
            info["frozen"] = bool(info["frozen"])
            result[mid] = info
    return result


def check_mutable(ctx, db, id):
    row = managed(ctx, db, id)
    if details(ctx, db, [id])[id]["frozen"]:
        raise Error("memory_frozen")
    return row


def _task(ctx, db, task_id):
    import tasks
    return tasks.get(ctx, db, task_id) if task_id else {}


def _event(db, mid, kind, reader, task):
    db.execute("INSERT OR IGNORE INTO memory_events_v1 VALUES(?,?,?,?,?,?,?)",
               (mid, kind, reader, task["id"], task["host"], task["sid"], now_iso()))


def _expiry(value):
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if not dt.tzinfo:
            raise ValueError()
    except (AttributeError, TypeError, ValueError) as exc:
        raise Error("invalid_expiry_use_iso8601_with_zone") from exc
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _recency_score(iso_ts: str) -> float:
    if not iso_ts:
        return 0.3
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        age_days = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0)
        return math.exp(-age_days / 45.0)
    except (ValueError, TypeError):
        return 0.3


def item(row) -> dict:
    data = dict(row)
    data["tags"] = json.loads(data["tags"])
    return data


def put(
    ctx: Scope,
    db,
    owner: str,
    conclusion: str,
    key: str | None = None,
    conditions: str = "",
    tags: list[str] | tuple[str, ...] = (),
    visibility: str = "private",
    category: str = "fact",
    portability: str = "project",
    importance: int = 3,
    source_sid: str = "",
    source_host: str | None = None,
    supersedes: str | None = None,
    scope: str | None = None,
    task_id: str | None = None,
    expires_at: str | None = None,
) -> dict:
    card = roles.show(ctx, owner)
    owner_id = card["id"]
    conclusion = required(conclusion)
    nonce = required(key) if key is not None else ("auto:" + uuid4().hex[:16])
    if not isinstance(tags, (list, tuple)) or any(not isinstance(t, str) for t in tags):
        raise Error("invalid_tags")
    if visibility not in VALID_VISIBILITY:
        raise Error("invalid_visibility")
    if category not in VALID_CATEGORIES:
        raise Error("invalid_category")
    if portability not in VALID_PORTABILITY:
        raise Error("invalid_portability")
    if not isinstance(importance, int) or isinstance(importance, bool) or not (1 <= importance <= 5):
        raise Error("invalid_importance")

    scope = scope or ("role" if portability == "portable" else "project")
    if scope not in VALID_SCOPES:
        raise Error("invalid_memory_scope")
    expires_at = _expiry(expires_at)
    if scope == "task" and not task_id:
        raise Error("task_required")
    if scope in ("task", "project") and portability == "portable":
        raise Error("project_not_portable")
    task = _task(ctx, db, task_id)
    if not isinstance(conditions, str):
        raise Error("invalid_conditions")
    existing = db.execute(
        "SELECT id FROM memories WHERE project=? AND owner=? AND nonce=?",
        (ctx.project, owner_id, nonce),
    ).fetchone()
    if existing:
        return {"id": existing["id"], "created": False}

    if supersedes:
        previous = check_mutable(ctx, db, supersedes)
        if previous["owner"] != owner_id or previous["status"] != "active":
            raise Error("invalid_supersede")

    import sessions
    source_sid = sessions.attach(ctx, db, sid=source_sid, host=source_host)
    mid = "mem_" + uuid4().hex
    ts = now_iso()
    host = source_host or ctx.host
    db.execute(
        """INSERT INTO memories(
               id, project, owner, conclusion, conditions, tags, category, portability,
               importance, visibility, status, superseded_by, source_host, source_sid,
               access_count, created_at, updated_at, nonce
           ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            mid, ctx.project, owner_id, conclusion, conditions or "",
            json.dumps(list(tags), ensure_ascii=False), category, portability,
            importance, visibility, "active", None, host, source_sid or "",
            0, ts, ts, nonce,
        ),
    )
    _schema(db)
    db.execute("INSERT INTO memory_meta_v1 VALUES(?,?,?,?,0)", (mid, scope, task_id or "", expires_at))
    if task:
        _event(db, mid, "formed", owner_id, dict(task, host=host, sid=source_sid or ""))
    reindex(db, mid)

    if supersedes:
        supersede(ctx, db, old_id=supersedes, new_id=mid)

    return {"id": mid, "created": True}


def managed(ctx: Scope, db, id: str):
    row = db.execute(
        "SELECT rowid AS rid, * FROM memories WHERE id=? AND project IN (?, '*')",
        (id, ctx.project),
    ).fetchone()
    if not row:
        raise Error("not_found")
    return row


def supersede(ctx: Scope, db, old_id: str, new_id: str) -> dict:
    """Mark an outdated memory as superseded by a newer one while preserving history."""
    old_row = check_mutable(ctx, db, old_id)
    new = managed(ctx, db, new_id)
    if old_row["status"] != "active" or new["status"] != "active" or new["owner"] != old_row["owner"]:
        raise Error("invalid_supersede")
    if old_row["id"] == new_id:
        raise Error("invalid_supersede")
    db.execute(
        "UPDATE memories SET status='superseded', superseded_by=?, updated_at=? WHERE id=?",
        (new_id, now_iso(), old_id),
    )
    return {"old_id": old_id, "new_id": new_id, "status": "superseded"}


def share(ctx: Scope, db, id: str, readers: list[str]) -> dict:
    managed(ctx, db, id)
    if not isinstance(readers, list):
        raise Error("invalid_readers")
    resolved_ids = sorted({roles.show(ctx, r)["id"] for r in readers})
    db.execute(
        "UPDATE memories SET visibility=?, updated_at=? WHERE id=?",
        ("shared" if resolved_ids else "private", now_iso(), id),
    )
    db.execute("DELETE FROM memory_grants WHERE memory_id=?", (id,))
    db.executemany("INSERT INTO memory_grants VALUES(?, ?)", [(id, r) for r in resolved_ids])
    return {"id": id, "readers": resolved_ids, "visibility": "shared" if resolved_ids else "private"}


def get(ctx: Scope, db, id: str, reader: str) -> dict:
    reader_id = roles.show(ctx, reader)["id"]
    row = db.execute(
        f"SELECT {COLUMNS} FROM memories m WHERE {VISIBLE_SQL} AND m.id=?",
        (ctx.project, reader_id, reader_id, id),
    ).fetchone()
    if row is None:
        raise Error("not_found")
    db.execute("UPDATE memories SET access_count = access_count + 1 WHERE id=?", (id,))
    return {"item": dict(item(row), **details(ctx, db, [id])[id])}


def _rank(ctx, db, query, reader_id, task_id, limit, category=None, include_inactive=False, brief=False,
          *, fallback=False):
    import sqlite3

    _schema(db)
    task = _task(ctx, db, task_id)
    groups = [next((g for g in ALIASES if term in g), (term,)) for term in _tokenize_query(query)]
    if brief and any(not group[0].isdigit() for group in groups):
        # A ticket number by itself is not evidence for unrelated background knowledge.
        groups = [group for group in groups if not group[0].isdigit()]
    terms = sorted(set(word for group in groups for word in group))
    conditions = [VISIBLE_SQL]
    params = [ctx.project, reader_id, reader_id]
    if category:
        conditions.append("m.category=?")
        params.append(category)
    if not include_inactive:
        conditions.extend(["m.status='active'", "(x.expires_at IS NULL OR x.expires_at='' OR x.expires_at>?)",
                           "(x.scope IS NULL OR x.scope!='task' OR x.task_id=?)"])
        params.extend([now_iso(), task_id if task.get("status") in ("pending", "running", "paused", "blocked") else None])

    # FTS5 trigram handles terms of length >= 3. Two-character Chinese terms still
    # require a substring fallback. Keep all visibility filtering in the parent SELECT.
    fts_terms = [w for w in terms if len(w) >= 3]
    fts = {}
    if fts_terms and search_mode(db) == "fts5_trigram":
        try:
            expression = " OR ".join('"' + w + '"' for w in fts_terms)
            fts = dict(db.execute("SELECT rowid,rank FROM memory_fts WHERE memory_fts MATCH ?", (expression,)))
        except sqlite3.OperationalError:
            fts = {}
    # A strong trigram hit can avoid repeating a substring scan for every overlapping
    # Chinese bigram. Fall back unless an accessible candidate covers the phrase.
    fast = brief and not fallback and 0 < len(fts) <= 500 and len(groups) >= 4
    if fast:
        pinned_ids = db.execute("""SELECT rowid FROM memories WHERE project IN (?, '*')
            AND importance=5 AND conditions='' AND status='active' LIMIT 201""", (ctx.project,)).fetchall()
        fast = len(pinned_ids) <= 200
    if fast:
        rowids = set(fts).union(r[0] for r in pinned_ids)
        match = ["m.rowid IN (" + ",".join("?" for _ in rowids) + ")"]
        params.extend(rowids)
    else:
        match = ["m.id=?"]
        params.append(query)
        if brief:
            match.append("(m.importance=5 AND m.conditions='')")
        for term in terms:
            match.append("instr(lower(m.conclusion||' '||m.conditions||' '||m.tags),?)>0")
            params.append(term)
    conditions.append("(" + " OR ".join(match) + ")")
    rows = db.execute(f"""SELECT {COLUMNS},m.rowid AS rid,coalesce(x.scope,'project') AS scope,
        coalesce(x.task_id,'') AS task_id,coalesce(x.expires_at,'') AS expires_at,coalesce(x.frozen,0) AS frozen
        FROM memories m LEFT JOIN memory_meta_v1 x ON m.id=x.memory_id
        WHERE {' AND '.join(conditions)} ORDER BY m.rowid DESC""", params)

    scored = []
    for row in rows:
        entry = item(row)
        rid = entry.pop("rid")
        haystack = " ".join([entry["conclusion"], entry["conditions"], *entry["tags"]]).casefold()
        matched = [g[0] for g in groups if any(
            (w in haystack if not w.isascii() else re.search(r"(?<![a-z0-9_])" + re.escape(w) + r"(?![a-z0-9_])", haystack))
            for w in g)]
        pinned = brief and entry["importance"] == 5 and not entry["conditions"]
        exact = entry["id"] == query
        if not (matched or pinned or exact):
            continue
        relevance = len(matched) / max(1, len(groups))
        freshness = _recency_score(entry["updated_at"] or entry["created_at"])
        bm25 = -fts.get(rid, 0)
        score = .68 * relevance + .04 * entry["importance"] + .08 * freshness + .04 * bm25 / (1 + bm25)
        entry.update(score=round(100 if exact else score, 5), matched=matched, pinned=pinned,
                     freshness=round(freshness, 3), fts_rank=fts.get(rid))
        scored.append(entry)
    if fast and not any(len(r["matched"]) >= max(4, len(groups) * .75) for r in scored):
        return _rank(ctx, db, query, reader_id, task_id, limit, category, include_inactive, brief, fallback=True)
    scored.sort(key=lambda x: (x["score"], x["importance"], x["updated_at"]), reverse=True)
    return scored[:max(1, min(limit, 50))]


def search(ctx, db, query, reader, limit=12, include_inactive=False, category=None, task_id=None):
    reader_id = roles.show(ctx, reader)["id"]
    items = _rank(ctx, db, required(query), reader_id, task_id, limit, category, include_inactive)
    for entry in items:
        db.execute("UPDATE memories SET access_count=access_count+1 WHERE id=?", (entry["id"],))
    return {"items": items}


def recall(ctx, db, reader, query, task_id=None):
    reader_id = roles.show(ctx, reader)["id"]
    items = _rank(ctx, db, required(query), reader_id, task_id, 30, brief=True)
    # Ignore spelling and punctuation changes. Preserve numbers and conditions.
    seen, output = set(), []
    best_hits = max((len(r["matched"]) for r in items), default=0)
    for entry in items:
        if (best_hits >= 4 and len(entry["matched"]) == 1 and not entry["pinned"]
                and len(entry["matched"][0]) == 2 and not entry["matched"][0].isascii()):
            continue
        if entry["scope"] == "role" and entry["owner"] != reader_id:
            continue
        key = re.sub(r"[^\w]", "", (entry["conclusion"] + "|" + entry["conditions"]).casefold())
        if key not in seen:
            output.append(entry)
            seen.add(key)
    return output[:18]


def record_recall(ctx, db, role_id, task_id, items, injected_ids):
    if not task_id:
        return
    task = _task(ctx, db, task_id)
    _schema(db)
    for entry in items:
        mid = entry["id"]
        _event(db, mid, "matched", role_id, task)
        _event(db, mid, "injected" if mid in injected_ids else "over_budget", role_id, task)


def adopt(ctx, db, id, task_id):
    task = _task(ctx, db, required(task_id))
    _schema(db)
    row = db.execute(f"SELECT m.id FROM memories m WHERE {VISIBLE_SQL} AND m.id=? AND m.status='active'",
                     (ctx.project, task["role_id"], task["role_id"], id)).fetchone()
    if not row or not db.execute("""SELECT 1 FROM memory_events_v1 WHERE memory_id=? AND task_id=?
            AND reader=? AND kind='injected'""", (id, task_id, task["role_id"])).fetchone():
        raise Error("memory_not_injected")
    _event(db, id, "adopted", task["role_id"], task)
    return {"id": id, "task_id": task_id, "adopted": True}


def freeze(ctx, db, id, frozen=True):
    managed(ctx, db, id)
    if not isinstance(frozen, bool):
        raise Error("invalid_frozen")
    _schema(db)
    db.execute("""INSERT INTO memory_meta_v1(memory_id,frozen) VALUES(?,?)
                  ON CONFLICT(memory_id) DO UPDATE SET frozen=excluded.frozen""", (id, int(frozen)))
    return {"id": id, "frozen": frozen}


def correct(ctx, db, id, conclusion, task_id=None):
    old = check_mutable(ctx, db, id)
    info = details(ctx, db, [id])[id]
    if old["status"] != "active":
        raise Error("memory_inactive")
    new = put(ctx, db, old["owner"], conclusion, conditions=old["conditions"], tags=json.loads(old["tags"]),
              category=old["category"], importance=old["importance"], visibility=old["visibility"],
              scope=info["scope"], expires_at=info["expires_at"], task_id=task_id or info["task_id"],
              portability=old["portability"], supersedes=id)
    db.execute("INSERT INTO memory_grants SELECT ?,reader FROM memory_grants WHERE memory_id=?", (new["id"], id))
    return dict(new, supersedes=id)


def explain(ctx, db, reader, id=None, query=None, task_id=None):
    if not id:
        if not query:
            raise Error("provide_memory_id_or_query")
        return {"items": recall(ctx, db, reader, query, task_id)}
    reader_id = roles.show(ctx, reader)["id"]
    entry = get(ctx, db, required(id), reader_id)["item"]
    _schema(db)
    history = [dict(row) for row in db.execute("""SELECT e.kind,e.task_id,e.host,e.sid,e.created_at,
         t.verification,t.feedback FROM memory_events_v1 e JOIN tasks t ON e.task_id=t.id
         WHERE e.memory_id=? AND e.reader=? AND t.project=? ORDER BY e.rowid DESC""", (id, reader_id, ctx.project))]
    prior = [r[0] for r in db.execute(f"SELECT m.id FROM memories m WHERE {VISIBLE_SQL} AND m.superseded_by=?",
                                     (ctx.project, reader_id, reader_id, id))]
    reason = entry["status"]
    if entry["expires_at"] and entry["expires_at"] <= now_iso():
        reason = "expired"
    elif entry["scope"] == "role" and entry["owner"] != reader_id:
        reason = "outside_role"
    elif entry["scope"] == "task" and (entry["task_id"] != task_id or
            _task(ctx, db, task_id)["status"] not in ("pending", "running", "paused", "blocked")):
        reason = "outside_task"
    if query:
        match = next((r for r in recall(ctx, db, reader, query, task_id) if r["id"] == id), {})
        if reason == "active" and not match:
            reason = "no_match_or_below_limit"
        entry.update(match)
    return dict(item=entry, reason=reason, history=history, supersedes=prior)


def candidates(ctx, db, role=None):
    import tasks
    # Candidates require evidence. They are never written back as new beliefs automatically.
    rows = tasks.list_tasks(ctx, db, role=role, limit=100)["tasks"]
    _schema(db)
    findings = []
    for t in rows:
        evidence = []
        if t["feedback"] == "negative" or t.get("kind") == "correction":
            evidence.append("correction")
        if t["decisions"]:
            evidence.append("decision")
        used = [r[0] for r in db.execute("SELECT memory_id FROM memory_events_v1 WHERE kind='adopted' AND task_id=?", (t["id"],))]
        if used:
            evidence.append("verified_reuse" if t["verification"] == "passed" else "reuse")
        if evidence:
            findings.append(dict(task_id=t["id"], title=t["title"], role_id=t["role_id"], evidence=evidence,
                                 memory_ids=used, decisions=t["decisions"], created_at=t["updated_at"], host=t["host"],
                                 sid=t["sid"], verification=t["verification"], feedback=t["feedback"]))
    return {"candidates": findings}


def list_memories(
    ctx: Scope,
    db,
    reader: str,
    scope_filter: str = "all",
    status: str = "active",
    limit: int = 30,
) -> dict:
    reader_id = roles.show(ctx, reader)["id"]
    extra = ""
    params: list = [ctx.project, reader_id, reader_id]
    if scope_filter == "private":
        extra = "AND m.owner=? AND m.visibility='private'"
        params.append(reader_id)
    elif scope_filter == "shared":
        extra = "AND m.visibility IN ('shared', 'public')"
    if status != "all":
        extra += " AND m.status=?"
        params.append(status)
    rows = db.execute(
        f"SELECT {COLUMNS} FROM memories m WHERE {VISIBLE_SQL} {extra} "
        f"ORDER BY m.importance DESC, m.updated_at DESC LIMIT ?",
        (*params, max(1, min(limit, 200))),
    ).fetchall()
    info = details(ctx, db, [r["id"] for r in rows])
    return {"items": [dict(item(r), **info[r["id"]]) for r in rows]}


def consolidate(
    ctx: Scope,
    db,
    owner: str,
    replace_ids: list[str] | None = None,
    summary_conclusion: str | None = None,
    conditions: str = "",
    tags: list[str] = (),
    importance: int = 4,
    category: str = "pattern",
) -> dict:
    """Inspect bloat or merge multiple fragmented memories into one crisp active memory."""
    owner_id = roles.show(ctx, owner)["id"]
    active_count = db.execute(
        "SELECT count(*) FROM memories WHERE project=? AND owner=? AND status='active'",
        (ctx.project, owner_id),
    ).fetchone()[0]
    if not replace_ids:
        rows = db.execute(
            f"SELECT {COLUMNS} FROM memories m WHERE project=? AND owner=? AND status='active' "
            f"ORDER BY importance ASC, access_count ASC, updated_at ASC LIMIT 20",
            (ctx.project, owner_id),
        ).fetchall()
        return {"owner": owner_id, "active_count": active_count, "candidates": [item(r) for r in rows]}

    if not summary_conclusion:
        raise Error("summary_conclusion_required")
    if not isinstance(replace_ids, (list, tuple)) or len(set(replace_ids)) != len(replace_ids):
        raise Error("invalid_replacement_ids")
    for mid in replace_ids:
        row = check_mutable(ctx, db, mid)
        if row["owner"] != owner_id:
            raise Error("not_authorized")
        if row["status"] != "active":
            raise Error("memory_inactive")
    metadata = details(ctx, db, replace_ids)
    constraints = {(m["scope"], m["task_id"] if m["scope"] == "task" else "", m["expires_at"])
                   for m in metadata.values()}
    if len(constraints) > 1:
        raise Error("incompatible_memory_scopes")
    merged_scope, task_id, expiry = constraints.pop()
    created = put(
        ctx,
        db,
        owner=owner_id,
        conclusion=summary_conclusion,
        scope=merged_scope,
        task_id=task_id,
        expires_at=expiry,
        conditions=conditions,
        tags=list(tags),
        visibility="private",
        category=category,
        importance=importance,
    )
    new_id = created["id"]
    archived = []
    for old_id in replace_ids:
        supersede(ctx, db, old_id=old_id, new_id=new_id)
        archived.append(old_id)
    return {"new_id": new_id, "superseded_ids": archived, "active_count_before": active_count}


COMMANDS = {
    "memory.put": put,
    "memory.correct": correct,
    "memory.freeze": freeze,
    "memory.explain": explain,
    "memory.adopt": adopt,
    "memory.candidates": candidates,
    "memory.share": share,
    "memory.get": get,
    "memory.search": search,
    "memory.list": list_memories,
    "memory.supersede": supersede,
    "memory.consolidate": consolidate,
}
