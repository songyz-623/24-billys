import json
import importlib.util
import os
import shutil
import subprocess
import sys
from unittest.mock import patch

from support import BillyCase, ROOT, PLUGIN


class ProjectInstall(BillyCase):
    def setUp(self):
        super().setUp()
        self.repo = self.temp / "source checkout"
        self.repo.mkdir()
        self.installer = self.repo / "install.py"
        shutil.copy2(ROOT / "install.py", self.installer)
        shutil.copytree(PLUGIN, self.repo / "skills/24-billys")
        self.runtime = self.cwd / ".billy/runtime"

    def install(self, *args, ok=True):
        proc = self.process(self.installer, ["--project", str(self.cwd), *args], {})
        self.assertEqual(proc.returncode == 0, ok, (proc.stdout, proc.stderr))
        return proc

    def installed_cli(self, host, operation, **args):
        result = subprocess.run(
            [sys.executable, str(self.runtime / "scripts/billy_cli.py"), operation],
            input=json.dumps(args), text=True, cwd=self.cwd, capture_output=True,
            env=dict(self.env, BILLY_HOST=host),
        )
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        return json.loads(result.stdout)

    def test_default_instructions_work_after_checkout_moves(self):
        self.install()
        self.repo.rename(self.temp / "moved")
        for name, labels in [
            ("AGENTS.md", ["Google Antigravity", "OpenAI Codex", "OpenCode"]),
            ("CLAUDE.md", ["Claude Code"]),
            ("GEMINI.md", ["Gemini CLI"]),
        ]:
            text = (self.cwd / name).read_text(encoding="utf8")
            self.assertNotIn(str(self.repo), text)
            for word in ["比利", "route", "brief", "finish", "BILLY_READER"]:
                self.assertIn(word, text)
            for label in labels:
                self.assertIn(label, text)
        for host in ("antigravity", "claude-code", "codex", "opencode", "trae", "kimi", "gemini"):
            self.assertEqual(self.installed_cli(host, "role.list")["roles"][0]["id"], "role_billy")
        self.assertTrue((self.runtime / "skills/24-billys/SKILL.md").is_file())
        self.assertTrue((self.runtime / "skills/24-billys/references/commands.md").is_file())
        self.assertTrue((self.cwd / ".trae/rules/24-billys.md").is_file())
        self.assertTrue((self.cwd / ".trae/skills/24-billys/SKILL.md").is_file())
        self.assertTrue((self.cwd / ".kimi/skills/24-billys/SKILL.md").is_file())

    def test_optional_hosts_and_git_ignore(self):
        (self.cwd / ".billy").mkdir()
        ignore = self.cwd / ".billy/.gitignore"
        ignore.write_bytes(b"private notes/\r\n")
        self.install("--agents", "cursor", "copilot")
        for name, label in [("AGENTS.md", "Cursor"), (".github/copilot-instructions.md", "GitHub Copilot")]:
            text = (self.cwd / name).read_text(encoding="utf8")
            self.assertIn(label, text)
            self.assertNotIn("OpenAI Codex", text)
        self.assertTrue((self.cwd / ".cursor/rules/24-billys.mdc").is_file())
        self.assertFalse((self.cwd / "CLAUDE.md").exists())
        ignore_text = ignore.read_bytes()
        self.assertTrue(ignore_text.startswith(b"private notes/\r\n"))
        self.assertIn(b"billy.db-wal", ignore_text)
        self.assertIn(b"__pycache__/", ignore_text)

    def test_merges_existing_guidance_adds_hosts_and_updates_runtime(self):
        path = self.cwd / "AGENTS.md"
        original = b"\xef\xbb\xbf# Existing\r\n\r\n  keep spacing  "
        path.write_bytes(original)
        path.chmod(0o640)
        original_mode = path.stat().st_mode & 0o777  # Windows only honors the read-only bit.
        override = self.cwd / "AGENTS.override.md"
        override.write_text("Personal Codex instructions\n")
        self.install("--agents", "codex")
        self.assertIn("OpenAI Codex", override.read_text(encoding="utf8"))
        self.assertFalse((self.cwd / "CLAUDE.md").exists())
        self.assertNotIn("OpenCode", path.read_text(encoding="utf8"))
        first = path.stat()
        self.install("--agents", "codex")
        self.assertEqual(path.stat().st_mtime_ns, first.st_mtime_ns)
        self.assertEqual(path.stat().st_mode & 0o777, original_mode)
        self.assertTrue(path.read_bytes().startswith(original[:3]))
        self.assertIn(original[3:], path.read_bytes())

        role = self.installed_cli("codex", "role.ensure", name="销售")
        mem = self.installed_cli("codex", "memory.put", owner=role["id"], conclusion="先核对数量", key="报价")
        path.write_bytes(path.read_bytes() + b"\r\nAnother user's edit.")
        module = self.repo / "skills/24-billys/scripts/roles.py"
        updated_module = module.read_bytes() + b"\n# release update\n"
        module.write_bytes(updated_module)
        self.install("--agents", "opencode", "gemini")
        self.assertEqual((self.runtime / "scripts/roles.py").read_bytes(), updated_module)
        self.assertIn("Gemini CLI", (self.cwd / "GEMINI.md").read_text(encoding="utf8"))
        self.assertIn("OpenAI Codex", path.read_text(encoding="utf8"))
        self.assertIn("OpenCode", path.read_text(encoding="utf8"))
        self.assertNotIn("OpenCode", override.read_text(encoding="utf8"))
        self.assertIn(original[3:] + b"\r\nAnother user's edit.", path.read_bytes())
        # Cross-host sharing: OpenCode sees the role and memory created under Codex!
        self.assertEqual(self.installed_cli("opencode", "role.show", id=role["id"])["name"], "销售")
        self.assertIn(mem["id"], str(self.installed_cli("opencode", "memory.search", query="核对", reader=role["id"])))

    def test_rejects_bad_markers_before_touching_any_other_file(self):
        agent = self.cwd / "AGENTS.md"
        agent.write_text("Human instructions\n")
        claude = self.cwd / "CLAUDE.md"
        for bad in [
            "<!-- BEGIN 24-billys -->\n",
            "<!-- END 24-billys -->\n<!-- BEGIN 24-billys -->\n",
            "<!-- BEGIN 24-billys -->\n<!-- BEGIN 24-billys -->\n<!-- END 24-billys -->\n",
        ]:
            with self.subTest(bad=bad):
                claude.write_text(bad)
                self.install(ok=False)
                self.assertEqual(agent.read_text(), "Human instructions\n")
                self.assertEqual(claude.read_text(), bad)
                self.assertFalse(self.runtime.exists())

    def test_rejects_external_symlinks_and_edited_runtime(self):
        outside = self.temp / "outside"
        outside.mkdir()
        (self.cwd / ".billy").symlink_to(outside)
        self.install(ok=False)
        self.assertEqual(list(outside.iterdir()), [])
        (self.cwd / ".billy").unlink()
        dest = self.cwd / "CLAUDE.md"
        dest.symlink_to(outside / "missing")
        self.install(ok=False)
        self.assertFalse((self.cwd / "AGENTS.md").exists())
        dest.unlink()
        self.install()
        helper = self.runtime / "scripts/roles.py"
        helper.write_text("local changes")
        self.install("--agents", "copilot", ok=False)
        self.assertFalse((self.cwd / ".github/copilot-instructions.md").exists())
        self.assertEqual(helper.read_text(), "local changes")

    def test_concurrent_installs_preserve_each_hosts_instructions(self):
        commands = [
            [sys.executable, str(self.installer), "--project", str(self.cwd), "--agents", host]
            for host in ("codex", "gemini", "opencode", "claude-code")
        ]
        procs = [
            subprocess.Popen(cmd, cwd=self.cwd, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for cmd in commands
        ]
        for proc in procs:
            output = proc.communicate(timeout=30)
            self.assertEqual(proc.returncode, 0, output)
        for name, labels in [
            ("AGENTS.md", ["OpenAI Codex", "OpenCode"]),
            ("CLAUDE.md", ["Claude Code"]),
            ("GEMINI.md", ["Gemini CLI"]),
        ]:
            text = (self.cwd / name).read_text(encoding="utf8")
            self.assertEqual(text.count("<!-- BEGIN 24-billys -->"), 1)
            for label in labels:
                self.assertIn(label, text)

    def test_late_conflict_keeps_editor_changes_and_rolls_back_other_files(self):
        agents = self.cwd / "AGENTS.md"
        agents.write_bytes(b"existing guidance")
        claude = self.cwd / "CLAUDE.md"
        module = importlib.util.spec_from_file_location("project_install", self.installer)
        installer = importlib.util.module_from_spec(module)
        module.loader.exec_module(installer)
        link = os.link

        def editor_creates_claude(source, dest):
            if dest == claude:
                claude.write_text("a concurrent edit")
            return link(source, dest)

        with patch.object(installer.os, "link", side_effect=editor_creates_claude):
            with self.assertRaises(FileExistsError):
                installer.install(self.cwd, ["codex", "claude-code"])
        self.assertEqual(claude.read_text(), "a concurrent edit")
        self.assertEqual(agents.read_bytes(), b"existing guidance")
        self.assertFalse((self.runtime / "scripts/billy_cli.py").exists())
        self.assertEqual(list(self.cwd.rglob(".24-billys-*")), [])

    def test_uninstall_keeps_original_guide_bytes(self):
        guides = {
            "AGENTS.md": b"\xef\xbb\xbf\r\n# Original\r\nLine two\r\n",
            "CLAUDE.md": b"\n\n# Rules\nKeep the final line",
        }
        for name, raw in guides.items():
            (self.cwd / name).write_bytes(raw)
        self.install("--agents", "codex", "claude-code")
        self.install("--uninstall")
        for name, raw in guides.items():
            self.assertEqual((self.cwd / name).read_bytes(), raw)

    def test_uninstall_preserves_user_rules_and_optional_purge_data(self):
        claude = self.cwd / "CLAUDE.md"
        claude.write_text("# My Existing Project Rules\nKeep diffs small.\n", encoding="utf8")

        res = self.install("--agents", "all")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("BEGIN 24-billys", claude.read_text(encoding="utf8"))
        self.assertTrue((self.cwd / ".cursor/rules/24-billys.mdc").is_file())
        self.assertTrue((self.cwd / ".billy/billy.db").is_file())

        # 1. Default --uninstall cleans 24-billys markers/stubs/runtime, preserves user rules AND .billy/ data
        u1 = subprocess.run(
            [sys.executable, str(self.installer), "--project", str(self.cwd), "--uninstall"],
            text=True, capture_output=True, env=self.env,
        )
        self.assertEqual(u1.returncode, 0, u1.stderr)
        self.assertEqual(claude.read_text(encoding="utf8"), "# My Existing Project Rules\nKeep diffs small.\n")
        self.assertFalse((self.cwd / "AGENTS.md").exists())
        self.assertFalse((self.cwd / ".cursor/rules/24-billys.mdc").exists())
        self.assertFalse((self.cwd / ".billy/runtime").exists())
        self.assertTrue((self.cwd / ".billy/billy.db").is_file())

        # 2. --uninstall --purge-data removes .billy/ completely with zero residue
        u2 = subprocess.run(
            [sys.executable, str(self.installer), "--project", str(self.cwd), "--uninstall", "--purge-data"],
            text=True, capture_output=True, env=self.env,
        )
        self.assertEqual(u2.returncode, 0, u2.stderr)
        self.assertFalse((self.cwd / ".billy").exists())
        self.assertEqual(claude.read_text(encoding="utf8"), "# My Existing Project Rules\nKeep diffs small.\n")
