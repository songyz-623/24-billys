"""Live state snapshot, context-isolation metrics, and interactive multi-host demo builder for 24 Billys UI."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import handoffs
import memory
import role_skills
import roles
import scope
import sessions
import store
import workflow

# Visually distinct accent palette assigned deterministically per persona
ROLE_ACCENTS = (
    "#f5b942",  # Billy gold
    "#38bdf8",  # Sky cyan
    "#a78bfa",  # Electric violet
    "#34d399",  # Emerald
    "#fb7185",  # Coral rose
    "#fb923c",  # Warm amber
    "#2dd4bf",  # Teal
    "#818cf8",  # Indigo
)

HOST_META = {
    "claude-code": {"label": "Claude Code", "color": "#f97316"},
    "codex": {"label": "Codex", "color": "#34d399"},
    "antigravity": {"label": "Antigravity", "color": "#38bdf8"},
    "cursor": {"label": "Cursor", "color": "#a78bfa"},
    "opencode": {"label": "OpenCode", "color": "#2dd4bf"},
    "trae": {"label": "Trae", "color": "#fb7185"},
    "hermes": {"label": "Hermes", "color": "#eab308"},
    "kimi": {"label": "Kimi Code", "color": "#60a5fa"},
    "gemini": {"label": "Gemini CLI", "color": "#818cf8"},
    "copilot": {"label": "Copilot", "color": "#94a3b8"},
    "cli": {"label": "CLI", "color": "#94a3b8"},
}


def _approx_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return max(1, int(cjk / 1.5 + other / 3.8))


def _accent_for(role_id: str, idx: int) -> str:
    if role_id == roles.MASTER:
        return ROLE_ACCENTS[0]
    return ROLE_ACCENTS[1 + ((idx - 1) % (len(ROLE_ACCENTS) - 1))]


def _host_info(host_name: str) -> dict:
    meta = HOST_META.get(host_name, {"label": host_name, "color": "#94a3b8"})
    return {"id": host_name, "label": meta["label"], "color": meta["color"]}


def collect_state(
    ctx: scope.Scope,
    db,
    *,
    demo: bool = False,
    replay_steps: list[dict] | None = None,
) -> dict:
    """Build a complete, read-only JSON snapshot of the project's Billy team for the Spotlight UI."""
    cfg = scope.load_config(ctx)
    all_cards = roles.cards(ctx)
    card_by_id = {c["id"]: c for c in all_cards}
    all_handoffs = handoffs.listing(ctx, db, limit=40)["handoffs"]
    drafts = role_skills.list_drafts(ctx)["drafts"]
    search_mode = store.search_mode(db)

    # Fetch all active memories + peer grants
    mem_rows = db.execute(
        f"SELECT {memory.COLUMNS} FROM memories m "
        "WHERE m.project=? AND m.status='active' "
        "ORDER BY m.importance DESC, m.updated_at DESC LIMIT 200",
        (ctx.project,),
    ).fetchall()

    grants_map: dict[str, list[str]] = {}
    for g in db.execute(
        "SELECT mg.memory_id, mg.reader FROM memory_grants mg "
        "JOIN memories m ON m.id=mg.memory_id WHERE m.project=? AND m.status='active'",
        (ctx.project,),
    ).fetchall():
        grants_map.setdefault(g["memory_id"], []).append(g["reader"])

    memories_list = []
    mem_counts: dict[str, dict[str, int]] = {}
    total_mem_tokens = 0
    for row in mem_rows:
        item = memory.item(row)
        owner = item["owner"]
        granted = grants_map.get(item["id"], [])
        item["owner_name"] = card_by_id.get(owner, {}).get("name", owner)
        item["granted_readers"] = granted
        item["granted_names"] = [card_by_id.get(r, {}).get("name", r) for r in granted]
        memories_list.append(item)

        bucket = mem_counts.setdefault(owner, {"private": 0, "shared": 0, "public": 0})
        bucket[item["visibility"]] = bucket.get(item["visibility"], 0) + 1
        total_mem_tokens += _approx_tokens(item["conclusion"] + " " + item["conditions"])

    # Recent events
    event_rows = db.execute(
        "SELECT id, host, kind, role_id, payload, created_at FROM events "
        "WHERE project=? ORDER BY id DESC LIMIT 40",
        (ctx.project,),
    ).fetchall()
    events_list = []
    for r in event_rows:
        try:
            payload = json.loads(r["payload"] or "{}")
        except ValueError:
            payload = {}
        rid = r["role_id"] or ""
        events_list.append({
            "id": r["id"],
            "host": r["host"],
            "kind": r["kind"],
            "role_id": rid,
            "role_name": card_by_id.get(rid, {}).get("name", rid or "Billy"),
            "payload": payload,
            "created_at": r["created_at"],
        })

    # Discover all collaborating hosts across memories, handoffs, events, sessions
    host_order: list[str] = []
    seen_hosts: set[str] = set()

    def _add_host(h: str | None) -> None:
        if h and h not in seen_hosts:
            seen_hosts.add(h)
            host_order.append(h)

    for e in events_list:
        _add_host(e["host"])
    for h in all_handoffs:
        _add_host(h.get("source_host"))
    for m in memories_list:
        _add_host(m.get("source_host"))
    for s in db.execute("SELECT DISTINCT host FROM sessions WHERE project=?", (ctx.project,)).fetchall():
        _add_host(s["host"])
    if not host_order:
        _add_host(ctx.host)

    # Track per-role last host / last event / handoff stats
    role_last_host: dict[str, str] = {}
    role_last_at: dict[str, str] = {}
    for e in events_list:
        rid = e["role_id"]
        if rid and rid not in role_last_host:
            role_last_host[rid] = e["host"]
            role_last_at[rid] = e["created_at"]
    for m in memories_list:
        rid = m["owner"]
        if rid and rid not in role_last_host:
            role_last_host[rid] = m["source_host"]

    ho_in: dict[str, int] = {}
    ho_out: dict[str, int] = {}
    for h in all_handoffs:
        ho_out[h["from_role"]] = ho_out.get(h["from_role"], 0) + 1
        ho_in[h["to_role"]] = ho_in.get(h["to_role"], 0) + 1

    # Determine who is currently in The Spot
    spot_role_id = roles.MASTER
    spot_status = "orchestrating"
    spot_task = "Ready to route tasks & orchestrate specialists"
    spot_host = host_order[0] if host_order else ctx.host
    spot_tokens = 0
    spot_budget = int(cfg.get("brief_budget_tokens", 2500))

    latest_brief = next((e for e in events_list if e["kind"] == "brief" and e["role_id"] in card_by_id), None)
    if latest_brief:
        rid = latest_brief["role_id"]
        newer_finish = next(
            (e for e in events_list if e["id"] > latest_brief["id"] and e["kind"] == "finish" and e["role_id"] == rid),
            None,
        )
        spot_role_id = rid
        spot_host = latest_brief["host"] or spot_host
        spot_task = latest_brief["payload"].get("task") or spot_task
        spot_tokens = int(latest_brief["payload"].get("estimated_tokens") or 0)
        spot_budget = int(latest_brief["payload"].get("budget_tokens") or spot_budget)
        spot_status = "completed" if newer_finish else "in_spot"
    elif events_list:
        top = events_list[0]
        if top["role_id"] in card_by_id:
            spot_role_id = top["role_id"]
            spot_host = top["host"] or spot_host
            spot_task = top["payload"].get("task") or spot_task

    # Build role cards payload
    roles_payload = []
    total_role_tokens = 0
    for idx, c in enumerate(all_cards):
        rid = c["id"]
        counts = mem_counts.get(rid, {"private": 0, "shared": 0, "public": 0})
        role_text = f"{c['background']} {c['personality']} {c['scope_do']} {c['scope_dont']} {' '.join(c['abilities'])}"
        total_role_tokens += _approx_tokens(role_text)
        roles_payload.append({
            "id": rid,
            "name": c["name"],
            "status": c["status"],
            "is_master": rid == roles.MASTER,
            "accent": _accent_for(rid, idx),
            "background": c["background"],
            "personality": c["personality"],
            "scope_do": c["scope_do"],
            "scope_dont": c["scope_dont"],
            "abilities": c["abilities"],
            "triggers": c["triggers"],
            "model_hint": c["model_hint"],
            "skills": c["skills"],
            "private_memories": counts["private"],
            "shared_memories": counts["shared"],
            "public_memories": counts["public"],
            "handoffs_in": ho_in.get(rid, 0),
            "handoffs_out": ho_out.get(rid, 0),
            "last_host": role_last_host.get(rid, ctx.host),
            "last_event_at": role_last_at.get(rid, ""),
        })

    # Real context isolation telemetry for the persona in The Spot
    walled_off_private = sum(
        1 for m in memories_list
        if m["visibility"] == "private" and m["owner"] != spot_role_id
    )
    visible_to_spot = sum(
        1 for m in memories_list
        if m["owner"] == spot_role_id
        or m["visibility"] == "public"
        or (m["visibility"] == "shared" and spot_role_id in m["granted_readers"])
    )
    total_handoff_tokens = sum(
        _approx_tokens(h["task_title"] + " " + h["summary"] + " " + " ".join(h["deliverables"] + h["decisions"]))
        for h in all_handoffs
    )
    unisolated_pool_tokens = total_role_tokens + total_mem_tokens + total_handoff_tokens
    if spot_tokens <= 0:
        spot_card = card_by_id.get(spot_role_id, {})
        spot_tokens = min(
            spot_budget,
            max(180, _approx_tokens(spot_card.get("background", "") + spot_card.get("personality", "") + spot_task) + visible_to_spot * 42),
        )
    isolated_ratio = 0
    if unisolated_pool_tokens > spot_tokens and unisolated_pool_tokens > 0:
        isolated_ratio = min(96, max(0, int(round((1 - spot_tokens / max(unisolated_pool_tokens, 1)) * 100))))

    project_name = Path(ctx.project).name if ctx.project and ctx.project != "*" else "global"
    active_count = sum(1 for r in roles_payload if r["status"] == "active")
    dormant_count = sum(1 for r in roles_payload if r["status"] == "dormant")
    pending_handoffs = sum(1 for h in all_handoffs if h["status"] == "pending")

    return {
        "version": "2.1.0",
        "demo": demo,
        "updated_at": scope.now_iso(),
        "project": {
            "name": project_name,
            "path": ctx.project,
            "billy_dir": str(ctx.directory),
            "search_mode": search_mode,
            "split_mode": cfg["split_mode"],
            "style": cfg["style"],
            "brief_budget_tokens": spot_budget,
        },
        "hosts": [_host_info(h) for h in host_order],
        "spotlight": {
            "role_id": spot_role_id,
            "role_name": card_by_id.get(spot_role_id, {}).get("name", "Billy"),
            "status": spot_status,
            "task": spot_task,
            "host": _host_info(spot_host),
            "estimated_tokens": spot_tokens,
            "budget_tokens": spot_budget,
        },
        "metrics": {
            "active_roles": active_count,
            "dormant_roles": dormant_count,
            "max_roles": int(cfg.get("max_active_roles", 24)),
            "total_memories": len(memories_list),
            "private_memories": sum(1 for m in memories_list if m["visibility"] == "private"),
            "shared_memories": sum(1 for m in memories_list if m["visibility"] == "shared"),
            "public_memories": sum(1 for m in memories_list if m["visibility"] == "public"),
            "pending_handoffs": pending_handoffs,
            "total_handoffs": len(all_handoffs),
            "skill_drafts": len(drafts),
            "walled_off_private": walled_off_private,
            "visible_to_spot": visible_to_spot,
            "unisolated_pool_tokens": unisolated_pool_tokens,
            "isolated_ratio_pct": isolated_ratio,
        },
        "roles": roles_payload,
        "memories": memories_list,
        "handoffs": all_handoffs,
        "events": events_list,
        "drafts": drafts,
        "replay_steps": replay_steps or [],
    }


def search_memories_snapshot(ctx: scope.Scope, db, reader: str, query: str, limit: int = 25) -> dict:
    """Execute real SQLite FTS5/BM25 RBAC-scoped memory search for the UI Memory Vault."""
    card = roles.resolve_role(ctx, reader)
    rid = card["id"]
    if not query.strip():
        res = memory.listing(ctx, db, reader=rid, scope_filter="all", limit=limit)
    else:
        res = memory.search(ctx, db, query=query.strip(), reader=rid, limit=limit)
    all_cards = {c["id"]: c["name"] for c in roles.cards(ctx)}
    items = []
    for item in res["items"]:
        enriched = dict(item)
        enriched["owner_name"] = all_cards.get(item["owner"], item["owner"])
        items.append(enriched)
    return {"reader": rid, "reader_name": card["name"], "query": query, "items": items}


def create_demo_workspace() -> tuple[tempfile.TemporaryDirectory, scope.Scope, list[dict]]:
    """Create an isolated temporary .billy/ workspace populated with a realistic multi-host team."""
    tmp = tempfile.TemporaryDirectory(prefix="billy-spot-demo-")
    proj = Path(tmp.name) / "pulse-calendar"
    proj.mkdir(parents=True, exist_ok=True)

    ctx_cc = scope.enable(mode="project", root=str(proj), host="claude-code", split_mode="ask", style="balanced")
    ctx_cdx = scope.Scope(ctx_cc.directory, ctx_cc.project, False, "codex")
    ctx_agy = scope.Scope(ctx_cc.directory, ctx_cc.project, False, "antigravity")

    scope.materialize(ctx_cc)
    roles.master(ctx_cc)

    with store.database(ctx_cc.directory) as db:
        # 1. Split specialists with crisp boundaries & personalities
        designer = roles.ensure(
            ctx_cc,
            occupation="Designer",
            background="Product & UI/UX designer focused on calm, scannable productivity interfaces.",
            personality="Opinionated about visual hierarchy, generous whitespace, and WCAG AA contrast.",
            scope_do="Design tokens, interaction flows, empty states, and interactive UI specs",
            scope_dont="Never touch backend SQL schemas or deployment scripts",
            abilities=["Design systems & typography scales", "Interactive prototype specs", "Accessibility contrast audits"],
            triggers=["design", "ui", "ux", "layout", "theme", "figma", "css"],
        )
        architect = roles.ensure(
            ctx_cc,
            occupation="Architect",
            background="Backend systems architect specializing in recurrence engines and timezone integrity.",
            personality="Prefers boring, deterministic data models over clever abstractions.",
            scope_do="SQLite schemas, API contracts, DST/timezone invariants, and failure boundaries",
            scope_dont="Never tweak CSS styling or marketing copy",
            abilities=["RFC-5545 recurrence modeling", "SQLite WAL indexing", "Zero-downtime schema migrations"],
            triggers=["architecture", "schema", "api", "timezone", "database", "rfc"],
        )
        engineer = roles.ensure(
            ctx_cdx,
            occupation="Engineer",
            background="Pragmatic full-stack engineer shipping tested, minimal-dependency features.",
            personality="Writes small focused diffs and proves every fix with a failing test first.",
            scope_do="Implement API endpoints, React calendar views, and unit tests",
            scope_dont="Never change product scope without Architect or Designer sign-off",
            abilities=["TypeScript & Python implementation", "Deterministic unit testing", "Performance profiling"],
            triggers=["code", "implement", "fix", "bug", "endpoint", "refactor"],
        )
        qa = roles.ensure(
            ctx_agy,
            occupation="QA",
            background="Adversarial QA engineer obsessed with DST boundaries, leap years, and race conditions.",
            personality="Skeptical until edge cases pass under both UTC and negative-offset timezones.",
            scope_do="Regression matrices, boundary fuzzing, bug reproduction, and release gates",
            scope_dont="Never silently patch production code without filing a handoff",
            abilities=["DST & leap-year boundary testing", "Concurrency race reproduction", "Release checklists"],
            triggers=["test", "qa", "regression", "edge case", "verify", "dst"],
        )
        growth = roles.ensure(
            ctx_cc,
            occupation="Growth",
            background="Developer-first launch strategist for open-source tools.",
            personality="Allergic to hype adjectives; leads with verifiable demos and real metrics.",
            scope_do="Positioning, Show HN / README narratives, and demo scripts",
            scope_dont="Never exaggerate unbuilt capabilities",
            abilities=["Developer positioning", "Launch copywriting", "Conversion analysis"],
            triggers=["launch", "growth", "readme", "marketing", "copy"],
        )
        # Put Growth in dormant outer orbit so users see Active vs Dormant visually
        roles.state(ctx_cc, growth["id"], "dormant")

        # 2. Populate realistic multi-host workflow (Claude Code -> Codex -> Antigravity)
        # Step A: Designer runs in Claude Code
        workflow.brief(ctx_cc, db, designer["id"], "Design week-view grid & reminder sheet tokens")
        res_des = workflow.finish(
            ctx_cc, db,
            role=designer["id"],
            task="Design week-view grid & reminder sheet tokens",
            outcome="Shipped dark-neutral token spec, 44px touch targets, and keyboard-first quick-add sheet.",
            to_role=engineer["id"],
            deliverables=["docs/design/week-grid-spec.md", "src/styles/tokens.css"],
            decisions_summary=["Use slate-950 surface with warm amber focus rings; reject purple gradients"],
            risks=["Mobile swipe-between-days needs 60fps snap lock"],
            next_action="Implement WeekGrid component consuming tokens.css and bind Cmd+K quick-add",
            remember=[
                {
                    "conclusion": "User prefers calm obsidian-slate surfaces (#090b10) and hates heavy purple SaaS gradients",
                    "conditions": "All UI mockups and CSS token updates",
                    "tags": ["theme", "contrast", "preference"],
                    "category": "preference",
                    "portability": "portable",
                    "importance": 5,
                },
                {
                    "conclusion": "Keep reminder cards under 3 lines; truncate attendees with +N pill",
                    "conditions": "Dense overlapping events in week view",
                    "tags": ["layout", "cards"],
                    "category": "pattern",
                    "importance": 4,
                },
            ],
            remember_shared=[
                {
                    "conclusion": "All primary action buttons enforce 44x44px minimum hit area and WCAG AA contrast >= 4.5:1",
                    "conditions": "UI components and QA visual checks",
                    "tags": ["a11y", "tokens", "design-system"],
                    "category": "decision",
                    "importance": 5,
                }
            ],
            sid="cc_019a7f",
            turn="t_design_01",
            host="claude-code",
        )

        # Architect records a peer-shared memory specifically granted to Engineer & QA
        arch_mem = memory.put(
            ctx_cc, db,
            owner=architect["id"],
            conclusion="Store recurring events as IANA timezone + local wall-clock + RRULE; never pre-flatten to UTC",
            conditions="Reminder scheduler & recurring event storage",
            tags=["timezone", "dst", "rrule", "sqlite"],
            visibility="shared",
            category="decision",
            importance=5,
            source_sid="cc_019b12",
            source_host="claude-code",
        )
        memory.share(ctx_cc, db, arch_mem["id"], [engineer["id"], qa["id"]])

        memory.put(
            ctx_cc, db,
            owner=architect["id"],
            conclusion="Internal note: keep SQLite WAL checkpoint at 1000 pages to avoid write stalls on large imports",
            conditions="Bulk ICS calendar import path",
            tags=["sqlite", "wal", "performance"],
            visibility="private",
            category="pattern",
            importance=4,
            source_sid="cc_019b12",
            source_host="claude-code",
        )

        # Step B: User switches to Codex — Engineer inherits Handoff #1 in isolated context
        h1_id = res_des["created_handoff"]["id"]
        workflow.brief(ctx_cdx, db, engineer["id"], "Implement WeekGrid + recurring reminder SQLite API", handoff_id=h1_id)
        res_eng = workflow.finish(
            ctx_cdx, db,
            role=engineer["id"],
            task="Implement WeekGrid + recurring reminder SQLite API",
            outcome="Built WeekGrid + Cmd+K quick-add + RFC-5545 recurrence endpoint with 28 passing tests.",
            to_role=qa["id"],
            deliverables=["src/components/WeekGrid.tsx", "api/recurrence.py", "tests/test_recurrence.py"],
            decisions_summary=["Evaluated RRULE lazily in 30-day windows to keep API latency under 12ms"],
            risks=["Spring-forward 02:30 local time shift needs explicit America/Los_Angeles regression tests"],
            next_action="Run DST transition & cross-midnight reminder matrix against api/recurrence.py",
            remember=[
                {
                    "conclusion": "Run pytest with TZ=UTC and TZ=America/Los_Angeles separately to catch implicit host-tz leaks",
                    "conditions": "Local test runs in Codex/CLI",
                    "tags": ["pytest", "timezone"],
                    "category": "pattern",
                    "portability": "portable",
                    "importance": 4,
                }
            ],
            remember_shared=[
                {
                    "conclusion": "Recurrence API returns ISO timestamps paired with original IANA tzid for client rendering",
                    "conditions": "GET /api/events?start=...&end=...",
                    "tags": ["api", "contract", "timezone"],
                    "category": "fact",
                    "importance": 4,
                }
            ],
            complete_handoff_id=h1_id,
            sid="cdx_88b204",
            turn="t_eng_02",
            host="codex",
        )

        # Step C: User switches to Antigravity — QA steps into The Spot to verify DST & edge cases
        h2_id = res_eng["created_handoff"]["id"]
        workflow.brief(ctx_agy, db, qa["id"], "Verify DST spring-forward & cross-midnight reminder edge cases", handoff_id=h2_id)
        memory.put(
            ctx_agy, db,
            owner=qa["id"],
            conclusion="Caught P0 pitfall: 02:30 America/Los_Angeles reminder on DST spring-forward was skipped instead of shifting to 03:00",
            conditions="Non-existent local wall times during DST spring-forward",
            tags=["dst", "pitfall", "bug", "timezone"],
            visibility="public",
            category="pitfall",
            importance=5,
            source_sid="agy_4f109e",
            source_host="antigravity",
        )
        memory.put(
            ctx_agy, db,
            owner=qa["id"],
            conclusion="Private QA fuzz seed 0x24B reproduces multi-day spanning event overlap in WeekGrid",
            conditions="Visual regression fuzzing",
            tags=["fuzz", "weekgrid"],
            visibility="private",
            category="fact",
            importance=3,
            source_sid="agy_4f109e",
            source_host="antigravity",
        )

        # Add one pending skill draft so draft counter is real
        role_skills.draft(
            ctx_agy,
            slug="dst-boundary-audit",
            description="Automated DST spring-forward / fall-back & leap-day reminder audit checklist",
            body="# DST Boundary Audit\n\n1. Test 02:30 non-existent local times.\n2. Test 01:30 ambiguous fall-back times.\n3. Verify IANA tzid round-trip.\n",
            created_by=qa["id"],
            role_bind_hint=qa["id"],
        )

        replay_steps = [
            {
                "id": "step_1",
                "label": "1. Split",
                "label_zh": "1. 分裂角色",
                "role_id": designer["id"],
                "host": _host_info("claude-code"),
                "status": "in_spot",
                "task": "Design week-view grid & reminder sheet tokens",
                "tokens": 890,
                "active_handoff_id": None,
                "caption": "[Claude Code] Billy splits Designer into The Spot — isolated 890-token brief, zero backend noise.",
                "caption_zh": "[Claude Code] 比利将「Designer」送入聚光灯 — 仅 890 token 干净简报，隔绝后端噪音。",
            },
            {
                "id": "step_2",
                "label": "2. Handoff #1",
                "label_zh": "2. 结构化交接",
                "role_id": designer["id"],
                "host": _host_info("claude-code"),
                "status": "completed",
                "task": "Shipped tokens.css → emitting Handoff #1 to Engineer",
                "tokens": 890,
                "active_handoff_id": h1_id,
                "caption": "[Claude Code] Designer finishes & emits structured Handoff #1 to Engineer. Private prefs stay private.",
                "caption_zh": "[Claude Code] 设计师退场并向工程师发出交接单 #1；个人审美记忆私有留存，设计规范共享。",
            },
            {
                "id": "step_3",
                "label": "3. Codex Switch",
                "label_zh": "3. 切到 Codex",
                "role_id": engineer["id"],
                "host": _host_info("codex"),
                "status": "in_spot",
                "task": "Implement WeekGrid + recurring reminder SQLite API",
                "tokens": 1140,
                "active_handoff_id": h1_id,
                "caption": "[Codex] Switched IDE! Engineer steps into The Spot reading the same .billy/ — inherits Handoff #1 + Architect's peer-shared RRULE decision.",
                "caption_zh": "[Codex] 无缝切换宿主！工程师进入聚光灯，直接接管 .billy/ 里的交接单 #1 与架构师定向共享的 RRULE 决策。",
            },
            {
                "id": "step_4",
                "label": "4. Handoff #2",
                "label_zh": "4. 交付测试",
                "role_id": engineer["id"],
                "host": _host_info("codex"),
                "status": "completed",
                "task": "28 tests passing → emitting Handoff #2 to QA with DST risk flag",
                "tokens": 1140,
                "active_handoff_id": h2_id,
                "caption": "[Codex] Engineer ships API + tests and flags DST spring-forward risk in Handoff #2 for QA.",
                "caption_zh": "[Codex] 工程师交付代码与 28 项测试，在交接单 #2 中明确标出夏令时边界风险给 QA。",
            },
            {
                "id": "step_5",
                "label": "5. Antigravity QA",
                "label_zh": "5. Antigravity 接力 QA",
                "role_id": qa["id"],
                "host": _host_info("antigravity"),
                "status": "in_spot",
                "task": "Verify DST spring-forward & cross-midnight reminder edge cases",
                "tokens": 1020,
                "active_handoff_id": h2_id,
                "caption": "[Antigravity] QA steps into The Spot (1,020 tok isolated brief), catches P0 DST bug, and writes a P5 shared pitfall to SQLite.",
                "caption_zh": "[Antigravity] QA 进入聚光灯（仅 1,020 tok 隔离上下文），揪出 P0 夏令时 Bug 并写入全局共享避坑记忆。",
            },
        ]

    return tmp, ctx_agy, replay_steps
