"""Summaries and provenance. Raw host messages never enter these tables."""
import hashlib
import memory
import roles as role_files
from scope import Error


def session_key(ctx, db, sid, create=False):
    memory.required(sid)
    if create:
        db.execute("INSERT OR IGNORE INTO sessions(project,sid) VALUES(?,?)", (ctx.project, sid))
    row = db.execute("SELECT ident FROM sessions WHERE project=? AND sid=?", (ctx.project, sid)).fetchone()
    if not row:
        raise Error("not_found")
    return row[0]


def seen(ctx, db, sid):
    sk = session_key(ctx, db, sid, True)
    analyzed = db.execute("SELECT 1 FROM turns WHERE session=? AND state='recorded' LIMIT 1", (sk,)).fetchone()
    return {"sid": sid, "state": "analyzed" if analyzed else "indexed"}


def pending(ctx, db, sid, turn):
    memory.required(turn)
    sk = session_key(ctx, db, sid, True)
    db.execute("INSERT OR IGNORE INTO turns(session,turn,state) VALUES(?,?,'pending')", (sk, turn))
    return db.execute("SELECT * FROM turns WHERE session=? AND turn=?", (sk, turn)).fetchone()


def skip(ctx, db, sid, turn):
    row = pending(ctx, db, sid, turn)
    if row["state"] == "recorded":
        raise Error("already_recorded")
    tid = row["ident"]
    for revision in db.execute("SELECT * FROM revision_undo WHERE turn=?", (tid,)).fetchall():
        mid = revision["memory_id"]
        later = db.execute("""SELECT next.turn FROM links original JOIN links next
            ON next.memory_id=original.memory_id AND next.kind='revised' AND next.rowid>original.rowid
            WHERE original.turn=? AND original.memory_id=? AND original.kind='revised'
            ORDER BY next.rowid LIMIT 1""", (tid, mid)).fetchone()
        before = (revision["old_conclusion"], revision["old_conditions"])
        if later:
            # A newer edit remains in force. If still tentative, transfer the original baseline.
            db.execute("UPDATE revision_undo SET old_conclusion=?,old_conditions=? WHERE turn=? AND memory_id=?",
                       (*before, later["turn"], mid))
        else:
            db.execute("UPDATE memories SET conclusion=?,conditions=? WHERE id=?", (*before, mid))
            memory.reindex(db, mid)
        db.execute("DELETE FROM links WHERE turn=? AND memory_id=? AND kind='revised'", (tid, mid))
    db.execute("DELETE FROM revision_undo WHERE turn=?", (tid,))
    db.execute("UPDATE turns SET state='skipped' WHERE ident=?", (tid,))
    return {"skipped": True}


def link(ctx, db, tid, mid, kind):
    memory.managed(ctx, db, mid)
    db.execute("INSERT OR IGNORE INTO links VALUES(?,?,?)", (tid, mid, kind))
    if kind not in ("formed", "verified", "used", "revised"):
        raise Error("invalid_link_kind")


def record(ctx, db, sid, turn, report):
    current = pending(ctx, db, sid, turn)
    tid = current["ident"]
    position = report.get("turn_order")
    if position is not None and type(position) is not int:
        raise Error("invalid_turn_order")
    if current["state"] == "recorded" and current["position"] is None and position is not None:
        db.execute("UPDATE turns SET position=? WHERE ident=?", (position, tid))
    if current["state"] != "pending":
        return {"applied": False, "memory_ids": []}
    db.execute("UPDATE turns SET topic=?,outcome=?,position=?,state='recorded' WHERE ident=?",
               (report.get("topic", ""), report.get("outcome", ""), position, tid))
    for action in report.get("actions", []):
        role_files.show(ctx, action["role_id"])
        db.execute("INSERT INTO actions VALUES(?,?,?,?,?)", (tid, action["role_id"],
                   memory.required(action["action"]), action["result"], action["basis"]))
    ids = []
    for entry in report.get("new_memories", []):
        mid = memory.put(ctx, db, **entry)["id"]
        link(ctx, db, tid, mid, "formed")
        ids.append(mid)
    for decision in report.get("decisions", []):
        mid = record_decision(ctx, db, decision)
        link(ctx, db, tid, mid, "formed")
        ids.append(mid)
    for entry in report.get("links", []):
        link(ctx, db, tid, entry["memory_id"], entry["kind"])
    db.execute("DELETE FROM revision_undo WHERE turn=?", (tid,))
    return {"applied": True, "memory_ids": ids}


def record_decision(ctx, db, decision):
    subject, stance, choice, reason, conditions = (
        memory.required(decision[field]) for field in ("subject", "stance", "choice", "reason", "conditions"))
    key = "decision:" + memory.required(decision["key"])
    text = f"{subject}\n我原先的意见：{stance}\n最终选择：{choice}\n理由：{reason}"
    mid = memory.put(ctx, db, decision["owner"], text, key, conditions=conditions,
                     tags=["立场与让步", subject], visibility="private")["id"]
    if memory.managed(ctx, db, mid)["visibility"] != "private":
        raise Error("decision_key_conflict")
    db.execute("INSERT OR IGNORE INTO decisions VALUES(?)", (mid,))
    return mid


def reflect(ctx, db, id, trait, sources, generalize=False):
    card = role_files.show(ctx, id)
    trait = role_files.validate_personality(trait)
    if "\n" in trait or not isinstance(sources, list) or not sources:
        raise Error("reflection_requires_sources")
    for mid in set(sources):
        row = memory.managed(ctx, db, mid)
        decision = db.execute("SELECT 1 FROM decisions WHERE memory_id=?", (mid,)).fetchone()
        if row["owner"] != id or row["project"] != ctx.project or not decision:
            raise Error("not_a_personal_decision")
    if ctx.global_roles and generalize is not True:
        return {"applied": False, "scope": "project_memory"}
    key = role_files.trait_key(id, trait)
    db.executemany("INSERT OR IGNORE INTO trait_sources VALUES(?,?)", [(key, mid) for mid in set(sources)])
    db.commit()  # A retry can finish a card write that was interrupted after provenance was saved.
    role_files.add_trait(card, trait, key)
    return {"applied": True}


def show(ctx, db, sid):
    sk = session_key(ctx, db, sid)
    turns = [dict(r) for r in db.execute("""SELECT turn,state,topic,outcome,position FROM turns
        WHERE session=? ORDER BY ident""", (sk,))]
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
    actions = db.execute("""SELECT t.turn,a.role_id,a.action,a.result,a.basis FROM actions a
        JOIN turns t ON a.turn=t.ident WHERE t.session=? ORDER BY coalesce(t.position,t.ident),a.rowid""", (sk,))
    return dict(sid=sid, state="analyzed" if done else "indexed",
                topic=next((t["topic"] for t in reversed(done) if t["topic"]), ""),
                outcome=next((t["outcome"] for t in reversed(done) if t["outcome"]), ""),
                turns=turns, actions=sorted(decorate(ctx, actions), key=lambda a: order[a['turn']]),
                links=[dict(r) for r in db.execute(
                    """SELECT t.turn,l.memory_id,l.kind FROM links l JOIN turns t ON l.turn=t.ident
                       WHERE t.session=? ORDER BY t.ident,l.rowid""", (sk,))])


def decorate(ctx, rows):
    names = {r["id"]: r["name"] for r in role_files.cards(ctx)}
    return [dict(dict(row), name=names.get(row["role_id"], "已删除角色")) for row in rows]


def history(ctx, db, id):
    rows = db.execute("""SELECT s.sid,t.turn,a.role_id,a.action,a.result,a.basis FROM actions a
        JOIN turns t ON a.turn=t.ident JOIN sessions s ON t.session=s.ident
        WHERE s.project=? AND a.role_id=? ORDER BY t.ident""", (ctx.project, id))
    actions = decorate(ctx, rows)
    abilities = {}
    for card in role_files.cards(ctx):
        if card["id"] == id:
            abilities = {ability_key(v): v for v in card["abilities"]}
    growth = []
    for r in db.execute("""SELECT s.sid,g.kind,g.ability_key FROM growth g JOIN sessions s
            ON s.ident=g.session WHERE s.project=? AND g.role_id=? ORDER BY g.rowid""", (ctx.project,id)):
        growth.append({"sid": r["sid"], "kind": r["kind"], "ability": abilities.get(r["ability_key"])})
    return {"actions": actions, "growth": growth}


def ability_key(ability):
    return hashlib.sha256(ability.encode()).hexdigest()


def ensure_role(ctx, db, origin_sid=None, **args):
    card = role_files.ensure(ctx, origin_sid=origin_sid, **args)
    if card["created"] and origin_sid:
        sk = session_key(ctx, db, origin_sid, True)
        db.execute("INSERT INTO growth VALUES(?,?,'born','')", (sk,card["id"]))
    return card


def learn_role(ctx, db, id, ability, sid=None):
    sk = session_key(ctx, db, sid, True) if sid is not None else None
    result = role_files.learn(ctx, id, ability)
    if result["changed"] and sk is not None:
        db.execute("INSERT OR IGNORE INTO growth VALUES(?,?,'learned',?)", (sk,id,ability_key(ability)))
    return result


def memory_history(ctx, db, id):
    memory.managed(ctx, db, id)
    rows = db.execute("""SELECT s.sid,t.turn,l.kind FROM links l JOIN turns t ON t.ident=l.turn
        JOIN sessions s ON s.ident=t.session WHERE memory_id=? AND s.project=? ORDER BY l.rowid""",
        (id, ctx.project))
    return {"links": [dict(r) for r in rows]}


def joint(ctx, db, roles):
    wanted = set(roles)
    if not wanted:
        return {"sessions": []}
    placeholders = ",".join("?" for _ in wanted)
    rows = db.execute(f"""SELECT s.sid FROM sessions s JOIN turns t ON t.session=s.ident
        JOIN actions a ON a.turn=t.ident WHERE s.project=? AND a.basis='observed'
        AND a.role_id IN ({placeholders}) GROUP BY s.ident HAVING count(DISTINCT a.role_id)=?
        ORDER BY max(t.ident) DESC""", (ctx.project, *wanted, len(wanted)))
    return {"sessions": [r[0] for r in rows]}


def revise(ctx, db, id, conclusion, conditions, sid, turn):
    row = memory.managed(ctx, db, id)
    t = pending(ctx, db, sid, turn)
    if t["state"] == "skipped":
        raise Error("turn_skipped")
    already = db.execute("SELECT 1 FROM links WHERE turn=? AND memory_id=? AND kind='revised'",
                         (t["ident"], id)).fetchone()
    if not already:
        if t["state"] == "pending":
            db.execute("INSERT INTO revision_undo VALUES(?,?,?,?)",
                       (t["ident"], id, row["conclusion"], row["conditions"]))
        db.execute("UPDATE memories SET conclusion=?,conditions=? WHERE id=?",
                   (memory.required(conclusion), conditions, id))
        memory.reindex(db, id, row["rid"])
        link(ctx, db, t["ident"], id, "revised")
    return {"id": id}


COMMANDS = {"role.ensure": ensure_role, "role.learn": learn_role, "role.reflect": reflect, "memory.revise": revise,
            "session.seen": seen, "session.record": record, "session.show": show,
            "session.skip": skip, "role.history": history, "memory.history": memory_history,
            "session.joint": joint}
