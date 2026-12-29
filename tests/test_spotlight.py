"""Spotlight regressions use only synthetic project data and local host fixtures."""
import json
import sys
import threading
import urllib.error
import urllib.request

from support import BillyCase, PLUGIN

sys.path.insert(0, str(PLUGIN / "scripts"))
import handoffs
import i18n
import memory
import roles
import scope
import store
import ui_server
import ui_state


class SpotlightTests(BillyCase):
    def setUp(self):
        super().setUp()
        self.enable()
        self.ctx = scope.resolve(cwd=self.cwd)
        self.role = self.call("role.ensure", occupation="Design", scope_do="UI")["id"]

    def history(self, db):
        for n in range(25):
            host = "codex" if n != 1 else "claude-code"
            sid = "same" if n < 2 else f"session_{n}"
            memory.put(self.ctx, db, self.role, f"Note {n}", source_host=host, source_sid=sid)
            handoffs.create(self.ctx, db, self.role, roles.MASTER, f"Title {n}", f"Task {n}",
                            source_host=host, source_sid=sid, deliverables=[f"artifact_{n}.py"])
        for n in range(202):
            memory.put(self.ctx, db, self.role, f"Extra {n}", source_host="codex", source_sid="same")
            if n < 85:
                handoffs.create(self.ctx, db, self.role, roles.MASTER, "Test", f"Packet {n}",
                                source_host="codex", source_sid="same")

    def test_snapshot_counts_and_identity(self):
        with store.database(self.ctx.directory) as db:
            self.history(db)
            state = ui_state.collect_state(self.ctx, db)
        self.assertEqual(state["metrics"]["total_memories"], 227)
        self.assertEqual(state["metrics"]["pending_handoffs"], 110)
        role = next(r for r in state["roles"] if r["id"] == self.role)
        self.assertEqual(role["session_count"], 25)
        same = {s["host"]: s for s in role["sessions"] if s["sid"] == "same"}
        self.assertEqual(same["codex"]["memory_count"], 203)
        self.assertEqual(same["claude-code"]["memory_count"], 1)
        self.assertEqual(same["codex"]["handoff_count"], 86)
        self.assertEqual(same["claude-code"]["handoff_count"], 1)

    def server(self):
        server, url = ui_server.build_server(self.ctx, port=0, strict_port=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return url + "/api/"

    def test_project_filter_pagination_and_revision(self):
        with store.database(self.ctx.directory) as db:
            self.history(db)
        api = self.server()

        def get(path):
            with urllib.request.urlopen(api + path) as response:
                return json.load(response)

        self.assertEqual(len(get("sessions?offset=20&limit=20")["sessions"]), 5)
        self.assertEqual(get("sessions?limit=5")["total"], 25)
        self.assertEqual(get("sessions?q=Design+artifact_1.py")["sessions"][0]["host"], "claude-code")
        self.assertEqual(get("sessions?q=same&host=codex")["total"], 1)
        a = get("session?sid=same&host=codex&limit=10&offset=200&reader=" + self.role)
        b = get("session?sid=same&host=claude-code&reader=" + self.role)
        self.assertEqual(a["totals"]["memories"], 203)
        self.assertEqual(len(a["memories"]), 3)
        self.assertEqual(b["totals"]["memories"], 1)
        self.assertEqual(a["totals"]["handoffs"], 86)
        self.assertEqual(len(a["handoffs"]), 0)
        for path in ["sessions?offset=-1", "session?sid=same&host=codex&limit=0",
                     "session?sid=same&host=codex&project_id=another", "sessions?limit=501"]:
            with self.assertRaises(urllib.error.HTTPError) as err:
                get(path)
            self.assertEqual(err.exception.code, 400)
        revision = get("state")["revision"]
        with store.database(self.ctx.directory) as db:
            memory.put(self.ctx, db, self.role, "Refresh filter")
        self.assertEqual(get("state?revision=" + revision)["metrics"]["total_memories"], 228)

    def test_review_and_control(self):
        with store.database(self.ctx.directory) as db:
            a, b, c = [memory.put(self.ctx, db, self.role, txt)["id"] for txt in ("A", "B", "C")]
        self.call("skill.draft", slug="preview", description="Synthetic", body="Check input", created_by=self.role)
        api = self.server()
        with urllib.request.urlopen(api+"state") as response:
            draft = json.load(response)["drafts"][0]
        self.assertIn("Check input", draft["body"])
        skill = dict(role=self.role, slug=draft["slug"], op="promote")
        with self.assertRaises(urllib.error.HTTPError):
            ui_server._post_json(api+"skill",dict(skill,revision="changed"))
        result = ui_server._post_json(api+"skill",dict(skill,revision=draft["revision"]))
        self.assertEqual(result["bound_roles"], [self.role])
        ui_server._post_json(api+"skill",dict(role=self.role,name="preview",op="unbind"))

        def edit(mid, op, **kwargs):
            return ui_server._post_json(api+"memory",dict(reader=self.role,id=mid,op=op,**kwargs))

        self.assertTrue(edit(a, "freeze")["frozen"])
        with self.assertRaises(urllib.error.HTTPError):
            edit(a, "correct", conclusion="Replacement")
        self.assertFalse(edit(a, "unfreeze")["frozen"])
        updated = edit(a, "correct", conclusion="Replacement")["id"]
        self.assertIn(a, edit(updated, "explain")["supersedes"])
        edit(b, "supersede", other=c)
        combined = edit(c, "consolidate", other=updated, conclusion="Combined")["new_id"]
        self.assertTrue(edit(combined, "forget")["deleted"])
        with urllib.request.urlopen(api+"state") as response:
            self.assertEqual(json.load(response)["memories"], [])

    def test_all_locales_and_pixel_baseline(self):
        import hashlib
        from ui_pixels import PIXELS

        # 2.4.2 baseline, original ui_server.py L914–1122, including costume and prop layers.
        self.assertEqual(hashlib.sha256(PIXELS.encode()).hexdigest(),
                         "adbe40b0d986ca2abe5b28641b294e3515cf0532c913ee467201d7704a64eb9e")
        for language in i18n.SUPPORTED_LANGS:
            self.assertEqual(set(i18n.UI_STRINGS[language]), set(i18n.UI_STRINGS["en"]))
        self.assertEqual(len(i18n.SUPPORTED_LANGS), 9)
        with store.database(self.ctx.directory) as db:
            memory.put(self.ctx, db, self.role, "</script> <b>Plain text</b>")
            html = ui_server.render_html(ui_state.collect_state(self.ctx, db))
        self.assertEqual(html.count("</script>"), 1)
        self.assertNotIn("close-all-ho-btn", html)
        for key in ["persona", "tasks", "sessions", "memory", "handoffs"]:
            self.assertIn(f'data-tab="{key}"', html)

    def test_work_independent_of_feedback_and_role(self):
        kwargs = dict(role=self.role, host="codex", sid="active")
        a = self.call("workflow.brief", task="Button color", turn="one", **kwargs)
        b = self.call("workflow.brief", task="Button height", turn="two", **kwargs)
        self.call("workflow.finish", task="Button color", outcome="Blue", task_id=a["task_id"], turn="one", **kwargs)
        with store.database(self.ctx.directory) as db:
            state = ui_state.collect_state(self.ctx, db)
        self.assertEqual([s["task_id"] for s in state["spotlights"]], [b["task_id"]])
        self.assertIn("active", [s["sid"] for s in state["sessions"]])
        self.call("workflow.finish", task="Button height", outcome="44px", task_id=b["task_id"], turn="two", **kwargs)
        with store.database(self.ctx.directory) as db:
            state = ui_state.collect_state(self.ctx, db)
        self.assertEqual(state["spotlights"], [])
        self.assertTrue(all(t["feedback"] == "unknown" for t in state["tasks"]))
        self.assertTrue(all(r["work_state"] == "idle" for r in state["roles"]))

    def test_handoff_and_wait_conditions_are_not_work(self):
        import tasks
        import workflow

        with store.database(self.ctx.directory) as db:
            packet = handoffs.create(self.ctx, db, roles.MASTER, self.role, "Check color", "Ask for review")
            first = workflow.brief(self.ctx, db, self.role, "Check color",
                                   handoff_id=packet["handoff"]["id"], require_review=True)
            tasks.create(self.ctx, db, roles.MASTER, "Collect checks", dependencies=[first["task_id"]])
            workflow.finish(self.ctx, db, self.role, "Check color", "Preview ready",
                            status="blocked", task_id=first["task_id"], remaining=["Review"])
            state = ui_state.collect_state(self.ctx, db)
        self.assertEqual(state["spotlights"], [])
        self.assertTrue(state["handoffs"][0]["in_use"])
        self.assertEqual({r["work_state"] for r in state["roles"]}, {"waiting_upstream", "awaiting_review"})

    def test_global_team_separate_project_sources_in_one_hub(self):
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, self.env, clear=True):
            workspaces = []
            for name in ["first", "second"]:
                path = self.temp / name
                path.mkdir()
                ctx = scope.enable(mode="global", root=path, host="cli")
                roles.master(ctx)
                with store.database(ctx.directory, project=ctx.project) as db:
                    memory.put(ctx, db, roles.MASTER, name, source_host="codex", source_sid="same")
                workspaces.append(ctx)
            hub, base, url = ui_server.build_hub_server(workspaces[0], port=0, strict_port=True)
            thread = threading.Thread(target=hub.serve_forever, daemon=True)
            thread.start()
            try:
                second = ui_server._post_json(base + "/api/register", {"project": workspaces[1].project})
                for name, link in [("first", url), ("second", second["url"])]:
                    with urllib.request.urlopen(link + "/api/state") as response:
                        data = json.load(response)
                    self.assertEqual([item["conclusion"] for item in data["memories"]], [name])
                    self.assertEqual(data["project"]["name"], name)
            finally:
                hub.shutdown()
                hub.server_close()
                thread.join(timeout=2)
