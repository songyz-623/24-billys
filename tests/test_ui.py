"""Tests for the zero-dependency Spotlight Live UI ('billy ui'), RBAC search API, demo mode, and HTML export."""
from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

from support import BillyCase, ROOT

SCRIPTS = ROOT / "skills" / "24-billys" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import scope  # noqa: E402
import store  # noqa: E402
import ui_server  # noqa: E402
import ui_state  # noqa: E402


class SpotlightUITests(BillyCase):
    def test_live_server_state_and_rbac_search(self):
        self.enable()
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

        ctx = scope.resolve(cwd=self.cwd, host="codex")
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
                self.assertNotIn("https://cdn.", html_body)

            with urllib.request.urlopen(url + "/api/state") as resp:
                state = json.loads(resp.read().decode("utf8"))
                self.assertEqual(state["spotlight"]["role_id"], eng)
                self.assertGreater(state["spotlight"]["estimated_tokens"], 0)
                self.assertEqual(state["metrics"]["walled_off_private"], 1)
                self.assertEqual(state["metrics"]["active_roles"], 3)

            # RBAC verification: Engineer MUST NOT see Designer's private memory via /api/search
            with urllib.request.urlopen(url + f"/api/search?reader={eng}&q=secret") as resp:
                res = json.loads(resp.read().decode("utf8"))
                self.assertEqual(res["items"], [])

            # Engineer CAN see Designer's public memory
            with urllib.request.urlopen(url + f"/api/search?reader={eng}&q=WCAG") as resp:
                res = json.loads(resp.read().decode("utf8"))
                self.assertEqual(len(res["items"]), 1)

            # Unknown route returns 404
            with self.assertRaises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(url + "/api/nope")
            self.assertEqual(err.exception.code, 404)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_demo_workspace_multi_host_and_replay(self):
        tmp, ctx, steps = ui_state.create_demo_workspace()
        try:
            with store.database(ctx.directory) as db:
                state = ui_state.collect_state(ctx, db, demo=True, replay_steps=steps)
            self.assertTrue(state["demo"])
            self.assertEqual(len(state["replay_steps"]), 5)
            host_ids = {h["id"] for h in state["hosts"]}
            self.assertTrue({"claude-code", "codex", "antigravity"}.issubset(host_ids))
            self.assertEqual(state["metrics"]["dormant_roles"], 1)
            self.assertGreaterEqual(state["metrics"]["active_roles"], 5)
            self.assertGreaterEqual(state["metrics"]["total_handoffs"], 2)
            self.assertGreater(state["metrics"]["walled_off_private"], 0)
            html_doc = ui_server.render_html(state, live=False)
            self.assertIn("pulse-calendar", html_doc)
            self.assertIn("Handoff #", html_doc)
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
