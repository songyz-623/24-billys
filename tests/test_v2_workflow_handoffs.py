"""High-level v2 workflow tests: route (ask/auto split), Subagent brief with token budget & handoffs,
atomic finish, multi-role relay, and dashboard generation."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest

from support import BillyCase, ROOT


class V2WorkflowTests(BillyCase):
    def run_cli(self, args, *, host="antigravity"):
        env = dict(self.env, BILLY_HOST=host)
        return subprocess.run(
            [sys.executable, str(ROOT / "billy"), *args],
            text=True, capture_output=True, cwd=self.cwd, env=env,
        )

    def test_route_propose_split_in_ask_mode_and_auto_split_when_configured(self):
        self.enable()
        # Default split_mode is "ask" -> recommends propose_split with requires_confirmation=True
        r = self.call("workflow.route", task="帮我重新设计登录页的视觉布局和配色")
        self.assertEqual(r["split_mode"], "ask")
        self.assertEqual(r["recommendation"]["decision"], "propose_split")
        self.assertEqual(r["recommendation"]["occupation"], "设计师")
        self.assertTrue(r["recommendation"]["requires_confirmation"])

        # Switch to auto -> recommends auto_split
        self.call("scope.config", split_mode="auto")
        r2 = self.call("workflow.route", task="帮我重新设计登录页的视觉布局和配色")
        self.assertEqual(r2["recommendation"]["decision"], "auto_split")
        self.assertFalse(r2["recommendation"]["requires_confirmation"])

        # After creating Designer, route summons existing Designer
        des_id = self.call("role.ensure", occupation="设计师")["id"]
        r3 = self.call("workflow.route", task="优化首页配色与交互排版")
        self.assertEqual(r3["recommendation"]["decision"], "summon")
        self.assertEqual(r3["recommendation"]["role_id"], des_id)

    def test_subagent_brief_handoff_relay_and_dashboard(self):
        self.assertEqual(self.run_cli(["init"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "设计师", "--do", "视觉交互", "--dont", "不动后端"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "前端", "--do", "组件实现", "--dont", "不改需求范围"]).returncode, 0)

        # Add a secret private note to Designer & a shared note to project
        self.run_cli(["memory", "add", "设计师", "设计师私有暗号：只用无衬线字体", "--importance", "5"])
        self.run_cli(["memory", "add", "比利", "全项目使用 Tailwind CSS v4", "--visibility", "public", "--importance", "5"])

        # Designer briefs, works, and finishes with handoff to Frontend
        b_des = self.run_cli(["brief", "设计师", "--task", "设计登录页"])
        self.assertEqual(b_des.returncode, 0, b_des.stderr)
        self.assertIn("设计师私有暗号", b_des.stdout)
        self.assertIn("Tailwind CSS v4", b_des.stdout)
        self.assertIn("严禁越界：不动后端", b_des.stdout)

        fin = self.run_cli([
            "--json", "finish", "设计师",
            "--task", "设计登录页",
            "--outcome", "已产出极简登录页设计稿",
            "--to", "前端",
            "--deliverable", "docs/login.md",
            "--risk", "移动端小屏键盘遮挡需实测",
            "--next-action", "按 docs/login.md 实现表单",
            "--remember", "表单间距统一 16px",
            "--sid", "conv_agy_99",
            "--turn", "turn_1",
        ])
        self.assertEqual(fin.returncode, 0, fin.stderr)
        fin_data = json.loads(fin.stdout)
        self.assertTrue(fin_data["finished"])
        self.assertTrue(fin_data["recorded_session"])
        hid = fin_data["created_handoff"]["id"]

        # Frontend calls brief -> MUST receive Designer's handoff + shared memory, NEVER Designer's private memory!
        b_fe = self.run_cli(["brief", "前端", "--task", "实现登录页表单"])
        self.assertEqual(b_fe.returncode, 0, b_fe.stderr)
        self.assertIn(f"上一棒交接单 (#{hid}", b_fe.stdout)
        self.assertIn("docs/login.md", b_fe.stdout)
        self.assertIn("Tailwind CSS v4", b_fe.stdout)
        self.assertNotIn("设计师私有暗号", b_fe.stdout)
        self.assertNotIn("表单间距统一 16px", b_fe.stdout)

        # Frontend completes handoff
        fin_fe = self.run_cli([
            "--json", "finish", "前端",
            "--task", "实现登录页表单",
            "--outcome", "已完成响应式表单与键盘适配",
            "--complete-handoff", str(hid),
            "--sid", "conv_claude_42",
        ], host="claude-code")
        self.assertEqual(fin_fe.returncode, 0, fin_fe.stderr)
        self.assertEqual(json.loads(fin_fe.stdout)["closed_handoff_id"], hid)

        # Verify handoff status is now done
        h_show = json.loads(self.run_cli(["--json", "handoff", "show", str(hid)]).stdout)["handoff"]
        self.assertEqual(h_show["status"], "done")

        # Dashboard exports both Markdown and standalone HTML
        md_out = self.cwd / ".billy/dashboard.md"
        html_out = self.cwd / ".billy/dashboard.html"
        dash = self.run_cli(["dashboard", "--out-md", str(md_out), "--out-html", str(html_out)])
        self.assertEqual(dash.returncode, 0, dash.stderr)
        self.assertTrue(md_out.is_file())
        self.assertTrue(html_out.is_file())
        self.assertIn("设计师", html_out.read_text(encoding="utf8"))
        self.assertIn("设计登录页", html_out.read_text(encoding="utf8"))

    def test_cli_abort_config_timeout_and_zero_ui_import_overhead(self):
        self.assertEqual(self.run_cli(["init"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "设计师", "--do", "视觉设计"]).returncode, 0)
        self.assertEqual(self.run_cli(["brief", "设计师", "--task", "画原型"]).returncode, 0)

        ab_human = self.run_cli(["abort", "设计师", "--reason", "用户取消"])
        self.assertEqual(ab_human.returncode, 0, ab_human.stderr)
        self.assertIn("已撤灯", ab_human.stdout)
        self.assertIn("用户取消", ab_human.stdout)

        ab_json = self.run_cli(["--json", "abort", "设计师", "--reason", "timeout"])
        self.assertEqual(ab_json.returncode, 0, ab_json.stderr)
        data = json.loads(ab_json.stdout)
        self.assertTrue(data["aborted"])
        self.assertEqual(data["reason"], "timeout")

        cfg_res = self.run_cli(["--json", "config", "--spotlight-timeout", "45"])
        self.assertEqual(cfg_res.returncode, 0, cfg_res.stderr)
        self.assertEqual(json.loads(cfg_res.stdout)["config"]["spotlight_timeout_minutes"], 45)

        # Verify zero-overhead lazy import: route/brief/abort/finish never load ui_state or ui_server
        probe = (
            "import sys; sys.path.insert(0, r'" + str(ROOT / "skills" / "24-billys" / "scripts") + "');"
            "import billy_cli;"
            "billy_cli.execute('workflow.route', {'task': '设计登录页'});"
            "billy_cli.execute('workflow.brief', {'role': '设计师', 'task': '画原型'});"
            "billy_cli.execute('workflow.abort', {'role': '设计师', 'reason': 'check'});"
            "assert 'ui_state' not in sys.modules and 'ui_server' not in sys.modules;"
            "print('OK')"
        )
        res = subprocess.run([sys.executable, "-c", probe], text=True, capture_output=True, cwd=self.cwd, env=self.env)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "OK")

    def test_handoff_auto_accept_on_brief_and_auto_close_on_finish(self):
        self.assertEqual(self.run_cli(["init"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "设计师", "--do", "视觉交互"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "前端", "--do", "组件实现"]).returncode, 0)

        # 1. Designer finishes with handoff to Frontend -> pending
        fin_des = json.loads(self.run_cli([
            "--json", "finish", "设计师",
            "--task", "画原型",
            "--outcome", "完成原型",
            "--to", "前端",
            "--deliverable", "docs/proto.md",
        ]).stdout)
        h1 = fin_des["created_handoff"]["id"]
        self.assertEqual(fin_des["created_handoff"]["status"], "pending")

        # 2. Frontend calls brief -> automatically marks incoming handoff as accepted
        self.assertEqual(self.run_cli(["brief", "前端", "--task", "实现原型"]).returncode, 0)
        h1_after_brief = json.loads(self.run_cli(["--json", "handoff", "show", str(h1)]).stdout)["handoff"]
        self.assertEqual(h1_after_brief["status"], "accepted")

        # 3. Frontend calls finish WITHOUT --complete-handoff -> h1 auto-closes to done, creates h2 -> Billy
        fin_fe = json.loads(self.run_cli([
            "--json", "finish", "前端",
            "--task", "实现原型",
            "--outcome", "完成实现",
            "--deliverable", "src/App.tsx",
        ]).stdout)
        self.assertEqual(fin_fe["closed_handoff_id"], h1)
        self.assertIn(h1, fin_fe["closed_handoff_ids"])
        h1_after_finish = json.loads(self.run_cli(["--json", "handoff", "show", str(h1)]).stdout)["handoff"]
        self.assertEqual(h1_after_finish["status"], "done")

        # 4. Billy wraps up -> pending handoff addressed to Billy auto-closes to done
        h2 = fin_fe["created_handoff"]["id"]
        self.assertEqual(fin_fe["created_handoff"]["to_role"], "role_billy")
        fin_billy = json.loads(self.run_cli([
            "--json", "finish", "比利",
            "--task", "汇总交付",
            "--outcome", "已验收合并",
        ]).stdout)
        self.assertIn(h2, fin_billy["closed_handoff_ids"])
        h2_after_billy = json.loads(self.run_cli(["--json", "handoff", "show", str(h2)]).stdout)["handoff"]
        self.assertEqual(h2_after_billy["status"], "done")

    def test_finish_auto_detects_subagent_sid_from_host_env(self):
        self.assertEqual(self.run_cli(["init"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "设计师", "--do", "视觉交互"]).returncode, 0)
        env = dict(self.env, ANTIGRAVITY_CONVERSATION_ID="sub_conv_auto_99")
        res = subprocess.run(
            [
                sys.executable, str(ROOT / "billy"), "--json", "finish", "设计师",
                "--task", "设计详情弹窗",
                "--outcome", "完成弹窗交互",
                "--remember", "弹窗支持 Esc 关闭",
            ],
            text=True, capture_output=True, cwd=self.cwd, env=env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["recorded_session"])
        sess = json.loads(self.run_cli(["--json", "session", "show", "sub_conv_auto_99"]).stdout)
        self.assertEqual(sess["sid"], "sub_conv_auto_99")
        self.assertEqual(sess["host"], "antigravity")


if __name__ == "__main__":
    unittest.main()
