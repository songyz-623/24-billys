"""Live state snapshot, exclusive-memory telemetry, and demo team builder for 24 Billys Spotlight UI."""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import adapters
import handoffs
import i18n
import memory
import role_skills
import roles
import scope
import store
import workflow

# Retro 16-bit high-contrast palette (harmonized with pixel-art noir stage)
ROLE_ACCENTS = (
    "#f5c451",  # Billy spotlight gold
    "#38e8ff",  # Retro cyan
    "#b78bfa",  # Pixel violet
    "#36f199",  # CRT emerald
    "#ff5c7c",  # Arcade coral
    "#ff944d",  # Warm tangerine
    "#5eead4",  # Teal
    "#818cf8",  # Indigo
    "#f472b6",  # Pixel pink
    "#a3e635",  # Lime CRT
    "#60a5fa",  # Cobalt sky
    "#fbbf24",  # Amber gold
)

HAIR_PARTS = ("messy", "bob", "ponytail", "spiky", "parted", "beret", "cap", "hood", "beanie", "headband")
EYE_PARTS = ("plain", "shades", "square_glasses", "round_glasses", "visor")
OUTFIT_PARTS = ("trench", "hoodie", "blazer", "scarf", "vest", "labcoat", "sweater")
PROP_PARTS = ("none", "palette", "blueprint", "terminal", "magnifier", "shield", "megaphone", "clipboard", "briefcase", "chart", "quill", "mug")

SKIN_TONES = (
    ("#f5c29b", "#d6966e"),
    ("#f7cca8", "#d89c74"),
    ("#ebb58d", "#c6875c"),
    ("#d99a6c", "#b07248"),
    ("#f1c6a8", "#cc9572"),
)
HAIR_COLORS = ("#61312a", "#2b3044", "#7c4322", "#1e293b", "#4a2b18", "#3b2421", "#5a3250", "#2f3e46", "#8c4a27", "#3d2c4f")
COAT_COLORS = (
    ("#1d3557", "#122238"),
    ("#3c2f6b", "#251d47"),
    ("#1b2a36", "#101b24"),
    ("#451d2d", "#2b111c"),
    ("#522a16", "#361a0c"),
    ("#1f3a68", "#142545"),
    ("#132b30", "#0b1a1e"),
    ("#2d3a4b", "#1a2330"),
    ("#3f274a", "#26162e"),
    ("#1f4037", "#122620"),
)

# Semantic profession presets: (id, keywords, hair, eyes, outfit, prop, hat_color, coat_idx, accent)
PROFESSION_PRESETS = (
    ("designer", ("设计", "designer", "ui", "ux", "视觉", "figma", "原型", "美术", "插画", "artist"),
     "beret", "plain", "scarf", "palette", "#ff5c7c", 0, "#38e8ff"),
    ("architect", ("架构", "architect", "schema", "系统设计", "rfc"),
     "parted", "square_glasses", "blazer", "blueprint", "#4c5678", 1, "#7ceeff"),
    ("devops", ("运维", "devops", "sre", "infra", "docker", "k8s", "部署", "ci"),
     "beanie", "visor", "hoodie", "terminal", "#ff944d", 2, "#36f199"),
    ("qa", ("测试", "qa", "tester", "回归", "用例", "fuzz", "verify", "质检"),
     "cap", "plain", "vest", "magnifier", "#d93d5c", 3, "#f5c451"),
    ("security", ("安全", "security", "audit", "漏洞", "渗透", "权限", "风控"),
     "hood", "visor", "vest", "shield", "#2dd4bf", 6, "#2dd4bf"),
    ("legal", ("法务", "律师", "合规", "legal", "lawyer", "counsel", "compliance", "合同"),
     "parted", "square_glasses", "blazer", "briefcase", "#334155", 5, "#f5c451"),
    ("data", ("数据", "分析", "算法", "财务", "会计", "data", "analyst", "finance", "ml", "ai"),
     "bob", "round_glasses", "labcoat", "chart", "#38e8ff", 7, "#38e8ff"),
    ("writer", ("文案", "编辑", "文档", "翻译", "内容", "writer", "copy", "editor", "docs", "translator"),
     "ponytail", "round_glasses", "sweater", "quill", "#b78bfa", 8, "#ffe484"),
    ("support", ("客服", "人事", "hr", "顾问", "心理", "support", "coach", "advisor", "recruiter"),
     "bob", "plain", "sweater", "mug", "#f472b6", 9, "#ff944d"),
    ("pm", ("产品", "pm", "product", "prd", "需求", "项目经理", "scrum"),
     "parted", "plain", "blazer", "clipboard", "#60a5fa", 5, "#f5c451"),
    ("growth", ("销售", "增长", "市场", "运营", "growth", "sales", "marketing", "gtm", "商务"),
     "headband", "plain", "vest", "megaphone", "#ff944d", 4, "#f5c451"),
    ("engineer", ("工程", "研发", "开发", "前端", "后端", "全栈", "移动", "ios", "android", "engineer", "dev", "code", "api"),
     "hood", "plain", "hoodie", "terminal", "#36f199", 2, "#36f199"),
)
PRESET_BY_NAME = {p[0]: p for p in PROFESSION_PRESETS}


HOST_BADGES: dict[str, tuple[str, str]] = {
    "antigravity": ("Antigravity", "#38e8ff"),
    "claude-code": ("Claude Code", "#ff944d"),
    "codex": ("Codex", "#36f199"),
    "cursor": ("Cursor", "#60a5fa"),
    "opencode": ("OpenCode", "#b78bfa"),
    "trae": ("Trae", "#f472b6"),
    "hermes": ("Hermes", "#f5c451"),
    "kimi": ("Kimi", "#5eead4"),
    "gemini": ("Gemini CLI", "#818cf8"),
    "copilot": ("Copilot", "#a3e635"),
    "cli": ("CLI", "#8f9db8"),
}

ORIGIN_SID_RE = re.compile(r"来源会话[：:]\s*([^\s\n]+)")


def _host_meta(raw_host: str | None) -> tuple[str, str, str]:
    hid = (raw_host or "cli").strip().lower() or "cli"
    if hid in HOST_BADGES:
        label, color = HOST_BADGES[hid]
        return hid, label, color
    ad = adapters.ADAPTERS.get(hid)
    if ad:
        return hid, ad.display_name, "#8f9db8"
    return hid, hid.upper(), "#8f9db8"


def _approx_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return max(1, int(cjk / 1.5 + other / 3.8))


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        cleaned = ts.strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"
        dt = datetime.fromisoformat(cleaned)
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _accent_for(role_id: str, idx: int) -> str:
    if role_id == roles.MASTER:
        return ROLE_ACCENTS[0]
    return ROLE_ACCENTS[1 + ((idx - 1) % (len(ROLE_ACCENTS) - 1))]


def _kw_match(text: str, kw: str) -> bool:
    if kw.isascii():
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])", text))
    return kw in text


def _match_preset(card: dict):
    name_low = (card.get("name") or "").casefold()
    for preset in PROFESSION_PRESETS:
        if any(_kw_match(name_low, kw) for kw in preset[1]):
            return preset
    blob = " ".join([
        card.get("scope_do", ""),
        " ".join(card.get("triggers", [])),
        " ".join(card.get("abilities", [])),
    ]).casefold()
    for preset in PROFESSION_PRESETS:
        if any(_kw_match(blob, kw) for kw in preset[1]):
            return preset
    return None


def _sprite_seed(role_id: str) -> int:
    return int(hashlib.sha256(role_id.encode("utf8")).hexdigest()[:12], 16)


def resolve_avatar(card: dict, idx: int, seen_signatures: set[tuple]) -> tuple[str, dict]:
    """Resolve a tailored, collision-resistant modular pixel avatar for any persona (1 to infinite)."""
    rid = card["id"]
    seed = _sprite_seed(rid)
    accent = _accent_for(rid, idx)

    if rid == roles.MASTER:
        return "billy", {
            "kind": "billy",
            "hair": "messy",
            "eyes": "shades",
            "outfit": "trench",
            "prop": "none",
            "pal": {
                "H": "#7c4322", "h": "#a45d31", "S": "#f5c29b", "s": "#d6966e",
                "E": "#0a0d14", "G": "#e2f4ff", "C": "#26324d", "c": "#151c2e",
                "A": "#f5c451", "B": "#141720",
            },
        }

    # Tier 1: Explicit user/agent avatar override in role card frontmatter
    raw_override = (card.get("avatar") or "").strip().lower()
    explicit_tokens = [tok for tok in raw_override.replace(":", "+").split("+") if tok] if raw_override else []

    matched = None
    for tok in explicit_tokens:
        if tok in PRESET_BY_NAME:
            matched = PRESET_BY_NAME[tok]
            break

    # Tier 2: Semantic profession matching across 20+ professions (role name priority + ASCII word boundary)
    if matched is None:
        matched = _match_preset(card)

    skin, skin_s = SKIN_TONES[seed % len(SKIN_TONES)]
    if matched:
        kind, _, hair, eyes, outfit, prop, hat_col, coat_idx, prop_accent = matched
        coat, coat_s = COAT_COLORS[coat_idx]
        hair_col = HAIR_COLORS[(seed >> 4) % len(HAIR_COLORS)]
        # Anti-collision: if another persona in the same project already shares this exact archetype
        # (e.g., Frontend + Backend + Mobile), vary headgear/coat/accent deterministically so they never clone!
        sig = (hair, eyes, outfit, prop, coat_idx)
        if sig in seen_signatures:
            alt_hairs = ("spiky", "parted", "bob", "beanie", "ponytail", "messy")
            hair = alt_hairs[(seed >> 8) % len(alt_hairs)]
            coat, coat_s = COAT_COLORS[(coat_idx + 1 + (seed >> 12)) % len(COAT_COLORS)]
            hat_col = accent
            prop_accent = accent
        seen_signatures.add((hair, eyes, outfit, prop, coat))
    else:
        # Tier 3: Infinite deterministic procedural RPG character (>46,000 combinations!)
        kind = "custom"
        hair = HAIR_PARTS[seed % len(HAIR_PARTS)]
        eyes = EYE_PARTS[(seed >> 4) % len(EYE_PARTS)]
        outfit = OUTFIT_PARTS[(seed >> 8) % len(OUTFIT_PARTS)]
        prop = PROP_PARTS[1 + ((seed >> 12) % (len(PROP_PARTS) - 1))]
        hair_col = HAIR_COLORS[(seed >> 16) % len(HAIR_COLORS)]
        coat, coat_s = COAT_COLORS[(seed >> 20) % len(COAT_COLORS)]
        hat_col = accent
        prop_accent = accent

    # Apply any explicit part-level overrides (e.g. --avatar beret+round_glasses+quill)
    for tok in explicit_tokens:
        if tok in HAIR_PARTS:
            hair = tok
        elif tok in EYE_PARTS:
            eyes = tok
        elif tok in OUTFIT_PARTS:
            outfit = tok
        elif tok in PROP_PARTS:
            prop = tok

    return kind, {
        "kind": kind,
        "hair": hair,
        "eyes": eyes,
        "outfit": outfit,
        "prop": prop,
        "pal": {
            "H": hair_col, "h": hat_col, "S": skin, "s": skin_s,
            "E": "#0a0e17", "G": "#d4f7ff", "C": coat, "c": coat_s,
            "A": prop_accent, "B": "#121621",
        },
    }


def collect_state(
    ctx: scope.Scope,
    db,
    *,
    demo: bool = False,
    replay_steps: list[dict] | None = None,
) -> dict:
    """Build a complete, read-only JSON snapshot of the project's unified .billy/ persona team."""
    cfg = scope.load_config(ctx)
    default_lang = "en" if demo else i18n.resolve_lang(cfg.get("lang"))
    all_cards = roles.cards(ctx)
    card_by_id = {c["id"]: c for c in all_cards}
    all_handoffs = handoffs.listing(ctx, db, limit=40)["handoffs"]
    for h in all_handoffs:
        sh, sh_lbl, sh_col = _host_meta(h.get("source_host"))
        h["source_host"] = sh
        h["source_host_label"] = sh_lbl
        h["source_host_color"] = sh_col
    drafts = role_skills.list_drafts(ctx)["drafts"]
    search_mode = store.search_mode(db)

    # Fetch active memories + peer grants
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
    for row in mem_rows:
        item = memory.item(row)
        owner = item["owner"]
        granted = grants_map.get(item["id"], [])
        sh, sh_lbl, sh_col = _host_meta(item.get("source_host"))
        item["source_host"] = sh
        item["source_host_label"] = sh_lbl
        item["source_host_color"] = sh_col
        item["owner_name"] = card_by_id.get(owner, {}).get("name", owner)
        item["granted_readers"] = granted
        item["granted_names"] = [card_by_id.get(r, {}).get("name", r) for r in granted]
        memories_list.append(item)

        bucket = mem_counts.setdefault(owner, {"private": 0, "shared": 0, "public": 0})
        bucket[item["visibility"]] = bucket.get(item["visibility"], 0) + 1

    # Recent team activity events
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
        eh, eh_lbl, eh_col = _host_meta(r["host"])
        events_list.append({
            "id": r["id"],
            "host": eh,
            "host_label": eh_lbl,
            "host_color": eh_col,
            "kind": r["kind"],
            "role_id": rid,
            "role_name": card_by_id.get(rid, {}).get("name", rid or "Billy"),
            "payload": payload,
            "created_at": r["created_at"],
        })

    # Per-role session & agent-host provenance aggregation
    role_sess_map: dict[str, dict[tuple[str, str], dict]] = {}
    role_host_seen: dict[str, set[str]] = {}
    sid_host_lookup: dict[str, tuple[str, str]] = {}
    for srow in db.execute(
        "SELECT host, sid, created_at FROM sessions WHERE project=? ORDER BY ident DESC",
        (ctx.project,),
    ).fetchall():
        sh, _, _ = _host_meta(srow["host"])
        prev = sid_host_lookup.get(srow["sid"])
        if prev is None or (prev[0] == "cli" and sh != "cli"):
            sid_host_lookup[srow["sid"]] = (sh, srow["created_at"] or "")

    def _touch_session(
        rid: str,
        raw_host: str | None,
        sid: str,
        *,
        source: str,
        summary: str = "",
        ts: str = "",
        inc_action: int = 0,
        inc_memory: int = 0,
        inc_handoff: int = 0,
    ) -> None:
        sid = (sid or "").strip()
        if not rid or not sid:
            return
        sh, sh_lbl, sh_col = _host_meta(raw_host)
        if sh == "cli" and sid in sid_host_lookup and sid_host_lookup[sid][0] != "cli":
            sh, sh_lbl, sh_col = _host_meta(sid_host_lookup[sid][0])
        role_host_seen.setdefault(rid, set()).add(sh)
        bucket = role_sess_map.setdefault(rid, {})
        key = (sh, sid)
        # Upgrade an earlier 'cli' fallback entry for the same sid when a real agent host is known
        if sh != "cli" and ("cli", sid) in bucket and key not in bucket:
            migrated = bucket.pop(("cli", sid))
            migrated["host"] = sh
            migrated["host_label"] = sh_lbl
            migrated["host_color"] = sh_col
            bucket[key] = migrated
        entry = bucket.get(key)
        if entry is None:
            entry = {
                "sid": sid,
                "host": sh,
                "host_label": sh_lbl,
                "host_color": sh_col,
                "sources": [],
                "summary": "",
                "last_seen": "",
                "action_count": 0,
                "memory_count": 0,
                "handoff_count": 0,
            }
            bucket[key] = entry
        if source and source not in entry["sources"]:
            entry["sources"].append(source)
        if summary and not entry["summary"]:
            entry["summary"] = summary
        if ts and ts > entry["last_seen"]:
            entry["last_seen"] = ts
        entry["action_count"] += inc_action
        entry["memory_count"] += inc_memory
        entry["handoff_count"] += inc_handoff

    for arow in db.execute(
        """SELECT s.host, s.sid, s.created_at, a.role_id, t.topic, t.outcome, a.action
           FROM actions a
           JOIN turns t ON a.turn = t.ident
           JOIN sessions s ON t.session = s.ident
           WHERE s.project=?
           ORDER BY t.ident DESC, a.rowid DESC""",
        (ctx.project,),
    ).fetchall():
        _touch_session(
            arow["role_id"],
            arow["host"],
            arow["sid"],
            source="action",
            summary=arow["topic"] or arow["action"] or arow["outcome"] or "",
            ts=arow["created_at"] or "",
            inc_action=1,
        )

    for grow in db.execute(
        """SELECT s.host, s.sid, s.created_at, g.role_id, g.kind
           FROM growth g
           JOIN sessions s ON g.session = s.ident
           WHERE s.project=?
           ORDER BY g.rowid DESC""",
        (ctx.project,),
    ).fetchall():
        _touch_session(
            grow["role_id"],
            grow["host"],
            grow["sid"],
            source=grow["kind"] or "growth",
            ts=grow["created_at"] or "",
        )

    for m in memories_list:
        if m.get("source_sid"):
            _touch_session(
                m["owner"],
                m.get("source_host"),
                m["source_sid"],
                source="memory",
                summary=m["conclusion"][:80],
                ts=m.get("updated_at") or m.get("created_at") or "",
                inc_memory=1,
            )
        elif m.get("source_host") and m["source_host"] != "cli":
            role_host_seen.setdefault(m["owner"], set()).add(m["source_host"])

    for h in all_handoffs:
        if h.get("source_sid"):
            _touch_session(
                h["from_role"],
                h.get("source_host"),
                h["source_sid"],
                source="handoff",
                summary=h.get("task_title") or "",
                ts=h.get("created_at") or "",
                inc_handoff=1,
            )
        elif h.get("source_host") and h["source_host"] != "cli":
            role_host_seen.setdefault(h["from_role"], set()).add(h["source_host"])

    for e in events_list:
        if e["role_id"] and e["host"] != "cli":
            role_host_seen.setdefault(e["role_id"], set()).add(e["host"])
        orig_sid = (e["payload"] or {}).get("origin_sid")
        if e["role_id"] and orig_sid:
            _touch_session(
                e["role_id"],
                e["host"],
                orig_sid,
                source="born",
                ts=e["created_at"] or "",
            )

    for c in all_cards:
        m_orig = ORIGIN_SID_RE.search(c.get("background") or "")
        if m_orig:
            osid = m_orig.group(1)
            ohost, ots = sid_host_lookup.get(osid, ("cli", ""))
            _touch_session(c["id"], ohost, osid, source="born", ts=ots)

    ho_in: dict[str, int] = {}
    ho_out: dict[str, int] = {}
    for h in all_handoffs:
        ho_out[h["from_role"]] = ho_out.get(h["from_role"], 0) + 1
        ho_in[h["to_role"]] = ho_in.get(h["to_role"], 0) + 1

    # Determine ALL currently on-duty personas in parallel from brief / finish / abort events
    default_budget = int(cfg.get("brief_budget_tokens", 2500))
    timeout_minutes = int(cfg.get("spotlight_timeout_minutes", 30))
    now_utc = datetime.now(timezone.utc)

    duty_rows = db.execute(
        "SELECT id, kind, role_id, payload, created_at FROM ("
        "  SELECT id, kind, role_id, payload, created_at FROM events "
        "  WHERE project=? AND kind IN ('brief', 'finish', 'abort') "
        "  ORDER BY id DESC LIMIT 120"
        ") ORDER BY id ASC",
        (ctx.project,),
    ).fetchall()

    on_duty_map: dict[str, dict] = {}
    last_finished_brief: dict | None = None
    last_brief_by_role: dict[str, dict] = {}
    for row in duty_rows:
        rid = row["role_id"] or ""
        if rid not in card_by_id:
            continue
        try:
            payload = json.loads(row["payload"] or "{}")
        except ValueError:
            payload = {}
        kind = row["kind"]
        if kind == "brief":
            entry = {
                "role_id": rid,
                "role_name": card_by_id[rid]["name"],
                "status": "in_spot",
                "task": payload.get("task") or "Working in The Spot",
                "estimated_tokens": int(payload.get("estimated_tokens") or 0),
                "budget_tokens": int(payload.get("budget_tokens") or default_budget),
                "started_at": row["created_at"],
                "event_id": row["id"],
            }
            on_duty_map[rid] = entry
            last_brief_by_role[rid] = entry
        elif kind == "finish":
            prev = on_duty_map.pop(rid, None) or last_brief_by_role.get(rid)
            if prev:
                last_finished_brief = dict(prev, status="completed")
            else:
                last_finished_brief = {
                    "role_id": rid,
                    "role_name": card_by_id[rid]["name"],
                    "status": "completed",
                    "task": payload.get("task") or "Completed task",
                    "estimated_tokens": 0,
                    "budget_tokens": default_budget,
                    "started_at": row["created_at"],
                    "event_id": row["id"],
                }
        elif kind == "abort":
            on_duty_map.pop(rid, None)

    spotlights: list[dict] = []
    timed_out_count = 0
    for entry in sorted(on_duty_map.values(), key=lambda x: x["event_id"]):
        if timeout_minutes > 0:
            started_dt = _parse_iso(entry.get("started_at"))
            if started_dt is not None and (now_utc - started_dt) > timedelta(minutes=timeout_minutes):
                timed_out_count += 1
                continue
        if entry["estimated_tokens"] <= 0:
            card_ref = card_by_id.get(entry["role_id"], {})
            entry["estimated_tokens"] = min(
                entry["budget_tokens"],
                max(180, _approx_tokens(card_ref.get("background", "") + card_ref.get("personality", "") + entry["task"])),
            )
        spotlights.append({
            "role_id": entry["role_id"],
            "role_name": entry["role_name"],
            "status": "in_spot",
            "task": entry["task"],
            "estimated_tokens": entry["estimated_tokens"],
            "budget_tokens": entry["budget_tokens"],
            "started_at": entry["started_at"],
        })

    # Backward-compatible primary spotlight summary
    spot_role_id = roles.MASTER
    spot_status = "orchestrating"
    spot_task = "Ready to route tasks & coordinate project specialists"
    spot_tokens = 0
    spot_budget = default_budget
    spot_started_at = None

    if spotlights:
        primary = spotlights[-1]
        spot_role_id = primary["role_id"]
        spot_status = "in_spot"
        spot_task = primary["task"]
        spot_tokens = primary["estimated_tokens"]
        spot_budget = primary["budget_tokens"]
        spot_started_at = primary["started_at"]
    elif last_finished_brief is not None:
        spot_role_id = last_finished_brief["role_id"]
        spot_status = "completed"
        spot_task = last_finished_brief["task"]
        spot_tokens = last_finished_brief["estimated_tokens"]
        spot_budget = last_finished_brief["budget_tokens"]
        spot_started_at = last_finished_brief["started_at"]
    elif events_list:
        top = events_list[0]
        if top["kind"] != "abort" and top["role_id"] in card_by_id:
            spot_role_id = top["role_id"]
            spot_task = top["payload"].get("task") or spot_task

    roles_payload = []
    seen_sigs: set[tuple] = set()
    for idx, c in enumerate(all_cards):
        rid = c["id"]
        counts = mem_counts.get(rid, {"private": 0, "shared": 0, "public": 0})
        sprite_kind, avatar_spec = resolve_avatar(c, idx, seen_sigs)
        sess_list = sorted(
            role_sess_map.get(rid, {}).values(),
            key=lambda x: (x["last_seen"], x["action_count"] + x["memory_count"] + x["handoff_count"]),
            reverse=True,
        )[:20]
        raw_hosts = sorted(role_host_seen.get(rid, set()))
        if len(raw_hosts) > 1 and "cli" in raw_hosts:
            raw_hosts = [h for h in raw_hosts if h != "cli"]
        agent_hosts = [
            {"id": h_id, "label": h_lbl, "color": h_col}
            for h_id, h_lbl, h_col in (_host_meta(h) for h in raw_hosts)
        ]
        roles_payload.append({
            "id": rid,
            "name": c["name"],
            "status": c["status"],
            "is_master": rid == roles.MASTER,
            "accent": _accent_for(rid, idx),
            "sprite_kind": sprite_kind,
            "avatar_spec": avatar_spec,
            "avatar": c.get("avatar", ""),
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
            "sessions": sess_list,
            "session_count": len(sess_list),
            "agent_hosts": agent_hosts,
        })

    # Exclusive memory isolation stats for the persona in The Spot
    exclusive_isolated = sum(
        1 for m in memories_list
        if m["visibility"] == "private" and m["owner"] != spot_role_id
    )
    visible_to_spot = sum(
        1 for m in memories_list
        if m["owner"] == spot_role_id
        or m["visibility"] == "public"
        or (m["visibility"] == "shared" and spot_role_id in m["granted_readers"])
    )
    if spot_tokens <= 0:
        spot_card = card_by_id.get(spot_role_id, {})
        spot_tokens = min(
            spot_budget,
            max(180, _approx_tokens(spot_card.get("background", "") + spot_card.get("personality", "") + spot_task) + visible_to_spot * 42),
        )

    project_name = Path(ctx.project).name if ctx.project and ctx.project != "*" else "global"
    active_count = sum(1 for r in roles_payload if r["status"] == "active")
    dormant_count = sum(1 for r in roles_payload if r["status"] == "dormant")
    pending_handoffs = sum(1 for h in all_handoffs if h["status"] in ("pending", "accepted"))

    return {
        "version": "2.4.2",
        "demo": demo,
        "lang": default_lang,
        "supported_langs": [{"code": k, "label": i18n.LANG_LABELS[k]} for k in i18n.SUPPORTED_LANGS],
        "i18n": i18n.UI_STRINGS,
        "updated_at": scope.now_iso(),
        "project": {
            "name": project_name,
            "path": ctx.project,
            "billy_dir": str(ctx.directory),
            "search_mode": search_mode,
            "split_mode": cfg["split_mode"],
            "style": cfg["style"],
            "brief_budget_tokens": spot_budget,
            "spotlight_timeout_minutes": timeout_minutes,
        },
        "spotlight": {
            "role_id": spot_role_id,
            "role_name": card_by_id.get(spot_role_id, {}).get("name", "Billy"),
            "status": spot_status,
            "task": spot_task,
            "estimated_tokens": spot_tokens,
            "budget_tokens": spot_budget,
            "started_at": spot_started_at,
        },
        "spotlights": spotlights,
        "metrics": {
            "active_roles": active_count,
            "dormant_roles": dormant_count,
            "on_duty_roles": len(spotlights),
            "timed_out_spotlights": timed_out_count,
            "total_memories": len(memories_list),
            "private_memories": sum(1 for m in memories_list if m["visibility"] == "private"),
            "shared_memories": sum(1 for m in memories_list if m["visibility"] == "shared"),
            "public_memories": sum(1 for m in memories_list if m["visibility"] == "public"),
            "pending_handoffs": pending_handoffs,
            "total_handoffs": len(all_handoffs),
            "skill_drafts": len(drafts),
            "exclusive_isolated": exclusive_isolated,
            "visible_to_spot": visible_to_spot,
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
    """Create an isolated temporary .billy/ workspace showcasing a unified project persona team."""
    tmp = tempfile.TemporaryDirectory(prefix="billy-spot-demo-")
    proj = Path(tmp.name) / "pulse-calendar"
    proj.mkdir(parents=True, exist_ok=True)

    ctx = scope.Scope(proj / ".billy", str(proj), False, "cli")
    scope.materialize(ctx)
    scope.save_config(ctx, {"split_mode": "ask", "style": "balanced", "lang": "en"})
    roles.master(ctx)

    with store.database(ctx.directory) as db:
        designer = roles.ensure(
            ctx,
            occupation="Designer",
            background="Product & UI/UX designer focused on calm, high-contrast interfaces.",
            personality="Opinionated about visual hierarchy, tactile spacing, and WCAG AA contrast.",
            scope_do="Design tokens, interaction flows, empty states, and visual specs",
            scope_dont="Never touch backend SQL schemas or deployment scripts",
            abilities=["Design systems & typography scales", "Interactive prototype specs", "Accessibility audits"],
            triggers=["design", "ui", "ux", "layout", "theme", "figma", "css"],
        )
        architect = roles.ensure(
            ctx,
            occupation="Architect",
            background="Systems architect specializing in recurrence engines and timezone integrity.",
            personality="Prefers boring, deterministic data models over clever abstractions.",
            scope_do="SQLite schemas, API contracts, DST/timezone invariants, and failure boundaries",
            scope_dont="Never tweak CSS styling or marketing copy",
            abilities=["RFC-5545 recurrence modeling", "SQLite WAL indexing", "Zero-downtime migrations"],
            triggers=["architecture", "schema", "api", "timezone", "database", "rfc"],
        )
        engineer = roles.ensure(
            ctx,
            occupation="Engineer",
            background="Pragmatic full-stack engineer shipping tested, minimal-dependency features.",
            personality="Writes small focused diffs and proves every fix with a failing test first.",
            scope_do="Implement API endpoints, calendar views, and unit tests",
            scope_dont="Never change product scope without Architect or Designer sign-off",
            abilities=["TypeScript & Python implementation", "Deterministic unit testing", "Performance profiling"],
            triggers=["code", "implement", "fix", "bug", "endpoint", "refactor"],
        )
        qa = roles.ensure(
            ctx,
            occupation="QA",
            background="Adversarial QA engineer obsessed with DST boundaries, leap years, and race conditions.",
            personality="Skeptical until edge cases pass under both UTC and negative-offset timezones.",
            scope_do="Regression matrices, boundary fuzzing, bug reproduction, and release gates",
            scope_dont="Never silently patch production code without filing a handoff",
            abilities=["DST & leap-year boundary testing", "Concurrency race reproduction", "Release checklists"],
            triggers=["test", "qa", "regression", "edge case", "verify", "dst"],
        )
        growth = roles.ensure(
            ctx,
            occupation="Growth",
            background="Developer-first launch strategist for open-source projects.",
            personality="Allergic to hype; leads with verifiable demos and real engineering tradeoffs.",
            scope_do="Positioning, documentation narratives, and launch demos",
            scope_dont="Never exaggerate unbuilt capabilities",
            abilities=["Developer positioning", "Launch storytelling", "Feedback analysis"],
            triggers=["launch", "growth", "readme", "marketing", "copy"],
        )
        roles.state(ctx, growth["id"], "dormant")

        # 1. Designer & Architect enter The Spot in parallel -> finish & hand off to Engineer
        workflow.brief(ctx, db, designer["id"], "Design week-view grid & reminder sheet tokens")
        workflow.brief(ctx, db, architect["id"], "Design RFC-5545 recurrence schema & timezone invariants")
        res_des = workflow.finish(
            ctx, db,
            role=designer["id"],
            task="Design week-view grid & reminder sheet tokens",
            outcome="Shipped dark-neutral token spec, 44px touch targets, and keyboard-first quick-add sheet.",
            to_role=engineer["id"],
            deliverables=["docs/design/week-grid-spec.md", "src/styles/tokens.css"],
            decisions_summary=["Use deep obsidian surface with warm gold focus rings; avoid neon purple gradients"],
            risks=["Mobile swipe-between-days needs 60fps snap lock"],
            next_action="Implement WeekGrid component consuming tokens.css and bind Cmd+K quick-add",
            remember=[
                {
                    "conclusion": "User prefers obsidian-navy surfaces (#080a12) and dislikes generic purple gradients",
                    "conditions": "All UI mockups and visual token updates",
                    "tags": ["theme", "contrast", "preference"],
                    "category": "preference",
                    "portability": "portable",
                    "importance": 5,
                },
                {
                    "conclusion": "Keep reminder cards under 3 lines; collapse extra attendees into a +N pill",
                    "conditions": "Dense overlapping events in week view",
                    "tags": ["layout", "cards"],
                    "category": "pattern",
                    "importance": 4,
                },
            ],
            remember_shared=[
                {
                    "conclusion": "All primary action buttons enforce 44x44px minimum hit area and WCAG AA contrast >= 4.5:1",
                    "conditions": "UI components and visual QA checks",
                    "tags": ["a11y", "tokens", "design-system"],
                    "category": "decision",
                    "importance": 5,
                }
            ],
            sid="sess_des_01",
            turn="t_design_01",
            host="antigravity",
        )

        # Architect records peer-shared decision granted to Engineer & QA + own exclusive note
        arch_mem = memory.put(
            ctx, db,
            owner=architect["id"],
            conclusion="Store recurring events as IANA timezone + local wall-clock + RRULE; never pre-flatten to UTC",
            conditions="Reminder scheduler & recurring event storage",
            tags=["timezone", "dst", "rrule", "sqlite"],
            visibility="shared",
            category="decision",
            importance=5,
            source_sid="sess_arc_02",
            source_host="claude-code",
        )
        memory.share(ctx, db, arch_mem["id"], [engineer["id"], qa["id"]])

        memory.put(
            ctx, db,
            owner=architect["id"],
            conclusion="Keep SQLite WAL autocheckpoint at 1000 pages to prevent write stalls on bulk ICS imports",
            conditions="Bulk calendar import pipeline",
            tags=["sqlite", "wal", "performance"],
            visibility="private",
            category="pattern",
            importance=4,
            source_sid="sess_arc_02",
            source_host="claude-code",
        )
        workflow.finish(
            ctx, db,
            role=architect["id"],
            task="Design RFC-5545 recurrence schema & timezone invariants",
            outcome="Locked IANA tzid + local wall-clock RRULE storage contract for Engineer & QA.",
            sid="sess_arc_02",
            turn="t_arc_01",
            host="claude-code",
        )

        # 2. Engineer takes The Spot -> picks up Handoff #1 -> emits Handoff #2 to QA
        h1_id = res_des["created_handoff"]["id"]
        workflow.brief(ctx, db, engineer["id"], "Implement WeekGrid + recurring reminder SQLite API", handoff_id=h1_id)
        res_eng = workflow.finish(
            ctx, db,
            role=engineer["id"],
            task="Implement WeekGrid + recurring reminder SQLite API",
            outcome="Built WeekGrid + Cmd+K quick-add + RFC-5545 recurrence endpoint with 28 passing tests.",
            to_role=qa["id"],
            deliverables=["src/components/WeekGrid.tsx", "api/recurrence.py", "tests/test_recurrence.py"],
            decisions_summary=["Evaluated RRULE lazily in 30-day windows to keep query latency under 12ms"],
            risks=["Spring-forward 02:30 local time shift needs explicit America/Los_Angeles regression tests"],
            next_action="Run DST transition & cross-midnight reminder matrix against api/recurrence.py",
            remember=[
                {
                    "conclusion": "Run pytest under both TZ=UTC and TZ=America/Los_Angeles to catch implicit local-tz leaks",
                    "conditions": "Local test runs before pushing recurrence changes",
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
            sid="sess_eng_03",
            turn="t_eng_02",
            host="codex",
        )

        # 3. QA steps into The Spot -> verifies DST & logs team-wide P5 pitfall
        h2_id = res_eng["created_handoff"]["id"]
        workflow.brief(ctx, db, qa["id"], "Verify DST spring-forward & cross-midnight reminder edge cases", handoff_id=h2_id)
        memory.put(
            ctx, db,
            owner=qa["id"],
            conclusion="Caught P0 pitfall: 02:30 America/Los_Angeles reminder on DST spring-forward was skipped instead of shifting to 03:00",
            conditions="Non-existent local wall times during DST spring-forward",
            tags=["dst", "pitfall", "bug", "timezone"],
            visibility="public",
            category="pitfall",
            importance=5,
            source_sid="sess_qa_04",
            source_host="cursor",
        )
        memory.put(
            ctx, db,
            owner=qa["id"],
            conclusion="QA fuzz seed 0x24B reproduces multi-day spanning event overlap in WeekGrid",
            conditions="Visual regression fuzzing",
            tags=["fuzz", "weekgrid"],
            visibility="private",
            category="fact",
            importance=3,
            source_sid="sess_qa_04",
            source_host="cursor",
        )

        role_skills.draft(
            ctx,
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
                "label_zh": "1. 分裂专家",
                "role_id": designer["id"],
                "status": "in_spot",
                "task": "Design week-view grid & reminder sheet tokens",
                "tokens": 890,
                "spotlights": [
                    {
                        "role_id": designer["id"],
                        "status": "in_spot",
                        "task": "Design week-view grid & reminder sheet tokens",
                        "estimated_tokens": 890,
                        "budget_tokens": 2500,
                    },
                ],
                "active_handoff_id": None,
                "caption": "Billy splits Designer into The Spot — clean 890-token brief, focused solely on UI tokens & visual flow.",
                "caption_zh": "比利将「Designer」送入聚光灯 — 仅 890 token 干净简报，专注视觉与交互，不被后端细节干扰。",
            },
            {
                "id": "step_2",
                "label": "2. Parallel ×2",
                "label_zh": "2. 双灯并行",
                "role_id": designer["id"],
                "status": "in_spot",
                "task": "Designer (UI tokens) & Architect (RRULE schema) working in parallel",
                "tokens": 890,
                "spotlights": [
                    {
                        "role_id": designer["id"],
                        "status": "in_spot",
                        "task": "Design week-view grid & reminder sheet tokens",
                        "estimated_tokens": 890,
                        "budget_tokens": 2500,
                    },
                    {
                        "role_id": architect["id"],
                        "status": "in_spot",
                        "task": "Design RFC-5545 recurrence schema & timezone invariants",
                        "estimated_tokens": 960,
                        "budget_tokens": 2500,
                    },
                ],
                "active_handoff_id": None,
                "caption": "Designer & Architect work in parallel inside an expanded spotlight — isolated contexts & independent token budgets, zero cross-pollution.",
                "caption_zh": "设计师与架构师同站扩大的聚光灯下并行执勤 — 独立上下文、独立 token 预算，双线推进互不污染。",
            },
            {
                "id": "step_3",
                "label": "3. Handoff #1",
                "label_zh": "3. 交接单 #1",
                "role_id": designer["id"],
                "status": "completed",
                "task": "Shipped tokens.css → emitting Handoff #1 to Engineer",
                "tokens": 890,
                "spotlights": [],
                "active_handoff_id": h1_id,
                "caption": "Designer finishes & fires structured Handoff #1 to Engineer. Aesthetic prefs stay in Designer's exclusive memory.",
                "caption_zh": "设计师退场并向工程师发出结构化交接单 #1；个人审美偏好留在独家记忆，设计规范全队共享。",
            },
            {
                "id": "step_4",
                "label": "4. Engineer",
                "label_zh": "4. 工程师接棒",
                "role_id": engineer["id"],
                "status": "in_spot",
                "task": "Implement WeekGrid + recurring reminder SQLite API",
                "tokens": 1140,
                "spotlights": [
                    {
                        "role_id": engineer["id"],
                        "status": "in_spot",
                        "task": "Implement WeekGrid + recurring reminder SQLite API",
                        "estimated_tokens": 1140,
                        "budget_tokens": 2500,
                    },
                ],
                "active_handoff_id": h2_id,
                "caption": "Engineer steps into The Spot (1,140 tok brief), inheriting Handoff #1 + Architect's RRULE decision, then emits Handoff #2 to QA.",
                "caption_zh": "工程师接棒进入聚光灯（1,140 tok 独立简报），承接交接单 #1 与架构师 RRULE 决策，完成后向 QA 发出交接单 #2。",
            },
            {
                "id": "step_5",
                "label": "5. QA Audit",
                "label_zh": "5. QA 验收入库",
                "role_id": qa["id"],
                "status": "in_spot",
                "task": "Verify DST spring-forward & cross-midnight reminder edge cases",
                "tokens": 1020,
                "spotlights": [
                    {
                        "role_id": qa["id"],
                        "status": "in_spot",
                        "task": "Verify DST spring-forward & cross-midnight reminder edge cases",
                        "estimated_tokens": 1020,
                        "budget_tokens": 2500,
                    },
                ],
                "active_handoff_id": h2_id,
                "caption": "QA steps into The Spot (1,020 tok isolated brief), catches a P0 DST bug, and writes a P5 team pitfall to .billy/billy.db.",
                "caption_zh": "QA 站上聚光灯（1,020 tok 隔离上下文），揪出 P0 夏令时 Bug 并写入全队共享避坑记忆。",
            },
        ]

    return tmp, ctx, replay_steps
