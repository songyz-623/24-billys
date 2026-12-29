"""Synthetic v3 onboarding, continuity and memory provenance regressions."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path
from unittest.mock import patch

from support import BillyCase, ROOT, PLUGIN

sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(ROOT / "benchmarks"))
import billy_cli
import quality
import scope


class Quality(BillyCase):
    def setUp(self):
        super().setUp()
        env = patch.dict(os.environ, {"HOME": str(self.temp), "USERPROFILE": str(self.temp), "BILLY_HOME": str(self.temp / "data"),
                                     "BILLY_CODEX_RPC_DISABLE": "1"}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def op(self, op, host="codex", **payload):
        return billy_cli.execute(op, payload, host=host, cwd=str(self.cwd))

    def setup_team(self):
        self.op("scope.enable", lang="zh-CN")
        for name in ("设计师", "前端工程师", "后端工程师"):
            self.op("role.ensure", occupation=name)

    def route(self, task, **kw):
        return self.op("workflow.route", task=task, **kw)["recommendation"]

    def test_empty_existing_incremental_and_renamed_card(self):
        first = self.op("scope.enable")["onboarding"]
        self.assertEqual((first["mode"], first["proposals"]), ("empty", []))
        self.assertEqual(self.route("按钮改蓝")["decision"], "billy_direct")
        self.assertEqual(self.op("scope.enable")["onboarding"]["mode"], "existing_team")
        self.cwd = self.temp / "old"
        self.cwd.mkdir()
        manifest = self.cwd / "package.json"
        manifest.write_text('{"dependencies":{"react":"*"},"scripts":{"dev":"vite"}}')
        (self.cwd / "requirements.txt").write_text("fastapi\n")
        (self.cwd / "AGENTS.md").write_text("Run local checks")
        old = self.op("scope.enable", lang="zh-CN")["onboarding"]
        self.assertEqual(old["mode"], "existing_project")
        self.assertEqual(old["facts"]["commands"], ["npm run dev"])
        self.assertEqual(old["review"]["used_chars"], 0)
        self.assertEqual(self.op("role.list")["active_count"], 1)
        card = self.op("role.ensure", occupation="前端工程师")
        path = Path(card["path"])
        edited = path.read_text().replace("## 背景", "## 背景\n手改内容")
        path.write_text(edited)
        plan = self.op("project.scan", apply=True, review_budget=4)
        self.assertEqual(plan["review"]["used_chars"], 4)
        self.assertEqual(plan["proposals"][0]["action"], "reuse")
        self.assertEqual(path.read_text(), edited)
        self.assertEqual([c["name"] for c in plan["created_roles"]], ["后端"])
        self.op("role.rename", id=card["id"], name="客户端专家")
        manifest.write_text('{"dependencies":{"vue":"*"}}')
        changed = self.op("project.scan", apply=True)
        self.assertFalse(changed["created_roles"])
        self.assertEqual(changed["consensus"]["state"], "changed")
        memories = self.op("memory.list", reader="比利")["items"]
        self.assertEqual(len(memories), 1)
        self.assertIn("Vue", memories[0]["conclusion"])
        previous = self.op("memory.explain", reader="比利", id=changed["saved_memory_id"])
        self.assertEqual(previous["supersedes"], [plan["saved_memory_id"]])
        self.assertEqual(self.op("project.scan", apply=True)["saved_memory_id"], changed["saved_memory_id"])

    def test_history_metadata_consent_skip_dedup(self):
        root = self.temp / ".codex"
        logs = root / "sessions"
        logs.mkdir(parents=True)
        db = sqlite3.connect(root / "state_5.sqlite")
        db.execute("CREATE TABLE threads(id TEXT,cwd TEXT)")
        db.executemany("INSERT INTO threads VALUES (?,?)", [("local", str(self.cwd)), ("foreign", str(self.temp))])
        db.commit()
        db.close()
        source = [{"type": "session_meta", "payload": {"id": "local", "cwd": str(self.cwd)}},
                  {"type": "event_msg", "payload": {"type": "user_message", "message": "Use 16px gap on sign-in forms"}},
                  {"type": "event_msg", "payload": {"type": "agent_message", "message": "PRIVATE SOURCE CONTENT"}}]
        (logs / "rollout-local.jsonl").write_text("\n".join(json.dumps(r) for r in source))
        first = self.op("scope.enable")["onboarding"]
        self.assertEqual([r["sid"] for r in first["history"]["sessions"]], ["local"])
        self.assertNotIn("16px", str(first))
        chosen = dict(history_host="codex", history_sids=["local", "foreign"])
        with self.assertRaisesRegex(scope.Error, "consent"):
            self.op("project.scan", **chosen)
        chosen.update(consent=True, import_summaries=["local=Login gap is 16px"])
        draft = self.op("project.scan", **chosen)["history"]
        self.assertFalse(draft["imported"])
        self.assertEqual([r["status"] for r in draft["previews"]], ["available", "unknown_source"])
        imported = self.op("project.scan", apply=True, **chosen)["history"]
        self.assertEqual(len(imported["imported"]), 1)
        self.assertEqual(len(self.op("memory.list", reader="比利")["items"]), 1)
        again = self.op("project.scan", apply=True, **chosen)["history"]
        self.assertFalse(again["imported"])
        self.assertTrue(again["previews"][0]["duplicate"])
        self.assertNotIn("PRIVATE SOURCE CONTENT", str(self.op("memory.list", reader="比利")))
        self.op("session.skip", sid="local", turn="never")
        self.assertEqual(self.op("project.scan", **chosen)["history"]["previews"][0]["status"], "skipped")

    def test_route_active_then_cross_host_and_switch_domain(self):
        self.setup_team()
        role, title = "前端工程师", "实现支付按钮"
        start = self.op("workflow.brief", role=role, task=title, host="claude-code", sid="a")
        mid = self.route("改蓝", host="claude-code", sid="a", resumable=True)
        self.assertEqual((mid["task_id"], mid["mode"]), (start["task_id"], "continue"))
        self.op("workflow.finish", role=role, task=title, outcome="done", host="claude-code",
                sid="a", execution_id=start["execution_id"], deliverables=["src/pay.tsx"])
        for query in ("昨天那个按钮，再蓝一点", "再亮一点", "src/pay.tsx"):
            rec = self.route(query, sid="b", resumable=True)
            self.assertEqual((rec["role_name"], rec["mode"], rec["related_id"], rec["files"]),
                             (role, "light", start["task_id"], ["src/pay.tsx"]))
            self.assertEqual(rec["context_id"], start["context_id"])
            self.assertIsNone(rec["task_id"])
        self.assertEqual(self.route("接下来给数据库加手机号字段")["role_name"], "后端工程师")
        self.assertEqual(self.op("task.list")["tasks"][0]["feedback"], "unknown")
        for query in ("Build a CLI", "Linux", "数据库系统设计"):
            self.assertNotEqual(self.route(query)["role_name"], "设计师")

    def test_route_accumulation_and_conflicting_ownership(self):
        self.op("scope.enable")
        for text in ("页面", "按钮"):
            self.assertEqual(self.route(text)["decision"], "billy_direct")
            self.op("workflow.finish", role="比利", task=text, outcome="done")
        self.assertEqual(self.route("表单")["decision"], "propose_split")
        self.op("role.ensure", occupation="前端")
        self.op("role.ensure", occupation="前端工程师")
        self.assertEqual(self.route("做一个按钮")["decision"], "clarify")
        self.assertEqual(self.route("做一个按钮", role="前端工程师")["role_name"], "前端工程师")

    def test_task_scope_visibility_expiry_and_budget(self):
        self.setup_team()
        role, query = "前端工程师", "登录页表单间距"
        initial = self.op("workflow.brief", role=role, task=query)
        tid = initial["task_id"]
        mid = self.op("memory.put", owner=role, scope="task", task_id=tid, conclusion="登录页表单间距 16px")["id"]
        self.op("memory.put", owner=role, conclusion="登录页表单间距 32px", importance=5, expires_at="2001-01-01T00:00Z")
        self.assertFalse(self.op("memory.search", reader=role, query=query)["items"])
        huge = self.op("memory.put", owner=role, conclusion=query + "x" * 5000)["id"]
        brief = self.op("workflow.brief", role=role, task=query, task_id=tid, mode="light", budget_tokens=450)
        self.assertEqual(brief["memory_ids"], [mid])
        self.assertNotIn(huge, brief["brief_markdown"])
        explains = self.op("memory.explain", reader=role, id=huge)
        self.assertIn("over_budget", [h["kind"] for h in explains["history"]])
        self.op("workflow.finish", role=role, task=query, task_id=tid, outcome="done")
        hits = self.op("memory.search", reader=role, task_id=tid, query=query)["items"]
        self.assertNotIn(mid, [r["id"] for r in hits])

    def test_confirmed_correction_and_adoption_history(self):
        self.setup_team()
        role = "前端工程师"
        old = self.op("memory.put", owner=role, conclusion="登录页的表单间距统一为 16px", category="preference")["id"]
        self.op("memory.freeze", id=old)
        with self.assertRaisesRegex(scope.Error, "memory_frozen"):
            self.op("memory.correct", id=old, conclusion="new")
        self.op("memory.freeze", id=old, frozen=False)
        new = self.op("memory.correct", id=old, conclusion="登录页的表单间距统一为 20px")["id"]
        query = "帮我调整登录页的表单间距"
        brief = self.op("workflow.brief", role=role, task=query, host="claude-code", sid="day30")
        self.assertEqual(brief["memory_ids"], [new])
        self.assertNotIn("16px", brief["brief_markdown"])
        tid = brief["task_id"]
        self.op("memory.adopt", id=new, task_id=tid)
        self.op("memory.adopt", id=new, task_id=tid)
        self.op("workflow.finish", role=role, task=query, task_id=tid, outcome="20px", verification="passed")
        exp = self.op("memory.explain", reader=role, id=new, query=query)
        self.assertEqual(exp["item"]["adopted_count"], 1)
        self.assertEqual(exp["supersedes"], [old])
        self.assertTrue(any(e["kind"] == "adopted" and e["verification"] == "passed"
                            and e["feedback"] == "unknown" and e["sid"] == "day30" for e in exp["history"]))
        self.assertEqual(self.op("memory.candidates")["candidates"][0]["evidence"], ["verified_reuse"])
        self.op("memory.forget", id=new)
        self.assertEqual(self.op("memory.candidates")["candidates"], [])

    def test_portable_preview_keeps_project_prose_local(self):
        self.op("scope.enable")
        role = self.op("role.ensure", occupation="前端", background="internal project secret")["id"]
        self.op("memory.put", owner=role, conclusion="internal customer", scope="project")
        mid = self.op("memory.put", owner=role, conclusion="Use contrast checks", scope="user",
                      portability="portable", category="pattern")["id"]
        target = self.temp / "bundle.json"
        preview = self.op("role.export", id=role, preview=True, dest=str(target))
        self.assertEqual(preview["memory_ids"], [mid])
        self.assertFalse(target.exists())
        self.op("role.export", id=role, dest=str(target), include_memories=[mid])
        self.assertNotIn("internal", target.read_text())
        self.assertIn("contrast", target.read_text())

    def test_synthetic_labels(self):
        data = quality.evaluate()
        self.assertFalse(data["simple"]["errors"])
        for group in data["routing"].values():
            self.assertGreaterEqual(group["correct"] / group["samples"], .9, group["misses"])
        for mode in data["recall"].values():
            self.assertEqual(mode["expired_or_private"], 0)
            self.assertEqual(mode["irrelevant"], 0)
            self.assertGreaterEqual(mode["hits"] / mode["samples"], .9)

    def test_cli_accumulation_correction_adoption_forget_and_role_delete(self):
        def cli(*args):
            process = self.process(ROOT / "billy", ["--json", *args], {})
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
            return json.loads(process.stdout)

        cli("init", "--lang", "zh-CN")
        for goal in ("页面", "按钮"):
            self.assertEqual(cli("route", "--task", goal)["recommendation"]["decision"], "billy_direct")
            cli("finish", "比利", "--task", goal, "--outcome", "完成")
        self.assertEqual(cli("route", "--task", "表单")["recommendation"]["occupation"], "前端")
        rid = cli("persona", "create", "前端工程师")["id"]
        self.assertEqual(cli("route", "--task", "提交逻辑")["recommendation"]["role_id"], rid)
        mid = cli("memory", "add", rid, "登录页的表单间距统一为 16px", "--scope", "role",
                  "--category", "preference")["id"]
        self.assertTrue(cli("memory", "freeze", mid)["frozen"])
        self.assertFalse(cli("memory", "freeze", mid, "--unfreeze")["frozen"])
        new = cli("memory", "correct", mid, "登录页的表单间距统一为 20px")["id"]
        title = "帮我调整登录页的表单间距 #0"
        cli("memory", "add", rid, "批次 0 订单幂等检查")
        start = cli("brief", rid, "--task", title, "--mode", "light")
        tid = start["task_id"]
        self.assertEqual(start["memory_ids"], [new])
        cli("memory", "adopt", new, "--task-id", tid)
        cli("finish", rid, "--task", title, "--outcome", "20px", "--execution-id", start["execution_id"],
            "--verification", "passed", "--evidence", "checked style")
        self.assertEqual(cli("memory", "explain", rid, "--id", new)["item"]["adopted_count"], 1)
        self.assertEqual(cli("memory", "candidates", "--role", rid)["candidates"][0]["memory_ids"], [new])
        cli("memory", "forget", new)
        self.assertEqual(cli("memory", "search", rid, "登录页表单间距")["items"], [])
        self.assertEqual(cli("memory", "candidates", "--role", rid)["candidates"], [])
        cli("persona", "delete", rid)
        db = sqlite3.connect(self.cwd / ".billy/billy.db")
        self.addCleanup(db.close)
        for table in ("memory_meta_v1", "memory_events_v1"):
            self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)
