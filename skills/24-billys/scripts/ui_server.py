"""Zero-dependency local HTTP server & Retro Pixel-Noir Spotlight Visualizer ('The Spot') for 24 Billys."""
from __future__ import annotations

import hashlib
import json
import os
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

import handoffs
import lifecycle
import memory
import role_skills
import roles
import scope
import session_viewer
import store
import ui_state

from ui_template import TEMPLATE
from ui_style import CSS
from ui_pixels import PIXELS
from ui_client import CLIENT
from ui_inspector import INSPECTOR
from ui_modal import MODAL

DEFAULT_PORT = 9871

HTML_TEMPLATE = TEMPLATE.replace("__CSS__", CSS).replace(
    "__CLIENT__", "\n".join((PIXELS, INSPECTOR, MODAL, CLIENT))
)


def render_html(state: dict, *, live: bool = False, api_base: str = "") -> str:
    """Render a completely offline, self-contained Pixel-Noir Spotlight UI HTML page."""
    safe_json = json.dumps(state, ensure_ascii=False).replace("</", "<\\/")
    return (
        HTML_TEMPLATE
        .replace("__IS_LIVE__", "true" if live else "false")
        .replace("__API_BASE__", json.dumps(api_base, ensure_ascii=False))
        .replace("__INITIAL_STATE__", safe_json)
    )


def _read_json_body(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length") or 0)
    if not 0 < length <= 65536 or handler.headers.get_content_type() != "application/json":
        raise ValueError("invalid_request")
    origin = handler.headers.get("Origin")
    if origin and origin != "http://" + handler.headers.get("Host", ""):
        raise ValueError("invalid_origin")
    data = json.loads(handler.rfile.read(length).decode("utf8"))
    if not isinstance(data, dict):
        raise ValueError("expected_json_object")
    return data


def _checked_project(ctx, db, expected):
    project_id = store.project_id(ctx, db)
    if expected is not None and project_id != expected:
        raise scope.Error("project_mismatch")
    return project_id


def _edit(ctx, db, path, data):
    if path == "/api/handoff/status":
        updates = {"accepted": handoffs.accept, "done": handoffs.done, "cancelled": handoffs.cancel}
        update = updates.get(data.get("status"))
        ids = data.get("ids", [data.get("id")])
        if not update or not isinstance(ids, list) or not ids or not all(type(i) is int and i>0 for i in ids):
            raise scope.Error("invalid_handoff_update")
        updated = [update(ctx, db, hid)["handoff"] for hid in dict.fromkeys(ids)]
        return {"updated": updated, "count": len(updated)}
    if path == "/api/role/state":
        if data.get("status") not in ("active", "dormant"):
            raise scope.Error("invalid_status")
        return roles.state(ctx, data["id"], data["status"])
    op = data["op"]
    if path == "/api/skill":
        role = roles.show(ctx, data["role"])["id"]
        if op == "unbind":
            return role_skills.unbind(ctx, role, data["name"])
        if op == "promote":
            slug = data["slug"]
            if not role_skills.SLUG_RE.fullmatch(slug):
                raise scope.Error("invalid_skill_slug")
            md = ctx.drafts_dir / slug / "SKILL.md"
            if (not md.is_file() or not md.resolve().is_relative_to(ctx.drafts_dir.resolve())
                    or hashlib.sha256(md.read_bytes()).hexdigest() != data.get("revision")):
                raise scope.Error("draft_changed")
            return role_skills.promote_draft(ctx, slug, [role])
    if path == "/api/memory":
        owner = roles.show(ctx, data["reader"])["id"]
        mid = data["id"]
        if op == "explain":
            return memory.explain(ctx, db, reader=owner, id=mid)
        for ref in ([mid, data["other"]] if op in ("supersede", "consolidate") else [mid]):
            row = memory.managed(ctx, db, ref)
            if row["project"] != ctx.project or row["owner"] != owner or row["status"] != "active":
                raise scope.Error("memory_mismatch")
        if op == "correct":
            return memory.correct(ctx, db, mid, data["conclusion"])
        if op in ("freeze", "unfreeze"):
            return memory.freeze(ctx, db, mid, op == "freeze")
        if op == "supersede":
            return memory.supersede(ctx, db, mid, data["other"])
        if op == "consolidate" and mid != data["other"]:
            return memory.consolidate(ctx, db, owner, [mid, data["other"]], data["conclusion"])
        if op == "forget":
            return lifecycle.forget(ctx, db, mid)
    raise scope.Error("invalid_operation")


def _revision(ctx):
    """Skip repeated large snapshots while files and the current minute are unchanged."""
    paths = [ctx.config_path, ctx.db_path, ctx.db_path.with_name("billy.db-wal")]
    paths.extend(sorted(ctx.roles_dir.glob("*.md")))
    paths.extend(sorted(ctx.drafts_dir.glob("*/SKILL.md")))
    timestamps = [int(time.time() // 60)]
    for path in paths:
        try:
            timestamps.append(path.stat().st_mtime_ns)
        except FileNotFoundError:
            timestamps.append(0)
    return hashlib.sha256(str(timestamps).encode()).hexdigest()[:24]


def _project_request(handler, ctx, path, parsed, *, base="", demo=False, replay_steps=None):
    """Shared by the project hub, single-project UI and demo."""
    mime = "application/json; charset=utf-8"
    qs = dict(urllib.parse.parse_qsl(parsed.query))
    post = handler.command == "POST"
    allowed = ("/api/memory", "/api/skill", "/api/role/state", "/api/handoff/status") if post else (
        "/", "/index.html", "/api/state", "/api/search", "/api/session", "/api/sessions",
    )
    if path not in allowed or (post and demo):
        handler._send(b'{"error":"not_found"}', mime, HTTPStatus.NOT_FOUND)
        return
    try:
        data = _read_json_body(handler) if post else qs
        if path == "/api/state" and qs.get("revision") == _revision(ctx):
            handler._send(b"", mime, HTTPStatus.NO_CONTENT)
            return
        with scope.locked(ctx.directory):
            scope.materialize(ctx)
            with store.database(ctx.directory, project=ctx.project) as db:
                project_id = _checked_project(ctx, db, data.get("project_id"))
                if post:
                    result = _edit(ctx, db, path, data)
                elif path == "/api/search":
                    result = ui_state.search_memories_snapshot(ctx, db, qs.get("reader", roles.MASTER), qs.get("q",""))
                elif path == "/api/session":
                    result = session_viewer.session_detail(
                        ctx, db, qs.get("sid", ""), host=qs.get("host"), reader=qs.get("reader"),
                        subagent=qs.get("subagent"), include_transcript=not demo,
                        offset=int(qs.get("offset", 0)), limit=int(qs["limit"]) if "limit" in qs else None,
                        max_messages=int(qs.get("max_messages", 80)),
                    )
                    result["project_id"] = project_id
                else:
                    result = ui_state.collect_state(ctx, db, demo=demo, replay_steps=replay_steps)
                    if path == "/api/sessions":
                        result = ui_state.session_page(result, qs)
            if path in ("/api/state", "/", "/index.html"):
                result["revision"] = _revision(ctx)
        if path in ("/", "/index.html"):
            handler._send(render_html(result, live=True, api_base=base).encode(), "text/html; charset=utf-8")
        else:
            handler._send(json.dumps(result, ensure_ascii=False).encode(), mime)
    except (ValueError, TypeError, KeyError, scope.Error) as exc:
        status = HTTPStatus.NOT_FOUND if str(exc) == "not_found" else HTTPStatus.BAD_REQUEST
        handler._send(json.dumps({"error": str(exc)}).encode(), mime, status)


def _hub_meta_path() -> Path:
    return scope.billy_home() / "ui-hub.json"


def _load_hub_meta() -> dict | None:
    p = _hub_meta_path()
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf8"))
        return data if isinstance(data, dict) else None
    except (ValueError, OSError):
        return None


def _save_hub_meta(bind_host: str, port: int) -> None:
    try:
        scope.billy_home().mkdir(parents=True, exist_ok=True, mode=0o700)
        scope.atomic(
            _hub_meta_path(),
            json.dumps({"pid": os.getpid(), "host": bind_host, "port": port}, ensure_ascii=False) + "\n",
        )
    except OSError:
        pass


def _clear_hub_meta(port: int | None = None) -> None:
    p = _hub_meta_path()
    try:
        if port is not None:
            meta = _load_hub_meta()
            if meta and meta.get("port") != port:
                return
        if p.exists():
            p.unlink()
    except OSError:
        pass


# The control plane is local. Never send project paths through the user's HTTP proxy.
_HUB_HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _probe_hub(bind_host: str, port: int, timeout: float = 0.5) -> dict | None:
    url = f"http://{bind_host}:{port}/api/health"
    try:
        with _HUB_HTTP.open(url, timeout=timeout) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf8"))
                if isinstance(data, dict) and data.get("app") == "24-billys" and data.get("mode") == "hub":
                    return data
    except (urllib.error.URLError, ValueError, OSError):
        return None
    return None


def _post_json(url: str, payload: dict, timeout: float = 1.5) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with _HUB_HTTP.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf8"))


def _assign_slug(project_path: str, slug_to_path: dict[str, str], path_to_slug: dict[str, str]) -> str:
    resolved = str(Path(project_path).resolve())
    if resolved in path_to_slug:
        return path_to_slug[resolved]
    base = Path(resolved).name.strip() or "project"
    base = base.replace("/", "-")
    if base in ("api", "index.html", "favicon.ico"):
        base = f"{base}-project"
    slug = base
    n = 2
    while slug in slug_to_path and slug_to_path[slug] != resolved:
        slug = f"{base}-{n}"
        n += 1
    slug_to_path[slug] = resolved
    path_to_slug[resolved] = slug
    return slug


class _SpotlightServer(ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer normally calls getfqdn here. A local dashboard already
        # has its display address and must start even when DNS is unavailable.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def build_hub_server(
    initial_ctx: scope.Scope | None = None,
    *,
    bind_host: str = "127.0.0.1",
    port: int = DEFAULT_PORT,
    strict_port: bool = False,
) -> tuple[ThreadingHTTPServer, str, str]:
    """Create a single-port multi-project Spotlight UI Hub serving /<project-name>."""
    lock = threading.Lock()
    slug_to_path: dict[str, str] = {}
    path_to_slug: dict[str, str] = {}
    default_slug = ""
    global_scopes = {}

    # Seed from global registry first, then ensure initial_ctx is registered & set as default
    try:
        for proj_root in scope.registry().get("projects", []):
            p = Path(proj_root)
            if p.is_dir() and (p / ".billy").is_dir():
                _assign_slug(str(p), slug_to_path, path_to_slug)
    except OSError:
        pass

    if initial_ctx is not None and initial_ctx.project and initial_ctx.project != "*":
        default_slug = _assign_slug(initial_ctx.project, slug_to_path, path_to_slug)
        if initial_ctx.global_roles:
            global_scopes[default_slug] = initial_ctx
    elif slug_to_path:
        default_slug = next(iter(slug_to_path))

    def _ctx_for_slug(slug: str) -> scope.Scope | None:
        with lock:
            proj_path = slug_to_path.get(slug)
            shared = global_scopes.get(slug)
        if not proj_path:
            return None
        p = Path(proj_path)
        if shared is not None:
            return shared if p.is_dir() and shared.db_path.is_file() else None
        if not (p / ".billy").is_dir():
            return None
        return scope.Scope(p / ".billy", str(p), False, "cli")

    chosen_port = _pick_port(bind_host, port, strict=strict_port)
    base_url_holder = [f"http://{bind_host}:{chosen_port}"]

    class HubHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def _send(self, body: bytes, content_type: str, status: int = HTTPStatus.OK, extra_headers: dict | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            raw_path = parsed.path

            if raw_path == "/api/health":
                with lock:
                    projs = [
                        {"slug": s, "path": p, "url": f"{base_url_holder[0]}/{urllib.parse.quote(s)}"}
                        for s, p in slug_to_path.items()
                    ]
                payload = json.dumps({
                    "app": "24-billys",
                    "mode": "hub",
                    "pid": os.getpid(),
                    "port": self.server.server_address[1],
                    "projects": projs,
                }, ensure_ascii=False).encode("utf8")
                self._send(payload, "application/json; charset=utf-8")
                return

            if raw_path in ("/", "/index.html"):
                with lock:
                    target_slug = default_slug or (next(iter(slug_to_path)) if slug_to_path else "")
                if target_slug:
                    loc = "/" + urllib.parse.quote(target_slug)
                    if parsed.query:
                        loc += "?" + parsed.query
                    self._send(b"", "text/plain; charset=utf-8", HTTPStatus.FOUND, {"Location": loc})
                    return
                self._send(b'{"error":"no_projects_registered"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                return

            segs = [urllib.parse.unquote(s) for s in raw_path.strip("/").split("/") if s]
            if not segs:
                self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                return

            slug = segs[0]
            rest = "/" + "/".join(segs[1:]) if len(segs) > 1 else "/"
            ctx = _ctx_for_slug(slug)
            if ctx is None:
                self._send(b'{"error":"project_not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                return

            api_base = "/" + urllib.parse.quote(slug)
            _project_request(self, ctx, rest, parsed, base=api_base)

        def do_POST(self) -> None:
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + self.headers.get("Host", ""):
                self._send(b'{"error":"invalid_origin"}', "application/json; charset=utf-8", HTTPStatus.FORBIDDEN)
                return
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/api/shutdown":
                self._send(b'{"stopping":true}', "application/json; charset=utf-8")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if parsed.path == "/api/register":
                try:
                    body = _read_json_body(self)
                    proj = str(Path(body["project"]).resolve())
                except (KeyError, TypeError, ValueError, OSError):
                    self._send(b'{"error":"invalid_project"}', "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                    return
                shared = None
                if not (Path(proj) / ".billy").is_dir():
                    reg = scope.registry()
                    if reg["global"] and proj in reg["roots"] and Path(proj).is_dir():
                        shared = scope.global_scope(proj, host="cli")
                    if not shared or not shared.db_path.is_file():
                        self._send(b'{"error":"not_initialized"}', "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                        return
                with lock:
                    slug = _assign_slug(proj, slug_to_path, path_to_slug)
                    if shared:
                        global_scopes[slug] = shared
                    else:
                        global_scopes.pop(slug, None)
                url = f"{base_url_holder[0]}/{urllib.parse.quote(slug)}"
                self._send(json.dumps({"slug": slug, "url": url}, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                return
            segs = [urllib.parse.unquote(s) for s in parsed.path.strip("/").split("/") if s]
            if len(segs) >= 3:
                slug = segs[0]
                rest = "/" + "/".join(segs[1:])
                ctx = _ctx_for_slug(slug)
                if ctx is None:
                    self._send(b'{"error":"project_not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                    return
                _project_request(self, ctx, rest, parsed)
                return
            self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)

    server = _SpotlightServer((bind_host, chosen_port), HubHandler)
    actual_port = server.server_address[1]
    base_url = f"http://{bind_host}:{actual_port}"
    base_url_holder[0] = base_url
    project_url = f"{base_url}/{urllib.parse.quote(default_slug)}" if default_slug else base_url
    return server, base_url, project_url


def _pick_port(host: str, preferred: int, strict: bool) -> int:
    if strict:
        return preferred
    for candidate in (preferred, *range(preferred + 1, preferred + 20), 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, candidate))
                return s.getsockname()[1]
            except OSError:
                continue
    return 0


def build_server(
    ctx: scope.Scope,
    *,
    bind_host: str = "127.0.0.1",
    port: int = DEFAULT_PORT,
    strict_port: bool = False,
    demo: bool = False,
    replay_steps: list[dict] | None = None,
) -> tuple[ThreadingHTTPServer, str]:
    """Create a local ThreadingHTTPServer serving the live Spotlight UI."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def _send(self, body: bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            _project_request(self, ctx, parsed.path, parsed, demo=demo, replay_steps=replay_steps)

        do_POST = do_GET

    chosen_port = _pick_port(bind_host, port, strict=strict_port)
    server = _SpotlightServer((bind_host, chosen_port), Handler)
    actual_port = server.server_address[1]
    url = f"http://{bind_host}:{actual_port}"
    return server, url


def stop_hub(*, bind_host: str = "127.0.0.1", port: int | None = None) -> int:
    """Stop a running background 24 Billys UI Hub cleanly via /api/shutdown."""
    candidates: list[tuple[str, int]] = []
    if port is not None:
        candidates.append((bind_host, port))
    else:
        meta = _load_hub_meta()
        if meta and meta.get("port"):
            candidates.append((meta.get("host") or bind_host, int(meta["port"])))
        if (bind_host, DEFAULT_PORT) not in candidates:
            candidates.append((bind_host, DEFAULT_PORT))

    for h, p in candidates:
        if _probe_hub(h, p):
            try:
                _post_json(f"http://{h}:{p}/api/shutdown", {})
            except (urllib.error.URLError, OSError):
                pass
            _clear_hub_meta(port=p)
            print(f"Stopped 24 Billys Spotlight UI Hub at http://{h}:{p}")
            return 0

    _clear_hub_meta()
    print("No running 24 Billys Spotlight UI Hub found.")
    return 0


def serve(
    *,
    cwd: str | None = None,
    host: str | None = None,
    bind_host: str = "127.0.0.1",
    port: int = DEFAULT_PORT,
    strict_port: bool = False,
    demo: bool = False,
    open_browser: bool = True,
    foreground: bool = False,
    stop: bool = False,
    on_ready: Callable[[str], None] | None = None,
) -> int:
    """Start or reuse the single-port multi-project Pixel-Noir Spotlight UI Hub (default :9871/<project>)."""
    if stop:
        return stop_hub(bind_host=bind_host, port=port if strict_port else None)

    if demo:
        tmp_ctx = None
        try:
            tmp_ctx, ctx, replay_steps = ui_state.create_demo_workspace()
            server, url = build_server(
                ctx,
                bind_host=bind_host,
                port=port,
                strict_port=strict_port,
                demo=True,
                replay_steps=replay_steps,
            )
            if on_ready:
                on_ready(url)
            else:
                print(f"24 Billys Spotlight UI [DEMO] running at {url}")
                print("Press Ctrl+C to stop.")
            if open_browser:
                threading.Timer(0.25, lambda: webbrowser.open(url)).start()
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
            return 0
        finally:
            if tmp_ctx is not None:
                tmp_ctx.cleanup()

    ctx = scope.resolve(cwd=cwd, host=host)

    # 1. Check if a 24 Billys Hub is already running on the target port (or recorded hub port)
    probe_ports = [port]
    if not strict_port:
        meta = _load_hub_meta()
        if meta and meta.get("port") and int(meta["port"]) not in probe_ports:
            probe_ports.append(int(meta["port"]))

    for cand_port in probe_ports:
        if _probe_hub(bind_host, cand_port):
            try:
                reg = _post_json(f"http://{bind_host}:{cand_port}/api/register", {"project": ctx.project})
                url = reg["url"]
                if on_ready:
                    on_ready(url)
                else:
                    print(f"24 Billys Spotlight UI [HUB] → {url}")
                if open_browser:
                    webbrowser.open(url)
                return 0
            except (urllib.error.URLError, KeyError, OSError):
                pass

    # 2. Foreground mode (also used by the spawned background daemon process)
    if foreground or on_ready is not None:
        server, base_url, project_url = build_hub_server(
            ctx,
            bind_host=bind_host,
            port=port,
            strict_port=strict_port,
        )
        actual_port = server.server_address[1]
        _save_hub_meta(bind_host, actual_port)
        if on_ready:
            on_ready(project_url)
        else:
            print(f"24 Billys Spotlight UI [HUB] running at {project_url}")
            print("Press Ctrl+C to stop.")
        if open_browser:
            threading.Timer(0.25, lambda: webbrowser.open(project_url)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
            _clear_hub_meta(port=actual_port)
        return 0

    # 3. Default lightweight background daemon mode: spawn once, share across all projects!
    cli_path = Path(__file__).resolve().parent / "billy_cli.py"
    cmd = [
        sys.executable,
        str(cli_path),
        "--project",
        ctx.project,
        "ui",
        "--foreground",
        "--no-open",
        "--host-addr",
        bind_host,
    ]
    if strict_port:
        cmd.extend(["--port", str(port)])

    popen_kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if os.name == "nt":
        # A Windows process locks its working directory until it exits. A shared
        # hub must not hold the first project open while serving other projects.
        popen_kwargs["cwd"] = str(Path(sys.executable).parent)
        popen_kwargs["env"] = dict(os.environ, BILLY_HOME=str(scope.billy_home()))
        popen_kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **popen_kwargs)

    # Allow cold interpreter starts on slower hosts. Confirm readiness using
    # the same endpoint used for reuse, not just the presence of a pid file.
    deadline = time.monotonic() + 15.0
    ready_port = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        check_ports = [port]
        if not strict_port:
            meta = _load_hub_meta()
            if meta and meta.get("port") and int(meta["port"]) not in check_ports:
                check_ports.insert(0, int(meta["port"]))
        for cp in check_ports:
            if _probe_hub(bind_host, cp, timeout=1.0):
                ready_port = cp
                break
        if ready_port is not None:
            break
        time.sleep(0.08)

    if ready_port is None:
        code = proc.poll()
        if code is None:
            meta = _load_hub_meta() or {}
            bound = meta.get("pid") == proc.pid
            reason = "health check timed out" if bound else "timed out before binding"
            # Do not leave a late-starting daemon behind after reporting failure.
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            if bound:
                _clear_hub_meta(port=meta.get("port"))
        else:
            reason = f"background process exited with code {code}"
        print(f"24 Billys error: failed to start Spotlight UI Hub on {bind_host}:{port} ({reason}). "
              "Use ui --foreground --no-open for details.", file=sys.stderr)
        return 1

    reg = _post_json(f"http://{bind_host}:{ready_port}/api/register", {"project": ctx.project})
    project_url = reg["url"]
    print(f"24 Billys Spotlight UI [HUB] running at {project_url}")
    print("Run `billy ui --stop` to stop the background server.")
    if open_browser:
        webbrowser.open(project_url)
    return 0
