"""Structured Handoff Packets for clean cross-role / cross-Subagent continuity."""
from __future__ import annotations

import json

import memory
import roles
from scope import Error, Scope, now_iso

VALID_STATUSES = ("pending", "accepted", "done", "cancelled")


def _row_to_dict(row, names: dict[str, str] | None = None) -> dict:
    data = dict(row)
    data["deliverables"] = json.loads(data["deliverables"])
    data["decisions"] = json.loads(data["decisions"])
    data["risks"] = json.loads(data["risks"])
    if names is not None:
        data["from_name"] = names.get(data["from_role"], data["from_role"])
        data["to_name"] = names.get(data["to_role"], data["to_role"])
    return data


def _name_map(ctx: Scope) -> dict[str, str]:
    return {c["id"]: c["name"] for c in roles.cards(ctx)}


def create(
    ctx: Scope,
    db,
    from_role: str,
    to_role: str,
    task_title: str,
    summary: str,
    deliverables: list[str] = (),
    decisions: list[str] = (),
    risks: list[str] = (),
    next_action: str = "",
    source_sid: str = "",
    source_host: str | None = None,
) -> dict:
    src_card = roles.show(ctx, from_role)
    dst_card = roles.show(ctx, to_role)
    title = memory.required(task_title)
    summary_text = memory.required(summary)
    for field_name, val in (("deliverables", deliverables), ("decisions", decisions), ("risks", risks)):
        if not isinstance(val, (list, tuple)) or any(not isinstance(x, str) for x in val):
            raise Error(f"invalid_{field_name}")

    ts = now_iso()
    host = source_host or ctx.host
    cursor = db.execute(
        """INSERT INTO handoffs(
               project, from_role, to_role, task_title, summary,
               deliverables, decisions, risks, next_action, status,
               source_host, source_sid, created_at, completed_at
           ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,NULL)""",
        (
            ctx.project, src_card["id"], dst_card["id"], title, summary_text,
            json.dumps(list(deliverables), ensure_ascii=False),
            json.dumps(list(decisions), ensure_ascii=False),
            json.dumps(list(risks), ensure_ascii=False),
            (next_action or "").strip(),
            "pending", host, source_sid or "", ts,
        ),
    )
    hid = cursor.lastrowid
    row = db.execute("SELECT * FROM handoffs WHERE id=?", (hid,)).fetchone()
    return {"handoff": _row_to_dict(row, _name_map(ctx))}


def show(ctx: Scope, db, id: int) -> dict:
    row = db.execute("SELECT * FROM handoffs WHERE id=? AND project=?", (int(id), ctx.project)).fetchone()
    if not row:
        raise Error("not_found")
    return {"handoff": _row_to_dict(row, _name_map(ctx))}


def listing(
    ctx: Scope,
    db,
    to_role: str | None = None,
    from_role: str | None = None,
    status: str | None = None,
    limit: int = 20,
) -> dict:
    clauses = ["project=?"]
    params: list = [ctx.project]
    if to_role:
        clauses.append("to_role=?")
        params.append(roles.show(ctx, to_role)["id"])
    if from_role:
        clauses.append("from_role=?")
        params.append(roles.show(ctx, from_role)["id"])
    if status:
        if status not in VALID_STATUSES:
            raise Error("invalid_handoff_status")
        clauses.append("status=?")
        params.append(status)
    rows = db.execute(
        f"SELECT * FROM handoffs WHERE {' AND '.join(clauses)} ORDER BY id DESC LIMIT ?",
        (*params, max(1, min(limit, 100))),
    ).fetchall()
    names = _name_map(ctx)
    return {"handoffs": [_row_to_dict(r, names) for r in rows]}


def pending_for(ctx: Scope, db, role_id: str, limit: int = 5) -> list[dict]:
    rows = db.execute(
        """SELECT * FROM handoffs
           WHERE project=? AND to_role=? AND status IN ('pending', 'accepted')
           ORDER BY id DESC LIMIT ?""",
        (ctx.project, role_id, limit),
    ).fetchall()
    names = _name_map(ctx)
    return [_row_to_dict(r, names) for r in rows]


def _set_status(ctx: Scope, db, id: int, new_status: str) -> dict:
    row = db.execute("SELECT * FROM handoffs WHERE id=? AND project=?", (int(id), ctx.project)).fetchone()
    if not row:
        raise Error("not_found")
    if row["status"] == new_status:
        return show(ctx,db,id)
    if row["status"] in ("done","cancelled"):
        raise Error("handoff_closed")
    if new_status in ("done","cancelled") and db.execute(
        "SELECT 1 FROM tasks WHERE project=? AND handoff_id=? AND status NOT IN ('delivered','cancelled')",
        (ctx.project,id)).fetchone():
        raise Error("handoff_in_use")
    completed_at = now_iso() if new_status in ("done", "cancelled") else None
    db.execute(
        "UPDATE handoffs SET status=?, completed_at=COALESCE(?, completed_at) WHERE id=?",
        (new_status, completed_at, int(id)),
    )
    updated = db.execute("SELECT * FROM handoffs WHERE id=?", (int(id),)).fetchone()
    return {"handoff": _row_to_dict(updated, _name_map(ctx))}


def accept(ctx: Scope, db, id: int) -> dict:
    return _set_status(ctx, db, id, "accepted")


def done(ctx: Scope, db, id: int) -> dict:
    return _set_status(ctx, db, id, "done")


def cancel(ctx: Scope, db, id: int) -> dict:
    return _set_status(ctx, db, id, "cancelled")


COMMANDS = {
    "handoff.create": create,
    "handoff.list": listing,
    "handoff.show": show,
    "handoff.accept": accept,
    "handoff.done": done,
    "handoff.cancel": cancel,
}
