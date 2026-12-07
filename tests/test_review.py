from pathlib import Path
from support import BillyCase
from test_history import FAKE


class ReviewRegressions(BillyCase):
    def test_nested_global_projects_have_separate_sources(self):
        self.enable("global")
        nested = self.cwd / "child"
        (nested/".git").mkdir(parents=True)
        exe = self.temp / "codex"
        exe.write_text(FAKE.replace('root if params["threadId"]!="X" else root+"-other"',
                                    'root+"/child" if params["threadId"]=="B" else root'))
        exe.chmod(0o700)
        self.env["PATH"] = str(self.temp) + ":" + self.env["PATH"]
        first = self.call("history.list", root=str(self.cwd))
        second = self.call("history.list", root=str(self.cwd), cursor=first["next_cursor"])
        self.assertNotIn("B", [row["sid"] for row in second["sessions"]])
        self.assertEqual(self.call("history.source", sid="B")["error"], "not_authorized")

    def test_edited_working_skill_survives_calls(self):
        skill = Path(self.enable()["skill_dir"]) / "SKILL.md"
        skill.write_text(skill.read_text() + "\n我的工作习惯。\n")
        self.call("status")
        self.assertIn("我的工作习惯。", skill.read_text())

    def test_scoped_role_origin_and_learning(self):
        self.enable("global")
        rid = self.call("role.ensure", name="测试", origin_sid="A", background="支付回归")["id"]
        self.call("role.learn", id=rid, ability="检查重试", sid="B")
        self.call("role.learn", id=rid, ability="检查重试", sid="B")
        growth = self.call("role.history", id=rid)["growth"]
        self.assertEqual([(r["kind"],r["sid"]) for r in growth], [("born","A"),("learned","B")])
        self.assertEqual(growth[1]["ability"], "检查重试")
        self.cwd = self.temp
        self.assertEqual(self.call("role.history", id=rid)["growth"], [])

    def test_mixed_turn_positions(self):
        self.enable()
        for i in range(4):
            self.call("session.record", sid="X", turn=str(i), report={})
        self.call("session.record", sid="A", turn="old", report=dict(outcome="排查中"))
        self.call("session.record", sid="A", turn="new", report=dict(outcome="已修复",turn_order=2))
        self.assertEqual(self.call("session.show", sid="A")["outcome"], "已修复")

    def test_skipping_revisions_in_reverse_order(self):
        self.enable()
        mid = self.call("memory.put", owner="role_billy", key="k", conclusion="原文")["id"]
        for sid, word in [("A","第一版"),("B","第二版")]:
            self.call("memory.revise", id=mid, conclusion=word, conditions="", sid=sid,turn="1")
        self.call("session.skip", sid="A", turn="1")
        self.assertEqual(self.call("memory.get", id=mid, reader="role_billy")["item"]["conclusion"], "第二版")
        self.call("session.skip", sid="B", turn="1")
        self.assertEqual(self.call("memory.get", id=mid, reader="role_billy")["item"]["conclusion"], "原文")
        self.assertEqual(self.call("memory.history", id=mid)["links"], [])
