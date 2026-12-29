"""End-to-end CLI walkthrough using synthetic session evidence in one existing project."""

from support import BillyCase, ROOT
import json
import subprocess
import sys


class ReleaseFlow(BillyCase):
    def cli(self, *args, host="codex"):
        p = subprocess.run(
            [sys.executable, str(ROOT / "billy"), "--json", "--host", host, *args],
            cwd=self.cwd,
            env=self.env,
            text=True,
            capture_output=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        return json.loads(p.stdout)

    def test_existing_checkout_handoff_and_follow_up(self):
        (self.cwd / "package.json").write_text('{"dependencies":{"react":"^18"}}')
        (self.cwd / "src").mkdir()
        (self.cwd / "src/Pay.tsx").write_text("export const Pay = () => <button>Pay</button>")
        self.assertEqual(self.cli("doctor")["project"], None)
        self.assertEqual(self.cli("init", "--lang", "zh-CN")["onboarding"]["mode"], "existing_project")
        self.assertEqual(self.cli("status")["active_roles"], 1)
        self.assertEqual(len(self.cli("scan", "--apply", "--only", "前端")["created_roles"]), 1)
        self.assertEqual(self.cli("init")["onboarding"]["mode"], "existing_team")
        work = self.cli("brief", "前端", "--task", "实现支付按钮", "--sid", "demo-a", host="claude-code")
        result = self.cli(
            "finish",
            "前端",
            "--task",
            "实现支付按钮",
            "--sid",
            "demo-a",
            "--execution-id",
            work["execution_id"],
            "--outcome",
            "支付按钮可用",
            "--deliverable",
            "src/Pay.tsx",
            "--decision",
            "保留原文案",
            "--next-action",
            "复核交付",
            "--to",
            "比利",
            host="claude-code",
        )
        current = self.cli("resume")
        self.assertEqual(current["handoffs"][0]["id"], result["created_handoff"]["id"])
        self.assertEqual(current["tasks"][0]["feedback"], "unknown")
        rec = self.cli("route", "--task", "昨天那个按钮，再蓝一点", "--sid", "demo-b")["recommendation"]
        self.assertEqual((rec["mode"], rec["related_id"]), ("light", work["task_id"]))
        change = self.cli(
            "brief",
            "前端",
            "--task",
            "再蓝一点",
            "--sid",
            "demo-b",
            "--mode",
            "light",
            "--kind",
            "change",
            "--related-id",
            rec["related_id"],
        )
        self.assertEqual(change["context_id"], work["context_id"])
        self.assertNotEqual(change["task_id"], work["task_id"])
        self.assertIn("保留原文案", change["brief_markdown"])
        self.assertIn("src/Pay.tsx", change["brief_markdown"])
        self.assertEqual(self.cli("task", "show", work["task_id"])["status"], "delivered")
        self.assertEqual(self.cli("status")["pending_handoffs"], 1)

    def test_skipped_cli_endpoints(self):
        self.cli("init")
        self.cli("session", "skip", "S", "T")
        for args in [
            ["persona", "create", "前端", "--origin-sid", "S"],
            ["persona", "learn", "比利", "no", "--sid", "S"],
            ["memory", "add", "比利", "no", "--sid", "S"],
            [
                "handoff",
                "create",
                "--from",
                "比利",
                "--to",
                "比利",
                "--task",
                "no",
                "--summary",
                "no",
                "--sid",
                "S",
            ],
        ]:
            self.assertTrue(self.cli(*args, "--turn", "T")["skipped"])
        status = self.cli("status")
        self.assertEqual(
            (status["active_roles"], status["active_memories"], status["pending_handoffs"]), (1, 0, 0)
        )
