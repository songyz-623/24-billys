"""Read-only session detail, Subagent discovery, and local Agent transcript viewer for 24 Billys Spotlight UI."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import codex_history
import handoffs
import memory
import roles
import scope
import ui_state

SAFE_SID_RE = re.compile(r"^[A-Za-z0-9._:@-]{1,128}$")
BRIEF_ROLE_RE = re.compile(r"#\s*聚光灯简报\s*[·•]\s*([^\n(（]+)")
UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
MAX_TRANSCRIPT_BYTES = 8 * 1024 * 1024  # 8 MB safety ceiling per file
MAX_SUBAGENTS = 30


def _is_safe_sid(sid: str) -> bool:
    return bool(sid and SAFE_SID_RE.fullmatch(sid) and ".." not in sid)


def _mtime_iso(path: Path) -> str:
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    except OSError:
        return ""


def _role_from_brief(text: str) -> str:
    if not text:
        return ""
    m = BRIEF_ROLE_RE.search(text[:600])
    return m.group(1).strip() if m else ""


def _first_preview(messages: list[dict]) -> tuple[str, str]:
    """Return (role_hint_from_brief, short_preview) from parsed messages."""
    for msg in messages:
        if msg.get("role") == "user" and msg.get("text"):
            txt = msg["text"].strip()
            role_hint = _role_from_brief(txt)
            first_line = next((ln.strip() for ln in txt.splitlines() if ln.strip()), "")
            return role_hint, first_line[:90]
    for msg in messages:
        if msg.get("text"):
            first_line = next((ln.strip() for ln in msg["text"].splitlines() if ln.strip()), "")
            return "", first_line[:90]
    return "", ""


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
    if isinstance(content, dict):
        return _extract_text_blocks(content.get("text") or content.get("content") or content.get("parts") or "")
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
                fh.readline()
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


def _read_first_json_line(path: Path) -> dict | None:
    try:
        with path.open("rb") as fh:
            first = fh.readline(65536).decode("utf8", errors="replace").strip()
        if not first.startswith("{"):
            return None
        obj = json.loads(first)
        return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Claude Code adapter + subagent discovery (<proj>/<sid>/subagents/*.jsonl)
# ---------------------------------------------------------------------------

def _parse_claude_jsonl(target: Path) -> list[dict]:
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
    return messages


def _find_claude_main_file(sid: str) -> tuple[Path | None, Path]:
    base = Path(os.environ.get("BILLY_CLAUDE_DIR", "~/.claude/projects")).expanduser()
    if not base.is_dir():
        return None, base
    matches: list[Path] = []
    for pattern in (f"*/{sid}.jsonl", f"*/*/{sid}.jsonl"):
        for p in base.glob(pattern):
            if p.is_file() and _safe_under(p, base):
                matches.append(p)
        if matches:
            break
    if not matches:
        return None, base
    return max(matches, key=lambda p: p.stat().st_mtime), base


def _discover_claude_subagents(main_file: Path, base: Path) -> list[tuple[dict, Path]]:
    sub_dir = main_file.parent / main_file.stem / "subagents"
    if not sub_dir.is_dir() or not _safe_under(sub_dir, base):
        return []
    found: list[tuple[dict, Path]] = []
    files = sorted(sub_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for p in files[:MAX_SUBAGENTS]:
        if not p.is_file() or not _safe_under(p, base):
            continue
        sub_id = p.stem
        if not _is_safe_sid(sub_id):
            continue
        meta_label = ""
        meta_file = p.with_suffix(".meta.json")
        if meta_file.is_file() and _safe_under(meta_file, base):
            try:
                mdata = json.loads(meta_file.read_text(encoding="utf8"))
                if isinstance(mdata, dict):
                    meta_label = str(mdata.get("role") or mdata.get("description") or mdata.get("agentType") or "").strip()
            except (OSError, ValueError):
                pass
        msgs = _parse_claude_jsonl(p)
        role_hint, preview = _first_preview(msgs)
        label = role_hint or meta_label or sub_id
        found.append((
            {
                "id": sub_id,
                "label": label[:40],
                "host": "claude-code",
                "message_count": len(msgs),
                "preview": preview,
                "updated_at": _mtime_iso(p),
            },
            p,
        ))
    return found


def _read_claude_code(sid: str, max_messages: int, subagent: str | None = None) -> tuple[dict | None, list[dict]]:
    main_file, base = _find_claude_main_file(sid)
    if main_file is None:
        return None, []
    sub_entries = _discover_claude_subagents(main_file, base)
    sub_meta_list = [m for m, _ in sub_entries]

    target = main_file
    if subagent:
        matched_path = next((p for m, p in sub_entries if m["id"] == subagent), None)
        if matched_path is None:
            return None, sub_meta_list
        target = matched_path

    messages = _parse_claude_jsonl(target)
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return (
        {
            "status": "available",
            "source": "claude-code",
            "path": str(target),
            "messages": clipped,
            "truncated": truncated,
            "total_messages": total,
        },
        sub_meta_list,
    )


# ---------------------------------------------------------------------------
# Codex adapter + subagent discovery (parent_thread_id in session_meta / spawn_agent)
# ---------------------------------------------------------------------------

def _parse_codex_jsonl(target: Path) -> list[dict]:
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
    return messages


def _find_codex_file(sid: str, base: Path) -> Path | None:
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
    return max(matches, key=lambda p: p.stat().st_mtime)


def _discover_codex_subagents(sid: str, main_file: Path, base: Path) -> list[tuple[dict, Path]]:
    found_map: dict[str, tuple[dict, Path]] = {}

    # 1. Scan sibling & nearby session files whose session_meta.payload.source.subagent.thread_spawn.parent_thread_id == sid
    search_roots = []
    if main_file.parent.is_dir():
        search_roots.append(main_file.parent)
    sessions_root = base / "sessions"
    if sessions_root.is_dir() and sessions_root not in search_roots:
        search_roots.append(sessions_root)

    scanned = 0
    for root in search_roots:
        it = root.glob("*.jsonl") if root == main_file.parent else root.rglob("*.jsonl")
        for p in it:
            if scanned >= 400 or len(found_map) >= MAX_SUBAGENTS:
                break
            if p == main_file or not p.is_file() or not _safe_under(p, base):
                continue
            scanned += 1
            first = _read_first_json_line(p)
            if not first or first.get("type") != "session_meta":
                continue
            pl = first.get("payload") if isinstance(first.get("payload"), dict) else {}
            src = pl.get("source") if isinstance(pl.get("source"), dict) else {}
            sub_info = src.get("subagent") if isinstance(src.get("subagent"), dict) else {}
            spawn = sub_info.get("thread_spawn") if isinstance(sub_info.get("thread_spawn"), dict) else {}
            if spawn.get("parent_thread_id") != sid:
                continue
            child_id = str(pl.get("id") or p.stem).strip()
            if not _is_safe_sid(child_id) or child_id in found_map:
                continue
            msgs = _parse_codex_jsonl(p)
            role_hint, preview = _first_preview(msgs)
            meta_lbl = str(
                spawn.get("agent_nickname")
                or spawn.get("agent_role")
                or pl.get("agent_nickname")
                or pl.get("agent_role")
                or ""
            ).strip()
            label = role_hint or meta_lbl or child_id[:16]
            found_map[child_id] = (
                {
                    "id": child_id,
                    "label": label[:40],
                    "host": "codex",
                    "message_count": len(msgs),
                    "preview": preview,
                    "updated_at": _mtime_iso(p),
                },
                p,
            )

    return sorted(found_map.values(), key=lambda item: item[0]["updated_at"])


def _read_codex(
    ctx: scope.Scope,
    db,
    sid: str,
    max_messages: int,
    subagent: str | None = None,
) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_CODEX_DIR", "~/.codex")).expanduser()
    main_file = _find_codex_file(sid, base)
    if main_file is not None:
        sub_entries = _discover_codex_subagents(sid, main_file, base)
        sub_meta_list = [m for m, _ in sub_entries]
        target = main_file
        if subagent:
            matched_path = next((p for m, p in sub_entries if m["id"] == subagent), None)
            if matched_path is None:
                return None, sub_meta_list
            target = matched_path
        messages = _parse_codex_jsonl(target)
        clipped, truncated, total = _clip_messages(messages, max_messages)
        return (
            {
                "status": "available",
                "source": "codex",
                "path": str(target),
                "messages": clipped,
                "truncated": truncated,
                "total_messages": total,
            },
            sub_meta_list,
        )

    if subagent or os.environ.get("BILLY_CODEX_RPC_DISABLE") == "1":
        return None, []
    try:
        res = codex_history.source(ctx, db, sid)
    except (scope.Error, OSError):
        return None, []
    if res.get("state") != "available":
        return None, []
    messages = [
        {"role": "assistant", "text": item.get("text", ""), "ts": item.get("turn", "")}
        for item in res.get("excerpt", [])
        if item.get("text")
    ]
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return (
        {
            "status": "available",
            "source": "codex",
            "path": "codex app-server",
            "messages": clipped,
            "truncated": truncated,
            "total_messages": total,
        },
        [],
    )


# ---------------------------------------------------------------------------
# Antigravity adapter + subagent discovery (invoke_subagent in transcript.jsonl)
# ---------------------------------------------------------------------------

def _parse_antigravity_jsonl(target: Path) -> list[dict]:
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
    return messages


def _walk_json(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from _walk_json(v)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_json(item)


def _discover_antigravity_subagents(sid: str, main_file: Path, base: Path) -> list[tuple[dict, Path]]:
    """Extract invoke_subagent child conversationIds referenced in main transcript.jsonl."""
    call_roles_by_id: dict[str, str] = {}
    pending_roles: list[str] = []
    child_roles: dict[str, str] = {}

    for obj in _read_jsonl_lines(main_file):
        line_str = json.dumps(obj, ensure_ascii=False)
        if "invoke_subagent" not in line_str and "conversationId" not in line_str:
            continue

        # 1. Inspect tool calls to capture Role / TypeName
        for node in _walk_json(obj):
            if not isinstance(node, dict):
                continue
            name = str(node.get("name") or node.get("tool_name") or node.get("function") or "")
            args = node.get("args") or node.get("arguments") or node.get("input")
            if isinstance(args, str) and args.strip().startswith("{"):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = None
            if name == "invoke_subagent" and isinstance(args, dict):
                r_lbl = str(args.get("Role") or args.get("role") or args.get("TypeName") or "").strip()
                call_id = str(node.get("id") or node.get("tool_call_id") or "").strip()
                if r_lbl:
                    if call_id:
                        call_roles_by_id[call_id] = r_lbl
                    pending_roles.append(r_lbl)

            # 2. Direct conversationId field in a dict (or embedded JSON string)
            cid = node.get("conversationId") or node.get("conversation_id")
            if isinstance(cid, str) and cid != sid and _is_safe_sid(cid):
                call_id = str(node.get("tool_call_id") or node.get("id") or "").strip()
                lbl = call_roles_by_id.get(call_id) or str(node.get("Role") or node.get("role") or "")
                if not lbl and pending_roles:
                    lbl = pending_roles.pop(0)
                child_roles.setdefault(cid, lbl)

            # 3. Tool output text containing `"conversationId": "<id>"`
            for field in ("output", "result", "text", "content"):
                val = node.get(field)
                if isinstance(val, str) and "conversationId" in val:
                    for m in re.finditer(r'"conversationId"\s*:\s*"([^"]+)"', val):
                        found_cid = m.group(1).strip()
                        if found_cid != sid and _is_safe_sid(found_cid):
                            call_id = str(node.get("tool_call_id") or node.get("id") or "").strip()
                            lbl = call_roles_by_id.get(call_id) or (pending_roles.pop(0) if pending_roles else "")
                            child_roles.setdefault(found_cid, lbl)

    found: list[tuple[dict, Path]] = []
    for cid, hint_lbl in list(child_roles.items())[:MAX_SUBAGENTS]:
        sub_path = base / cid / ".system_generated" / "logs" / "transcript.jsonl"
        if not sub_path.is_file() or not _safe_under(sub_path, base):
            continue
        msgs = _parse_antigravity_jsonl(sub_path)
        role_hint, preview = _first_preview(msgs)
        label = role_hint or hint_lbl or cid[:14]
        found.append((
            {
                "id": cid,
                "label": label[:40],
                "host": "antigravity",
                "message_count": len(msgs),
                "preview": preview,
                "updated_at": _mtime_iso(sub_path),
            },
            sub_path,
        ))
    return found


def _read_antigravity(sid: str, max_messages: int, subagent: str | None = None) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_ANTIGRAVITY_DIR", "~/.gemini/antigravity/brain")).expanduser()
    if not base.is_dir():
        return None, []
    main_file = base / sid / ".system_generated" / "logs" / "transcript.jsonl"
    if not main_file.is_file() or not _safe_under(main_file, base):
        return None, []
    sub_entries = _discover_antigravity_subagents(sid, main_file, base)
    sub_meta_list = [m for m, _ in sub_entries]

    target = main_file
    if subagent:
        matched_path = next((p for m, p in sub_entries if m["id"] == subagent), None)
        if matched_path is None:
            return None, sub_meta_list
        target = matched_path

    messages = _parse_antigravity_jsonl(target)
    clipped, truncated, total = _clip_messages(messages, max_messages)
    return (
        {
            "status": "available",
            "source": "antigravity",
            "path": str(target),
            "messages": clipped,
            "truncated": truncated,
            "total_messages": total,
        },
        sub_meta_list,
    )


# ---------------------------------------------------------------------------
# Gemini CLI adapter
# ---------------------------------------------------------------------------

def _read_gemini_cli(sid: str, max_messages: int) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_GEMINI_DIR", "~/.gemini/tmp")).expanduser()
    if not base.is_dir():
        return None, []
    matches: list[Path] = []
    for p in base.glob(f"*/chats/*{sid}*.json"):
        if p.is_file() and _safe_under(p, base):
            matches.append(p)
    if not matches:
        return None, []
    target = max(matches, key=lambda p: p.stat().st_mtime)
    try:
        if target.stat().st_size > MAX_TRANSCRIPT_BYTES:
            return None, []
        data = json.loads(target.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return None, []
    raw_msgs = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(raw_msgs, list):
        return None, []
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
    return (
        {
            "status": "available",
            "source": "gemini",
            "path": str(target),
            "messages": clipped,
            "truncated": truncated,
            "total_messages": total,
        },
        [],
    )


def load_agent_transcript(
    ctx: scope.Scope,
    db,
    sid: str,
    host: str = "cli",
    *,
    subagent: str | None = None,
    max_messages: int = 40,
) -> tuple[dict, list[dict]]:
    if os.environ.get("BILLY_TRANSCRIPT_DISABLE") == "1" or not _is_safe_sid(sid):
        return (
            {"status": "unavailable", "source": host, "messages": [], "truncated": False, "total_messages": 0},
            [],
        )
    if subagent and not _is_safe_sid(subagent):
        raise scope.Error("not_found")

    order = [host] if host in ("claude-code", "codex", "antigravity", "gemini") else []
    for fallback in ("claude-code", "codex", "antigravity", "gemini"):
        if fallback not in order:
            order.append(fallback)

    for candidate in order:
        res = None
        subs: list[dict] = []
        if candidate == "claude-code":
            res, subs = _read_claude_code(sid, max_messages, subagent=subagent)
        elif candidate == "codex":
            res, subs = _read_codex(ctx, db, sid, max_messages, subagent=subagent)
        elif candidate == "antigravity":
            res, subs = _read_antigravity(sid, max_messages, subagent=subagent)
        elif candidate == "gemini" and not subagent:
            res, subs = _read_gemini_cli(sid, max_messages)
        if res is not None:
            return res, subs

    return (
        {
            "status": "unavailable",
            "source": host,
            "messages": [],
            "truncated": False,
            "total_messages": 0,
        },
        [],
    )


def session_detail(
    ctx: scope.Scope,
    db,
    sid: str,
    *,
    host: str | None = None,
    reader: str | None = None,
    subagent: str | None = None,
    include_transcript: bool = True,
    max_messages: int = 40,
) -> dict:
    """Return full Billy-recorded session provenance + read-only local Agent & Subagent transcripts."""
    sid = (sid or "").strip()
    subagent = (subagent or "").strip() or None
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

    # 4. Read-only local Agent & Subagent transcripts
    if include_transcript:
        transcript, subagents = load_agent_transcript(
            ctx, db, sid, hid, subagent=subagent, max_messages=max_messages
        )
    else:
        transcript = {"status": "unavailable", "source": hid, "messages": [], "truncated": False, "total_messages": 0}
        subagents = []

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
        "subagents": subagents,
        "active_subagent": subagent if (subagent and transcript.get("status") == "available") else None,
        "transcript": transcript,
    }
