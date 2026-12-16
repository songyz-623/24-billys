"""High-level Billy v2 workflow engine: route, token-budgeted Subagent brief, atomic finish, and dashboard."""
from __future__ import annotations

import json
import re
from pathlib import Path
from uuid import uuid4

import handoffs
import memory
import role_skills
import roles
import scope
import sessions

# Suggestive occupation keywords for zero-LLM-cost split hints
OCCUPATION_HINTS = (
    ("设计师", ("设计", "ui", "ux", "视觉", "交互", "原型", "排版", "配色", "审美", "布局", "figma", "样式")),
    ("产品经理", ("需求", "prd", "规格", "验收", "用户故事", "产品方案", "功能规划", "roadmap")),
    ("架构师", ("架构", "系统设计", "技术选型", "模块拆分", "重构方案", "高并发", "扩展性")),
    ("测试", ("测试", "qa", "用例", "回归", "边界", "压测", "验证", "发布检查", "e2e")),
    ("安全审计员", ("安全", "漏洞", "渗透", "权限审计", "注入", "越权", "合规")),
    ("前端", ("前端", "react", "vue", "nextjs", "tailwind", "css", "组件", "页面实现")),
    ("后端", ("后端", "数据库", "sql", "服务端", "接口实现", "鉴权", "队列", "缓存")),
    ("工程师", ("代码", "bug", "报错", "修复", "实现", "开发", "脚本", "cli")),
)


def _approx_tokens(text: str) -> int:
    """Fast cross-language token estimator (~1 token per 1.8 CJK chars or 4 ASCII chars)."""
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return max(1, int(cjk / 1.5 + other / 3.8))


def _truncate_to_tokens(lines: list[str], budget: int) -> list[str]:
    selected = []
    used = 0
    for line in lines:
        cost = _approx_tokens(line)
        if used + cost > budget and selected:
            break
        selected.append(line)
        used += cost
    return selected


def route(ctx: scope.Scope, db, task: str) -> dict:
    """Zero-LLM-cost local pre-routing: score active roles, inspect pending handoffs, and surface split policy."""
    task = memory.required(task)
    task_low = task.casefold()
    cfg = scope.load_config(ctx)
    all_cards = roles.cards(ctx)
    pending_all = handoffs.listing(ctx, db, status="pending", limit=20)["handoffs"]
    pending_by_role: dict[str, list[dict]] = {}
    for h in pending_all:
        pending_by_role.setdefault(h["to_role"], []).append(h)

    scored = []
    for card in all_cards:
        if card["status"] != "active":
            continue
        score = 0.0
        matched_signals = []
        if card["name"].casefold() in task_low and card["id"] != roles.MASTER:
            score += 5.0
            matched_signals.append("name:" + card["name"])
        for trig in card["triggers"]:
            if trig.casefold() in task_low:
                score += 2.0 if card["id"] != roles.MASTER else 0.5
                matched_signals.append("trigger:" + trig)
        for ab in card["abilities"]:
            words = [w for w in re.split(r"[\s,，、/]+", ab.casefold()) if len(w) >= 2]
            if any(w in task_low for w in words):
                score += 1.0
                matched_signals.append("ability")
                break
        inbox = pending_by_role.get(card["id"], [])
        if inbox:
            score += 1.5
            matched_signals.append(f"pending_handoffs:{len(inbox)}")
        scored.append({
            "id": card["id"],
            "name": card["name"],
            "score": round(score, 2),
            "signals": matched_signals,
            "scope_do": card["scope_do"],
            "scope_dont": card["scope_dont"],
            "skills": [s["name"] for s in card["skills"]],
            "pending_handoffs": [h["id"] for h in inbox],
        })

    scored.sort(key=lambda x: (x["score"], x["id"] != roles.MASTER), reverse=True)
    specialists = [s for s in scored if s["id"] != roles.MASTER and s["score"] >= 2.0]

    suggested_split = None
    existing_names = {c["name"] for c in all_cards}
    for occupation, keywords in OCCUPATION_HINTS:
        if occupation in existing_names:
            continue
        hits = [kw for kw in keywords if kw in task_low]
        if hits:
            suggested_split = {"occupation": occupation, "matched_keywords": hits}
            break

    if specialists:
        recommendation = {
            "decision": "summon",
            "role_id": specialists[0]["id"],
            "role_name": specialists[0]["name"],
            "reason": f"命中已有角色「{specialists[0]['name']}」({', '.join(specialists[0]['signals'])})",
        }
    elif suggested_split and (
        cfg.get("max_active_roles", 0) <= 0
        or len([c for c in all_cards if c["status"] == "active"]) < cfg["max_active_roles"]
    ):
        recommendation = {
            "decision": "propose_split" if cfg["split_mode"] == "ask" else "auto_split",
            "occupation": suggested_split["occupation"],
            "reason": f"任务命中新专业领域关键词 {suggested_split['matched_keywords']}，当前尚无「{suggested_split['occupation']}」角色。",
            "requires_confirmation": cfg["split_mode"] == "ask",
        }
    else:
        recommendation = {
            "decision": "billy_direct",
            "role_id": roles.MASTER,
            "role_name": "比利",
            "reason": "未触发特定专业分工或属轻量协调任务，可由比利直接处理。",
        }

    return {
        "task": task,
        "split_mode": cfg["split_mode"],
        "recommendation": recommendation,
        "candidates": scored,
        "dormant_roles": [{"id": c["id"], "name": c["name"]} for c in all_cards if c["status"] == "dormant"],
        "pending_handoffs": [
            {"id": h["id"], "from": h["from_name"], "to": h["to_name"], "title": h["task_title"]}
            for h in pending_all[:5]
        ],
    }


def brief(
    ctx: scope.Scope,
    db,
    role: str,
    task: str,
    handoff_id: int | None = None,
    budget_tokens: int | None = None,
) -> dict:
    """Assemble a clean, token-budgeted Subagent Briefing Packet with strict context isolation."""
    card = roles.show(ctx, role)
    role_id = card["id"]
    task = memory.required(task)
    cfg = scope.load_config(ctx)
    budget = int(budget_tokens or cfg.get("brief_budget_tokens", 2500))
    style = cfg.get("style", "balanced")

    # 1. Core Role Identity & Boundaries
    role_lines = [
        f"# 聚光灯简报 · {card['name']} ({role_id})",
        f"- 当前任务：{task}",
        f"- 表达风格：{style}",
    ]
    if card["background"]:
        role_lines.append(f"- 背景：{card['background']}")
    if card["personality"]:
        role_lines.append(f"- 性格与工作品味：{card['personality']}")
    if card["scope_do"]:
        role_lines.append(f"- 核心职责：{card['scope_do']}")
    if card["scope_dont"]:
        role_lines.append(f"- 严禁越界：{card['scope_dont']}")
    if card["abilities"]:
        role_lines.append("- 已掌握方法：" + "；".join(card["abilities"][:8]))

    # 2. Bound Skills (strictly scoped to this role only)
    skill_lines = []
    if card["skills"]:
        skill_lines.append("## 专属技能（仅在相关时读取入口）")
        for s in card["skills"]:
            desc = f" — {s['description']}" if s.get("description") else ""
            skill_lines.append(f"- `{s['name']}`: `{s['entry']}`{desc}")

    # 3. Incoming Handoff Packet
    active_handoff = None
    if handoff_id is not None:
        active_handoff = handoffs.show(ctx, db, handoff_id)["handoff"]
    else:
        inbox = handoffs.pending_for(ctx, db, role_id, limit=1)
        if inbox:
            active_handoff = inbox[0]

    if active_handoff and active_handoff["to_role"] == role_id and active_handoff["status"] == "pending":
        active_handoff = handoffs.accept(ctx, db, active_handoff["id"])["handoff"]

    handoff_lines = []
    if active_handoff:
        handoff_lines.append(f"## 上一棒交接单 (#{active_handoff['id']} 来自 {active_handoff['from_name']})")
        handoff_lines.append(f"- 主题：{active_handoff['task_title']}")
        handoff_lines.append(f"- 摘要：{active_handoff['summary']}")
        if active_handoff["deliverables"]:
            handoff_lines.append("- 交付物：" + "，".join(active_handoff["deliverables"]))
        if active_handoff["decisions"]:
            handoff_lines.append("- 关键决定：" + "；".join(active_handoff["decisions"]))
        if active_handoff["risks"]:
            handoff_lines.append("- 风险与未完成：" + "；".join(active_handoff["risks"]))
        if active_handoff["next_action"]:
            handoff_lines.append(f"- 下一步建议：{active_handoff['next_action']}")

    # 4. Memory Retrieval (Core always-on importance=5 + Task-relevant FTS/BM25 top hits)
    always_rows = db.execute(
        f"SELECT {memory.COLUMNS} FROM memories m WHERE {memory.VISIBLE_SQL} "
        f"AND m.status='active' AND m.importance=5 ORDER BY m.owner=? DESC, m.updated_at DESC LIMIT 8",
        (ctx.project, role_id, role_id, role_id),
    ).fetchall()
    always_items = [memory.item(r) for r in always_rows]
    recalled = memory.search(ctx, db, query=task, reader=role_id, limit=10)["items"]

    # Merge & deduplicate while preserving priority
    seen_ids = set()
    private_mems, shared_mems = [], []
    for entry in always_items + recalled:
        if entry["id"] in seen_ids:
            continue
        seen_ids.add(entry["id"])
        if entry["owner"] == role_id and entry["visibility"] == "private":
            private_mems.append(entry)
        else:
            shared_mems.append(entry)

    # Budget allocation for memories
    fixed_cost = _approx_tokens("\n".join(role_lines + skill_lines + handoff_lines))
    exit_lines = [
        "## 退场契约（完成后必做）",
        "1. 专注职责边界内工作，不读取其他角色的私有记忆。",
        f"2. 完成后执行 `billy finish {card['name']} --task \"...\" --outcome \"...\"` 写入交接单、提炼 0~3 条高价值总结记忆（若在独立 Subagent 会话中，优先传当前 Subagent 自己的会话 ID，或留空由宿主环境变量自动捕获）。",
        "3. 若提炼出可复用的项目专属工作流，可用 `billy skill draft` 生成草稿待用户转正。",
    ]
    mem_budget = max(300, budget - fixed_cost - _approx_tokens("\n".join(exit_lines)))

    shared_lines = []
    if shared_mems:
        raw_shared = [
            f"- [{m['id']}|P{m['importance']}|{m['category']}] {m['conclusion']}"
            + (f"（适用：{m['conditions']}）" if m["conditions"] else "")
            for m in shared_mems[:6]
        ]
        trimmed = _truncate_to_tokens(raw_shared, int(mem_budget * 0.45))
        if trimmed:
            shared_lines = ["## 项目共享共识与决策"] + trimmed

    private_lines = []
    if private_mems:
        raw_priv = [
            f"- [{m['id']}|P{m['importance']}|{m['category']}] {m['conclusion']}"
            + (f"（适用：{m['conditions']}）" if m["conditions"] else "")
            for m in private_mems[:8]
        ]
        trimmed = _truncate_to_tokens(raw_priv, int(mem_budget * 0.55))
        if trimmed:
            private_lines = ["## 我的私有记忆与经验"] + trimmed

    sections = [
        "\n".join(role_lines),
        "\n".join(skill_lines),
        "\n".join(handoff_lines),
        "\n".join(shared_lines),
        "\n".join(private_lines),
        "\n".join(exit_lines),
    ]
    markdown = "\n\n".join(s for s in sections if s.strip()) + "\n"
    est_tokens = _approx_tokens(markdown)
    sessions.log_event(ctx, db, "brief", role_id, {
        "task": task,
        "handoff_id": active_handoff["id"] if active_handoff else None,
        "estimated_tokens": est_tokens,
        "budget_tokens": budget,
    })

    return {
        "role": {"id": role_id, "name": card["name"], "model_hint": card["model_hint"]},
        "task": task,
        "handoff_id": active_handoff["id"] if active_handoff else None,
        "estimated_tokens": est_tokens,
        "budget_tokens": budget,
        "memory_ids": [m["id"] for m in (shared_mems[:6] + private_mems[:8])],
        "brief_markdown": markdown,
    }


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
) -> dict:
    """Atomic one-shot exit: close incoming handoff, emit next handoff, persist summary memories & provenance."""
    card = roles.show(ctx, role)
    role_id = card["id"]
    resolved_host = host or ctx.host
    sid = (sid or "").strip() or scope.detect_sid()
    task = memory.required(task)
    outcome = memory.required(outcome)

    # 1. Close incoming handoff(s): explicit complete_handoff_id, or auto-close accepted/briefed handoffs
    closed_handoff = None
    closed_handoff_ids: list[int] = []
    if complete_handoff_id is not None:
        closed_handoff = handoffs.done(ctx, db, complete_handoff_id)["handoff"]
        closed_handoff_ids.append(closed_handoff["id"])
    else:
        to_close: list[int] = []
        for row in db.execute(
            "SELECT id FROM handoffs WHERE project=? AND to_role=? AND status='accepted' ORDER BY id ASC",
            (ctx.project, role_id),
        ).fetchall():
            to_close.append(row["id"])
        last_duty = db.execute(
            "SELECT kind, payload FROM events WHERE project=? AND role_id=? AND kind IN ('brief','finish','abort') "
            "ORDER BY id DESC LIMIT 1",
            (ctx.project, role_id),
        ).fetchone()
        if last_duty and last_duty["kind"] == "brief":
            try:
                b_payload = json.loads(last_duty["payload"] or "{}")
            except ValueError:
                b_payload = {}
            bhid = b_payload.get("handoff_id")
            if isinstance(bhid, int) and bhid not in to_close:
                hrow = db.execute(
                    "SELECT id FROM handoffs WHERE id=? AND project=? AND to_role=? AND status IN ('pending','accepted')",
                    (bhid, ctx.project, role_id),
                ).fetchone()
                if hrow:
                    to_close.append(hrow["id"])
        if role_id == roles.MASTER:
            for row in db.execute(
                "SELECT id FROM handoffs WHERE project=? AND to_role=? AND status='pending' ORDER BY id ASC",
                (ctx.project, role_id),
            ).fetchall():
                if row["id"] not in to_close:
                    to_close.append(row["id"])
        for hid in to_close:
            closed = handoffs.done(ctx, db, hid)["handoff"]
            closed_handoff_ids.append(closed["id"])
            closed_handoff = closed

    # 2. Emit outgoing handoff (defaults to Billy if deliverables/risks/next_action exist or to_role specified)
    created_handoff = None
    if to_role or deliverables or risks or next_action:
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
        )
        saved_memory_ids.append(res["id"])
        return res["id"]

    for item in remember:
        _save_entry(item, "private")
    for item in remember_shared:
        _save_entry(item, "public")

    for dec in decisions:
        d = dict(dec)
        d.setdefault("owner", role_id)
        d.setdefault("key", uuid4().hex[:12])
        mid = sessions.record_decision(ctx, db, d, source_sid=sid, source_host=resolved_host)
        saved_memory_ids.append(mid)

    # 4. Persist learned abilities
    learned = []
    for ab in abilities_learned:
        r = sessions.learn_role(ctx, db, role_id, ab, sid=sid or None)
        if r.get("changed"):
            learned.append(ab)

    # 5. Record real session/turn trace when host session id is available
    recorded_session = False
    if sid:
        turn_id = turn or ("t_" + uuid4().hex[:8])
        turn_row = sessions.pending(ctx, db, sid, turn_id, host=resolved_host)
        if turn_row["state"] == "pending":
            tid = turn_row["ident"]
            db.execute(
                "UPDATE turns SET topic=?, outcome=?, state='recorded' WHERE ident=?",
                (task, outcome, tid),
            )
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

    sessions.log_event(ctx, db, "finish", role_id, {
        "task": task,
        "handoff_id": created_handoff["id"] if created_handoff else None,
        "memory_count": len(saved_memory_ids),
    })

    return {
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


def abort(
    ctx: scope.Scope,
    db,
    role: str,
    reason: str = "",
) -> dict:
    """Cancel an in-progress spotlight assignment (e.g. interrupted Subagent) cleanly."""
    card = roles.show(ctx, role)
    role_id = card["id"]
    clean_reason = (reason or "").strip()
    sessions.log_event(ctx, db, "abort", role_id, {
        "reason": clean_reason,
    })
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
        role_stats.append({
            "id": c["id"], "name": c["name"], "status": c["status"],
            "scope_do": c["scope_do"], "scope_dont": c["scope_dont"],
            "personality": c["personality"], "skills": [s["name"] for s in c["skills"]],
            "private_memories": priv, "shared_memories": shared,
        })

    md_lines = [
        f"# 24 Billys 项目团队看板",
        f"- 项目：`{ctx.project}`",
        f"- 分裂模式：`{cfg['split_mode']}` | 风格：`{cfg['style']}` | 简报预算：`{cfg['brief_budget_tokens']} tokens`",
        "",
        "## 角色花名册",
        "| 角色 | 状态 | 私有/共享记忆 | 绑定技能 | 职责 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in role_stats:
        sk = ", ".join(r["skills"]) if r["skills"] else "-"
        md_lines.append(f"| **{r['name']}** | `{r['status']}` | {r['private_memories']} / {r['shared_memories']} | {sk} | {r['scope_do'] or '-'} |")

    if drafts:
        md_lines.extend(["", "## 待转正的草稿技能"])
        for d in drafts:
            md_lines.append(f"- `{d['slug']}` (作者: {d['created_by_name'] or d['created_by']}): {d['description']}")

    if recent_handoffs:
        md_lines.extend(["", "## 最近交接链路"])
        for h in recent_handoffs:
            md_lines.append(f"- **#{h['id']}** `{h['status']}` {h['from_name']} → {h['to_name']}：**{h['task_title']}** — {h['summary']}")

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

    return {"roles": role_stats, "drafts": drafts, "recent_handoffs": recent_handoffs, "markdown": md_text, **written}


COMMANDS = {
    "workflow.route": route,
    "workflow.brief": brief,
    "workflow.finish": finish,
    "workflow.abort": abort,
    "workflow.dashboard": dashboard,
}
