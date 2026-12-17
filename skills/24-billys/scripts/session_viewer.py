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
USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)
META_TAG_RE = re.compile(
    r"<(?:ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|SYSTEM_MESSAGE)>.*?</(?:ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|SYSTEM_MESSAGE)>",
    re.S,
)
ENCRYPTED_BLOB_RE = re.compile(r"^gAAAAA[A-Za-z0-9_=-]{40,}$")
EXEC_CMD_RE = re.compile(r"""(?:cmd\s*:\s*|exec_command\s*\(\s*\{\s*cmd\s*:\s*)(?:`([^`]+)`|"([^"]+)"|'([^']+)')""")
SYSTEM_MSG_PREFIXES = (
    "<environment_context>",
    "<permissions",
    "<instructions>",
    "<INSTRUCTIONS>",
    "<app-context>",
    "<multi_agent_role>",
    "<multi_agent_mode>",
)
MAX_TRANSCRIPT_BYTES = 8 * 1024 * 1024  # 8 MB safety ceiling per file
MAX_SUBAGENTS = 30
NOISE_TOOLS = {"update_focus"}


def _is_encrypted_blob(val: str) -> bool:
    s = (val or "").strip()
    return bool(s and ENCRYPTED_BLOB_RE.fullmatch(s))


def _is_system_wrapper(text: str) -> bool:
    s = (text or "").lstrip()
    return any(s.startswith(p) for p in SYSTEM_MSG_PREFIXES)


def _extract_exec_summary(raw: str) -> str:
    if not raw:
        return ""
    m = EXEC_CMD_RE.search(raw)
    if m:
        cmd = next((g for g in m.groups() if g), "")
        if cmd:
            return " ".join(cmd.split())[:160]
    first = next((ln.strip() for ln in raw.splitlines() if ln.strip()), "")
    return first[:160]


def _agent_path_label(agent_path: str) -> str:
    s = _unwrap_str(agent_path).strip("/")
    if not s:
        return ""
    leaf = s.rsplit("/", 1)[-1].strip()
    if not leaf or leaf.lower() == "root":
        return ""
    return leaf


def _sid_role_index(ctx: scope.Scope, db, name_map: dict[str, str]) -> dict[str, dict]:
    """Map every known project sid to its real Billy role name(s) and task title."""
    roles_by_sid: dict[str, list[str]] = {}
    task_by_sid: dict[str, str] = {}

    def _add(sid_val: str | None, role_id: str | None, task: str | None = None) -> None:
        s = (sid_val or "").strip()
        if not s:
            return
        if role_id:
            lst = roles_by_sid.setdefault(s, [])
            if role_id not in lst:
                lst.append(role_id)
        t = (task or "").strip()
        if t and s not in task_by_sid:
            task_by_sid[s] = t

    for r in db.execute(
        """SELECT s.sid, a.role_id, t.topic
           FROM actions a
           JOIN turns t ON a.turn = t.ident
           JOIN sessions s ON t.session = s.ident
           WHERE s.project=?
           ORDER BY s.ident ASC, t.ident ASC, a.rowid ASC""",
        (ctx.project,),
    ).fetchall():
        _add(r["sid"], r["role_id"], r["topic"])

    for r in db.execute(
        """SELECT source_sid, from_role, task_title
           FROM handoffs
           WHERE project=? AND source_sid IS NOT NULL AND source_sid != ''
           ORDER BY id ASC""",
        (ctx.project,),
    ).fetchall():
        # Prefer handoff task_title over generic turn topic
        sid_k = (r["source_sid"] or "").strip()
        if sid_k and (r["task_title"] or "").strip():
            task_by_sid[sid_k] = r["task_title"].strip()
        _add(r["source_sid"], r["from_role"], r["task_title"])

    for r in db.execute(
        """SELECT source_sid, owner
           FROM memories
           WHERE project=? AND status='active' AND source_sid IS NOT NULL AND source_sid != ''
           ORDER BY rowid ASC""",
        (ctx.project,),
    ).fetchall():
        _add(r["source_sid"], r["owner"])

    for r in db.execute(
        """SELECT s.sid, g.role_id
           FROM growth g
           JOIN sessions s ON g.session = s.ident
           WHERE s.project=?
           ORDER BY g.rowid ASC""",
        (ctx.project,),
    ).fetchall():
        _add(r["sid"], r["role_id"])

    out: dict[str, dict] = {}
    for s, rids in roles_by_sid.items():
        non_billy = [rid for rid in rids if rid != "role_billy"]
        chosen = non_billy or rids
        names: list[str] = []
        for rid in chosen:
            nm = name_map.get(rid, rid)
            if nm and nm not in names:
                names.append(nm)
        out[s] = {
            "role_name": " / ".join(names[:2]) if names else "",
            "task_title": task_by_sid.get(s, ""),
        }
    return out


def _disambiguate_subagent_labels(sub_metas: list[dict]) -> None:
    """Append #1, #2... only when the exact same role label appears multiple times."""
    counts: dict[str, int] = {}
    for m in sub_metas:
        lbl = m.get("label") or ""
        counts[lbl] = counts.get(lbl, 0) + 1
    seen: dict[str, int] = {}
    for m in sub_metas:
        lbl = m.get("label") or ""
        if counts.get(lbl, 0) > 1:
            idx = seen.get(lbl, 0) + 1
            seen[lbl] = idx
            m["label"] = f"{lbl} #{idx}"[:40]


def _is_safe_sid(sid: str) -> bool:
    return bool(sid and SAFE_SID_RE.fullmatch(sid) and ".." not in sid)


def _unwrap_str(val) -> str:
    """Decode JSON-quoted arg strings like '\"Backend Engineer\"' cleanly."""
    if val is None:
        return ""
    if not isinstance(val, str):
        try:
            return json.dumps(val, ensure_ascii=False)
        except (TypeError, ValueError):
            return str(val)
    s = val.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded.strip()
        except ValueError:
            return s[1:-1].strip()
    return s


def _clean_user_prompt(text: str) -> str:
    if not text:
        return ""
    m = USER_REQ_RE.search(text)
    if m:
        return m.group(1).strip()
    cleaned = META_TAG_RE.sub("", text).strip()
    return cleaned or text.strip()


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
            if _is_system_wrapper(txt):
                continue
            role_hint = _role_from_brief(txt)
            first_line = next((ln.strip() for ln in txt.splitlines() if ln.strip()), "")
            return role_hint, first_line[:90]
    for msg in messages:
        if msg.get("text"):
            txt = msg["text"].strip()
            if _is_system_wrapper(txt):
                continue
            first_line = next((ln.strip() for ln in txt.splitlines() if ln.strip()), "")
            return "", first_line[:90]
    return "", ""


def _summarize_tool_call(
    name: str,
    args: dict | str | None,
    *,
    target_map: dict[str, str] | None = None,
) -> dict | None:
    """Build a concise, readable summary entry for an agent tool invocation."""
    clean_name = _unwrap_str(name)
    if not clean_name or clean_name in NOISE_TOOLS:
        return None
    if isinstance(args, str):
        stripped = args.strip()
        if stripped.startswith("{"):
            try:
                args = json.loads(stripped)
            except ValueError:
                args = {"raw": args}
        elif stripped:
            args = {"raw": args}
        else:
            args = {}
    d = args if isinstance(args, dict) else {}

    def _get(*keys: str) -> str:
        for k in keys:
            if k in d and d[k] is not None:
                v = _unwrap_str(d[k])
                if v:
                    return v
        return ""

    tmap = target_map or {}
    detail = ""
    body = ""
    low = clean_name.lower()
    if low in ("read_file", "write_file", "edit_file", "view_file", "write_to_file", "replace_file_content", "read", "write", "edit"):
        path = _get("Path", "path", "file_path", "TargetFile", "AbsolutePath")
        detail = path
    elif low in ("run_command", "bash", "shell", "shell_command", "exec_command"):
        summary = _get("toolSummary", "description")
        cmd = _get("CommandLine", "command", "cmd")
        if summary and cmd:
            detail = f"{summary}: {cmd[:140]}"
        else:
            detail = (summary or cmd)[:160]
    elif low == "exec":
        detail = _extract_exec_summary(_get("cmd", "command", "raw"))
    elif low in ("send_message",):
        raw_body = _get("Message", "message", "content")
        rcpt = _get("Recipient", "recipient", "target")
        rcpt_lbl = tmap.get(rcpt) or (tmap.get(f"/root/{rcpt}") if rcpt else "")
        if not rcpt_lbl:
            if rcpt == "/root":
                rcpt_lbl = "parent"
            elif rcpt.startswith("/root/"):
                rcpt_lbl = rcpt.rsplit("/", 1)[-1]
            elif rcpt:
                rcpt_lbl = rcpt[:16]
            else:
                rcpt_lbl = "parent"
        if _is_encrypted_blob(raw_body):
            detail = f"→ {rcpt_lbl} (encrypted)"
            body = ""
        else:
            detail = f"→ {rcpt_lbl}"
            body = raw_body
    elif low in ("invoke_subagent", "agent", "task", "spawn_agent"):
        role_lbl = _get("Role", "role", "subagent_type", "agent_type", "task_name", "description")
        mapped_lbl = tmap.get(role_lbl) or (tmap.get(f"/root/{role_lbl}") if role_lbl else "")
        prompt = _get("Prompt", "prompt", "message")
        if _is_encrypted_blob(prompt):
            prompt = "(encrypted)"
        detail = mapped_lbl or role_lbl or prompt[:100]
    elif low in ("grep", "grep_search", "find_by_name", "glob", "search_web"):
        detail = _get("query", "Query", "pattern", "Pattern", "SearchPath")[:140]
    elif low in ("update_steps",):
        detail = "progress checklist"
    else:
        for k in ("path", "Path", "query", "command", "title", "name", "description", "url", "raw"):
            v = _get(k)
            if v and not _is_encrypted_blob(v):
                detail = v[:140]
                break

    entry = {"name": clean_name, "detail": detail[:220]}
    if body:
        entry["body"] = body[:2400]
    return entry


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


def _clip_messages(messages: list[dict], max_messages: int, max_chars: int = 2600) -> tuple[list[dict], bool, int]:
    total = len(messages)
    truncated = total > max_messages
    sliced = messages[-max_messages:] if truncated else messages
    out = []
    for msg in sliced:
        text = (msg.get("text") or "").strip()
        thinking = (msg.get("thinking") or "").strip()
        tools = msg.get("tools") or []
        if not text and not thinking and not tools:
            continue
        clipped = len(text) > max_chars
        item: dict = {
            "role": msg.get("role") or "assistant",
            "text": (text[:max_chars] + "…") if clipped else text,
            "ts": msg.get("ts") or "",
            "clipped": clipped,
        }
        if thinking:
            item["thinking"] = (thinking[:900] + "…") if len(thinking) > 900 else thinking
        if tools:
            item["tools"] = tools[:12]
        out.append(item)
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
        ts = str(obj.get("timestamp") or "")
        content = msg.get("content")
        text = _extract_text_blocks(content)
        thinking = ""
        tools: list[dict] = []
        if isinstance(content, list):
            think_parts = []
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "thinking" and isinstance(block.get("thinking"), str):
                    think_parts.append(block["thinking"].strip())
                elif btype == "tool_use":
                    tc = _summarize_tool_call(block.get("name", ""), block.get("input"))
                    if tc:
                        tools.append(tc)
            thinking = "\n".join(p for p in think_parts if p)
        if not text and not thinking and not tools:
            continue
        norm_role = role if text else "step"
        messages.append({"role": norm_role, "text": text, "thinking": thinking, "tools": tools, "ts": ts})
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


def _discover_claude_subagents(
    main_file: Path,
    base: Path,
    *,
    sid_roles: dict[str, dict] | None = None,
) -> list[tuple[dict, Path]]:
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
                    meta_label = _unwrap_str(mdata.get("role") or mdata.get("description") or mdata.get("agentType") or "")
            except (OSError, ValueError):
                pass
        msgs = _parse_claude_jsonl(p)
        role_hint, preview = _first_preview(msgs)
        db_info = (sid_roles or {}).get(sub_id) or {}
        label = db_info.get("role_name") or role_hint or meta_label or sub_id
        found.append((
            {
                "id": sub_id,
                "label": label[:40],
                "host": "claude-code",
                "message_count": len(msgs),
                "preview": db_info.get("task_title") or preview,
                "updated_at": _mtime_iso(p),
            },
            p,
        ))
    _disambiguate_subagent_labels([m for m, _ in found])
    return found


def _read_claude_code(
    sid: str,
    max_messages: int,
    subagent: str | None = None,
    *,
    sid_roles: dict[str, dict] | None = None,
) -> tuple[dict | None, list[dict]]:
    main_file, base = _find_claude_main_file(sid)
    if main_file is None:
        return None, []
    sub_entries = _discover_claude_subagents(main_file, base, sid_roles=sid_roles)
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
# Codex adapter + subagent discovery (parent_thread_id in session_meta)
# ---------------------------------------------------------------------------

def _parse_codex_jsonl(target: Path, *, target_map: dict[str, str] | None = None) -> list[dict]:
    messages: list[dict] = []
    for obj in _read_jsonl_lines(target):
        ts = str(obj.get("timestamp") or "")
        etype = obj.get("type")
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        ptype = payload.get("type")
        if etype == "response_item" and ptype == "message":
            role = payload.get("role")
            if role in ("user", "assistant"):
                text = _extract_text_blocks(payload.get("content"))
                if text and not (role == "user" and _is_system_wrapper(text)):
                    if not (messages and messages[-1].get("role") == role and messages[-1].get("text") == text):
                        messages.append({"role": role, "text": text, "ts": ts})
        elif etype == "response_item" and ptype == "reasoning":
            summary = payload.get("summary")
            if isinstance(summary, list):
                parts = [
                    str(item.get("text") or "").strip()
                    for item in summary
                    if isinstance(item, dict) and str(item.get("text") or "").strip()
                ]
                think = "\n".join(parts).strip()
                if think:
                    messages.append({"role": "step", "text": "", "thinking": think, "ts": ts})
        elif etype == "response_item" and ptype in ("function_call", "custom_tool_call"):
            tc = _summarize_tool_call(
                payload.get("name", ""),
                payload.get("arguments") or payload.get("input"),
                target_map=target_map,
            )
            if tc:
                messages.append({"role": "step", "text": "", "tools": [tc], "ts": ts})
        elif etype == "event_msg" and ptype in ("user_message", "agent_message"):
            role = "user" if ptype == "user_message" else "assistant"
            text = _extract_text_blocks(payload.get("message") or payload.get("text") or payload.get("content"))
            if text and not (role == "user" and _is_system_wrapper(text)):
                if not (messages and messages[-1].get("role") == role and messages[-1].get("text") == text):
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


def _discover_codex_subagents(
    sid: str,
    main_file: Path,
    base: Path,
    *,
    sid_roles: dict[str, dict] | None = None,
) -> tuple[list[tuple[dict, Path]], dict[str, str]]:
    found_map: dict[str, tuple[dict, Path, str]] = {}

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
            db_info = (sid_roles or {}).get(child_id) or {}
            agent_path = _unwrap_str(spawn.get("agent_path") or pl.get("agent_path") or "")
            explicit_role = _unwrap_str(spawn.get("agent_role") or pl.get("agent_role") or "")
            path_lbl = _agent_path_label(agent_path)
            # Never fall back to Codex random nicknames (Galileo, Cicero, Socrates, etc.)
            label = db_info.get("role_name") or role_hint or explicit_role or path_lbl or child_id[:12]
            found_map[child_id] = (
                {
                    "id": child_id,
                    "label": label[:40],
                    "host": "codex",
                    "message_count": len(msgs),
                    "preview": db_info.get("task_title") or preview,
                    "updated_at": _mtime_iso(p),
                },
                p,
                agent_path,
            )

    ordered = sorted(found_map.values(), key=lambda item: item[0]["updated_at"])
    _disambiguate_subagent_labels([m for m, _, _ in ordered])

    target_map: dict[str, str] = {}
    for meta, _, ap in ordered:
        if ap:
            target_map[ap] = meta["label"]
            leaf = _agent_path_label(ap)
            if leaf:
                target_map.setdefault(leaf, meta["label"])

    return [(m, p) for m, p, _ in ordered], target_map


def _read_codex(
    ctx: scope.Scope,
    db,
    sid: str,
    max_messages: int,
    subagent: str | None = None,
    *,
    sid_roles: dict[str, dict] | None = None,
) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_CODEX_DIR", "~/.codex")).expanduser()
    main_file = _find_codex_file(sid, base)
    if main_file is not None:
        sub_entries, target_map = _discover_codex_subagents(sid, main_file, base, sid_roles=sid_roles)
        sub_meta_list = [m for m, _ in sub_entries]
        target = main_file
        if subagent:
            matched_path = next((p for m, p in sub_entries if m["id"] == subagent), None)
            if matched_path is None:
                return None, sub_meta_list
            target = matched_path
        messages = _parse_codex_jsonl(target, target_map=target_map)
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

def _parse_antigravity_jsonl(target: Path, *, initial_prompt: str = "") -> list[dict]:
    messages: list[dict] = []
    has_user_msg = False
    for obj in _read_jsonl_lines(target):
        ts = str(obj.get("timestamp") or obj.get("created_at") or "")
        raw_type = (obj.get("type") or "").strip().lower()
        raw_role = (obj.get("role") or obj.get("author") or raw_type).strip().lower()
        raw_src = (obj.get("source") or "").strip().lower()

        if raw_role in ("human", "user", "user_input", "user_message", "subagent_input") or raw_src == "user_explicit":
            text = _clean_user_prompt(_extract_text_blocks(obj.get("content") or obj.get("text") or obj.get("message")))
            if text:
                has_user_msg = True
                messages.append({"role": "user", "text": text, "ts": ts})
            continue

        if raw_role in ("assistant", "model", "agent", "ai", "planner_response", "agent_message"):
            text = _extract_text_blocks(obj.get("content") or obj.get("text") or obj.get("message") or obj.get("parts"))
            thinking = (obj.get("thinking") or "").strip() if isinstance(obj.get("thinking"), str) else ""
            tools: list[dict] = []
            raw_tcs = obj.get("tool_calls")
            if isinstance(raw_tcs, list):
                for tc in raw_tcs:
                    if not isinstance(tc, dict):
                        continue
                    summary = _summarize_tool_call(tc.get("name", ""), tc.get("args") or tc.get("arguments"))
                    if summary:
                        tools.append(summary)
            if not text and not thinking and not tools:
                continue
            # If this step has assistant reply text, show as assistant; otherwise show as an execution step
            role = "assistant" if text else "step"
            messages.append({"role": role, "text": text, "thinking": thinking, "tools": tools, "ts": ts})

    if initial_prompt and not has_user_msg:
        messages.insert(0, {"role": "user", "text": _clean_user_prompt(initial_prompt), "ts": ""})
    return messages


def _walk_json(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from _walk_json(v)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_json(item)


def _discover_antigravity_subagents(
    sid: str,
    main_file: Path,
    base: Path,
    *,
    sid_roles: dict[str, dict] | None = None,
) -> list[tuple[dict, Path, str]]:
    """Extract invoke_subagent child conversationIds, roles, and initial prompts from main transcript.jsonl."""
    call_meta_by_id: dict[str, tuple[str, str]] = {}
    pending_calls: list[tuple[str, str]] = []
    child_info: dict[str, tuple[str, str]] = {}

    for obj in _read_jsonl_lines(main_file):
        line_str = json.dumps(obj, ensure_ascii=False)
        if "invoke_subagent" not in line_str and "conversationId" not in line_str:
            continue

        for node in _walk_json(obj):
            if not isinstance(node, dict):
                continue
            name = _unwrap_str(node.get("name") or node.get("tool_name") or node.get("function") or "")
            args = node.get("args") or node.get("arguments") or node.get("input")
            if isinstance(args, str) and args.strip().startswith("{"):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = None
            if name == "invoke_subagent" and isinstance(args, dict):
                r_lbl = _unwrap_str(args.get("Role") or args.get("role") or args.get("TypeName") or "")
                prompt = _unwrap_str(args.get("Prompt") or args.get("prompt") or "")
                call_id = _unwrap_str(node.get("id") or node.get("tool_call_id") or "")
                if call_id:
                    call_meta_by_id[call_id] = (r_lbl, prompt)
                pending_calls.append((r_lbl, prompt))

            cid = node.get("conversationId") or node.get("conversation_id")
            if isinstance(cid, str):
                cid = _unwrap_str(cid)
            if isinstance(cid, str) and cid != sid and _is_safe_sid(cid):
                call_id = _unwrap_str(node.get("tool_call_id") or node.get("id") or "")
                lbl, prompt = call_meta_by_id.get(call_id, ("", ""))
                if not lbl:
                    lbl = _unwrap_str(node.get("Role") or node.get("role") or "")
                if not lbl and not prompt and pending_calls:
                    lbl, prompt = pending_calls.pop(0)
                child_info.setdefault(cid, (lbl, prompt))

            for field in ("output", "result", "text", "content"):
                val = node.get(field)
                if isinstance(val, str) and "conversationId" in val:
                    for m in re.finditer(r'"conversationId"\s*:\s*"([^"]+)"', val):
                        found_cid = m.group(1).strip()
                        if found_cid != sid and _is_safe_sid(found_cid):
                            call_id = _unwrap_str(node.get("tool_call_id") or node.get("id") or "")
                            lbl, prompt = call_meta_by_id.get(call_id, ("", ""))
                            if not lbl and not prompt and pending_calls:
                                lbl, prompt = pending_calls.pop(0)
                            child_info.setdefault(found_cid, (lbl, prompt))

    found: list[tuple[dict, Path, str]] = []
    for cid, (hint_lbl, prompt) in list(child_info.items())[:MAX_SUBAGENTS]:
        sub_path = base / cid / ".system_generated" / "logs" / "transcript.jsonl"
        if not sub_path.is_file() or not _safe_under(sub_path, base):
            continue
        msgs = _parse_antigravity_jsonl(sub_path, initial_prompt=prompt)
        role_hint, preview = _first_preview(msgs)
        db_info = (sid_roles or {}).get(cid) or {}
        label = _unwrap_str(db_info.get("role_name") or role_hint or hint_lbl or cid[:14])
        found.append((
            {
                "id": cid,
                "label": label[:40],
                "host": "antigravity",
                "message_count": len(msgs),
                "preview": db_info.get("task_title") or preview,
                "updated_at": _mtime_iso(sub_path),
            },
            sub_path,
            prompt,
        ))
    _disambiguate_subagent_labels([m for m, _, _ in found])
    return found


def _read_antigravity(
    sid: str,
    max_messages: int,
    subagent: str | None = None,
    *,
    sid_roles: dict[str, dict] | None = None,
) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_ANTIGRAVITY_DIR", "~/.gemini/antigravity/brain")).expanduser()
    if not base.is_dir():
        return None, []
    main_file = base / sid / ".system_generated" / "logs" / "transcript.jsonl"
    if not main_file.is_file() or not _safe_under(main_file, base):
        return None, []
    sub_entries = _discover_antigravity_subagents(sid, main_file, base, sid_roles=sid_roles)
    sub_meta_list = [m for m, _, _ in sub_entries]

    target = main_file
    initial_prompt = ""
    if subagent:
        matched = next(((p, pr) for m, p, pr in sub_entries if m["id"] == subagent), None)
        if matched is None:
            return None, sub_meta_list
        target, initial_prompt = matched

    messages = _parse_antigravity_jsonl(target, initial_prompt=initial_prompt)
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
    max_messages: int = 80,
    sid_roles: dict[str, dict] | None = None,
) -> tuple[dict, list[dict]]:
    if os.environ.get("BILLY_TRANSCRIPT_DISABLE") == "1" or not _is_safe_sid(sid):
        return (
            {"status": "unavailable", "source": host, "messages": [], "truncated": False, "total_messages": 0},
            [],
        )
    if subagent and not _is_safe_sid(subagent):
        raise scope.Error("not_found")

    if sid_roles is None:
        name_map = {c["id"]: c["name"] for c in roles.cards(ctx)}
        sid_roles = _sid_role_index(ctx, db, name_map)

    order = [host] if host in ("claude-code", "codex", "antigravity", "gemini") else []
    for fallback in ("claude-code", "codex", "antigravity", "gemini"):
        if fallback not in order:
            order.append(fallback)

    for candidate in order:
        res = None
        subs: list[dict] = []
        if candidate == "claude-code":
            res, subs = _read_claude_code(sid, max_messages, subagent=subagent, sid_roles=sid_roles)
        elif candidate == "codex":
            res, subs = _read_codex(ctx, db, sid, max_messages, subagent=subagent, sid_roles=sid_roles)
        elif candidate == "antigravity":
            res, subs = _read_antigravity(sid, max_messages, subagent=subagent, sid_roles=sid_roles)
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
    max_messages: int = 80,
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
        sid_roles = _sid_role_index(ctx, db, name_map)
        transcript, subagents = load_agent_transcript(
            ctx, db, sid, hid, subagent=subagent, max_messages=max_messages, sid_roles=sid_roles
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
