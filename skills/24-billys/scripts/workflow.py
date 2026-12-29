"""High-level Billy v3 workflow engine: route, token-budgeted Subagent brief, atomic finish, and dashboard."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import uuid4

import handoffs
import memory
import role_skills
import roles
import scope
import sessions
import tasks


def route(ctx, db, task, **options):
    import routing

    return routing.route(ctx, db, task, **options)


def skipped(ctx, db, sid, host, turn):
    return bool(
        sid
        and turn
        and db.execute(
            """SELECT 1 FROM sessions s JOIN turns t ON s.ident=t.session
        WHERE s.project=? AND s.host=? AND s.sid=? AND t.turn=? AND state='skipped'""",
            (ctx.project, host, sid, turn),
        ).fetchone()
    )


def _approx_tokens(text: str) -> int:
    """Fast cross-language token estimator (~1 token per 1.8 CJK chars or 4 ASCII chars)."""
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return max(1, int(cjk / 1.5 + other / 3.8))


def brief(
    ctx: scope.Scope,
    db,
    role: str,
    task: str,
    handoff_id: int | None = None,
    budget_tokens: int | None = None,
    task_id=None,
    sid="",
    turn="",
    host=None,
    parent_sid="",
    mode="isolated",
    **options,
) -> dict:
    """Assemble a clean, token-budgeted Subagent Briefing Packet with strict context isolation."""
    card = roles.show(ctx, role)
    role_id = card["id"]
    task = memory.required(task)
    cfg = scope.load_config(ctx)
    budget = int(budget_tokens if budget_tokens is not None else cfg.get("brief_budget_tokens", 2500))
    style = cfg.get("style", "balanced")

    host = scope.host_id(host or ctx.host)
    source = "explicit" if sid else "environment"
    sid = sid or scope.detect_sid(host)
    if skipped(ctx, db, sid, host, turn):
        return {"skipped": True, "brief_markdown": ""}
    if mode not in ("light", "continue", "isolated", "direct"):
        raise scope.Error("invalid_execution_mode")
    if task_id:
        item = tasks.choose(ctx, db, role_id, task, handoff_id, task_id)
        if options and any(value for value in options.values()):
            raise scope.Error("update_existing_task_separately")
        handoff_id = item["handoff_id"]
        active_handoff = tasks.inbound(ctx, db, role_id, task, handoff_id) if handoff_id else None
    else:
        scoped = any(options.get(k) for k in ("related_id", "parent_id", "context_id"))
        active_handoff = (
            None if scoped and handoff_id is None else tasks.inbound(ctx, db, role_id, task, handoff_id)
        )
        handoff_id = active_handoff["id"] if active_handoff else None
        if not options.get("related_id") and not options.get("parent_id"):
            options["related_id"] = tasks.from_handoff(db, ctx, handoff_id)
        item = tasks.create(ctx, db, role_id, task, handoff_id=handoff_id, host=host, sid=sid, **options)
    task_id = item["id"]
    if not sid and item["host"] == host and item["status"] == "running":
        sid, source = item["sid"], "execution"
    sid = sessions.attach(ctx, db, sid=sid, host=host, parent_sid=parent_sid, source=source)
    execution_id = tasks.start(ctx, db, item, host, sid, turn)
    if active_handoff and active_handoff["status"] == "pending":
        active_handoff = handoffs.accept(ctx, db, handoff_id)["handoff"]

    from cli_text import labels

    tr = labels(cfg.get("lang"), task + card["name"])

    def line(key, value):
        return "- " + tr[key] + tr["sep"] + value

    role_lines = [f"# {tr['brief']} · {card['name']} ({role_id})", line("task", task)]
    if card["scope_dont"]:
        role_lines.append(line("avoid", card["scope_dont"]))
    if item["criteria"]:
        role_lines.append(line("criteria", item["criteria"]))
    if item["require_check"]:
        role_lines.append(tr["check"])
    if item["require_review"]:
        role_lines.append(tr["review"])
    mandatory = "\n".join(role_lines)
    if active_handoff:
        h = active_handoff
        role_lines.append(f"## {tr['handoff']} (#{h['id']} {tr['origin']} {h['from_name']})")
        for key, field in (
            ("subject", "task_title"),
            ("summary", "summary"),
            ("files", "deliverables"),
            ("decisions", "decisions"),
            ("risks", "risks"),
            ("next", "next_action"),
        ):
            value = h[field]
            if value:
                role_lines.append(line(key, ", ".join(value) if isinstance(value, list) else value))
    if item["related_id"]:
        previous = tasks.get(ctx, db, item["related_id"])
        role_lines.append(line("previous", previous["title"] + " — " + previous["outcome"]))
        role_lines.extend(line("files", x) for x in previous["deliverables"])
        role_lines.extend(line("decisions", x) for x in previous["decisions"])
    if item["outcome"]:
        role_lines.extend([item["outcome"], *item["remaining"], item["next_action"]])
    if mode == "isolated":
        for key, value in (
            ("scope", card["scope_do"]),
            ("style", style),
            ("background", card["background"]),
            ("preferences", card["personality"]),
            ("methods", ", ".join(card["abilities"][:8])),
        ):
            if value:
                role_lines.append(line(key, value))
        if card["skills"]:
            role_lines.append("## " + tr["skills"])
            for skill in card["skills"]:
                desc = f" — {skill['description']}" if skill.get("description") else ""
                role_lines.append(f"- `{skill['name']}` · `{skill['entry']}`{desc}")
    contract = tr["exit"]
    footer = f"## {contract}\nTask {task_id} · {execution_id}\n" + (
        f'billy finish {role_id} --execution-id {execution_id} --task "..." --outcome "..."'
    )
    # Reserve the exit contract and keep memory lines indivisible.
    header = "\n".join(role_lines)
    markdown = header + "\n\n" + footer + "\n"
    clipped = _approx_tokens(markdown) > budget
    if clipped:
        lo, hi = 0, len(header)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if _approx_tokens(header[:mid] + "…\n\n" + footer + "\n") <= budget:
                lo = mid
            else:
                hi = mid - 1
        if lo < len(mandatory):
            raise scope.Error("budget_too_small_for_scope")
        markdown = header[:lo] + "…\n\n" + footer + "\n"
    if _approx_tokens(markdown) > budget:
        raise scope.Error("budget_too_small_for_contract")
    items = [] if clipped else memory.recall(ctx, db, reader=role_id, query=task, task_id=task_id)
    injected = []
    sections = {}
    for m in items:
        private = m["owner"] == role_id and m["visibility"] == "private"
        heading = tr["private" if private else "shared"]
        if len(sections.get(heading, [])) >= (8 if private else 6):
            continue
        line = f"- [{m['id']}|P{m['importance']}|{m['category']}] {m['conclusion']}"
        if m["conditions"]:
            line += " (" + m["conditions"] + ")"
        block = ("" if heading in sections else "## " + heading + "\n") + line + "\n"
        if _approx_tokens(markdown + block) > budget:
            continue
        sections.setdefault(heading, []).append(line)
        injected.append(m["id"])
        markdown = markdown[: -len(footer) - 1] + block + footer + "\n"
    if sections:
        content = "".join("## " + name + "\n" + "\n".join(lines) + "\n" for name, lines in sections.items())
        markdown = header + "\n\n" + content + footer + "\n"
    memory.record_recall(ctx, db, role_id, task_id, items, injected)
    est_tokens = _approx_tokens(markdown)
    result = dict(
        task=task,
        task_id=task_id,
        execution_id=execution_id,
        context_id=item["context_id"],
        handoff_id=handoff_id,
        estimated_tokens=est_tokens,
        budget_tokens=budget,
        mode=mode,
        sid=sid,
        route_reason=item["route_reason"],
        truncated=clipped,
    )
    sessions.log_event(ctx, db, "brief", role_id, result, host=host)
    return dict(
        result,
        role={"id": role_id, "name": card["name"], "model_hint": card["model_hint"]},
        memory_ids=injected,
        brief_markdown=markdown,
    )


def finish(
    ctx: scope.Scope,
    db,
    role: str,
    task: str,
    outcome: str,
    to_role: str | None = None,
    deliverables: list[str] = (),
    decisions_summary: list[str] = (),
    risks: list[str] = (),
    next_action: str = "",
    remember: list[dict | str] = (),
    remember_shared: list[dict | str] = (),
    decisions: list[dict] = (),
    abilities_learned: list[str] = (),
    complete_handoff_id: int | None = None,
    sid: str = "",
    turn: str = "",
    host: str | None = None,
    task_id=None,
    execution_id=None,
    parent_sid="",
    status="delivered",
    verification="unverified",
    evidence="",
    remaining=(),
    related_id=None,
    context_id=None,
) -> dict:
    """Atomic one-shot exit: close incoming handoff, emit next handoff, persist summary memories & provenance."""
    card = roles.show(ctx, role)
    role_id = card["id"]
    resolved_host = scope.host_id(host or ctx.host)
    source = "explicit" if sid else "environment"
    sid = (sid or "").strip() or scope.detect_sid(resolved_host)
    if skipped(ctx, db, sid, resolved_host, turn):
        return {"finished": False, "skipped": True, "saved_memory_ids": [], "created_handoff": None}
    task = memory.required(task)
    outcome = memory.required(outcome)
    for ability in tasks.strings(abilities_learned):
        if ability.splitlines() != [ability]:
            raise scope.Error("invalid_ability")
    # Never keep a copy of user notes in the retry key.
    payload = [
        role_id,
        task,
        outcome,
        to_role,
        deliverables,
        decisions_summary,
        risks,
        next_action,
        remember,
        remember_shared,
        decisions,
        abilities_learned,
        complete_handoff_id,
        status,
        verification,
        evidence,
        remaining,
        related_id,
        context_id,
    ]
    fingerprint = hashlib.sha256(tasks.encode(payload).encode()).hexdigest()
    previous = None
    if execution_id:
        previous = db.execute(
            "SELECT * FROM executions WHERE project=? AND id=? AND role_id=?",
            (ctx.project, execution_id, role_id),
        ).fetchone()
        if not previous or (task_id and previous["task_id"] != task_id):
            raise scope.Error("execution_mismatch")
        task_id = previous["task_id"]
    elif task_id:
        previous = db.execute(
            """SELECT * FROM executions WHERE project=? AND role_id=? AND task_id=?
           ORDER BY rowid DESC LIMIT 1""",
            (ctx.project, role_id, task_id),
        ).fetchone()
    elif sid and turn:
        previous = db.execute(
            """SELECT e.* FROM executions e JOIN tasks t ON e.task_id=t.id
            WHERE e.project=? AND e.role_id=? AND e.host=? AND e.sid=? AND e.turn=? AND t.title=?
            AND e.receipt IS NOT NULL ORDER BY e.rowid DESC LIMIT 1""",
            (ctx.project, role_id, resolved_host, sid, turn, task),
        ).fetchone()
    if previous and previous["ended_at"]:
        if previous["fingerprint"] != fingerprint or not previous["receipt"]:
            raise scope.Error("execution_already_ended")
        return json.loads(previous["receipt"])
    item = tasks.choose(ctx, db, role_id, task, complete_handoff_id, task_id)
    if item and (
        context_id and context_id != item["context_id"] or related_id and related_id != item["related_id"]
    ):
        raise scope.Error("task_mismatch")
    if item:
        if item["status"] != "running":
            raise scope.Error("start_task_with_brief")
        active = db.execute(
            "SELECT * FROM executions WHERE task_id=? AND ended_at IS NULL", (item["id"],)
        ).fetchone()
        if not active:
            raise scope.Error("missing_execution")
        execution_id = active["id"]
        if not sid and active["host"] == resolved_host:
            source = "execution"
            sid = active["sid"]
        if not turn and sid == active["sid"] and active["host"] == resolved_host:
            turn = active["turn"]
        if skipped(ctx, db, active["sid"], active["host"], active["turn"]) or skipped(
            ctx, db, sid, resolved_host, turn
        ):
            return {"finished": False, "skipped": True, "saved_memory_ids": [], "created_handoff": None}
        complete_handoff_id = item["handoff_id"]
    else:
        incoming = None
        if complete_handoff_id is not None or not (context_id or related_id):
            incoming = tasks.inbound(ctx, db, role_id, task, complete_handoff_id, finishing=True)
        complete_handoff_id = incoming["id"] if incoming else None
        item = tasks.create(
            ctx,
            db,
            role_id,
            task,
            host=resolved_host,
            sid=sid,
            context_id=context_id,
            related_id=related_id or tasks.from_handoff(db, ctx, complete_handoff_id),
            handoff_id=complete_handoff_id,
        )
        execution_id = tasks.start(ctx, db, item, resolved_host, sid, turn)
    task_id = item["id"]
    tasks.validate_delivery(ctx, db, item, status, verification, remaining, evidence)
    sid = sessions.attach(ctx, db, sid=sid, host=resolved_host, parent_sid=parent_sid, source=source)
    tasks.close(
        ctx,
        db,
        item,
        execution_id,
        resolved_host,
        sid,
        turn,
        status,
        outcome,
        verification,
        evidence,
        deliverables,
        decisions_summary,
        remaining,
        risks,
        next_action,
    )
    closed_handoff = None
    closed_handoff_ids = []
    if complete_handoff_id is not None and status in ("delivered", "cancelled"):
        tasks.inbound(ctx, db, role_id, task, complete_handoff_id)
        change = handoffs.done if status == "delivered" else handoffs.cancel
        closed_handoff = change(ctx, db, complete_handoff_id)["handoff"]
        closed_handoff_ids.append(complete_handoff_id)

    # 2. Emit outgoing handoff (defaults to Billy if deliverables/risks/next_action exist or to_role specified)
    created_handoff = None
    if to_role or (
        status == "delivered" and (deliverables or risks or next_action) and role_id != roles.MASTER
    ):
        target = to_role or roles.MASTER
        created_handoff = handoffs.create(
            ctx,
            db,
            from_role=role_id,
            to_role=target,
            task_title=task,
            summary=outcome,
            deliverables=list(deliverables),
            decisions=list(decisions_summary),
            risks=list(risks),
            next_action=next_action,
            source_sid=sid,
            source_host=resolved_host,
        )["handoff"]

    # 3. Persist private and shared summary memories
    saved_memory_ids = []

    def _save_entry(raw_entry, default_visibility: str):
        if isinstance(raw_entry, str):
            entry = {"conclusion": raw_entry}
        elif isinstance(raw_entry, dict):
            entry = dict(raw_entry)
        else:
            raise scope.Error("invalid_memory_entry")
        res = memory.put(
            ctx,
            db,
            owner=role_id,
            conclusion=entry["conclusion"],
            key=entry.get("key"),
            conditions=entry.get("conditions", ""),
            tags=entry.get("tags", []),
            visibility=entry.get("visibility", default_visibility),
            category=entry.get("category", "fact"),
            portability=entry.get("portability", "project"),
            importance=entry.get("importance", 3),
            source_sid=sid,
            source_host=resolved_host,
            supersedes=entry.get("supersedes"),
            scope=entry.get("scope"),
            expires_at=entry.get("expires_at"),
            task_id=task_id,
        )
        saved_memory_ids.append(res["id"])
        return res["id"]

    for note in remember:
        _save_entry(note, "private")
    for note in remember_shared:
        _save_entry(note, "public")

    for dec in decisions:
        d = dict(dec)
        d.setdefault("owner", role_id)
        d.setdefault("key", uuid4().hex[:12])
        mid = sessions.record_decision(ctx, db, d, source_sid=sid, source_host=resolved_host)
        saved_memory_ids.append(mid)

    # Transactional outbox. Materialize only *after* SQLite commits; recover on next entry.
    learned = []
    for ab in abilities_learned:
        ab = ab.strip()
        if ab in card["abilities"] or ab in learned:
            continue
        db.execute("INSERT OR IGNORE INTO pending_learning VALUES(?,?)", (role_id, ab))
        if sid:
            sk = sessions.session_key(ctx, db, sid, create=True, host=resolved_host)
            db.execute(
                "INSERT OR IGNORE INTO growth VALUES(?,?,'learned',?)",
                (sk, role_id, sessions.ability_key(ab)),
            )
        learned.append(ab)

    # 5. Record real session/turn trace when host session id is available
    recorded_session = False
    if sid:
        turn_id = turn or ("t_" + uuid4().hex[:8])
        turn_row = sessions.pending(ctx, db, sid, turn_id, host=resolved_host)
        tid = turn_row["ident"]
        if turn_row["state"] == "pending":
            db.execute(
                "UPDATE turns SET topic=?, outcome=?, state='recorded' WHERE ident=?",
                (task, outcome, tid),
            )
        if turn_row["state"] in ("pending", "recorded"):
            db.execute(
                "INSERT INTO actions VALUES(?,?,?,?,?)",
                (tid, role_id, task, outcome, "observed"),
            )
            for mid in saved_memory_ids:
                sessions.link(ctx, db, tid, mid, "formed")
            recorded_session = True

    # 6. Check consolidation threshold
    cfg = scope.load_config(ctx)
    active_mem_count = db.execute(
        "SELECT count(*) FROM memories WHERE project=? AND owner=? AND status='active'",
        (ctx.project, role_id),
    ).fetchone()[0]
    needs_consolidation = active_mem_count >= cfg.get("consolidate_threshold", 50)

    sessions.log_event(
        ctx,
        db,
        "finish",
        role_id,
        {
            "task": task,
            "handoff_id": created_handoff["id"] if created_handoff else None,
            "memory_count": len(saved_memory_ids),
            "sid": sid,
            "task_id": task_id,
            "execution_id": execution_id,
            "status": status,
            "route_reason": item["route_reason"],
        },
        host=resolved_host,
    )

    result = {
        "task_id": task_id,
        "execution_id": execution_id,
        "context_id": item["context_id"],
        "status": status,
        "verification": verification,
        "feedback": item["feedback"],
        "finished": True,
        "role_id": role_id,
        "role_name": card["name"],
        "closed_handoff_id": closed_handoff["id"] if closed_handoff else None,
        "closed_handoff_ids": closed_handoff_ids,
        "created_handoff": created_handoff,
        "saved_memory_ids": saved_memory_ids,
        "abilities_learned": learned,
        "recorded_session": recorded_session,
        "active_memory_count": active_mem_count,
        "needs_consolidation": needs_consolidation,
    }

    db.execute(
        "UPDATE executions SET receipt=?,fingerprint=?,emitted_handoff=? WHERE id=?",
        (tasks.encode(result), fingerprint, created_handoff["id"] if created_handoff else None, execution_id),
    )
    return result


def abort(
    ctx: scope.Scope,
    db,
    role: str,
    reason: str = "",
    task_id=None,
    execution_id=None,
    sid="",
    turn="",
) -> dict:
    """Cancel an in-progress spotlight assignment (e.g. interrupted Subagent) cleanly."""
    card = roles.show(ctx, role)
    role_id = card["id"]
    clean_reason = (reason or "").strip()
    if execution_id:
        row = db.execute(
            "SELECT task_id FROM executions WHERE project=? AND role_id=? AND id=? AND ended_at IS NULL",
            (ctx.project, role_id, execution_id),
        ).fetchone()
        if not row or task_id and row[0] != task_id:
            raise scope.Error("execution_mismatch")
        task_id = row[0]
    item = tasks.choose(ctx, db, role_id, task_id=task_id)
    if item:
        active = db.execute(
            "SELECT * FROM executions WHERE task_id=? AND ended_at IS NULL", (item["id"],)
        ).fetchone()
        if active and skipped(ctx, db, active["sid"], active["host"], active["turn"]):
            return {"skipped": True, "aborted": False}
        tasks.update(ctx, db, item["id"], status="cancelled", reason=clean_reason)
    else:
        sid = sessions.attach(ctx, db, sid=sid)
        sessions.log_event(ctx, db, "abort", role_id, {"reason": clean_reason, "sid": sid, "turn": turn})
    return {
        "aborted": True,
        "role_id": role_id,
        "role_name": card["name"],
        "reason": clean_reason,
    }


def dashboard(ctx: scope.Scope, db, out_md: str | None = None, out_html: str | None = None) -> dict:
    """Generate a clean Markdown (and optional standalone HTML) overview of the project's Billy team."""
    all_cards = roles.cards(ctx)
    cfg = scope.load_config(ctx)
    recent_handoffs = handoffs.listing(ctx, db, limit=15)["handoffs"]
    drafts = role_skills.list_drafts(ctx)["drafts"]

    role_stats = []
    for c in all_cards:
        priv = db.execute(
            "SELECT count(*) FROM memories WHERE project=? AND owner=? AND status='active' AND visibility='private'",
            (ctx.project, c["id"]),
        ).fetchone()[0]
        shared = db.execute(
            "SELECT count(*) FROM memories WHERE project=? AND owner=? AND status='active' AND visibility!='private'",
            (ctx.project, c["id"]),
        ).fetchone()[0]
        role_stats.append(
            {
                "id": c["id"],
                "name": c["name"],
                "status": c["status"],
                "scope_do": c["scope_do"],
                "scope_dont": c["scope_dont"],
                "personality": c["personality"],
                "skills": [s["name"] for s in c["skills"]],
                "private_memories": priv,
                "shared_memories": shared,
            }
        )

    md_lines = [
        "# 24 Billys 项目团队看板",
        f"- 项目：`{ctx.project}`",
        f"- 分裂模式：`{cfg['split_mode']}` | 风格：`{cfg['style']}` | 简报预算：`{cfg['brief_budget_tokens']} tokens`",
        "",
        "## 角色花名册",
        "| 角色 | 状态 | 私有/共享记忆 | 绑定技能 | 职责 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in role_stats:
        sk = ", ".join(r["skills"]) if r["skills"] else "-"
        md_lines.append(
            f"| **{r['name']}** | `{r['status']}` | {r['private_memories']} / {r['shared_memories']} | {sk} | {r['scope_do'] or '-'} |"
        )

    if drafts:
        md_lines.extend(["", "## 待转正的草稿技能"])
        for d in drafts:
            md_lines.append(
                f"- `{d['slug']}` (作者: {d['created_by_name'] or d['created_by']}): {d['description']}"
            )

    if recent_handoffs:
        md_lines.extend(["", "## 最近交接链路"])
        for h in recent_handoffs:
            md_lines.append(
                f"- **#{h['id']}** `{h['status']}` {h['from_name']} → {h['to_name']}：**{h['task_title']}** — {h['summary']}"
            )

    md_text = "\n".join(md_lines) + "\n"
    written = {}
    if out_md:
        p = Path(out_md).expanduser().resolve()
        scope.atomic(p, md_text)
        written["markdown_path"] = str(p)

    if out_html:
        import ui_server
        import ui_state

        state = ui_state.collect_state(ctx, db, demo=False)
        doc = ui_server.render_html(state, live=False)
        p = Path(out_html).expanduser().resolve()
        scope.atomic(p, doc)
        written["html_path"] = str(p)

    return {
        "roles": role_stats,
        "drafts": drafts,
        "recent_handoffs": recent_handoffs,
        "markdown": md_text,
        **written,
    }


COMMANDS = {
    "workflow.route": route,
    "workflow.brief": brief,
    "workflow.finish": finish,
    "workflow.abort": abort,
    "workflow.dashboard": dashboard,
}
