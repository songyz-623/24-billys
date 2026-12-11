"""Tests for the Pixel-Noir Spotlight Live UI ('billy ui'), RBAC search, 9-language config, and HTML export."""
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

import i18n  # noqa: E402
import scope  # noqa: E402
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
