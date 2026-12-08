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


def _tokenize_query(query: str) -> list[str]:
    """Split mixed Chinese/English query into clean search terms without losing CJK phrases."""
    raw_parts = re.split(r"[\s,，、;；/|]+", query.strip())
    terms = []
    seen = set()
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        low = part.casefold()
        if low not in seen:
            seen.add(low)
            terms.append(part)
    return terms


def _recency_score(iso_ts: str) -> float:
    if not iso_ts:
        return 0.3
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        age_days = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0)
        return math.exp(-age_days / 45.0)
    except ValueError:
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

    existing = db.execute(
        "SELECT id FROM memories WHERE project=? AND owner=? AND nonce=?",
        (ctx.project, owner_id, nonce),
    ).fetchone()
    if existing:
        return {"id": existing["id"], "created": False}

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
    old_row = managed(ctx, db, old_id)
    managed(ctx, db, new_id)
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
    return {"item": item(row)}


def _candidate_score(entry: dict, terms: list[str], fts_hits: set[str], exact_id: str) -> float:
    if entry["id"] == exact_id:
        return 100.0
    haystack = (entry["conclusion"] + " " + entry["conditions"]).casefold()
    tags_lower = [t.casefold() for t in entry["tags"]]
    hit_terms = 0
    tag_bonus = 0.0
    for term in terms:
        low = term.casefold()
        if low in tags_lower:
            hit_terms += 1
            tag_bonus += 0.25
        elif any(low in tg for tg in tags_lower) or low in haystack:
            hit_terms += 1
    term_ratio = (hit_terms / max(1, len(terms))) if terms else 0.0
    fts_bonus = 0.15 if entry["id"] in fts_hits else 0.0
    imp_norm = entry["importance"] / 5.0
    rec = _recency_score(entry["updated_at"] or entry["created_at"])
    return round(0.45 * min(1.0, term_ratio + tag_bonus + fts_bonus) + 0.35 * imp_norm + 0.20 * rec, 4)


def search(
    ctx: Scope,
    db,
    query: str,
    reader: str,
    limit: int = 12,
    include_inactive: bool = False,
    category: str | None = None,
) -> dict:
    reader_id = roles.show(ctx, reader)["id"]
    query = required(query)
    terms = _tokenize_query(query)
    status_clause = "" if include_inactive else "AND m.status='active'"
    cat_clause = "AND m.category=?" if category else ""
    cat_params = [category] if category else []

    # Collect FTS5 candidate IDs for terms >= 3 chars (trigram requirement)
    fts_ids: set[str] = set()
    if search_mode(db) == "fts5_trigram":
        for term in terms:
            if len(term) >= 3:
                escaped = '"' + term.replace('"', '""') + '"'
                try:
                    for row in db.execute(
                        "SELECT m.id FROM memories m JOIN memory_fts f ON m.rowid=f.rowid WHERE f.body MATCH ?",
                        (escaped,),
                    ):
                        fts_ids.add(row["id"])
                except Exception:
                    pass

    # Build multi-term OR filter across conclusion, conditions, tags, exact id, and FTS hits
    or_clauses = ["m.id=?"]
    or_params: list = [query]
    for term in terms:
        or_clauses.append("instr(lower(m.conclusion), lower(?)) > 0")
        or_clauses.append("instr(lower(m.conditions), lower(?)) > 0")
        or_clauses.append("instr(lower(m.tags), lower(?)) > 0")
        or_params.extend([term, term, term])
    if fts_ids:
        placeholders = ",".join("?" for _ in fts_ids)
        or_clauses.append(f"m.id IN ({placeholders})")
        or_params.extend(fts_ids)

    sql = (
        f"SELECT {COLUMNS} FROM memories m "
        f"WHERE {VISIBLE_SQL} {status_clause} {cat_clause} "
        f"AND ({' OR '.join(or_clauses)})"
    )
    rows = db.execute(sql, (ctx.project, reader_id, reader_id, *cat_params, *or_params)).fetchall()

    scored = []
    for row in rows:
        entry = item(row)
        score = _candidate_score(entry, terms, fts_ids, query)
        entry["score"] = score
        scored.append(entry)
    scored.sort(key=lambda x: (x["score"], x["importance"], x["updated_at"]), reverse=True)
    top = scored[:max(1, min(limit, 50))]

    for entry in top:
        db.execute("UPDATE memories SET access_count = access_count + 1 WHERE id=?", (entry["id"],))
    return {"items": top}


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
    return {"items": [item(r) for r in rows]}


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
    created = put(
        ctx,
        db,
        owner=owner_id,
        conclusion=summary_conclusion,
        conditions=conditions,
        tags=list(tags),
        visibility="private",
        category=category,
        importance=importance,
    )
    new_id = created["id"]
    archived = []
    for old_id in replace_ids:
        row = managed(ctx, db, old_id)
        if row["owner"] != owner_id:
            raise Error("not_authorized")
        if old_id != new_id:
            supersede(ctx, db, old_id=old_id, new_id=new_id)
            archived.append(old_id)
    return {"new_id": new_id, "superseded_ids": archived, "active_count_before": active_count}


COMMANDS = {
    "memory.put": put,
    "memory.share": share,
    "memory.get": get,
    "memory.search": search,
    "memory.list": list_memories,
    "memory.supersede": supersede,
    "memory.consolidate": consolidate,
}
