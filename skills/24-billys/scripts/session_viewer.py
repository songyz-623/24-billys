"""Read-only session detail, Subagent discovery, and local Agent transcript viewer for 24 Billys Spotlight UI."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import sessions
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


def _sid_role_index(ctx: scope.Scope, db, name_map: dict[str, str], host: str) -> dict[str, dict]:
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
           WHERE s.project=? AND s.host=?
           ORDER BY s.ident ASC, t.ident ASC, a.rowid ASC""",
        (ctx.project, host),
    ).fetchall():
        _add(r["sid"], r["role_id"], r["topic"])

    for r in db.execute(
        """SELECT source_sid, from_role, task_title
           FROM handoffs
           WHERE project=? AND source_host=? AND source_sid IS NOT NULL AND source_sid != ''
           ORDER BY id ASC""",
        (ctx.project, host),
    ).fetchall():
        # Prefer handoff task_title over generic turn topic
        sid_k = (r["source_sid"] or "").strip()
        if sid_k and (r["task_title"] or "").strip():
            task_by_sid[sid_k] = r["task_title"].strip()
        _add(r["source_sid"], r["from_role"], r["task_title"])

    for r in db.execute(
        """SELECT source_sid, owner
           FROM memories
           WHERE project=? AND source_host=? AND status='active' AND source_sid IS NOT NULL AND source_sid != ''
           ORDER BY rowid ASC""",
        (ctx.project, host),
    ).fetchall():
        _add(r["source_sid"], r["owner"])

    for r in db.execute(
        """SELECT s.sid, g.role_id
           FROM growth g
           JOIN sessions s ON g.session = s.ident
           WHERE s.project=? AND s.host=?
           ORDER BY g.rowid ASC""",
        (ctx.project, host),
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
    return bool(isinstance(sid, str) and sid and sid != '.' and SAFE_SID_RE.fullmatch(sid) and ".." not in sid)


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


def _known(ctx, db, host, sid):
    key = (ctx.project, host, sid)
    return bool(db.execute("""SELECT 1 FROM sessions WHERE project=? AND host=? AND sid=?
        UNION ALL SELECT 1 FROM memories WHERE project=? AND source_host=? AND source_sid=?
        UNION ALL SELECT 1 FROM handoffs WHERE project=? AND source_host=? AND source_sid=? LIMIT 1""",
        key * 3).fetchone())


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
        tools = msg.get("tools") or []
        if not text and not tools:
            continue
        clipped = len(text) > max_chars
        item: dict = {
            "role": msg.get("role") or "assistant",
            "text": (text[:max_chars] + "…") if clipped else text,
            "ts": msg.get("ts") or "",
            "clipped": clipped,
        }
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
        tools: list[dict] = []
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "tool_use":
                    tc = _summarize_tool_call(block.get("name", ""), block.get("input"))
                    if tc:
                        tools.append(tc)
        if not text and not tools:
            continue
        norm_role = role if text else "step"
        messages.append({"role": norm_role, "text": text, "tools": tools, "ts": ts})
    return messages


def _find_claude_main_file(ctx, sid: str) -> tuple[Path | None, Path]:
    base = Path(os.environ.get("BILLY_CLAUDE_DIR", "~/.claude/projects")).expanduser()
    if not base.is_dir():
        return None, base
    matches: list[Path] = []
    for pattern in (f"*/{sid}.jsonl", f"*/*/{sid}.jsonl"):
        for p in base.glob(pattern):
            if p.is_file() and _safe_under(p, base):
                meta = _read_first_json_line(p) or {}
                if meta.get("sessionId") == sid and codex_history.in_project(ctx, meta.get("cwd")):
                    matches.append(p)
        if matches:
            break
    if not matches:
        return None, base
    return max(matches, key=lambda p: p.stat().st_mtime), base


def _discover_claude_subagents(
    ctx,
    main_file: Path,
    base: Path,
    *,
    sid_roles: dict[str, dict] | None = None,
    blocked: frozenset[str] = frozenset(),
) -> list[tuple[dict, Path]]:
    sub_dir = main_file.parent / main_file.stem / "subagents"
    if not sub_dir.is_dir() or not _safe_under(sub_dir, base):
        return []
    found: list[tuple[dict, Path]] = []
    files = sorted(sub_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for p in files[:MAX_SUBAGENTS]:
        if not p.is_file() or not _safe_under(p, base):
            continue
        meta = _read_first_json_line(p) or {}
        sub_id = meta.get("agentId")
        if (meta.get("sessionId") != main_file.stem or not codex_history.in_project(ctx, meta.get("cwd"))
                or sub_id not in (p.stem, p.stem.removeprefix("agent-"))
                or not _is_safe_sid(sub_id)):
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
        msgs = [] if sub_id in blocked else _parse_claude_jsonl(p)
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
    ctx,
    sid: str,
    max_messages: int,
    subagent: str | None = None,
    *,
    sid_roles: dict[str, dict] | None = None,
    blocked: frozenset[str] = frozenset(),
) -> tuple[dict | None, list[dict]]:
    main_file, base = _find_claude_main_file(ctx, sid)
    if main_file is None:
        return None, []
    sub_entries = _discover_claude_subagents(ctx, main_file, base, sid_roles=sid_roles, blocked=blocked)
    sub_meta_list = [m for m, _ in sub_entries]

    target = main_file
    if subagent in blocked:
        return None, sub_meta_list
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


def _find_codex_file(ctx, sid: str, base: Path) -> Path | None:
    if not base.is_dir():
        return None
    matches: list[Path] = []
    for sub in ("sessions", "archived_sessions"):
        root = base / sub
        if not root.is_dir():
            continue
        for p in root.rglob(f"*{sid}*.jsonl"):
            if p.is_file() and _safe_under(p, base):
                row = _read_first_json_line(p) or {}
                meta = row.get("payload")
                if (row.get("type") == "session_meta" and isinstance(meta, dict)
                        and meta.get("id") == sid and codex_history.in_project(ctx, meta.get("cwd"))):
                    matches.append(p)
        if matches:
            break
    if not matches:
        return None
    return max(matches, key=lambda p: p.stat().st_mtime)


def _discover_codex_subagents(
    ctx,
    sid: str,
    main_file: Path,
    base: Path,
    *,
    sid_roles: dict[str, dict] | None = None,
    blocked: frozenset[str] = frozenset(),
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
            child_id = pl.get("id")
            if (not _is_safe_sid(child_id) or child_id in found_map or child_id == sid
                    or not codex_history.in_project(ctx, pl.get("cwd"))):
                continue
            msgs = [] if child_id in blocked else _parse_codex_jsonl(p)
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
    blocked: frozenset[str] = frozenset(),
) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_CODEX_DIR", "~/.codex")).expanduser()
    main_file = _find_codex_file(ctx, sid, base)
    if main_file is not None:
        sub_entries, target_map = _discover_codex_subagents(ctx, sid, main_file, base, sid_roles=sid_roles, blocked=blocked)
        sub_meta_list = [m for m, _ in sub_entries]
        target = main_file
        if subagent in blocked:
            return None, sub_meta_list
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

    if subagent or os.environ.get("BILLY_CODEX_DIR") or os.environ.get("BILLY_CODEX_RPC_DISABLE") == "1":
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
            tools: list[dict] = []
            raw_tcs = obj.get("tool_calls")
            if isinstance(raw_tcs, list):
                for tc in raw_tcs:
                    if not isinstance(tc, dict):
                        continue
                    summary = _summarize_tool_call(tc.get("name", ""), tc.get("args") or tc.get("arguments"))
                    if summary:
                        tools.append(summary)
            if not text and not tools:
                continue
            # If this step has assistant reply text, show as assistant; otherwise show as an execution step
            role = "assistant" if text else "step"
            messages.append({"role": role, "text": text, "tools": tools, "ts": ts})

    if initial_prompt and not has_user_msg:
        messages.insert(0, {"role": "user", "text": _clean_user_prompt(initial_prompt), "ts": ""})
    return messages


def _discover_antigravity_subagents(
    ctx,
    sid: str,
    main_file: Path,
    base: Path,
    *,
    sid_roles: dict[str, dict] | None = None,
    blocked: frozenset[str] = frozenset(),
) -> list[tuple[dict, Path, str]]:
    """Extract invoke_subagent child conversationIds, roles, and initial prompts from main transcript.jsonl."""
    pending_calls = {}
    child_info = {}
    for obj in _read_jsonl_lines(main_file):
        if obj.get("source") != "MODEL":
            continue
        for call in obj.get("tool_calls") or []:
            if not isinstance(call, dict) or call.get("name") != "invoke_subagent":
                continue
            args = call.get("args") or call.get("arguments")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    continue
            if isinstance(args, dict):
                label = _unwrap_str(args.get("Role") or args.get("role") or args.get("TypeName"))
                prompt = _unwrap_str(args.get("Prompt") or args.get("prompt"))
                pending_calls[call.get("id") or len(pending_calls)] = (label, prompt)

        # Never treat an ID mentioned in prose as proof of a parent-child link.
        if not pending_calls or obj.get("type") not in ("GENERIC", "TOOL_RESULT"):
            continue
        result = obj.get("output") or obj.get("result") or obj.get("content")
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except ValueError:
                continue
        if not isinstance(result, dict):
            continue
        cid = result.get("conversationId") or result.get("conversation_id")
        call_id = obj.get("tool_call_id")
        if not call_id and len(pending_calls) == 1:
            call_id = next(iter(pending_calls))
        if call_id in pending_calls and cid != sid and _is_safe_sid(cid):
            child_info[cid] = pending_calls.pop(call_id)

    found: list[tuple[dict, Path, str]] = []
    for cid, (hint_lbl, prompt) in list(child_info.items())[:MAX_SUBAGENTS]:
        sub_path = base / cid / ".system_generated" / "logs" / "transcript.jsonl"
        if not sub_path.is_file() or not _safe_under(sub_path, base):
            continue
        meta = _read_first_json_line(sub_path) or {}
        if meta.get("conversationId") != cid or not codex_history.in_project(ctx, meta.get("cwd")):
            continue
        msgs = [] if cid in blocked else _parse_antigravity_jsonl(sub_path, initial_prompt=prompt)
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
    ctx,
    sid: str,
    max_messages: int,
    subagent: str | None = None,
    *,
    sid_roles: dict[str, dict] | None = None,
    blocked: frozenset[str] = frozenset(),
) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_ANTIGRAVITY_DIR", "~/.gemini/antigravity/brain")).expanduser()
    if not base.is_dir():
        return None, []
    main_file = base / sid / ".system_generated" / "logs" / "transcript.jsonl"
    if not main_file.is_file() or not _safe_under(main_file, base):
        return None, []
    meta = _read_first_json_line(main_file) or {}
    if meta.get("conversationId") != sid or not codex_history.in_project(ctx, meta.get("cwd")):
        return None, []
    sub_entries = _discover_antigravity_subagents(ctx, sid, main_file, base, sid_roles=sid_roles, blocked=blocked)
    sub_meta_list = [m for m, _, _ in sub_entries]

    target = main_file
    initial_prompt = ""
    if subagent in blocked:
        return None, sub_meta_list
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

def _read_gemini_cli(ctx, sid: str, max_messages: int) -> tuple[dict | None, list[dict]]:
    base = Path(os.environ.get("BILLY_GEMINI_DIR", "~/.gemini/tmp")).expanduser()
    if not base.is_dir():
        return None, []
    for p in base.glob("*/chats/*.json"):
        if not (p.is_file() and _safe_under(p, base)):
            continue
        try:
            if p.stat().st_size > MAX_TRANSCRIPT_BYTES:
                continue
            data = json.loads(p.read_text(encoding="utf8"))
        except (OSError, ValueError):
            continue
        if (isinstance(data, dict) and data.get("sessionId") == sid
                and codex_history.in_project(ctx, data.get("cwd"))):
            target = p
            break
    else:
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


def _unavailable(host):
    return {"status": "unavailable", "source": host, "messages": [], "truncated": False, "total_messages": 0}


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
        return _unavailable(host), []
    if subagent and not _is_safe_sid(subagent):
        raise scope.Error("not_found")
    if type(max_messages) is not int or not 1 <= max_messages <= 1000:
        raise scope.Error("invalid_page")
    # A file reader has no reliable turn boundaries. Fail closed if a turn was skipped.
    blocked = frozenset(r[0] for r in db.execute("""SELECT s.sid FROM sessions s JOIN turns t ON t.session=s.ident
        WHERE s.project=? AND s.host=? AND t.state='skipped'""", (ctx.project, host)))
    if sid in blocked:
        return _unavailable(host), []
    if sid_roles is None:
        name_map = {c["id"]: c["name"] for c in roles.cards(ctx)}
        sid_roles = _sid_role_index(ctx, db, name_map, host)
    res, subs = None, []
    try:
        if host == "claude-code":
            res, subs = _read_claude_code(ctx, sid, max_messages, subagent, sid_roles=sid_roles, blocked=blocked)
        elif host == "codex":
            res, subs = _read_codex(ctx, db, sid, max_messages, subagent, sid_roles=sid_roles, blocked=blocked)
        elif host == "antigravity":
            res, subs = _read_antigravity(ctx, sid, max_messages, subagent, sid_roles=sid_roles, blocked=blocked)
        elif host == "gemini" and not subagent:
            res, subs = _read_gemini_cli(ctx, sid, max_messages)
    except (OSError, ValueError, TypeError, AttributeError, RecursionError):
        return _unavailable(host), []
    for child in subs:
        if child["id"] in blocked:
            child.update(label=child["id"], preview="", message_count=0)
    return res or _unavailable(host), subs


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
    offset: int = 0,
    limit: int | None = None,
) -> dict:
    """Resolve a single (project, host, SID) before querying any Billy records."""
    if not _is_safe_sid(sid) or (subagent and not _is_safe_sid(subagent)):
        raise scope.Error("not_found")
    if (type(offset) is not int or offset < 0
            or limit is not None and (type(limit) is not int or not 1 <= limit <= 500)):
        raise scope.Error("invalid_page")
    hid = sessions.resolve_host(ctx, db, sid, host)
    if not _known(ctx, db, hid, sid):
        raise scope.Error("not_found")
    _, hlabel, hcolor = ui_state._host_meta(hid)
    reader_id = roles.resolve_role(ctx, reader)["id"] if reader else None
    name_map = {c["id"]: c["name"] for c in roles.cards(ctx)}
    transcript, subagents = _unavailable(hid), []
    if include_transcript:
        transcript, subagents = load_agent_transcript(
            ctx, db, sid, hid, subagent=subagent, max_messages=max_messages,
            sid_roles=_sid_role_index(ctx, db, name_map, hid),
        )
    children = {child["id"]: child for child in subagents}
    for row in db.execute("""SELECT sid,last_activity_at FROM sessions
            WHERE project=? AND host=? AND parent_sid=? ORDER BY ident""", (ctx.project, hid, sid)):
        children.setdefault(row["sid"], {
            "id": row["sid"], "host": hid, "label": row["sid"], "preview": "",
            "message_count": 0, "updated_at": row["last_activity_at"],
        })
    if subagent and subagent not in children:
        raise scope.Error("not_found")
    active = subagent or sid
    identity = (ctx.project, hid, active)
    meta = db.execute("""SELECT ident,created_at,parent_sid,source,last_activity_at FROM sessions
        WHERE project=? AND host=? AND sid=?""", identity).fetchone()
    if subagent and meta and meta["parent_sid"] and meta["parent_sid"] != sid:
        raise scope.Error("conflicting_session_parent")
    ident = meta["ident"] if meta else None
    totals = {}

    def page(key, fields, sql, params, order):
        totals[key] = db.execute("SELECT count(*) " + sql, params).fetchone()[0]
        rows = db.execute(f"SELECT {fields} {sql} ORDER BY {order} LIMIT ? OFFSET ?",
                          (*params, limit or -1, offset))
        return [dict(r) for r in rows]

    turns = page("turns", "turn,state,topic,outcome,position", "FROM turns WHERE session=?",
                 (ident,), "coalesce(position,ident),ident")
    actions = page("actions", "t.turn,a.role_id,a.action,a.result,a.basis",
                   "FROM actions a JOIN turns t ON a.turn=t.ident WHERE t.session=?",
                   (ident,), "coalesce(t.position,t.ident),a.rowid")
    growth = page("growth", "role_id,kind", "FROM growth WHERE session=?", (ident,), "rowid")
    for r in actions + growth:
        r["role_name"] = name_map.get(r["role_id"], r["role_id"])

    memory_sql = """FROM memories m WHERE m.project=? AND m.status='active'
        AND ((m.source_host=? AND m.source_sid=?) OR m.id IN
             (SELECT l.memory_id FROM links l JOIN turns t ON t.ident=l.turn WHERE t.session=?))"""
    params = (*identity, ident)
    all_count = db.execute("SELECT count(*) " + memory_sql, params).fetchone()[0]
    if reader_id:
        memory_sql += " AND " + memory.VISIBLE_SQL
        params += (ctx.project, reader_id, reader_id)
    mems = [memory.item(r) for r in page("memories", memory.COLUMNS, memory_sql, params,
                                         "m.importance DESC,m.updated_at DESC,m.rowid DESC")]
    for item in mems:
        item["owner_name"] = name_map.get(item["owner"], item["owner"])
    emitted = [handoffs._row_to_dict(r, name_map) for r in page(
        "handoffs", "*", "FROM handoffs WHERE project=? AND source_host=? AND source_sid=?", identity, "id DESC")]
    for item in mems + emitted:
        _, item["source_host_label"], item["source_host_color"] = ui_state._host_meta(item.get("source_host"))
    return {
        "sid": active,
        "parent_sid": sid if subagent else (meta["parent_sid"] if meta else ""),
        "host": hid, "host_label": hlabel, "host_color": hcolor,
        "created_at": meta["created_at"] if meta else "",
        "last_activity_at": meta["last_activity_at"] if meta else "",
        "source": meta["source"] if meta else "",
        "has_records": bool(meta or all_count or totals["handoffs"]),
        "turns": turns, "actions": actions, "growth": growth,
        "memories": mems, "isolated_memories": all_count - totals["memories"],
        "handoffs": emitted, "totals": totals, "offset": offset, "limit": limit,
        "subagents": list(children.values()), "active_subagent": subagent or None, "transcript": transcript,
    }
