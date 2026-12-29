"""Read-only JSON-RPC adapter for the local Codex thread store."""
from contextlib import contextmanager
import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import shutil
from threading import Thread
import time

import scope
import sessions


class HostUnavailable(Exception):
    pass


@contextmanager
def host(host_id=None):
    resolved = scope.host_id(host_id)
    if resolved not in ("codex", "cli"):
        raise HostUnavailable
    try:
        process = subprocess.Popen([shutil.which("codex") or "codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, encoding="utf8")
    except OSError as error:
        raise HostUnavailable from error
    messages = Queue()

    def read():
        try:
            for line in process.stdout:
                messages.put(json.loads(line))
        except (OSError, ValueError):
            pass
        finally:
            messages.put(None)

    worker = Thread(target=read, daemon=True)
    worker.start()
    serial = 0

    def send(msg):
        try:
            process.stdin.write(json.dumps(msg) + "\n")
            process.stdin.flush()
        except OSError as error:
            raise HostUnavailable from error

    def rpc(method, params):
        nonlocal serial
        serial += 1
        send({"id": serial, "method": method, "params": params})
        end = time.monotonic() + 10
        while time.monotonic() < end:
            try:
                msg = messages.get(timeout=max(0, end - time.monotonic()))
            except Empty as error:
                raise HostUnavailable from error
            if msg is None:
                raise HostUnavailable
            if msg.get("id") == serial:
                if "result" not in msg:
                    raise HostUnavailable
                return msg["result"]
        raise HostUnavailable

    try:
        rpc("initialize", {"clientInfo": {"name": "billy", "title": "比利", "version": "0.2.0"}})
        send({"method": "initialized", "params": {}})
        yield rpc
    finally:
        process.terminate()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        worker.join(timeout=1)
        process.stdin.close()
        process.stdout.close()


def in_project(ctx, raw):
    if not isinstance(raw, (str, Path)) or not raw or not Path(raw).is_absolute():
        return False
    path = Path(raw).resolve()
    return path.is_relative_to(Path(ctx.project)) and scope.resolve(path, host=ctx.host) == ctx


def list_page(ctx, db, root, cursor=None):
    root = Path(root).resolve()
    if not in_project(ctx, root):
        raise scope.Error("not_authorized")
    state = json.loads(cursor) if cursor is not None else {"archived": False, "page": None}
    try:
        with host(ctx.host) as rpc:
            page = rpc("thread/list", {"archived": state["archived"], "cursor": state["page"], "limit": 50,
                    "sourceKinds": ["cli", "vscode", "appServer", "exec"]})
    except HostUnavailable:
        return {"state": "unavailable", "sessions": [], "next_cursor": None}
    found = []
    for row in page["data"]:
        path = row.get("cwd")
        if in_project(ctx, path) and Path(path).resolve().is_relative_to(root):
            sessions.seen(ctx, db, row["id"], host="codex", source="history")
            found.append({"sid": row["id"], "host": "codex", "title": row.get("name"), "archived": state["archived"]})
    token = page.get("nextCursor")
    next_state = {"archived": state["archived"], "page": token} if token else None
    if not token and not state["archived"]:
        next_state = {"archived": True, "page": None}
    return {"state": "available", "sessions": found,
            "next_cursor": json.dumps(next_state) if next_state is not None else None}


def source(ctx, db, sid, turn=None, cursor=None):
    try:
        with host(ctx.host) as rpc:
            meta = rpc("thread/read", {"threadId": sid}).get("thread", {})
            if meta.get("id") != sid or not in_project(ctx, meta.get("cwd")):
                raise scope.Error("not_authorized")
            page = rpc("thread/turns/list", {"threadId": sid, "cursor": cursor,
                       "itemsView": "full", "sortDirection": "asc", "limit": 5})
    except HostUnavailable:
        return {"state": "unavailable", "excerpt": [], "next_cursor": None}
    blocked = {r[0] for r in db.execute("""SELECT t.turn FROM turns t JOIN sessions s ON s.ident=t.session
        WHERE s.project=? AND s.host='codex' AND s.sid=? AND t.state='skipped'""", (ctx.project, sid))}
    excerpts = []
    for row in page["data"]:
        if row["id"] in blocked or (turn and turn != row["id"]):
            continue
        texts = []
        for item in row.get("items", []):
            if item["type"] == "userMessage":
                texts.extend(v["text"] for v in item.get("content", []) if v.get("type") == "text")
            elif item["type"] == "agentMessage":
                texts.append(item.get("text", ""))
        text = "\n".join(texts)
        excerpts.append({"turn": row["id"], "text": text[:12000], "truncated": len(text) > 12000})
    return {"state": "available", "excerpt": excerpts, "next_cursor": page.get("nextCursor")}


COMMANDS = {"history.list": list_page, "history.source": source}
