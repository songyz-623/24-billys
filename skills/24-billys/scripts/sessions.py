"""Multi-host session provenance, atomic turn recording, skip/undo rollback, and evidence-backed reflection."""
from __future__ import annotations

import hashlib
import json
import os

import memory
import roles as role_files
import scope
from scope import Error, Scope, now_iso


def log_event(ctx: Scope, db, kind: str, role_id: str = "", payload: dict | None = None,
              host: str | None = None) -> None:
    db.execute(
        "INSERT INTO events(project, host, kind, role_id, payload, created_at) VALUES(?,?,?,?,?,?)",
        (ctx.project, scope.host_id(host or ctx.host), kind, role_id,
         json.dumps(payload or {}, ensure_ascii=False), now_iso()),
    )


def resolve_host(ctx, db, sid, host=None):
    """Only a bare legacy CLI lookup may infer a unique historical host."""
    if host or ctx.host != "cli" or os.environ.get("BILLY_HOST"):
        return scope.host_id(host or ctx.host)
    rows = db.execute("""SELECT host FROM sessions WHERE project=? AND sid=?
        UNION SELECT source_host FROM memories WHERE project=? AND source_sid=?
        UNION SELECT source_host FROM handoffs WHERE project=? AND source_sid=?""",
        (ctx.project, sid) * 3).fetchall()
    if len(rows) > 1:
        raise Error("ambiguous_session")
    return rows[0][0] if rows else ctx.host


def attach(ctx: Scope, db, sid: str = "", host: str | None = None,
           parent_sid: str = "", source: str = "") -> str:
    resolved = scope.host_id(host or ctx.host)
    if not sid:
        sid = scope.detect_sid(resolved)
        source = source or "environment"
    if sid:
        sid = memory.required(sid)
        session_key(ctx, db, sid, create=True, host=resolved, parent_sid=parent_sid, source=source)
    return sid or ""


def session_key(ctx: Scope, db, sid: str, create: bool = False, host: str | None = None,
                parent_sid: str = "", source: str = "") -> int:
    sid = memory.required(sid)
    resolved = scope.host_id(host or ctx.host) if create else resolve_host(ctx, db, sid, host)
    key = (ctx.project, resolved, sid)
    if create:
        if parent_sid:
            parent_sid = memory.required(parent_sid)
            existing = db.execute("SELECT parent_sid FROM sessions WHERE project=? AND host=? AND sid=?",
                                  key).fetchone()
            if existing and existing[0] and existing[0] != parent_sid:
                raise Error("conflicting_session_parent")
            cycle = db.execute("""WITH RECURSIVE ancestors(sid) AS (
                VALUES(?) UNION SELECT s.parent_sid FROM sessions s JOIN ancestors a ON a.sid=s.sid
                WHERE s.project=? AND s.host=? AND s.parent_sid<>'')
                SELECT 1 FROM ancestors WHERE sid=?""", (parent_sid, *key)).fetchone()
            if cycle:
                raise Error("invalid_session_parent")
            db.execute("""INSERT OR IGNORE INTO sessions(project,host,sid,source)
                          VALUES(?,?,?,'parent')""", (ctx.project, resolved, parent_sid))
        ts = now_iso()
        db.execute("""INSERT INTO sessions(project,host,sid,created_at,last_activity_at,source,parent_sid)
            VALUES(?,?,?,?,?,?,?) ON CONFLICT(project,host,sid) DO UPDATE SET
            created_at=CASE WHEN created_at='' THEN excluded.created_at ELSE created_at END,
            last_activity_at=excluded.last_activity_at,
            parent_sid=CASE WHEN parent_sid='' THEN excluded.parent_sid ELSE parent_sid END,
            source=CASE WHEN source IN ('legacy','parent') OR excluded.source='hook'
                        THEN excluded.source ELSE source END""",
            (*key, ts, ts, source or "explicit", parent_sid or ""))
    row = db.execute("SELECT ident FROM sessions WHERE project=? AND host=? AND sid=?", key).fetchone()
    if not row:
        raise Error("not_found")
    return row["ident"]


def seen(ctx: Scope, db, sid: str, host: str | None = None, parent_sid: str = "", source: str = "") -> dict:
    sk = session_key(ctx, db, sid, create=True, host=host, parent_sid=parent_sid, source=source)
    analyzed = db.execute("SELECT 1 FROM turns WHERE session=? AND state='recorded' LIMIT 1", (sk,)).fetchone()
    return {"sid": sid, "host": host or ctx.host, "state": "analyzed" if analyzed else "indexed"}


def pending(ctx: Scope, db, sid: str, turn: str, host: str | None = None):
    turn = memory.required(turn)
    sk = session_key(ctx, db, sid, create=True, host=host)
    db.execute("INSERT OR IGNORE INTO turns(session, turn, state) VALUES(?, ?, 'pending')", (sk, turn))
    return db.execute("SELECT * FROM turns WHERE session=? AND turn=?", (sk, turn)).fetchone()


def skip(ctx: Scope, db, sid: str, turn: str, host: str | None = None) -> dict:
    row = pending(ctx, db, sid, turn, host=resolve_host(ctx, db, sid, host))
    if row["state"] == "recorded":
        raise Error("already_recorded")
    tid = row["ident"]
    for revision in db.execute("SELECT * FROM revision_undo WHERE turn=?", (tid,)).fetchall():
        mid = revision["memory_id"]
        later = db.execute(
            """SELECT next.turn FROM links original JOIN links next
               ON next.memory_id=original.memory_id AND next.kind='revised' AND next.rowid>original.rowid
               WHERE original.turn=? AND original.memory_id=? AND original.kind='revised'
               ORDER BY next.rowid LIMIT 1""",
            (tid, mid),
        ).fetchone()
        before = (revision["old_conclusion"], revision["old_conditions"])
        if later:
            db.execute(
                "UPDATE revision_undo SET old_conclusion=?, old_conditions=? WHERE turn=? AND memory_id=?",
                (*before, later["turn"], mid),
            )
        else:
            db.execute(
                "UPDATE memories SET conclusion=?, conditions=?, updated_at=? WHERE id=?",
                (*before, now_iso(), mid),
            )
            memory.reindex(db, mid)
        db.execute("DELETE FROM links WHERE turn=? AND memory_id=? AND kind='revised'", (tid, mid))
    db.execute("DELETE FROM revision_undo WHERE turn=?", (tid,))
    db.execute("UPDATE turns SET state='skipped' WHERE ident=?", (tid,))
    return {"skipped": True}


def link(ctx: Scope, db, tid: int, mid: str, kind: str) -> None:
    if kind not in ("formed", "verified", "used", "revised"):
        raise Error("invalid_link_kind")
    memory.managed(ctx, db, mid)
    db.execute("INSERT OR IGNORE INTO links VALUES(?,?,?)", (tid, mid, kind))


def record_decision(ctx: Scope, db, decision: dict, source_sid: str = "", source_host: str | None = None) -> str:
    subject, stance, choice, reason, conditions = (
        memory.required(decision[field]) for field in ("subject", "stance", "choice", "reason", "conditions")
    )
    key = "decision:" + memory.required(decision["key"])
    text = f"{subject}\n我原先的意见：{stance}\n最终选择：{choice}\n理由：{reason}"
    mid = memory.put(
        ctx,
        db,
        owner=decision["owner"],
        conclusion=text,
        key=key,
        conditions=conditions,
        tags=["立场与让步", subject],
        visibility="private",
        category="decision",
        importance=4,
        source_sid=source_sid,
        source_host=source_host,
    )["id"]
    if memory.managed(ctx, db, mid)["visibility"] != "private":
        raise Error("decision_key_conflict")
    db.execute("INSERT OR IGNORE INTO decisions VALUES(?)", (mid,))
    return mid


def record(ctx: Scope, db, sid: str, turn: str, report: dict, host: str | None = None,
           execution_id: str = "", parent_sid: str = "") -> dict:
    sid, turn = memory.required(sid), memory.required(turn)
    resolved_host = resolve_host(ctx, db, sid, host)
    current = db.execute("""SELECT t.* FROM turns t JOIN sessions s ON t.session=s.ident
        WHERE s.project=? AND s.host=? AND s.sid=? AND t.turn=?""", (ctx.project, resolved_host, sid, turn)).fetchone()
    if current and current["state"] == "skipped":
        return {"applied": False, "memory_ids": []}
    if parent_sid:
        attach(ctx, db, sid, resolved_host, parent_sid)
    current = pending(ctx, db, sid, turn, host=resolved_host)
    tid = current["ident"]
    position = report.get("turn_order")
    if position is not None and type(position) is not int:
        raise Error("invalid_turn_order")
    if current["state"] == "recorded" and current["position"] is None and position is not None:
        db.execute("UPDATE turns SET position=? WHERE ident=?", (position, tid))
    participants = sorted({a["role_id"] for a in report.get("actions", [])})
    key = "execution:" + execution_id if execution_id else "roles:" + json.dumps(participants)
    digest = hashlib.sha256(json.dumps(report, sort_keys=True).encode("utf8")).hexdigest()
    prior = db.execute("SELECT digest FROM turn_reports WHERE turn=? AND report_key=?", (tid, key)).fetchone()
    if prior and execution_id and prior[0] != digest:
        raise Error("conflicting_replay")
    if prior:
        return {"applied": False, "memory_ids": []}
    if current["state"] == "recorded" and not execution_id:
        # A legacy turn has no per-participant receipt, so retain v2 replay semantics.
        if not participants or not db.execute("SELECT 1 FROM turn_reports WHERE turn=?", (tid,)).fetchone():
            return {"applied": False, "memory_ids": []}
    db.execute("INSERT INTO turn_reports VALUES(?,?,?)", (tid, key, digest))
    if current["state"] == "pending":
        db.execute(
            "UPDATE turns SET topic=?, outcome=?, position=?, state='recorded' WHERE ident=?",
            (report.get("topic", ""), report.get("outcome", ""), position, tid),
        )
    for action in report.get("actions", []):
        card = role_files.show(ctx, action["role_id"])
        db.execute(
            "INSERT INTO actions VALUES(?,?,?,?,?)",
            (tid, card["id"], memory.required(action["action"]), action["result"], action["basis"]),
        )
    ids = []
    for entry in report.get("new_memories", []):
        payload = dict(entry)
        payload.update(source_sid=sid, source_host=resolved_host)
        mid = memory.put(ctx, db, **payload)["id"]
        link(ctx, db, tid, mid, "formed")
        ids.append(mid)
    for decision in report.get("decisions", []):
        mid = record_decision(ctx, db, decision, source_sid=sid, source_host=resolved_host)
        link(ctx, db, tid, mid, "formed")
        ids.append(mid)
    for entry in report.get("links", []):
        link(ctx, db, tid, entry["memory_id"], entry["kind"])
    db.execute("DELETE FROM revision_undo WHERE turn=?", (tid,))
    return {"applied": True, "memory_ids": ids}


def reflect(ctx: Scope, db, id: str, trait: str, sources: list[str], generalize: bool = False) -> dict:
    card = role_files.show(ctx, id)
    role_id = card["id"]
    trait = role_files.validate_personality(trait)
    if "\n" in trait or not isinstance(sources, list) or not sources:
        raise Error("reflection_requires_sources")
    for mid in set(sources):
        row = memory.managed(ctx, db, mid)
        decision = db.execute("SELECT 1 FROM decisions WHERE memory_id=?", (mid,)).fetchone()
        if row["owner"] != role_id or row["project"] != ctx.project or not decision:
            raise Error("not_a_personal_decision")
    if ctx.global_roles and generalize is not True:
        return {"applied": False, "scope": "project_memory"}
    key = role_files.trait_key(role_id, trait)
    db.executemany("INSERT OR IGNORE INTO trait_sources VALUES(?, ?)", [(key, mid) for mid in set(sources)])
    db.commit()
    role_files.add_trait(card, trait, key)
    log_event(ctx, db, "reflect", role_id, {"trait": trait, "sources": list(set(sources))})
    return {"applied": True}


def decorate(ctx: Scope, rows) -> list[dict]:
    names = {r["id"]: r["name"] for r in role_files.cards(ctx)}
    return [dict(dict(row), name=names.get(row["role_id"], "已删除角色")) for row in rows]


def list_sessions(ctx: Scope, db, host: str | None = None, query: str = "",
                  offset: int = 0, limit: int = 50) -> dict:
    if type(limit) is not int or not 1 <= limit <= 500 or type(offset) is not int or offset < 0:
        raise Error("invalid_page")
    params = [ctx.project]
    where = "s.project=?"
    if host:
        where += " AND s.host=?"
        params.append(scope.host_id(host))
    if query:
        needle = query.strip().lower()
        role_ids = [r["id"] for r in role_files.cards(ctx) if needle in r["name"].lower()]
        matches = ",".join("?" for _ in role_ids) or "NULL"
        where += f""" AND (
            instr(lower(s.host||' '||s.sid||' '||s.created_at||' '||s.last_activity_at),?)
            OR EXISTS (SELECT 1 FROM turns t LEFT JOIN actions a ON t.ident=a.turn
                       WHERE t.session=s.ident AND (instr(lower(t.topic),?) OR a.role_id IN ({matches})))
            OR EXISTS (SELECT 1 FROM tasks w WHERE w.project=s.project AND w.host=s.host AND w.sid=s.sid
                       AND (instr(lower(w.title),?) OR w.role_id IN ({matches})))
            OR EXISTS (SELECT 1 FROM handoffs h WHERE h.project=s.project AND h.source_host=s.host
                       AND h.source_sid=s.sid AND (instr(lower(h.task_title||' '||h.deliverables),?)
                       OR h.from_role IN ({matches}))))"""
        params.extend([needle] + [needle, *role_ids] * 3)
    total = db.execute("SELECT count(*) FROM sessions s WHERE " + where, params).fetchone()[0]
    rows = db.execute(f"""SELECT host,sid,parent_sid,source,created_at,last_activity_at
        FROM sessions s WHERE {where} ORDER BY last_activity_at DESC,ident DESC LIMIT ? OFFSET ?""",
        (*params, limit, offset))
    return {"sessions": [dict(r) for r in rows], "total": total, "offset": offset, "limit": limit}


def show(ctx: Scope, db, sid: str, host: str | None = None) -> dict:
    sk = session_key(ctx, db, sid, host=host)
    sess = db.execute("SELECT host, sid, parent_sid, source, created_at, last_activity_at FROM sessions WHERE ident=?", (sk,)).fetchone()
    turns = [
        dict(r)
        for r in db.execute(
            "SELECT turn, state, topic, outcome, position FROM turns WHERE session=? ORDER BY ident",
            (sk,),
        )
    ]
    known = {t["position"] for t in turns if t["position"] is not None}
    next_free = 1
    order = {}
    for t in turns:
        if t["position"] is None:
            while next_free in known:
                next_free += 1
            order[t["turn"]] = next_free
            next_free += 1
        else:
            order[t["turn"]] = t["position"]
    turns.sort(key=lambda t: order[t["turn"]])
    done = [t for t in turns if t["state"] == "recorded"]
    actions = db.execute(
        """SELECT t.turn, a.role_id, a.action, a.result, a.basis FROM actions a
           JOIN turns t ON a.turn=t.ident WHERE t.session=?
           ORDER BY coalesce(t.position, t.ident), a.rowid""",
        (sk,),
    )
    return {
        **dict(sess),
        "state": "analyzed" if done else "indexed",
        "topic": next((t["topic"] for t in reversed(done) if t["topic"]), ""),
        "outcome": next((t["outcome"] for t in reversed(done) if t["outcome"]), ""),
        "turns": turns,
        "actions": sorted(decorate(ctx, actions), key=lambda a: order[a["turn"]]),
        "links": [
            dict(r)
            for r in db.execute(
                """SELECT t.turn, l.memory_id, l.kind FROM links l JOIN turns t ON l.turn=t.ident
                   WHERE t.session=? ORDER BY t.ident, l.rowid""",
                (sk,),
            )
        ],
    }


def ability_key(ability: str) -> str:
    return hashlib.sha256(ability.encode("utf8")).hexdigest()


def history(ctx: Scope, db, id: str) -> dict:
    card = role_files.show(ctx, id)
    role_id = card["id"]
    rows = db.execute(
        """SELECT s.host, s.sid, t.turn, a.role_id, a.action, a.result, a.basis
           FROM actions a JOIN turns t ON a.turn=t.ident JOIN sessions s ON t.session=s.ident
           WHERE s.project=? AND a.role_id=? ORDER BY t.ident""",
        (ctx.project, role_id),
    )
    abilities = {ability_key(v): v for v in card["abilities"]}
    growth = []
    for r in db.execute(
        """SELECT s.host, s.sid, g.kind, g.ability_key FROM growth g JOIN sessions s
           ON s.ident=g.session WHERE s.project=? AND g.role_id=? ORDER BY g.rowid""",
        (ctx.project, role_id),
    ):
        growth.append({"host": r["host"], "sid": r["sid"], "kind": r["kind"], "ability": abilities.get(r["ability_key"])})
    return {"actions": decorate(ctx, rows), "growth": growth}


def ensure_role(ctx: Scope, db, origin_sid: str | None = None, host: str | None = None,
                parent_sid: str = "", **args) -> dict:
    origin_sid = attach(ctx, db, origin_sid, host, parent_sid)
    card = role_files.ensure(ctx, origin_sid=origin_sid, **args)
    if card["created"]:
        if origin_sid:
            sk = session_key(ctx, db, origin_sid, create=True, host=host)
            db.execute("INSERT OR IGNORE INTO growth VALUES(?, ?, 'born', '')", (sk, card["id"]))
        log_event(ctx, db, "split", card["id"], {"name": card["name"], "origin_sid": origin_sid or ""}, host=host)
    return card


def learn_role(ctx: Scope, db, id: str, ability: str, sid: str | None = None,
               host: str | None = None, parent_sid: str = "") -> dict:
    sid = attach(ctx, db, sid, host, parent_sid)
    card = role_files.show(ctx, id)
    sk = session_key(ctx, db, sid, host=host or ctx.host) if sid else None
    result = role_files.learn(ctx, card["id"], ability)
    if result["changed"] and sk is not None:
        db.execute("INSERT OR IGNORE INTO growth VALUES(?, ?, 'learned', ?)", (sk, card["id"], ability_key(ability)))
    return result


def memory_history(ctx: Scope, db, id: str) -> dict:
    row = memory.managed(ctx, db, id)
    rows = db.execute(
        """SELECT s.host, s.sid, t.turn, l.kind FROM links l JOIN turns t ON t.ident=l.turn
           JOIN sessions s ON s.ident=t.session WHERE memory_id=? AND s.project=? ORDER BY l.rowid""",
        (id, ctx.project),
    )
    return {
        "id": id,
        "status": row["status"],
        "superseded_by": row["superseded_by"],
        "source_host": row["source_host"],
        "source_sid": row["source_sid"],
        "links": [dict(r) for r in rows],
    }


def joint(ctx: Scope, db, roles: list[str]) -> dict:
    wanted = {role_files.show(ctx, r)["id"] for r in roles}
    if not wanted:
        return {"sessions": []}
    placeholders = ",".join("?" for _ in wanted)
    rows = db.execute(
        f"""SELECT s.host, s.sid FROM sessions s JOIN turns t ON t.session=s.ident
            JOIN actions a ON a.turn=t.ident WHERE s.project=? AND a.basis='observed'
            AND a.role_id IN ({placeholders}) GROUP BY s.ident HAVING count(DISTINCT a.role_id)=?
            ORDER BY max(t.ident) DESC""",
        (ctx.project, *wanted, len(wanted)),
    )
    return {"sessions": [r["sid"] for r in rows], "details": [dict(r) for r in rows]}


def revise(ctx: Scope, db, id: str, conclusion: str, conditions: str, sid: str, turn: str,
           host: str | None = None) -> dict:
    row = memory.managed(ctx, db, id)
    memory.check_mutable(ctx, db, id)
    t = pending(ctx, db, sid, turn, host=resolve_host(ctx, db, sid, host))
    if t["state"] == "skipped":
        raise Error("turn_skipped")
    already = db.execute(
        "SELECT 1 FROM links WHERE turn=? AND memory_id=? AND kind='revised'",
        (t["ident"], id),
    ).fetchone()
    if not already:
        if t["state"] == "pending":
            db.execute(
                "INSERT INTO revision_undo VALUES(?,?,?,?)",
                (t["ident"], id, row["conclusion"], row["conditions"]),
            )
        db.execute(
            "UPDATE memories SET conclusion=?, conditions=?, updated_at=? WHERE id=?",
            (memory.required(conclusion), conditions, now_iso(), id),
        )
        memory.reindex(db, id, row["rid"])
        link(ctx, db, t["ident"], id, "revised")
    return {"id": id}


COMMANDS = {
    "role.ensure": ensure_role,
    "role.learn": learn_role,
    "role.reflect": reflect,
    "memory.revise": revise,
    "session.seen": seen,
    "session.list": list_sessions,
    "session.record": record,
    "session.show": show,
    "session.skip": skip,
    "role.history": history,
    "memory.history": memory_history,
    "session.joint": joint,
}
