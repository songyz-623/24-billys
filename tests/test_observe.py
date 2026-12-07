import json
from pathlib import Path
import sqlite3
from support import BillyCase


class Observe(BillyCase):
    def hook(self, event, turn="t"):
        payload = dict(hook_event_name=event, cwd=str(self.cwd), session_id="S", turn_id=turn,
                       prompt="NEVER_COPY_PROMPT", last_assistant_message="NEVER_COPY_REPLY",
                       transcript_path="NEVER_COPY_PATH")
        p = self.process(self.plugin / "hooks/observe.py", [], payload)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout or "{}")

    def test_event_lifecycle_and_minimization(self):
        self.assertEqual(self.hook("UserPromptSubmit"), {})
        work = Path(self.enable()["skill_dir"])
        self.assertFalse(self.call("status")["events_seen"])
        self.hook("SessionStart")
        self.assertTrue(self.call("status")["events_seen"])
        context = self.hook("UserPromptSubmit")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("session.record", context)
        self.assertIn("billy_cli.py", context)
        self.assertNotIn("NEVER_COPY", context)
        self.hook("Stop")
        self.assertEqual(self.call("session.show", sid="S")["turns"][0]["state"], "pending")
        self.call("session.skip", sid="S", turn="t")
        self.hook("UserPromptSubmit")
        self.assertFalse(self.call("session.record", sid="S", turn="t", report={})["applied"])
        self.hook("UserPromptSubmit", "t2")
        result = self.call("session.record", sid="S", turn="t2", report=dict(new_memories=[
            dict(owner="role_billy", conclusion="先检查订单", key="S:t2:1")]))
        self.hook("Stop", "t2")
        self.hook("Stop", "t2")
        self.assertEqual(len(self.call("memory.history", id=result["memory_ids"][0])["links"]), 1)
        with sqlite3.connect(work / "memory.sqlite3") as db:
            self.assertNotIn("NEVER_COPY", "\n".join(db.iterdump()))
        for card in work.rglob("*.md"):
            self.assertNotIn("NEVER_COPY", card.read_text())

    def test_customized_working_skill_loads_current_package(self):
        work = Path(self.enable()["skill_dir"])
        old = work / "SKILL.md"
        old.write_text("# 比利\n我的称呼：小李。\n<!-- billy-cli: /old-version/scripts/billy_cli.py -->\n")
        binding = self.hook("UserPromptSubmit")["hookSpecificOutput"]["additionalContext"]
        self.assertIn(str(self.plugin / "skills/24-billys/SKILL.md"),binding)
        self.assertIn(str(old),binding)
        self.assertIn("我的称呼",old.read_text())
        self.assertIn(str(self.plugin / "skills/24-billys/SKILL.md"),old.read_text())
        self.assertNotIn("/old-version/scripts",old.read_text())

    def test_learn_and_revise(self):
        self.enable()
        tester = self.role("测试")
        data = dict(id=tester, ability="检查重试", sid="A")
        self.assertTrue(self.call("role.learn", **data)["changed"])
        self.assertFalse(self.call("role.learn", **data)["changed"])
        mid = self.call("memory.put", owner=tester, conclusion="直接重试", key="1")["id"]
        self.call("memory.revise", id=mid, conclusion="先检查订单", conditions="超时时", sid="A", turn="2")
        self.assertEqual(self.call("memory.get", id=mid, reader=tester)["item"]["conclusion"], "先检查订单")
        self.assertEqual(self.call("memory.history", id=mid)["links"][0]["kind"], "revised")
