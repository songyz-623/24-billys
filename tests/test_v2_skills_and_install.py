"""Skill ecosystem (multi-host scan, dual-track trial, self-generated draft->promote)
and universal multi-host installer tests (Antigravity, Claude Code, Codex, OpenCode, Trae, Hermes, Kimi, Cursor, Gemini, Copilot, CLI)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from support import BillyCase, ROOT

MIT_TEXT = """MIT License

Copyright (c) 2026 Test

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


class V2SkillsAndInstallTests(BillyCase):
    def run_cli(self, args):
        return subprocess.run(
            [sys.executable, str(ROOT / "billy"), *args],
            text=True, capture_output=True, cwd=self.cwd, env=self.env,
        )

    def test_self_generated_skill_draft_promote_and_brief_injection(self):
        self.assertEqual(self.run_cli(["init"]).returncode, 0)
        self.assertEqual(self.run_cli(["persona", "create", "设计师"]).returncode, 0)

        # Draft a project skill
        d = self.run_cli([
            "--json", "skill", "draft", "ui-contrast-check",
            "--description", "检查文字与背景对比度是否满足 WCAG AA",
            "--body", "# UI Contrast Check\n1. 正文对比度 >= 4.5:1\n2. 禁用浅灰字配白底",
            "--by", "设计师",
        ])
        self.assertEqual(d.returncode, 0, d.stderr)
        self.assertTrue((self.cwd / ".billy/skills/_drafts/ui-contrast-check/SKILL.md").is_file())

        drafts = json.loads(self.run_cli(["--json", "skill", "drafts"]).stdout)["drafts"]
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0]["slug"], "ui-contrast-check")

        # Promote draft -> moves to .billy/skills/ and binds to Designer
        p = self.run_cli(["--json", "skill", "promote", "ui-contrast-check", "--bind", "设计师"])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue((self.cwd / ".billy/skills/ui-contrast-check/SKILL.md").is_file())
        self.assertFalse((self.cwd / ".billy/skills/_drafts/ui-contrast-check").exists())

        # Designer's brief includes the bound skill; Engineer's brief does NOT!
        self.run_cli(["persona", "create", "工程师"])
        b_des = self.run_cli(["brief", "设计师", "--task", "审查页面视觉"]).stdout
        b_eng = self.run_cli(["brief", "工程师", "--task", "写接口"]).stdout
        self.assertIn("ui-contrast-check", b_des)
        self.assertNotIn("ui-contrast-check", b_eng)

    def test_multi_host_skill_scan_and_checklist_trial(self):
        self.enable()
        des = self.role("设计师")
        # Plant skills in Trae and Hermes skill directories
        trae_skill = self.cwd / ".trae/skills/trae-grid/SKILL.md"
        trae_skill.parent.mkdir(parents=True)
        trae_skill.write_text("---\nname: trae-grid\ndescription: 栅格系统检查\n---\n# Grid\n", encoding="utf8")
        (trae_skill.parent / "LICENSE").write_text(MIT_TEXT, encoding="utf8")

        hermes_skill = self.temp / ".hermes/skills/hermes-notes/SKILL.md"
        hermes_skill.parent.mkdir(parents=True)
        hermes_skill.write_text("---\nname: hermes-notes\ndescription: Hermes 笔记整理\n---\n# Notes\n", encoding="utf8")

        scanned = self.call("skill.scan", query="")
        names = {s["name"] for s in scanned["skills"]}
        self.assertIn("trae-grid", names)
        self.assertIn("hermes-notes", names)

        # Acquire external skill and verify via checklist mode (non-deterministic workflow skill!)
        cand = self.call("skill.search", query="grid", source="local")["candidates"][0]["candidate"]
        pkg = self.call("skill.acquire", candidate=cand)["package"]
        trial = self.call(
            "skill.trial.start", id=des, package=pkg, task="审核栅格布局",
            mode="checklist", checklist=["确认 12 栏对齐", "检查移动端断点"],
        )
        fin = self.call("skill.trial.finish", id=des, trial=trial["trial"], verdict=True, notes="人工与用例均通过")
        self.assertTrue(fin["passed"])
        card = self.call("role.show", id=des)
        self.assertEqual([s["name"] for s in card["skills"]], ["trae-grid"])

    def test_universal_installer_all_hosts_global_and_cli(self):
        # Pre-existing CLAUDE.md should be preserved non-invasively
        (self.cwd / "CLAUDE.md").write_text("# Existing Project Notes\nKeep me.\n", encoding="utf8")
        bin_dir = self.temp / "bin"
        proc = subprocess.run(
            [
                sys.executable, str(ROOT / "install.py"),
                "--project", str(self.cwd),
                "--agents", "all",
                "--global-hosts", "hermes", "antigravity",
                "--install-cli", str(bin_dir),
            ],
            text=True, capture_output=True, env=self.env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # Verify all mainstream host entrypoints exist
        for rel in (
            "AGENTS.md",
            "CLAUDE.md",
            "GEMINI.md",
            ".github/copilot-instructions.md",
            ".trae/rules/24-billys.md",
            ".cursor/rules/24-billys.mdc",
            ".agents/skills/24-billys/SKILL.md",
            ".claude/skills/24-billys/SKILL.md",
            ".trae/skills/24-billys/SKILL.md",
            ".kimi/skills/24-billys/SKILL.md",
            ".billy/billy.db",
            ".billy/roles/比利.md",
            ".billy/runtime/scripts/billy_cli.py",
        ):
            self.assertTrue((self.cwd / rel).is_file(), f"Missing expected installed file: {rel}")

        # Existing CLAUDE.md content preserved
        claude_text = (self.cwd / "CLAUDE.md").read_text(encoding="utf8")
        self.assertIn("Keep me.", claude_text)
        self.assertIn("<!-- BEGIN 24-billys -->", claude_text)

        # Global Hermes & Antigravity skills installed
        self.assertTrue((self.temp / ".hermes/skills/24-billys/SKILL.md").is_file())
        self.assertTrue((self.temp / ".gemini/config/skills/24-billys/SKILL.md").is_file())

        # Standalone CLI launcher works directly!
        cli_run = subprocess.run(
            [str(bin_dir / ("billy.cmd" if sys.platform == "win32" else "billy")), "status", "--json"],
            text=True, capture_output=True, cwd=self.cwd, env=self.env,
        )
        self.assertEqual(cli_run.returncode, 0, cli_run.stderr)
        status = json.loads(cli_run.stdout)
        self.assertEqual(status["active_roles"], 1)
        self.assertEqual(status["config"]["split_mode"], "ask")

        # Re-running install.py is idempotent
        proc2 = subprocess.run(
            [sys.executable, str(ROOT / "install.py"), "--project", str(self.cwd), "--agents", "all"],
            text=True, capture_output=True, env=self.env,
        )
        self.assertEqual(proc2.returncode, 0, proc2.stderr)

    def test_self_contained_skill_folder_works_like_npx_skills_add(self):
        """Simulate `npx skills add`: copy ONLY skills/24-billys/ into an isolated directory with no parent repo."""
        import shutil
        isolated_skill = self.temp / "isolated_home/.agents/skills/24-billys"
        shutil.copytree(ROOT / "skills/24-billys", isolated_skill)
        cli = isolated_skill / "scripts/billy_cli.py"
        self.assertTrue((isolated_skill / "SKILL.md").is_file())
        self.assertTrue((isolated_skill / "references/commands.md").is_file())
        self.assertTrue(cli.is_file())

        def run_iso(args):
            return subprocess.run(
                [sys.executable, str(cli), *args],
                text=True, capture_output=True, cwd=self.cwd, env=self.env,
            )

        self.assertEqual(run_iso(["init", "--json"]).returncode, 0)
        self.assertEqual(run_iso(["persona", "create", "设计师", "--do", "视觉交互"]).returncode, 0)
        brief = run_iso(["brief", "设计师", "--task", "设计首页"])
        self.assertEqual(brief.returncode, 0, brief.stderr)
        self.assertIn("聚光灯简报 · 设计师", brief.stdout)
        fin = run_iso(["finish", "设计师", "--task", "设计首页", "--outcome", "完成", "--remember", "保持克制"])
        self.assertEqual(fin.returncode, 0, fin.stderr)


if __name__ == "__main__":
    unittest.main()
