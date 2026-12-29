"""Project-scoped work items. A delivery is final; its context can be reused."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

import roles
import scope
from scope import Error


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


STATES = ("pending", "running", "blocked", "paused", "delivered", "failed", "cancelled")
TERMINAL = ("delivered", "cancelled")
CHECKS = ("passed", "failed", "partial", "unverified", "not_required")
FEEDBACK = ("unknown", "positive", "negative")
SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
 id TEXT PRIMARY KEY, project TEXT NOT NULL, context_id TEXT NOT NULL,
 title TEXT NOT NULL, role_id TEXT NOT NULL, status TEXT NOT NULL,
 activity TEXT NOT NULL DEFAULT 'idle', parent_id TEXT REFERENCES tasks(id),
 related_id TEXT REFERENCES tasks(id), handoff_id INTEGER REFERENCES handoffs(id),
 host TEXT NOT NULL, sid TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 outcome TEXT NOT NULL DEFAULT '', next_action TEXT NOT NULL DEFAULT '',
 verification TEXT NOT NULL DEFAULT 'unverified', feedback TEXT NOT NULL DEFAULT 'unknown',
 details TEXT NOT NULL DEFAULT '{}', archived INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS tasks_by_owner ON tasks(project,role_id,status);
CREATE INDEX IF NOT EXISTS tasks_by_parent ON tasks(project,parent_id);
CREATE INDEX IF NOT EXISTS tasks_by_context ON tasks(project,context_id);
CREATE INDEX IF NOT EXISTS tasks_by_inbox ON tasks(project,handoff_id);
CREATE TABLE IF NOT EXISTS executions (
 id TEXT PRIMARY KEY, project TEXT NOT NULL, task_id TEXT NOT NULL REFERENCES tasks(id),
 role_id TEXT NOT NULL, host TEXT NOT NULL, sid TEXT NOT NULL, turn TEXT NOT NULL,
 started_at TEXT NOT NULL, ended_at TEXT, start_host TEXT, start_sid TEXT, start_turn TEXT,
 report TEXT,
 fingerprint TEXT, receipt TEXT, emitted_handoff INTEGER REFERENCES handoffs(id)
);
CREATE UNIQUE INDEX IF NOT EXISTS tasks_one_run ON executions(task_id) WHERE ended_at IS NULL;
CREATE INDEX IF NOT EXISTS executions_session ON executions(project,host,sid,turn,role_id);
CREATE INDEX IF NOT EXISTS executions_handoff ON executions(emitted_handoff);
CREATE TABLE IF NOT EXISTS pending_learning (
 role_id TEXT NOT NULL, ability TEXT NOT NULL, PRIMARY KEY(role_id,ability)
);
"""


def new_id(prefix):
    return prefix + "_" + uuid4().hex


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def strings(items):
    if not isinstance(items, (tuple, list)) or any(not isinstance(i, str) or not i.strip() for i in items):
        raise Error("invalid_text_list")
    return list(items)


def get(ctx, db, task_id):
    row = db.execute("SELECT * FROM tasks WHERE project=? AND id=?", (ctx.project, task_id)).fetchone()
    if not row:
        raise Error("task_not_found")
    item = dict(row)
    item.update(json.loads(item.pop("details")))
    return item


def _require_ready(ctx, db, item):
    for dep in item["dependencies"]:
        if get(ctx, db, dep)["status"] != "delivered":
            raise Error("dependency_not_delivered: " + dep)


def create(
    ctx,
    db,
    role,
    title,
    *,
    parent_id=None,
    related_id=None,
    context_id=None,
    dependencies=(),
    criteria="",
    require_check=False,
    require_review=False,
    route_reason="",
    handoff_id=None,
    host=None,
    sid="",
    kind="work",
):
    rid = roles.show(ctx, role)["id"]
    if not isinstance(title, str) or not title.strip():
        raise Error("missing_title")
    if kind not in ("work", "change", "correction", "redo"):
        raise Error("invalid_task_kind")
    if handoff_id is not None:
        inbound(ctx, db, rid, title, handoff_id)
        if db.execute(
            "SELECT 1 FROM tasks WHERE project=? AND handoff_id=? AND status NOT IN ('cancelled','delivered')",
            (ctx.project, handoff_id),
        ).fetchone():
            raise Error("handoff_already_claimed")
    for ref in [parent_id, related_id]:
        if ref:
            previous = get(ctx, db, ref)
            if ref == parent_id and previous["status"] in TERMINAL:
                raise Error("parent_closed")
            if context_id and context_id != previous["context_id"]:
                raise Error("context_mismatch")
            context_id = previous["context_id"]
    if (
        context_id
        and not db.execute(
            "SELECT 1 FROM tasks WHERE project=? AND context_id=?", (ctx.project, context_id)
        ).fetchone()
    ):
        raise Error("context_not_found")
    dependencies = strings(dependencies)
    for dep in dependencies:
        get(ctx, db, dep)
    ancestor = parent_id
    while ancestor:
        if ancestor in dependencies:
            raise Error("circular_dependency")
        ancestor = get(ctx, db, ancestor)["parent_id"]
    task_id = new_id("task")
    ts = now_iso()
    details = dict(
        dependencies=dependencies,
        criteria=criteria,
        require_check=require_check,
        require_review=require_review,
        reviewed=False,
        deliverables=[],
        remaining=[],
        decisions=[],
        risks=[],
        route_reason=route_reason,
        kind=kind,
        evidence="",
    )
    db.execute(
        """INSERT INTO tasks
        (id,project,context_id,title,role_id,status,parent_id,related_id,handoff_id,host,sid,created_at,updated_at,details)
        VALUES(?,?,?,?,?,'pending',?,?,?,?,?,?,?,?)""",
        (
            task_id,
            ctx.project,
            context_id or new_id("ctx"),
            title.strip(),
            rid,
            parent_id,
            related_id,
            handoff_id,
            host or ctx.host,
            sid,
            ts,
            ts,
            encode(details),
        ),
    )
    return get(ctx, db, task_id)


def start(ctx, db, item, host, sid, turn):
    if item["status"] in TERMINAL:
        raise Error("task_closed")
    _require_ready(ctx, db, item)
    current = db.execute(
        "SELECT id FROM executions WHERE task_id=? AND ended_at IS NULL", (item["id"],)
    ).fetchone()
    ts = now_iso()
    if current:
        run_id = current["id"]
        db.execute("UPDATE executions SET host=?,sid=?,turn=? WHERE id=?", (host, sid, turn, run_id))
    else:
        run_id = new_id("run")
        db.execute(
            """INSERT INTO executions
          (id,project,task_id,role_id,host,sid,turn,started_at,start_host,start_sid,start_turn) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (run_id, ctx.project, item["id"], item["role_id"], host, sid, turn, ts, host, sid, turn),
        )
    db.execute(
        """UPDATE tasks SET status='running',activity='running',host=?,sid=?,updated_at=?,archived=0
                  WHERE id=?""",
        (host, sid, ts, item["id"]),
    )
    return run_id


def stop(ctx, db, host, sid, turn):
    """No heartbeat is not proof of delivery. Never stop work in another session."""
    if not sid:
        return
    db.execute(
        """UPDATE tasks SET activity='unknown'
        WHERE project=? AND host=? AND sid=? AND status='running'
        AND id IN (SELECT task_id FROM executions WHERE ended_at IS NULL AND (?='' OR turn=?))""",
        (ctx.project, host, sid, turn or "", turn or ""),
    )


def validate_delivery(ctx, db, item, status, verification, remaining, evidence):
    if status not in ("delivered", "blocked", "paused", "failed", "cancelled") or verification not in CHECKS:
        raise Error("invalid_status_or_verification")
    if status != "delivered":
        return
    _require_ready(ctx, db, item)
    if remaining or verification == "failed" or (item["require_check"] and verification != "passed"):
        raise Error("unfinished_work: report blocked or failed")
    if item["require_check"] and not evidence.strip():
        raise Error("missing_evidence")
    if item["require_review"] and not item["reviewed"]:
        raise Error("review_required")
    if db.execute(
        "SELECT 1 FROM tasks WHERE parent_id=? AND status NOT IN ('delivered','cancelled')", (item["id"],)
    ).fetchone():
        raise Error("unfinished_children")


def close(
    ctx,
    db,
    item,
    run_id,
    host,
    sid,
    turn,
    status,
    outcome,
    verification,
    evidence,
    deliverables,
    decisions,
    remaining,
    risks,
    next_action,
):
    details = json.loads(db.execute("SELECT details FROM tasks WHERE id=?", (item["id"],)).fetchone()[0])
    details.update(
        deliverables=strings(deliverables),
        decisions=strings(decisions),
        remaining=strings(remaining),
        risks=strings(risks),
        evidence=evidence,
    )
    ts = now_iso()
    db.execute(
        """UPDATE tasks SET status=?,activity='idle',updated_at=?,outcome=?,verification=?,
                  next_action=?,details=?,host=?,sid=? WHERE project=? AND id=?""",
        (status, ts, outcome, verification, next_action, encode(details), host, sid, ctx.project, item["id"]),
    )
    report = dict(
        status=status, outcome=outcome, verification=verification, next_action=next_action, **details
    )
    db.execute(
        "UPDATE executions SET ended_at=?,host=?,sid=?,turn=?,report=? WHERE id=? AND ended_at IS NULL",
        (ts, host, sid, turn, encode(report), run_id),
    )


def choose(ctx, db, rid, title=None, handoff_id=None, task_id=None):
    """Legacy calls can only claim an unambiguous execution."""
    if task_id:
        item = get(ctx, db, task_id)
        if item["role_id"] != rid or (handoff_id is not None and item["handoff_id"] != handoff_id):
            raise Error("task_mismatch")
        return item
    rows = db.execute(
        """SELECT id,title,handoff_id FROM tasks
                       WHERE project=? AND role_id=? AND status='running'""",
        (ctx.project, rid),
    ).fetchall()
    if handoff_id is not None:
        rows = [r for r in rows if r["handoff_id"] == handoff_id]
    if title and handoff_id is None:
        rows = [r for r in rows if r["title"] == title]
    if len(rows) > 1:
        raise Error("ambiguous_task: " + ", ".join(r["id"] for r in rows))
    return get(ctx, db, rows[0]["id"]) if rows else None


def inbound(ctx, db, rid, title, explicit=None, *, finishing=False):
    if explicit is not None:
        import handoffs

        row = handoffs.show(ctx, db, explicit)["handoff"]
        if row["to_role"] != rid or row["status"] not in ("accepted", "pending"):
            raise Error("invalid_handoff_target_or_state")
        return row
    states = "('accepted')" if finishing and rid != roles.MASTER else "('pending','accepted')"
    rows = db.execute(
        f"""SELECT id,task_title FROM handoffs h
        WHERE project=? AND to_role=? AND status IN {states} AND NOT EXISTS
        (SELECT 1 FROM tasks WHERE handoff_id=h.id AND status NOT IN ('delivered','cancelled'))""",
        (ctx.project, rid),
    ).fetchall()
    exact = [r for r in rows if r["task_title"] == title]
    rows = exact or rows
    if len(rows) > 1:
        raise Error("ambiguous_handoff: " + ", ".join(str(r["id"]) for r in rows))
    if rows:
        return inbound(ctx, db, rid, title, rows[0]["id"])
    return None


def from_handoff(db, ctx, handoff_id):
    if handoff_id is not None:
        row = db.execute(
            "SELECT task_id FROM executions WHERE emitted_handoff=? AND project=?", (handoff_id, ctx.project)
        ).fetchone()
        return row[0] if row else None


def update(
    ctx,
    db,
    task_id,
    *,
    feedback=None,
    role=None,
    criteria=None,
    approve=False,
    archived=None,
    status=None,
    reason="",
):
    item = get(ctx, db, task_id)
    details = json.loads(db.execute("SELECT details FROM tasks WHERE id=?", (task_id,)).fetchone()[0])
    if feedback is not None and feedback not in FEEDBACK:
        raise Error("invalid_feedback")
    if (role or criteria is not None or approve or status) and item["status"] in TERMINAL:
        raise Error("task_closed")
    if role and item["status"] == "running":
        raise Error("pause_before_reassigning")
    rid = roles.show(ctx, role)["id"] if role else item["role_id"]
    if rid != item["role_id"] and item["handoff_id"]:
        db.execute(
            "UPDATE handoffs SET to_role=? WHERE id=? AND project=? AND status IN ('pending','accepted')",
            (rid, item["handoff_id"], ctx.project),
        )
    if criteria is not None:
        details.update(criteria=criteria, reviewed=False)
    if approve:
        details.update(reviewed=True)
    if status:
        if status not in ("paused", "cancelled"):
            raise Error("use_brief_or_finish")
        run = db.execute(
            "SELECT id FROM executions WHERE task_id=? AND ended_at IS NULL", (task_id,)
        ).fetchone()
        db.execute(
            "UPDATE executions SET ended_at=?,report=? WHERE task_id=? AND ended_at IS NULL",
            (now_iso(), encode(dict(status=status, outcome=reason)), task_id),
        )
        db.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))
        if status == "cancelled" and item["handoff_id"]:
            import handoffs

            handoffs.cancel(ctx, db, item["handoff_id"])
        import sessions

        sessions.log_event(
            ctx,
            db,
            "abort",
            item["role_id"],
            dict(
                task_id=task_id,
                reason=reason,
                status=status,
                sid=item["sid"],
                execution_id=run[0] if run else None,
                route_reason=item["route_reason"],
            ),
            host=item["host"],
        )
    db.execute(
        """UPDATE tasks SET role_id=?,details=?,feedback=?,archived=?,status=?,activity=?,
                  updated_at=?,next_action=? WHERE id=?""",
        (
            rid,
            encode(details),
            feedback or item["feedback"],
            item["archived"] if archived is None else int(archived),
            status or item["status"],
            "idle" if status else item["activity"],
            now_iso(),
            reason or item["next_action"],
            task_id,
        ),
    )
    return get(ctx, db, task_id)


def list_tasks(
    ctx,
    db,
    role=None,
    limit=100,
    offset=0,
    *,
    task_id=None,
    context_id=None,
    archived=None,
    prioritize_open=False,
):
    where, params = ["t.project=?"], [ctx.project]
    for col, val in [
        ("role_id", roles.show(ctx, role)["id"] if role else None),
        ("id", task_id),
        ("context_id", context_id),
        ("archived", archived),
    ]:
        if val is not None:
            where.append(f"t.{col}=?")
            params.append(val)
    filt = " AND ".join(where)
    total = db.execute("SELECT count(*) FROM tasks t WHERE " + filt, params).fetchone()[0]
    order = "t.updated_at DESC,t.rowid DESC"
    if prioritize_open:
        order = "(t.status IN ('delivered','cancelled')), " + order
    rows = db.execute(
        """SELECT t.*, e.id AS execution_id FROM tasks t LEFT JOIN executions e
        ON e.task_id=t.id AND e.ended_at IS NULL WHERE """
        + filt
        + " ORDER BY "
        + order
        + " LIMIT ? OFFSET ?",
        (*params, max(1, int(limit)), max(0, int(offset))),
    )
    names = {r["id"]: r["name"] for r in roles.cards(ctx)}
    timeout = scope.load_config(ctx).get("spotlight_timeout_minutes", 30)
    result = []
    for row in rows:
        entry = dict(row)
        entry.update(json.loads(entry.pop("details")))
        entry["role_name"] = names.get(row["role_id"], row["role_id"])
        if timeout and entry["activity"] == "running":
            ts = datetime.fromisoformat(row["updated_at"].replace("Z", "+00:00"))
            if (datetime.now(timezone.utc) - ts).total_seconds() > timeout * 60:
                entry["activity"] = "unknown"
        result.append(entry)
    return {"tasks": result, "total": total}


def show(ctx, db, task_id):
    data = list_tasks(ctx, db, task_id=task_id)
    if not data["tasks"]:
        raise Error("task_not_found")
    item = data["tasks"][0]
    item["executions"] = [
        dict(row)
        for row in db.execute(
            """SELECT id,role_id,host,sid,turn,
        report,start_host,start_sid,start_turn,started_at,ended_at,emitted_handoff FROM executions WHERE task_id=? ORDER BY rowid""",
            (task_id,),
        )
    ]
    for run in item["executions"]:
        run.update(json.loads(run.pop("report") or "{}"))
    return item


def resume(ctx, db, role=None, task_id=None, context_id=None):
    data = list_tasks(
        ctx,
        db,
        role,
        task_id=task_id,
        context_id=context_id,
        archived=None if task_id else False,
        limit=50,
        prioritize_open=True,
    )
    if task_id and not data["tasks"]:
        raise Error("task_not_found")
    groups = {"open": [], "blocked": [], "delivered": [], "cancelled": []}
    for item in data["tasks"]:
        status = item["status"]
        group = status if status in groups else "blocked" if status == "failed" else "open"
        groups[group].append(item)
    query = "SELECT h.* FROM handoffs h WHERE h.project=? AND h.status IN ('pending','accepted')"
    params = [ctx.project]
    if role:
        query += " AND h.to_role=?"
        params.append(roles.show(ctx, role)["id"])
    if task_id or context_id:
        query += """ AND EXISTS (SELECT 1 FROM tasks t LEFT JOIN executions e ON e.task_id=t.id
                     WHERE t.project=h.project AND (? IS NULL OR t.id=?) AND (? IS NULL OR t.context_id=?)
                     AND h.id IN (t.handoff_id,e.emitted_handoff))"""
        params.extend([task_id, task_id, context_id, context_id])
    inbox = [dict(h) for h in db.execute(query + " ORDER BY h.id DESC LIMIT 20", params)]
    data.update(
        groups=groups, handoffs=inbox, suggested=next(iter(groups["open"] or groups["blocked"]), None)
    )
    return data


COMMANDS = {
    "task.create": create,
    "task.show": show,
    "task.list": list_tasks,
    "task.update": update,
    "workflow.resume": resume,
}
