"""Read-only session detail & local Agent transcript viewer for 24 Billys Spotlight UI."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import codex_history
import handoffs
import memory
import roles
import scope
import ui_state

SAFE_SID_RE = re.compile(r"^[A-Za-z0-9._:@-]{1,128}$")
MAX_TRANSCRIPT_BYTES = 8 * 1024 * 1024  # 8 MB safety ceiling per file


def _is_safe_sid(sid: str) -> bool:
    return bool(sid and SAFE_SID_RE.fullmatch(sid) and ".." not in sid)


def _project_has_sid(ctx: scope.Scope, db, sid: str) -> bool:
    if not _is_safe_sid(sid):
        return False
    checks = (
        ("SELECT 1 FROM sessions WHERE project=? AND sid=? LIMIT 1", (ctx.project, sid)),
        ("SELECT 1 FROM memories WHERE project=? AND source_sid=? LIMIT 1", (ctx.project, sid)),
        ("SELECT 1 FROM handoffs WHERE project=? AND source_sid=? LIMIT 1", (ctx.project, sid)),
    )
    for sql, params in checks:
        if db.execute(sql, params).fetchone():
            return True
    for r in db.execute(
        "SELECT payload FROM events WHERE project=? AND payload LIKE ? LIMIT 20",
        (ctx.project, f"%{sid}%"),
    ).fetchall():
        try:
            payload = json.loads(r["payload"] or "{}")
        except ValueError:
            continue
        if payload.get("origin_sid") == sid or payload.get("sid") == sid:
            return True
    for card in roles.cards(ctx):
        m = ui_state.ORIGIN_SID_RE.search(card.get("background") or "")
        if m and m.group(1) == sid:
            return True
    return False


def _resolve_session_host(ctx: scope.Scope, db, sid: str, hint_host: str | None = None) -> str:
    candidates: list[str] = []
    if hint_host:
        candidates.append(hint_host.strip().lower())
    for row in db.execute(
        "SELECT host FROM sessions WHERE project=? AND sid=? ORDER BY ident DESC",
        (ctx.project, sid),
    ).fetchall():
        candidates.append((row["host"] or "cli").strip().lower())
    for row in db.execute(
        "SELECT source_host FROM memories WHERE project=? AND source_sid=? ORDER BY rowid DESC LIMIT 5",
        (ctx.project, sid),
    ).fetchall():
        candidates.append((row["source_host"] or "cli").strip().lower())
    for row in db.execute(
        "SELECT source_host FROM handoffs WHERE project=? AND source_sid=? ORDER BY id DESC LIMIT 5",
        (ctx.project, sid),
    ).fetchall():
        candidates.append((row["source_host"] or "cli").strip().lower())
    for h in candidates:
        if h and h != "cli":
            return h
    return candidates[0] if candidates else "cli"


def _extract_text_blocks(content) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, dict):
                itype = item.get("type")
                if itype in ("text", "input_text", "output_text", None):
                    txt = item.get("text") or item.get("content")
                    if isinstance(txt, str) and txt.strip():
                        parts.append(txt.strip())
        return "\n".join(parts).strip()
    return ""


def _clip_messages(messages: list[dict], max_messages: int, max_chars: int = 2400) -> tuple[list[dict], bool, int]:
    total = len(messages)
    truncated = total > max_messages
    sliced = messages[-max_messages:] if truncated else messages
    out = []
    for msg in sliced:
        text = (msg.get("text") or "").strip()
        if not text:
            continue
        clipped = len(text) > max_chars
        out.append({
            "role": msg.get("role") or "assistant",
            "text": (text[:max_chars] + "…") if clipped else text,
            "ts": msg.get("ts") or "",
            "clipped": clipped,
        })
    return out, truncated, total


def _safe_under(path: Path, root: Path) -> bool:
    try:
        return path.resolve().is_relative_to(root.resolve())
    except OSError:
        return False


def _read_jsonl_lines(path: Path) -> list[dict]:
    try:
        size = path.stat().st_size
    except OSError:
        return []
    if size <= 0:
        return []
    try:
        with path.open("rb") as fh:
            if size > MAX_TRANSCRIPT_BYTES:
                fh.seek(size - MAX_TRANSCRIPT_BYTES)
                fh.readline()  # drop partial first line
            raw = fh.read().decode("utf8", errors="replace")
    except OSError:
        return []
    parsed: list[dict] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            parsed.append(obj)
    return parsed


def _read_claude_code(sid: str, max_messages: int) -> dict | None:
    base = Path(os.environ.get("BILLY_CLAUDE_DIR", "~/.claude/projects")).expanduser()
    if not base.is_dir():
        return None
    matches: list[Path] = []
    for pattern in (f"*/{sid}.jsonl", f"*/*/{sid}.jsonl"):
        for p in base.glob(pattern):
            if p.is_file() and _safe_under(p, base):
                matches.append(p)
        if matches:
            break
    if not matches:
        return None
    target = max(matches, key=lambda p: p.stat().st_mtime)
    messages: list[dict] = []
    for obj in _read_jsonl_lines(target):
        etype = obj.get("type")
        if etype not in ("user", "assistant"):
            continue
        if obj.get("isMeta"):
            continue
        msg = obj.get("message")
        if not isinstance(msg, dict):
            continue
        role = msg.get("role") or etype
        if role not in ("user", "assistant"):
            continue
        text = _extract_text_blocks(msg.get("content"))
        if not text:
            continue
        messages.append({"role": role, "text": text, "ts": str(obj.get("timestamp") or "")})
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return {
        "status": "available",
        "source": "claude-code",
        "path": str(target),
        "messages": clipped,
        "truncated": truncated,
        "total_messages": total,
    }


def _read_codex_files(sid: str, max_messages: int) -> dict | None:
    base = Path(os.environ.get("BILLY_CODEX_DIR", "~/.codex")).expanduser()
    if not base.is_dir():
        return None
    matches: list[Path] = []
    for sub in ("sessions", "archived_sessions"):
        root = base / sub
        if not root.is_dir():
            continue
        for p in root.rglob(f"*{sid}*.jsonl"):
            if p.is_file() and _safe_under(p, base):
                matches.append(p)
        if matches:
            break
    if not matches:
        return None
    target = max(matches, key=lambda p: p.stat().st_mtime)
    messages: list[dict] = []
    for obj in _read_jsonl_lines(target):
        ts = str(obj.get("timestamp") or "")
        etype = obj.get("type")
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        if etype == "response_item" and payload.get("type") == "message":
            role = payload.get("role")
            if role in ("user", "assistant"):
                text = _extract_text_blocks(payload.get("content"))
                if text:
                    messages.append({"role": role, "text": text, "ts": ts})
        elif etype == "event_msg" and payload.get("type") in ("user_message", "agent_message"):
            role = "user" if payload.get("type") == "user_message" else "assistant"
            text = _extract_text_blocks(payload.get("message") or payload.get("text") or payload.get("content"))
            if text:
                messages.append({"role": role, "text": text, "ts": ts})
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return {
        "status": "available",
        "source": "codex",
        "path": str(target),
        "messages": clipped,
        "truncated": truncated,
        "total_messages": total,
    }


def _read_codex(ctx: scope.Scope, db, sid: str, max_messages: int) -> dict | None:
    from_file = _read_codex_files(sid, max_messages)
    if from_file is not None:
        return from_file
    if os.environ.get("BILLY_CODEX_RPC_DISABLE") == "1":
        return None
    try:
        res = codex_history.source(ctx, db, sid)
    except (scope.Error, OSError):
        return None
    if res.get("state") != "available":
        return None
    messages = [
        {"role": "assistant", "text": item.get("text", ""), "ts": item.get("turn", "")}
        for item in res.get("excerpt", [])
        if item.get("text")
    ]
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return {
        "status": "available",
        "source": "codex",
        "path": "codex app-server",
        "messages": clipped,
        "truncated": truncated,
        "total_messages": total,
    }


def _read_antigravity(sid: str, max_messages: int) -> dict | None:
    base = Path(os.environ.get("BILLY_ANTIGRAVITY_DIR", "~/.gemini/antigravity/brain")).expanduser()
    if not base.is_dir():
        return None
    target = base / sid / ".system_generated" / "logs" / "transcript.jsonl"
    if not target.is_file() or not _safe_under(target, base):
        return None
    messages: list[dict] = []
    for obj in _read_jsonl_lines(target):
        ts = str(obj.get("timestamp") or obj.get("created_at") or "")
        role = (obj.get("role") or obj.get("author") or obj.get("type") or "").strip().lower()
        if role in ("human", "user", "user_input", "user_message"):
            norm_role = "user"
        elif role in ("assistant", "model", "agent", "ai", "planner_response", "agent_message"):
            norm_role = "assistant"
        else:
            continue
        text = _extract_text_blocks(
            obj.get("content") or obj.get("text") or obj.get("message") or obj.get("parts")
        )
        if text:
            messages.append({"role": norm_role, "text": text, "ts": ts})
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return {
        "status": "available",
        "source": "antigravity",
        "path": str(target),
        "messages": clipped,
        "truncated": truncated,
        "total_messages": total,
    }


def _read_gemini_cli(sid: str, max_messages: int) -> dict | None:
    base = Path(os.environ.get("BILLY_GEMINI_DIR", "~/.gemini/tmp")).expanduser()
    if not base.is_dir():
        return None
    matches: list[Path] = []
    for p in base.glob(f"*/chats/*{sid}*.json"):
        if p.is_file() and _safe_under(p, base):
            matches.append(p)
    if not matches:
        return None
    target = max(matches, key=lambda p: p.stat().st_mtime)
    try:
        if target.stat().st_size > MAX_TRANSCRIPT_BYTES:
            return None
        data = json.loads(target.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return None
    raw_msgs = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(raw_msgs, list):
        return None
    messages: list[dict] = []
    for item in raw_msgs:
        if not isinstance(item, dict):
            continue
        raw_role = (item.get("type") or item.get("role") or "").strip().lower()
        if raw_role in ("user", "human"):
            role = "user"
        elif raw_role in ("gemini", "model", "assistant"):
            role = "assistant"
        else:
            continue
        text = _extract_text_blocks(item.get("content") or item.get("text"))
        if text:
            messages.append({"role": role, "text": text, "ts": str(item.get("timestamp") or "")})
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return {
        "status": "available",
        "source": "gemini",
        "path": str(target),
        "messages": clipped,
        "truncated": truncated,
        "total_messages": total,
    }


def load_agent_transcript(
    ctx: scope.Scope,
    db,
    sid: str,
    host: str = "cli",
    *,
    max_messages: int = 40,
) -> dict:
    if os.environ.get("BILLY_TRANSCRIPT_DISABLE") == "1" or not _is_safe_sid(sid):
        return {"status": "unavailable", "source": host, "messages": [], "truncated": False, "total_messages": 0}

    order = [host] if host in ("claude-code", "codex", "antigravity", "gemini") else []
    for fallback in ("claude-code", "codex", "antigravity", "gemini"):
        if fallback not in order:
            order.append(fallback)

    for candidate in order:
        res = None
        if candidate == "claude-code":
            res = _read_claude_code(sid, max_messages)
        elif candidate == "codex":
            res = _read_codex(ctx, db, sid, max_messages)
        elif candidate == "antigravity":
            res = _read_antigravity(sid, max_messages)
        elif candidate == "gemini":
            res = _read_gemini_cli(sid, max_messages)
        if res is not None:
            return res

    return {
        "status": "unavailable",
        "source": host,
        "messages": [],
        "truncated": False,
        "total_messages": 0,
    }


def session_detail(
    ctx: scope.Scope,
    db,
    sid: str,
    *,
    host: str | None = None,
    reader: str | None = None,
    include_transcript: bool = True,
    max_messages: int = 40,
) -> dict:
    """Return full Billy-recorded session provenance + read-only local Agent transcript when available."""
    sid = (sid or "").strip()
    if not _project_has_sid(ctx, db, sid):
        raise scope.Error("not_found")

    all_cards = roles.cards(ctx)
    name_map = {c["id"]: c["name"] for c in all_cards}
    resolved_host = _resolve_session_host(ctx, db, sid, hint_host=host)
    hid, hlabel, hcolor = ui_state._host_meta(resolved_host)

    reader_id = None
    if reader:
        try:
            reader_id = roles.resolve_role(ctx, reader)["id"]
        except scope.Error:
            reader_id = None

    # 1. Billy sessions / turns / actions / growth across matching session rows
    sess_rows = db.execute(
        "SELECT ident, host, created_at FROM sessions WHERE project=? AND sid=? ORDER BY ident ASC",
        (ctx.project, sid),
    ).fetchall()
    sess_idents = [r["ident"] for r in sess_rows]
    created_at = sess_rows[0]["created_at"] if sess_rows else ""

    turns: list[dict] = []
    actions: list[dict] = []
    growth: list[dict] = []
    linked_mem_ids: set[str] = set()

    if sess_idents:
        ph = ",".join("?" for _ in sess_idents)
        turns = [
            dict(r)
            for r in db.execute(
                f"SELECT ident, turn, state, topic, outcome, position FROM turns "
                f"WHERE session IN ({ph}) ORDER BY coalesce(position, ident), ident",
                tuple(sess_idents),
            ).fetchall()
        ]
        for a in db.execute(
            f"""SELECT t.turn, a.role_id, a.action, a.result, a.basis
                FROM actions a JOIN turns t ON a.turn = t.ident
                WHERE t.session IN ({ph})
                ORDER BY coalesce(t.position, t.ident), a.rowid""",
            tuple(sess_idents),
        ).fetchall():
            d = dict(a)
            d["role_name"] = name_map.get(d["role_id"], d["role_id"])
            actions.append(d)

        for g in db.execute(
            f"SELECT role_id, kind FROM growth WHERE session IN ({ph}) ORDER BY rowid",
            tuple(sess_idents),
        ).fetchall():
            growth.append({
                "role_id": g["role_id"],
                "role_name": name_map.get(g["role_id"], g["role_id"]),
                "kind": g["kind"],
            })

        for lrow in db.execute(
            f"""SELECT l.memory_id FROM links l JOIN turns t ON l.turn = t.ident
                WHERE t.session IN ({ph})""",
            tuple(sess_idents),
        ).fetchall():
            linked_mem_ids.add(lrow["memory_id"])

    # 2. Memories formed in or sourced from this session (RBAC-aware when reader is specified)
    grants_map: dict[str, list[str]] = {}
    for g in db.execute(
        "SELECT mg.memory_id, mg.reader FROM memory_grants mg "
        "JOIN memories m ON m.id=mg.memory_id WHERE m.project=? AND m.status='active'",
        (ctx.project,),
    ).fetchall():
        grants_map.setdefault(g["memory_id"], []).append(g["reader"])

    mem_rows = db.execute(
        f"SELECT {memory.COLUMNS} FROM memories m "
        "WHERE m.project=? AND m.status='active' AND m.source_sid=? "
        "ORDER BY m.importance DESC, m.updated_at DESC LIMIT 100",
        (ctx.project, sid),
    ).fetchall()
    seen_mids: set[str] = set()
    raw_mems = []
    for row in mem_rows:
        seen_mids.add(row["id"])
        raw_mems.append(row)
    extra_mids = sorted(linked_mem_ids - seen_mids)
    if extra_mids:
        ph = ",".join("?" for _ in extra_mids)
        for row in db.execute(
            f"SELECT {memory.COLUMNS} FROM memories m WHERE m.project=? AND m.status='active' AND m.id IN ({ph})",
            (ctx.project, *extra_mids),
        ).fetchall():
            raw_mems.append(row)

    visible_mems: list[dict] = []
    isolated_mem_count = 0
    for row in raw_mems:
        item = memory.item(row)
        granted = grants_map.get(item["id"], [])
        if reader_id is not None:
            allowed = (
                item["owner"] == reader_id
                or item["visibility"] == "public"
                or (item["visibility"] == "shared" and reader_id in granted)
            )
            if not allowed:
                isolated_mem_count += 1
                continue
        sh, sh_lbl, sh_col = ui_state._host_meta(item.get("source_host"))
        item["owner_name"] = name_map.get(item["owner"], item["owner"])
        item["source_host"] = sh
        item["source_host_label"] = sh_lbl
        item["source_host_color"] = sh_col
        visible_mems.append(item)

    # 3. Handoffs emitted from this session
    ho_rows = db.execute(
        "SELECT * FROM handoffs WHERE project=? AND source_sid=? ORDER BY id DESC LIMIT 40",
        (ctx.project, sid),
    ).fetchall()
    ho_list = []
    for r in ho_rows:
        h = handoffs._row_to_dict(r, name_map)
        sh, sh_lbl, sh_col = ui_state._host_meta(h.get("source_host"))
        h["source_host"] = sh
        h["source_host_label"] = sh_lbl
        h["source_host_color"] = sh_col
        ho_list.append(h)

    # 4. Read-only local Agent transcript
    transcript = (
        load_agent_transcript(ctx, db, sid, hid, max_messages=max_messages)
        if include_transcript
        else {"status": "unavailable", "source": hid, "messages": [], "truncated": False, "total_messages": 0}
    )
    if transcript.get("status") == "available" and hid == "cli" and transcript.get("source"):
        hid, hlabel, hcolor = ui_state._host_meta(transcript["source"])

    return {
        "sid": sid,
        "host": hid,
        "host_label": hlabel,
        "host_color": hcolor,
        "created_at": created_at,
        "turns": [{k: v for k, v in t.items() if k != "ident"} for t in turns],
        "actions": actions,
        "growth": growth,
        "memories": visible_mems,
        "isolated_memories": isolated_mem_count,
        "handoffs": ho_list,
        "transcript": transcript,
    }
