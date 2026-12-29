"""Tests for the Pixel-Noir Spotlight Live UI ('billy ui'), RBAC search, 9-language config, and HTML export."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from support import BillyCase, ROOT

SCRIPTS = ROOT / "skills" / "24-billys" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import i18n  # noqa: E402
import scope  # noqa: E402
import session_viewer  # noqa: E402
import store  # noqa: E402
import ui_server  # noqa: E402
import ui_state  # noqa: E402


class SpotlightUITests(BillyCase):
    def test_live_server_state_and_rbac_search(self):
        self.enable()
        self.call("scope.config", lang="ja")
        des = self.call(
            "role.ensure",
            occupation="设计师",
            scope_do="UI tokens & layout",
            scope_dont="No backend SQL",
            abilities=["Design systems"],
        )["id"]
        eng = self.call(
            "role.ensure",
            occupation="工程师",
            scope_do="Backend APIs",
            scope_dont="No CSS tweaks",
            abilities=["Python APIs"],
        )["id"]
        self.call(
            "memory.put",
            owner=des,
            conclusion="Designer secret palette note #090b10",
            visibility="private",
            importance=5,
        )
        self.call(
            "memory.put",
            owner=des,
            conclusion="Public WCAG AA contrast >= 4.5:1",
            visibility="public",
            importance=5,
        )
        self.call("workflow.brief", role=eng, task="Implement REST endpoint")

        ctx = scope.resolve(cwd=self.cwd)
        server, url = ui_server.build_server(ctx, bind_host="127.0.0.1", port=0, strict_port=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(url + "/") as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                html_body = resp.read().decode("utf8")
                self.assertIn("24 BILLYS", html_body)
                self.assertIn("THE SPOT", html_body)
                self.assertIn("renderPixelSprite", html_body)
                self.assertNotIn("https://cdn.", html_body)

            with urllib.request.urlopen(url + "/api/state") as resp:
                state = json.loads(resp.read().decode("utf8"))
                self.assertEqual(state["lang"], "ja")
                self.assertEqual(len(state["supported_langs"]), len(i18n.SUPPORTED_LANGS))
                self.assertNotIn("hosts", state)
                self.assertNotIn("max_roles", state["metrics"])
                self.assertEqual(state["spotlight"]["role_id"], eng)
                self.assertGreater(state["spotlight"]["estimated_tokens"], 0)
                self.assertEqual(state["metrics"]["exclusive_isolated"], 1)
                self.assertEqual(state["metrics"]["active_roles"], 3)

            # RBAC verification: Engineer MUST NOT see Designer's private memory via /api/search
            with urllib.request.urlopen(url + f"/api/search?reader={eng}&q=secret") as resp:
                res = json.loads(resp.read().decode("utf8"))
                self.assertEqual(res["items"], [])

            # Engineer CAN see Designer's public memory
            with urllib.request.urlopen(url + f"/api/search?reader={eng}&q=WCAG") as resp:
                res = json.loads(resp.read().decode("utf8"))
                self.assertEqual(len(res["items"]), 1)

            with self.assertRaises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(url + "/api/nope")
            self.assertEqual(err.exception.code, 404)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_demo_workspace_pixel_sprites_and_9_langs(self):
        tmp, ctx, steps = ui_state.create_demo_workspace()
        try:
            with store.database(ctx.directory) as db:
                state = ui_state.collect_state(ctx, db, demo=True, replay_steps=steps)
            self.assertTrue(state["demo"])
            self.assertEqual(len(state["replay_steps"]), 5)
            self.assertEqual(len(state["i18n"]), 9)
            self.assertEqual(state["metrics"]["dormant_roles"], 1)
            self.assertGreaterEqual(state["metrics"]["active_roles"], 5)
            self.assertGreaterEqual(state["metrics"]["total_handoffs"], 2)
            self.assertGreater(state["metrics"]["exclusive_isolated"], 0)
            sprite_kinds = {r["sprite_kind"] for r in state["roles"]}
            self.assertTrue({"billy", "designer", "architect", "engineer", "qa", "growth"}.issubset(sprite_kinds))
            html_doc = ui_server.render_html(state, live=False)
            self.assertIn("pulse-calendar", html_doc)
            self.assertIn("hero-bob", html_doc)
            self.assertIn("beamProfile", html_doc)
            # Step 2 showcases dual parallel spotlights (Designer + Architect)
            step2 = state["replay_steps"][1]
            self.assertEqual(len(step2["spotlights"]), 2)
            # All 9 languages include the parallel on_duty label
            for lang_code in i18n.SUPPORTED_LANGS:
                self.assertIn("on_duty", i18n.UI_STRINGS[lang_code])
        finally:
            tmp.cleanup()

    def test_dashboard_html_export_uses_spotlight_renderer(self):
        self.enable()
        self.call("role.ensure", occupation="设计师", scope_do="UI specs")
        out_html = Path(self.cwd) / "spot-report.html"
        res = self.call("workflow.dashboard", out_html=str(out_html))
        self.assertTrue(out_html.is_file())
        self.assertEqual(res["html_path"], str(out_html.resolve()))
        content = out_html.read_text(encoding="utf8")
        self.assertIn("THE SPOT", content)
        self.assertIn("const IS_LIVE = false;", content)

    def test_modular_avatar_matching_anti_collision_and_override(self):
        self.enable()
        self.call("role.ensure", occupation="前端", scope_do="React UI components")
        self.call("role.ensure", occupation="后端", scope_do="Python SQL APIs")
        self.call("role.ensure", occupation="法务", scope_do="Contract review and compliance")
        self.call("role.ensure", occupation="数据分析师", scope_do="SQL metrics and finance charts")
        self.call("role.ensure", occupation="文案编辑", scope_do="Docs and blog copy")
        custom = self.call(
            "role.ensure",
            occupation="顾问",
            scope_do="Custom advisory",
            avatar="beret+round_glasses+quill",
        )
        self.assertEqual(custom["avatar"], "beret+round_glasses+quill")
        edited = self.call("role.edit", id=custom["id"], avatar="cap+visor+shield")
        self.assertEqual(edited["avatar"], "cap+visor+shield")

        ctx = scope.resolve(cwd=self.cwd)
        with store.database(ctx.directory) as db:
            state = ui_state.collect_state(ctx, db)
        by_name = {r["name"]: r for r in state["roles"]}
        # Semantic profession matches
        self.assertEqual(by_name["法务"]["avatar_spec"]["prop"], "briefcase")
        self.assertEqual(by_name["数据分析师"]["avatar_spec"]["prop"], "chart")
        self.assertEqual(by_name["文案编辑"]["avatar_spec"]["prop"], "quill")
        # Explicit part-level override respected
        self.assertEqual(by_name["顾问"]["avatar_spec"]["hair"], "cap")
        self.assertEqual(by_name["顾问"]["avatar_spec"]["eyes"], "visor")
        self.assertEqual(by_name["顾问"]["avatar_spec"]["prop"], "shield")
        # Sibling roles (前端 vs 后端) MUST NOT produce identical sprites!
        self.assertNotEqual(by_name["前端"]["avatar_spec"], by_name["后端"]["avatar_spec"])

    def test_same_seed_preserves_parts_and_distinguishes_siblings(self):
        from unittest.mock import patch

        def render_team():
            seen = set()
            return [ui_state.resolve_avatar(
                {"id": f"role_{i}", "name": "前端", "avatar": "cap+visor+shield"}, i, seen
            )[1] for i in range(1, 25)]

        with patch.object(ui_state, "_sprite_seed", return_value=42):
            team = render_team()
            self.assertEqual(team, render_team())
        self.assertEqual(len({json.dumps(spec, sort_keys=True) for spec in team}), 24)
        for spec in team:
            self.assertEqual((spec["hair"], spec["eyes"], spec["prop"]), ("cap", "visor", "shield"))

    def test_parallel_spotlights_abort_and_timeout(self):
        from datetime import datetime, timedelta, timezone

        self.enable()
        des = self.call("role.ensure", occupation="设计师", scope_do="UI tokens")["id"]
        arc = self.call("role.ensure", occupation="架构师", scope_do="Schema design")["id"]
        eng = self.call("role.ensure", occupation="工程师", scope_do="API impl")["id"]
        qa = self.call("role.ensure", occupation="测试", scope_do="DST tests")["id"]

        # 4 personas enter The Spot in parallel
        self.call("workflow.brief", role=des, task="Design tokens")
        self.call("workflow.brief", role=arc, task="Design RRULE schema")
        self.call("workflow.brief", role=eng, task="Build WeekGrid API")
        self.call("workflow.brief", role=qa, task="Fuzz DST boundaries")

        ctx = scope.resolve(cwd=self.cwd)
        with store.database(ctx.directory) as db:
            st4 = ui_state.collect_state(ctx, db)
        self.assertEqual([s["role_id"] for s in st4["spotlights"]], [des, arc, eng, qa])
        self.assertEqual(st4["metrics"]["on_duty_roles"], 4)
        for item in st4["spotlights"]:
            self.assertGreater(item["estimated_tokens"], 0)
            self.assertGreater(item["budget_tokens"], 0)
            self.assertTrue(item["started_at"])

        # Abort QA -> QA exits spotlights while other 3 remain lit
        ab = self.call("workflow.abort", role=qa, reason="Subagent stream dropped")
        self.assertTrue(ab["aborted"])
        self.assertEqual(ab["role_id"], qa)
        self.assertEqual(ab["reason"], "Subagent stream dropped")

        with store.database(ctx.directory) as db:
            st3 = ui_state.collect_state(ctx, db)
        self.assertEqual([s["role_id"] for s in st3["spotlights"]], [des, arc, eng])

        # Finish Designer -> Architect & Engineer remain lit in parallel
        self.call("workflow.finish", role=des, task="Design tokens", outcome="Done")
        with store.database(ctx.directory) as db:
            st2 = ui_state.collect_state(ctx, db)
        self.assertEqual([s["role_id"] for s in st2["spotlights"]], [arc, eng])

        # Backdate Architect's brief by 45 minutes -> view-layer 30m timeout dims Architect without mutating DB
        stale_ts = (datetime.now(timezone.utc) - timedelta(minutes=45)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        with store.database(ctx.directory) as db:
            db.execute(
                "UPDATE events SET created_at=? WHERE project=? AND kind='brief' AND role_id=?",
                (stale_ts, ctx.project, arc),
            )
            st_timeout = ui_state.collect_state(ctx, db)
        self.assertEqual([s["role_id"] for s in st_timeout["spotlights"]], [eng])
        self.assertEqual(st_timeout["metrics"]["timed_out_spotlights"], 1)

        # Disabling timeout (0) restores Architect in view, confirming read-only non-destructive filtering
        self.call("scope.config", spotlight_timeout_minutes=0)
        with store.database(ctx.directory) as db:
            st_no_timeout = ui_state.collect_state(ctx, db)
        self.assertEqual([s["role_id"] for s in st_no_timeout["spotlights"]], [arc, eng])
        self.assertEqual(st_no_timeout["metrics"]["timed_out_spotlights"], 0)

    def test_hub_multi_project_single_port_disambiguation_and_shutdown(self):
        import subprocess
        import tempfile

        self.assertEqual(ui_server.DEFAULT_PORT, 9871)

        with tempfile.TemporaryDirectory(prefix="billy-hub-") as td:
            p1 = Path(td) / "work" / "my-app"
            p2 = Path(td) / "personal" / "my-app"
            p3 = Path(td) / "other" / "alpha-app"
            for p in (p1, p2, p3):
                p.mkdir(parents=True, exist_ok=True)
                subprocess.run(
                    [sys.executable, str(ROOT / "billy"), "init"],
                    cwd=str(p), env=self.env, check=True, capture_output=True,
                )
            subprocess.run(
                [sys.executable, str(ROOT / "billy"), "persona", "create", "设计师", "--do", "UI"],
                cwd=str(p1), env=self.env, check=True, capture_output=True,
            )
            subprocess.run(
                [sys.executable, str(ROOT / "billy"), "persona", "create", "法务", "--do", "合同"],
                cwd=str(p2), env=self.env, check=True, capture_output=True,
            )

            ctx1 = scope.Scope(p1 / ".billy", str(p1), False, "cli")
            server, base_url, proj1_url = ui_server.build_hub_server(ctx1, bind_host="127.0.0.1", port=0, strict_port=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                self.assertTrue(proj1_url.endswith("/my-app"))
                # Register duplicate-basename project p2 and distinct p3 on the SAME port
                reg2 = ui_server._post_json(base_url + "/api/register", {"project": str(p2)})
                reg3 = ui_server._post_json(base_url + "/api/register", {"project": str(p3)})
                self.assertEqual(reg2["slug"], "my-app-2")
                self.assertEqual(reg3["slug"], "alpha-app")

                # Verify isolated HTML & state per project slug on the same port
                with urllib.request.urlopen(base_url + "/my-app") as resp:
                    html1 = resp.read().decode("utf8")
                    self.assertIn('const API_BASE = "/my-app";', html1)
                with urllib.request.urlopen(base_url + "/my-app/api/state") as resp:
                    st1 = json.loads(resp.read().decode("utf8"))
                    self.assertIn("设计师", [r["name"] for r in st1["roles"]])
                    self.assertNotIn("法务", [r["name"] for r in st1["roles"]])
                with urllib.request.urlopen(base_url + "/my-app-2/api/state") as resp:
                    st2 = json.loads(resp.read().decode("utf8"))
                    self.assertIn("法务", [r["name"] for r in st2["roles"]])
                    self.assertNotIn("设计师", [r["name"] for r in st2["roles"]])

                # Clean shutdown via /api/shutdown
                shut = ui_server._post_json(base_url + "/api/shutdown", {})
                self.assertTrue(shut["stopping"])
                thread.join(timeout=3)
                self.assertFalse(thread.is_alive())
            finally:
                server.server_close()

    def test_dashboard_binding_does_not_require_reverse_dns(self):
        from unittest.mock import patch

        self.enable()
        ctx = scope.resolve(cwd=self.cwd)
        with patch("socket.getfqdn", side_effect=AssertionError("unexpected reverse lookup")):
            for build in (ui_server.build_hub_server, ui_server.build_server):
                with self.subTest(build=build.__name__):
                    server, url, *_ = build(ctx, port=0, strict_port=True)
                    with server:
                        self.assertEqual(server.server_name, "127.0.0.1")
                        self.assertGreater(server.server_port, 0)
                        self.assertIn(f":{server.server_port}", url)

    def test_cli_ui_daemon_start_reuse_and_stop(self):
        import socket
        import subprocess
        import tempfile

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            free_port = s.getsockname()[1]

        with tempfile.TemporaryDirectory(prefix="billy-daemon-") as td:
            p1 = Path(td) / "proj-one"
            p2 = Path(td) / "proj-two"
            for p in (p1, p2):
                p.mkdir(parents=True, exist_ok=True)
                subprocess.run(
                    [sys.executable, str(ROOT / "billy"), "init"],
                    cwd=str(p), env=self.env, check=True, capture_output=True,
                )
            # A system proxy must not intercept control calls to loopback.
            self.env.update(http_proxy="http://127.0.0.1:1", HTTP_PROXY="http://127.0.0.1:1",
                            no_proxy="", NO_PROXY="")
            try:
                r1 = subprocess.run(
                    [sys.executable, str(ROOT / "billy"), "ui", "--port", str(free_port), "--no-open"],
                    cwd=str(p1), env=self.env, text=True, capture_output=True, timeout=25,
                )
                self.assertEqual(r1.returncode, 0, r1.stderr)
                self.assertIn(f"http://127.0.0.1:{free_port}/proj-one", r1.stdout)

                # Second project reuses the exact same Hub port & PID
                h1 = ui_server._probe_hub("127.0.0.1", free_port)
                self.assertIsNotNone(h1)

                r2 = subprocess.run(
                    [sys.executable, str(ROOT / "billy"), "ui", "--port", str(free_port), "--no-open"],
                    cwd=str(p2), env=self.env, text=True, capture_output=True, timeout=25,
                )
                self.assertEqual(r2.returncode, 0, r2.stderr)
                self.assertIn(f"http://127.0.0.1:{free_port}/proj-two", r2.stdout)

                h2 = ui_server._probe_hub("127.0.0.1", free_port)
                self.assertEqual(h1["pid"], h2["pid"])
                # The shared daemon must not lock the project it was started from.
                moved = p1.rename(p1.with_name("moved"))
                moved.rename(p1)
            finally:
                r_stop = subprocess.run(
                    [sys.executable, str(ROOT / "billy"), "ui", "--port", str(free_port), "--stop"],
                    cwd=str(p1), env=self.env, text=True, capture_output=True, timeout=25,
                )
                self.assertEqual(r_stop.returncode, 0, r_stop.stderr)
            self.assertIsNone(ui_server._probe_hub("127.0.0.1", free_port))

    def test_session_agent_provenance_no_id_boxes_and_interactive_apis(self):
        self.enable()
        des = self.call(
            "role.ensure",
            occupation="设计师",
            scope_do="UI specs",
            origin_sid="sess_origin_agy",
        )["id"]
        eng = self.call("role.ensure", occupation="工程师", scope_do="API impl")["id"]

        # Record multi-agent provenance across Antigravity, Claude Code, and Codex
        fin_des = self.call(
            "workflow.finish",
            role=des,
            task="Design dark palette",
            outcome="Shipped tokens",
            to_role=eng,
            deliverables=["tokens.css"],
            remember=["Prefer crisp pixel borders"],
            sid="sess_claude_01",
            turn="t_1",
            host="claude-code",
        )
        h1_id = fin_des["created_handoff"]["id"]
        self.call(
            "memory.put",
            owner=eng,
            conclusion="Use SQLite WAL mode",
            visibility="private",
            importance=4,
            source_sid="sess_codex_99",
            source_host="codex",
        )

        ctx = scope.resolve(cwd=self.cwd)
        with store.database(ctx.directory) as db:
            state = ui_state.collect_state(ctx, db)

        self.assertNotIn("hosts", state)
        by_id = {r["id"]: r for r in state["roles"]}
        des_sessions = {s["sid"]: s for s in by_id[des]["sessions"]}
        self.assertIn("sess_claude_01", des_sessions)
        self.assertEqual(des_sessions["sess_claude_01"]["host"], "claude-code")
        self.assertEqual(des_sessions["sess_claude_01"]["host_label"], "Claude Code")
        self.assertIn("sess_origin_agy", des_sessions)

        eng_sessions = {s["sid"]: s for s in by_id[eng]["sessions"]}
        self.assertIn("sess_codex_99", eng_sessions)
        self.assertEqual(eng_sessions["sess_codex_99"]["host_label"], "Codex")
        self.assertEqual(state["handoffs"][0]["source_host_label"], "Claude Code")

        # Verify HTML removes blocking #ID boxes and includes interactive controls
        html_doc = ui_server.render_html(state, live=True)
        self.assertNotIn("topBadges", html_doc)
        self.assertIn("ho-beam-hit", html_doc)
        self.assertIn("stage-tooltip", html_doc)
        self.assertIn("kpi-roles-card", html_doc)
        self.assertIn("/api/handoff/status", html_doc)
        self.assertIn("/api/role/state", html_doc)

        # Verify all 9 languages carry new interactive & provenance i18n keys
        for lang_code in i18n.SUPPORTED_LANGS:
            for key in ("sessions", "history_lines", "ho_open", "mark_done", "close_all", "copied"):
                self.assertIn(key, i18n.UI_STRINGS[lang_code])

        # Verify interactive POST APIs work against live server
        server, url = ui_server.build_server(ctx, bind_host="127.0.0.1", port=0, strict_port=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            res_ho = ui_server._post_json(url + "/api/handoff/status", {"ids": [h1_id], "status": "done"})
            self.assertEqual(res_ho["count"], 1)
            self.assertEqual(res_ho["updated"][0]["status"], "done")

            res_role = ui_server._post_json(url + "/api/role/state", {"id": eng, "status": "dormant"})
            self.assertEqual(res_role["status"], "dormant")

            with urllib.request.urlopen(url + "/api/state") as resp:
                fresh = json.loads(resp.read().decode("utf8"))
            self.assertEqual(fresh["metrics"]["pending_handoffs"], 0)
            self.assertEqual(fresh["metrics"]["dormant_roles"], 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_session_detail_endpoint_rbac_and_local_transcripts(self):
        import os
        import tempfile

        self.enable()
        des = self.call("role.ensure", occupation="设计师", scope_do="UI specs")["id"]
        eng = self.call("role.ensure", occupation="工程师", scope_do="API impl")["id"]
        self.call(
            "workflow.finish",
            role=des,
            task="Design modal",
            outcome="Shipped session viewer modal",
            to_role=eng,
            deliverables=["ui_server.py"],
            remember=["Designer private modal color note"],
            remember_shared=["Public modal keyboard Esc contract"],
            sid="sess_claude_modal_01",
            turn="turn_m1",
            host="claude-code",
        )
        self.call(
            "memory.put",
            owner=eng,
            conclusion="Codex WAL indexing tip",
            visibility="private",
            importance=4,
            source_sid="sess_codex_wal_02",
            source_host="codex",
        )

        with tempfile.TemporaryDirectory(prefix="billy-transcripts-") as td:
            td_path = Path(td)
            claude_proj = td_path / "claude" / "proj-a"
            claude_proj.mkdir(parents=True, exist_ok=True)
            (claude_proj / "sess_claude_modal_01.jsonl").write_text(
                "\n".join([
                    json.dumps({"sessionId": "sess_claude_modal_01", "cwd": str(self.cwd), "type": "user", "timestamp": "2026-12-16T01:00:00Z", "message": {"role": "user", "content": "请把会话弹窗也加上"}}),
                    json.dumps({"sessionId": "sess_claude_modal_01", "cwd": str(self.cwd), "type": "assistant", "timestamp": "2026-12-16T01:00:05Z", "message": {"role": "assistant", "content": [{"type": "text", "text": "好的，支持点开看原始对话和 Billy 记录。"}]}}),
                ]) + "\n",
                encoding="utf8",
            )
            codex_sess = td_path / "codex" / "sessions" / "2026" / "12" / "16"
            codex_sess.mkdir(parents=True, exist_ok=True)
            (codex_sess / "rollout-2026-12-16-sess_codex_wal_02.jsonl").write_text(
                "\n".join([
                    json.dumps({"type": "session_meta", "payload": {"id": "sess_codex_wal_02", "cwd": str(self.cwd)}}),
                    json.dumps({"type": "event_msg", "timestamp": "2026-12-16T02:00:00Z", "payload": {"type": "user_message", "message": "Check WAL mode"}}),
                    json.dumps({"type": "response_item", "timestamp": "2026-12-16T02:00:03Z", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "WAL mode verified."}]}}),
                ]) + "\n",
                encoding="utf8",
            )

            old_env = {k: os.environ.get(k) for k in ("BILLY_CLAUDE_DIR", "BILLY_CODEX_DIR", "BILLY_CODEX_RPC_DISABLE")}
            os.environ["BILLY_CLAUDE_DIR"] = str(td_path / "claude")
            os.environ["BILLY_CODEX_DIR"] = str(td_path / "codex")
            os.environ["BILLY_CODEX_RPC_DISABLE"] = "1"
            try:
                ctx = scope.resolve(cwd=self.cwd)
                server, url = ui_server.build_server(ctx, bind_host="127.0.0.1", port=0, strict_port=True)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    # 1. Engineer views Designer's Claude Code session -> sees transcript + public mem + actions/handoff, NOT Designer private mem!
                    with urllib.request.urlopen(url + f"/api/session?sid=sess_claude_modal_01&host=claude-code&reader={eng}") as resp:
                        data = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(data["host"], "claude-code")
                    self.assertEqual(data["host_label"], "Claude Code")
                    self.assertEqual(len(data["actions"]), 1)
                    self.assertEqual(len(data["handoffs"]), 1)
                    self.assertEqual(len(data["memories"]), 1)
                    self.assertIn("Esc contract", data["memories"][0]["conclusion"])
                    self.assertEqual(data["isolated_memories"], 1)
                    self.assertEqual(data["transcript"]["status"], "available")
                    self.assertEqual(len(data["transcript"]["messages"]), 2)
                    self.assertIn("请把会话弹窗也加上", data["transcript"]["messages"][0]["text"])

                    # 2. Codex session loads local JSONL transcript cleanly
                    with urllib.request.urlopen(url + f"/api/session?sid=sess_codex_wal_02&host=codex&reader={eng}") as resp:
                        data2 = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(data2["transcript"]["status"], "available")
                    self.assertEqual(len(data2["transcript"]["messages"]), 2)
                    self.assertIn("WAL mode verified", data2["transcript"]["messages"][1]["text"])

                    # 3. Unknown / path-traversal sid MUST return 404
                    for bad_sid in ("nonexistent_sid", "../etc/passwd"):
                        with self.assertRaises(urllib.error.HTTPError) as err:
                            urllib.request.urlopen(url + f"/api/session?sid={urllib.parse.quote(bad_sid)}")
                        self.assertEqual(err.exception.code, 404)
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=2)
            finally:
                for k, v in old_env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    def test_subagent_discovery_and_switching_across_claude_codex_antigravity(self):
        import os
        import tempfile

        self.enable()
        des = self.call("role.ensure", occupation="设计师", scope_do="UI specs")["id"]
        be = self.call("role.ensure", occupation="后端工程师", scope_do="Backend APIs")["id"]
        qa = self.call("role.ensure", occupation="测试", scope_do="QA")["id"]

        self.call("memory.put", owner=des, conclusion="Claude main note", source_sid="cc_main_01", source_host="claude-code")
        self.call("memory.put", owner=be, conclusion="Codex main note", source_sid="cx_main_02", source_host="codex")
        self.call("memory.put", owner=qa, conclusion="Antigravity main note", source_sid="ag_main_03", source_host="antigravity")

        with tempfile.TemporaryDirectory(prefix="billy-subagents-") as td:
            td_path = Path(td)

            # 1. Claude Code main + subagents/<agent>.jsonl
            cc_proj = td_path / "claude" / "my-proj"
            cc_sub = cc_proj / "cc_main_01" / "subagents"
            cc_sub.mkdir(parents=True, exist_ok=True)
            (cc_proj / "cc_main_01.jsonl").write_text(
                json.dumps({"sessionId": "cc_main_01", "cwd": str(self.cwd), "type": "user", "message": {"role": "user", "content": "主会话开始"}}) + "\n",
                encoding="utf8",
            )
            (cc_sub / "agent-des1.jsonl").write_text(
                "\n".join([
                    json.dumps({"sessionId": "cc_main_01", "cwd": str(self.cwd), "agentId": "agent-des1", "type": "user", "message": {"role": "user", "content": "# 聚光灯简报 · 设计师 (role_x)\n- 当前任务：设计弹窗"}}),
                    json.dumps({"sessionId": "cc_main_01", "cwd": str(self.cwd), "agentId": "agent-des1", "type": "assistant", "message": {"role": "assistant", "content": "已完成弹窗视觉设计"}}),
                ]) + "\n",
                encoding="utf8",
            )

            # 2. Codex main + child thread linked by parent_thread_id in session_meta
            cx_day = td_path / "codex" / "sessions" / "2026" / "12" / "16"
            cx_day.mkdir(parents=True, exist_ok=True)
            (cx_day / "rollout-2026-12-16-cx_main_02.jsonl").write_text(
                "\n".join([
                    json.dumps({"type": "session_meta", "payload": {"id": "cx_main_02", "cwd": str(self.cwd)}}),
                    json.dumps({"type": "event_msg", "payload": {"type": "user_message", "message": "Codex main task"}}),
                ]) + "\n",
                encoding="utf8",
            )
            (cx_day / "rollout-2026-12-16-cx_sub_be1.jsonl").write_text(
                "\n".join([
                    json.dumps({
                        "type": "session_meta",
                        "payload": {
                            "id": "cx_sub_be1", "cwd": str(self.cwd),
                            "source": {"subagent": {"thread_spawn": {"parent_thread_id": "cx_main_02", "agent_role": "worker"}}},
                        },
                    }),
                    json.dumps({"type": "event_msg", "payload": {"type": "user_message", "message": "# 聚光灯简报 · 后端工程师 (role_be)\n实现接口"}}),
                    json.dumps({"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "后端接口已实现"}]}}),
                ]) + "\n",
                encoding="utf8",
            )

            # 3. Antigravity main transcript referencing invoke_subagent with JSON-quoted args & PLANNER_RESPONSE steps
            ag_main = td_path / "ag" / "ag_main_03" / ".system_generated" / "logs"
            ag_sub = td_path / "ag" / "ag_sub_qa1" / ".system_generated" / "logs"
            ag_main.mkdir(parents=True, exist_ok=True)
            ag_sub.mkdir(parents=True, exist_ok=True)
            (ag_main / "transcript.jsonl").write_text(
                "\n".join([
                    json.dumps({"conversationId": "ag_main_03", "cwd": str(self.cwd), "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "<USER_REQUEST>\n帮我派发测试角色验收\n</USER_REQUEST>\n<ADDITIONAL_METADATA>meta</ADDITIONAL_METADATA>"}),
                    json.dumps({
                        "type": "PLANNER_RESPONSE",
                        "source": "MODEL",
                        "tool_calls": [{
                            "name": "invoke_subagent",
                            "args": {
                                "Role": "\"QA Tester\"",
                                "TypeName": "\"self\"",
                                "Prompt": "\"请执行边界回归测试并汇报\"",
                            },
                        }],
                    }),
                    json.dumps({
                        "type": "GENERIC",
                        "source": "MODEL",
                        "content": '{"conversationId": "ag_sub_qa1"}',
                    }),
                ]) + "\n",
                encoding="utf8",
            )
            (ag_sub / "transcript.jsonl").write_text(
                "\n".join([
                    json.dumps({
                        "type": "PLANNER_RESPONSE",
                        "source": "MODEL",
                        "conversationId": "ag_sub_qa1", "cwd": str(self.cwd),
                        "thinking": "Need to run pytest across DST edge cases.",
                        "tool_calls": [
                            {"name": "run_command", "args": {"CommandLine": "\"pytest tests/\"", "toolSummary": "\"Run regression suite\""}},
                            {"name": "send_message", "args": {"Recipient": "\"ag_main_03\"", "Message": "\"28 条边界用例全部通过，无回归问题。\""}},
                        ],
                    }),
                    json.dumps({
                        "type": "PLANNER_RESPONSE",
                        "source": "MODEL",
                        "content": "全部 28 条用例通过",
                    }),
                ]) + "\n",
                encoding="utf8",
            )

            env_keys = ("BILLY_CLAUDE_DIR", "BILLY_CODEX_DIR", "BILLY_ANTIGRAVITY_DIR", "BILLY_CODEX_RPC_DISABLE")
            old_env = {k: os.environ.get(k) for k in env_keys}
            os.environ["BILLY_CLAUDE_DIR"] = str(td_path / "claude")
            os.environ["BILLY_CODEX_DIR"] = str(td_path / "codex")
            os.environ["BILLY_ANTIGRAVITY_DIR"] = str(td_path / "ag")
            os.environ["BILLY_CODEX_RPC_DISABLE"] = "1"
            try:
                ctx = scope.resolve(cwd=self.cwd)
                server, url = ui_server.build_server(ctx, bind_host="127.0.0.1", port=0, strict_port=True)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    # Claude Code discovery + switch
                    with urllib.request.urlopen(url + "/api/session?sid=cc_main_01&host=claude-code") as resp:
                        d_cc = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(len(d_cc["subagents"]), 1)
                    self.assertEqual(d_cc["subagents"][0]["id"], "agent-des1")
                    self.assertEqual(d_cc["subagents"][0]["label"], "设计师")
                    with urllib.request.urlopen(url + "/api/session?sid=cc_main_01&host=claude-code&subagent=agent-des1") as resp:
                        d_cc_sub = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(d_cc_sub["active_subagent"], "agent-des1")
                    self.assertEqual(d_cc_sub["sid"], "agent-des1")
                    self.assertEqual(d_cc_sub["memories"], [])
                    self.assertFalse(d_cc_sub["has_records"])
                    self.assertIn("已完成弹窗视觉设计", d_cc_sub["transcript"]["messages"][1]["text"])

                    # Codex discovery + switch
                    with urllib.request.urlopen(url + "/api/session?sid=cx_main_02&host=codex") as resp:
                        d_cx = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(len(d_cx["subagents"]), 1)
                    self.assertEqual(d_cx["subagents"][0]["id"], "cx_sub_be1")
                    self.assertEqual(d_cx["subagents"][0]["label"], "后端工程师")
                    with urllib.request.urlopen(url + "/api/session?sid=cx_main_02&host=codex&subagent=cx_sub_be1") as resp:
                        d_cx_sub = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(d_cx_sub["active_subagent"], "cx_sub_be1")
                    self.assertIn("后端接口已实现", d_cx_sub["transcript"]["messages"][1]["text"])

                    # Antigravity discovery + switch (unquoted label + parent Prompt + PLANNER_RESPONSE tool_calls/thinking)
                    with urllib.request.urlopen(url + "/api/session?sid=ag_main_03&host=antigravity") as resp:
                        d_ag = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(len(d_ag["subagents"]), 1)
                    self.assertEqual(d_ag["subagents"][0]["id"], "ag_sub_qa1")
                    self.assertEqual(d_ag["subagents"][0]["label"], "QA Tester")
                    self.assertEqual(d_ag["subagents"][0]["message_count"], 3)
                    with urllib.request.urlopen(url + "/api/session?sid=ag_main_03&host=antigravity&subagent=ag_sub_qa1") as resp:
                        d_ag_sub = json.loads(resp.read().decode("utf8"))
                    self.assertEqual(d_ag_sub["active_subagent"], "ag_sub_qa1")
                    msgs_ag = d_ag_sub["transcript"]["messages"]
                    self.assertEqual(len(msgs_ag), 3)
                    self.assertEqual(msgs_ag[0]["role"], "user")
                    self.assertIn("请执行边界回归测试并汇报", msgs_ag[0]["text"])
                    self.assertEqual(msgs_ag[1]["role"], "step")
                    self.assertNotIn("thinking", msgs_ag[1])
                    self.assertEqual(msgs_ag[1]["tools"][0]["name"], "run_command")
                    self.assertIn("28 条边界用例全部通过", msgs_ag[1]["tools"][1]["body"])
                    self.assertIn("全部 28 条用例通过", msgs_ag[2]["text"])

                    # Path traversal subagent MUST be rejected
                    with self.assertRaises(urllib.error.HTTPError) as err:
                        urllib.request.urlopen(url + "/api/session?sid=cc_main_01&host=claude-code&subagent=../evil")
                    self.assertEqual(err.exception.code, 404)
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=2)
            finally:
                for k, v in old_env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    def test_codex_subagent_uses_billy_role_names_and_cleans_transcript(self) -> None:
        self.enable()
        pm = self.call("role.ensure", occupation="产品经理", scope_do="PM")["id"]
        arch = self.call("role.ensure", occupation="架构师", scope_do="Arch")["id"]

        # Register main session + 3 subagents in Billy DB (two for 架构师, one for 产品经理)
        self.call(
            "memory.put",
            owner="role_billy",
            conclusion="Main codex session anchor",
            visibility="public",
            source_sid="cx_parent_99",
            source_host="codex",
        )
        self.call(
            "workflow.finish",
            role=pm,
            task="需求澄清与范围确认",
            outcome="完成范围清单",
            to_role="role_billy",
            sid="cx_sub_pm1",
            turn="t_pm1",
            host="codex",
        )
        self.call(
            "workflow.finish",
            role=arch,
            task="阶段 1B 架构设计",
            outcome="完成架构草案",
            to_role="role_billy",
            sid="cx_sub_arch1",
            turn="t_arch1",
            host="codex",
        )
        self.call(
            "workflow.finish",
            role=arch,
            task="交付闸门改造",
            outcome="完成闸门实现",
            to_role="role_billy",
            sid="cx_sub_arch2",
            turn="t_arch2",
            host="codex",
        )

        fernet_blob = "gAAAAABrI2UijOSQgOkWP6rXgXz7uRJvlwRK5078w-PKA8nS-dvMUiNS_wMgIHTqgrgQOo5nFTAechM-abc123=="
        with tempfile.TemporaryDirectory(prefix="billy-codex-roles-") as td:
            td_path = Path(td)
            cx_day = td_path / "codex" / "sessions" / "2026" / "12" / "16"
            cx_day.mkdir(parents=True, exist_ok=True)
            (cx_day / "rollout-2026-12-16-cx_parent_99.jsonl").write_text(
                json.dumps({"type": "session_meta", "payload": {"id": "cx_parent_99", "cwd": str(self.cwd)}}) + "\n",
                encoding="utf8",
            )

            def _write_sub(fname: str, cid: str, nick: str, apath: str, extra_lines: list[dict], mtime: float) -> None:
                p = cx_day / fname
                lines = [
                    {
                        "type": "session_meta",
                        "payload": {
                            "id": cid, "cwd": str(self.cwd),
                            "agent_nickname": nick,
                            "agent_path": apath,
                            "source": {
                                "subagent": {
                                    "thread_spawn": {
                                        "parent_thread_id": "cx_parent_99",
                                        "agent_nickname": nick,
                                        "agent_path": apath,
                                        "agent_role": None,
                                    }
                                }
                            },
                        },
                    },
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": "<environment_context>\n<cwd>/tmp</cwd>\n</environment_context>"}],
                        },
                    },
                    *extra_lines,
                ]
                p.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf8")
                os.utime(p, (mtime, mtime))

            _write_sub(
                "rollout-1-cx_sub_pm1.jsonl",
                "cx_sub_pm1",
                "Galileo",
                "/root/product",
                [{"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "产品范围已确认"}]}}],
                1797480001.0,
            )
            _write_sub(
                "rollout-2-cx_sub_arch1.jsonl",
                "cx_sub_arch1",
                "Hilbert",
                "/root/architecture",
                [{"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "架构方案已定"}]}}],
                1797480002.0,
            )
            _write_sub(
                "rollout-3-cx_sub_arch2.jsonl",
                "cx_sub_arch2",
                "Peirce",
                "/root/gate_impl",
                [
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "function_call",
                            "name": "send_message",
                            "arguments": json.dumps({"target": "/root/architecture", "message": fernet_blob}),
                        },
                    },
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "custom_tool_call",
                            "name": "exec",
                            "input": 'text((await tools.exec_command({cmd:"pytest -q test/test_gate.py"})).output)\n',
                        },
                    },
                    {"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "闸门验收通过"}]}},
                ],
                1797480003.0,
            )
            # Unregistered subagent: MUST NOT show Codex random nickname ("Socrates"); fall back to agent_path leaf
            _write_sub(
                "rollout-4-cx_sub_unreg.jsonl",
                "cx_sub_unreg",
                "Socrates",
                "/root/release_review",
                [{"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "发布审查完成"}]}}],
                1797480004.0,
            )

            env_keys = ("BILLY_CODEX_DIR", "BILLY_CODEX_RPC_DISABLE")
            old_env = {k: os.environ.get(k) for k in env_keys}
            os.environ["BILLY_CODEX_DIR"] = str(td_path / "codex")
            os.environ["BILLY_CODEX_RPC_DISABLE"] = "1"
            try:
                ctx = scope.resolve(cwd=self.cwd)
                with store.database(ctx.directory) as db:
                    detail = session_viewer.session_detail(ctx, db, "cx_parent_99", host="codex")
                    labels = [s["label"] for s in detail["subagents"]]
                    self.assertEqual(labels, ["产品经理", "架构师 #1", "架构师 #2", "release_review"])
                    for banned in ("Galileo", "Hilbert", "Peirce", "Socrates"):
                        self.assertNotIn(banned, " ".join(labels))
                    self.assertEqual(detail["subagents"][0]["preview"], "需求澄清与范围确认")

                    sub_detail = session_viewer.session_detail(
                        ctx, db, "cx_parent_99", host="codex", subagent="cx_sub_arch2"
                    )
                    self.assertEqual(sub_detail["sid"], "cx_sub_arch2")
                    self.assertEqual([h["task_title"] for h in sub_detail["handoffs"]], ["交付闸门改造"])
                    self.assertEqual(sub_detail["memories"], [])
                    msgs = sub_detail["transcript"]["messages"]
                    # <environment_context> filtered out -> 3 clean items: send_message, exec, assistant
                    self.assertEqual(len(msgs), 3)
                    send_tc = msgs[0]["tools"][0]
                    self.assertEqual(send_tc["name"], "send_message")
                    self.assertEqual(send_tc["detail"], "→ 架构师 #1 (encrypted)")
                    self.assertNotIn("body", send_tc)
                    exec_tc = msgs[1]["tools"][0]
                    self.assertEqual(exec_tc["name"], "exec")
                    self.assertIn("pytest -q test/test_gate.py", exec_tc["detail"])
                    self.assertEqual(msgs[2]["text"], "闸门验收通过")
            finally:
                for k, v in old_env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
