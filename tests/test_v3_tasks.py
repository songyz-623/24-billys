"""Release invariants. All data lives in a temporary copy of the operator's environment."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from support import ROOT

sys.path.insert(0, str(ROOT / "skills/24-billys/scripts"))
import billy_cli
import scope


class TaskFlow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "app"
        self.project.mkdir()
        env = patch.dict(
            os.environ,
            {"HOME": temp.name, "USERPROFILE": temp.name, "BILLY_HOME": str(self.root / "home"), "BILLY_HOST": "codex"},
            clear=True,
        )
        env.start()
        self.addCleanup(env.stop)
        self.call("scope.enable", lang="zh-CN")
        for role in ["前端", "测试"]:
            self.call("role.ensure", occupation=role)

    def call(self, op, **data):
        return billy_cli.execute(op, data, cwd=str(self.project))

    def brief(self, task="A", role="前端", **kw):
        return self.call("workflow.brief", role=role, task=task, **kw)

    def finish(self, task="A", role="前端", outcome="done", **kw):
        return self.call("workflow.finish", task=task, role=role, outcome=outcome, **kw)

    def handoff(self, task, role="前端"):
        return self.call("handoff.create", from_role="测试", to_role=role, task_title=task, summary=task)[
            "handoff"
        ]["id"]

    def test_parallel_exact_close(self):
        a, b = self.handoff("A"), self.handoff("B")
        self.brief("A", handoff_id=a)
        self.brief("B", handoff_id=b)
        self.assertEqual(self.finish("A")["closed_handoff_ids"], [a])
        self.assertEqual(self.call("handoff.show", id=b)["handoff"]["status"], "accepted")

    def test_skip_precedes_all_writes(self):
        self.call("session.skip", sid="s1", turn="1")
        self.finish(sid="s1", turn="1", remember=["never"], to_role="测试", abilities_learned=["never"])
        self.assertEqual(self.call("status")["active_memories"], 0)
        self.assertFalse(self.call("handoff.list")["handoffs"])
        self.assertNotIn("never", self.call("role.show", id="前端")["abilities"])

    def test_replay_same_turn_multiple_roles(self):
        kw = dict(sid="s1", turn="1", remember=["one"], to_role="比利")
        a = self.finish(**kw)
        self.assertEqual(self.finish(**kw), a)
        self.finish("B", role="测试", **kw)
        self.assertEqual(len(self.call("session.show", sid="s1")["actions"]), 2)
        self.assertEqual(self.call("status")["active_memories"], 2)

    def test_invalid_learn_no_partial_changes(self):
        with self.assertRaises(scope.Error):
            self.finish(abilities_learned=["must rollback", ""], remember=["skip"])
        self.assertNotIn("must rollback", self.call("role.show", id="前端")["abilities"])
        self.assertEqual(self.call("status")["active_memories"], 0)

    def test_budget_matches_visible_ids(self):
        for i in range(7):
            self.call("memory.put", owner="前端", conclusion=str(i) + "登录页" * 50, importance=5)
        b = self.brief("登录页", budget_tokens=400)
        self.assertTrue(all(mid in b["brief_markdown"] for mid in b["memory_ids"]))
        self.assertLessEqual(b["estimated_tokens"], 400)

    def test_gates_retries_and_explicit_feedback(self):
        root = self.brief(require_review=True, require_check=True)
        t = root["task_id"]
        child = self.brief("B", "测试", parent_id=t)
        dep = self.call("task.create", role="测试", title="C", dependencies=[t])
        with self.assertRaisesRegex(scope.Error, "dependency"):
            self.brief("C", "测试", task_id=dep["id"])
        with self.assertRaisesRegex(scope.Error, "unfinished_work"):
            self.finish(task_id=t)
        with self.assertRaisesRegex(scope.Error, "review_required"):
            self.finish(task_id=t, verification="passed", evidence="unit tests")
        self.call("task.update", task_id=t, approve=True)
        with self.assertRaisesRegex(scope.Error, "unfinished_children"):
            self.finish(task_id=t, verification="passed", evidence="unit tests")
        self.finish("B", "测试", execution_id=child["execution_id"], status="failed", outcome="test failed")
        retry = self.brief("B", "测试", task_id=child["task_id"])
        self.assertNotEqual(retry["execution_id"], child["execution_id"])
        self.finish("B", "测试", execution_id=retry["execution_id"])
        runs = self.call("task.show", task_id=child["task_id"])["executions"]
        self.assertEqual(runs[0]["outcome"], "test failed")
        with self.assertRaisesRegex(scope.Error, "evidence"):
            self.finish(task_id=t, verification="passed")
        kw = dict(execution_id=root["execution_id"], verification="passed", evidence="unit tests")
        first = self.finish(**kw)
        self.assertEqual(first["feedback"], "unknown")
        with self.assertRaisesRegex(scope.Error, "execution_already_ended"):
            self.finish(outcome="changed", **kw)
        self.call("task.update", task_id=t, feedback="negative", archived=True)
        self.assertEqual(self.call("workflow.resume", task_id=t)["tasks"][0]["feedback"], "negative")
        self.brief("C", "测试", task_id=dep["id"])
        with self.assertRaisesRegex(scope.Error, "task_closed"):
            self.brief(task_id=t)

    def test_ambiguity_claim_and_resume(self):
        a, b = self.handoff("A"), self.handoff("B")
        with self.assertRaisesRegex(scope.Error, "ambiguous_handoff"):
            self.brief("C")
        work = self.brief(handoff_id=a, sid="old", turn="1")
        with self.assertRaisesRegex(scope.Error, "handoff_in_use"):
            self.call("handoff.done", id=a)
        self.brief("B", handoff_id=b)
        with self.assertRaisesRegex(scope.Error, "ambiguous_task"):
            self.call("workflow.abort", role="前端")
        self.finish(execution_id=work["execution_id"], status="blocked", remaining=["permission"])
        self.assertEqual(self.call("workflow.resume")["groups"]["blocked"][0]["remaining"], ["permission"])
        self.call("task.update", task_id=work["task_id"], role="测试")
        self.brief(role="测试", task_id=work["task_id"])
        self.finish(role="测试", task_id=work["task_id"])
        self.assertEqual(self.call("handoff.show", id=a)["handoff"]["status"], "done")
        with self.assertRaisesRegex(scope.Error, "handoff_closed"):
            self.call("handoff.accept", id=a)
        self.assertEqual(self.call("handoff.show", id=b)["handoff"]["status"], "accepted")

    def test_outbox_recovers_after_card_error(self):
        kw = dict(sid="s1", turn="2", abilities_learned=["恢复"], remember=["durable"])
        with patch("roles.learn", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                self.finish(**kw)
        self.assertEqual(self.call("status")["active_memories"], 1)
        self.finish(**kw)
        self.assertEqual(self.call("role.show", id="前端")["abilities"].count("恢复"), 1)
        self.assertEqual(self.call("status")["active_memories"], 1)

    def test_unrelated_title_and_skipped_read(self):
        a = self.brief("A", sid="x", turn="1")
        self.finish("B", sid="y", turn="2")
        self.assertEqual(self.call("task.show", task_id=a["task_id"])["status"], "running")
        self.call("session.skip", sid="x", turn="1")
        with patch.dict(os.environ, {"CODEX_THREAD_ID": "x", "BILLY_TURN": "1"}):
            self.assertTrue(self.call("memory.put", owner="前端", conclusion="never")["skipped"])
            self.assertEqual(self.call("status")["active_memories"], 0)
            self.assertTrue(self.finish(execution_id=a["execution_id"])["skipped"])

    def test_cli_locales_preserve_user_strings(self):
        import cli_text
        import i18n

        for lang in i18n.SUPPORTED_LANGS:
            self.call("scope.config", lang=lang)
            tr = cli_text.labels(lang)
            self.assertEqual(len(tr), len(cli_text.KEYS) + len(cli_text.CLI_KEYS) + 1)
            title = "当前任务：do not translate this (" + lang + ")"
            b = self.brief(title)
            self.assertIn(tr["brief"], b["brief_markdown"])
            self.assertIn(title, b["brief_markdown"])
            for op, key in [
                ("workflow.resume", "tasks"),
                ("project.scan", "scan"),
                ("status", "roles"),
                ("doctor", "runtime"),
            ]:
                self.assertIn(tr[key], billy_cli._format_human(op, self.call(op)))

    def test_same_role_two_tasks_one_turn_start_and_finish_provenance(self):
        os.environ["CODEX_THREAD_ID"] = "env-demo"
        for task in ["A", "B"]:
            b = self.brief(task, turn="1")
            self.finish(task, execution_id=b["execution_id"], turn="2", sid="child", parent_sid="env-demo")
            run = self.call("task.show", task_id=b["task_id"])["executions"][0]
            self.assertEqual(
                (run["start_sid"], run["start_turn"], run["sid"], run["turn"]),
                ("env-demo", "1", "child", "2"),
            )
        self.assertEqual(len(self.call("session.show", sid="child")["actions"]), 2)

    def test_role_origin_in_db_only(self):
        card = self.call("role.ensure", occupation="架构师", origin_sid="never-commit")
        self.assertNotIn("never-commit", Path(card["path"]).read_text())
        origin = self.call("role.history", id=card["id"])["growth"][0]
        self.assertEqual((origin["host"], origin["sid"]), ("codex", "never-commit"))

    def test_explicit_follow_up_does_not_take_unrelated_inbox(self):
        original = self.finish("A")
        unrelated = self.handoff("B")
        change = self.brief("A2", related_id=original["task_id"], kind="change")
        self.assertIsNone(change["handoff_id"])
        self.finish("A2", execution_id=change["execution_id"])
        self.assertEqual(self.call("handoff.show", id=unrelated)["handoff"]["status"], "pending")

    def test_paused_assignment_cannot_be_claimed_by_finishing_another_task(self):
        incoming = self.handoff("A")
        run = self.brief("A", handoff_id=incoming)
        self.call("task.update", task_id=run["task_id"], status="paused")
        with self.assertRaisesRegex(scope.Error, "handoff_already_claimed"):
            self.finish("B", complete_handoff_id=incoming)
        self.assertEqual(self.call("handoff.show", id=incoming)["handoff"]["status"], "accepted")
