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
        shutil.copytree(PLUGIN, self.repo / "plugins/24-billys")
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
        for name, hosts in [("AGENTS.md", ["codex", "opencode"]), ("CLAUDE.md", ["claude-code"]),
                            ("GEMINI.md", ["gemini"])]:
            text = (self.cwd / name).read_text()
            self.assertNotIn(str(self.repo), text)
            for word in ["比利", "role.list", "role.ensure", "memory.search", "BILLY_READER"]:
                self.assertIn(word, text)
            for host in hosts:
                line = next(line for line in text.splitlines() if "scope.enable" in line and f"BILLY_HOST={host} " in line)
                command = line.split("`")[1]
                result = subprocess.run(["sh", "-c", command], cwd=self.cwd, env=self.env, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
                self.assertEqual(json.loads(result.stdout)["project_key"], str(self.cwd))
                self.assertEqual(self.installed_cli(host, "role.list")["roles"][0]["id"], "role_billy")
        self.assertTrue((self.runtime / "skills/24-billys/SKILL.md").is_file())
        self.assertTrue((self.runtime / "skills/24-billys/references/commands.md").is_file())

    def test_optional_hosts_and_git_ignore(self):
        (self.cwd / ".billy").mkdir()
        ignore = self.cwd / ".billy/.gitignore"
        ignore.write_bytes(b"private notes/\r\n")
        self.install("--agents", "cursor", "copilot")
        for name, host in [("AGENTS.md", "cursor"), (".github/copilot-instructions.md", "copilot")]:
            text = (self.cwd / name).read_text()
            self.assertIn("BILLY_HOST=" + host, text)
            self.assertNotIn("BILLY_HOST=codex", text)
            self.assertEqual(self.installed_cli(host, "scope.enable", mode="project", root=".")["project_key"], str(self.cwd))
        self.assertFalse((self.cwd / "CLAUDE.md").exists())
        self.assertEqual(ignore.read_bytes(), b"private notes/\r\n/skills/\r\n/hosts/\r\n__pycache__/\r\n")

    def test_merges_existing_guidance_adds_hosts_and_updates_runtime(self):
        path = self.cwd / "AGENTS.md"
        original = b"\xef\xbb\xbf# Existing\r\n\r\n  keep spacing  "
        path.write_bytes(original)
        path.chmod(0o640)
        override = self.cwd / "AGENTS.override.md"
        override.write_text("Personal Codex instructions\n")
        self.install("--agents", "codex")
        self.assertIn("BILLY_HOST=codex", override.read_text())
        self.assertFalse((self.cwd / "CLAUDE.md").exists())
        self.assertNotIn("BILLY_HOST=opencode", path.read_text())
        first = path.stat()
        self.install("--agents", "codex")
        self.assertEqual(path.stat().st_mtime_ns, first.st_mtime_ns)
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        self.assertTrue(path.read_bytes().startswith(original[:3]))
        self.assertIn(original[3:], path.read_bytes())
        self.installed_cli("codex", "scope.enable", mode="project", root=".")
        role = self.installed_cli("codex", "role.ensure", name="销售")
        memory = self.installed_cli("codex", "memory.put", owner=role["id"], conclusion="先核对数量", key="报价")
        path.write_bytes(path.read_bytes() + b"\r\nAnother user's edit.")
        module = self.repo / "plugins/24-billys/scripts/roles.py"
        updated_module = module.read_bytes() + b"\n# release update\n"
        module.write_bytes(updated_module)
        self.install("--agents", "opencode", "gemini")
        self.assertEqual((self.runtime / "scripts/roles.py").read_bytes(), updated_module)
        self.assertIn("BILLY_HOST=gemini", (self.cwd / "GEMINI.md").read_text())
        self.assertIn("BILLY_HOST=codex", path.read_text())
        self.assertIn("BILLY_HOST=opencode", path.read_text())
        self.assertNotIn("BILLY_HOST=opencode", override.read_text())
        self.assertIn(original[3:] + b"\r\nAnother user's edit.", path.read_bytes())
        self.assertEqual(self.installed_cli("codex", "role.show", id=role["id"])["name"], "销售")
        self.assertIn(memory["id"], str(self.installed_cli("codex", "memory.search", query="核对", reader=role["id"])))

    def test_rejects_bad_markers_before_touching_any_other_file(self):
        agent = self.cwd / "AGENTS.md"
        agent.write_text("Human instructions\n")
        claude = self.cwd / "CLAUDE.md"
        for bad in ["<!-- BEGIN 24-billys -->\n", "<!-- END 24-billys -->\n<!-- BEGIN 24-billys -->\n",
                    "<!-- BEGIN 24-billys -->\n<!-- BEGIN 24-billys -->\n<!-- END 24-billys -->\n"]:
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
        commands = [[sys.executable, str(self.installer), "--project", str(self.cwd), "--agents", host]
                    for host in ("codex", "gemini", "opencode", "claude-code")]
        procs = [subprocess.Popen(cmd, cwd=self.cwd, env=self.env, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) for cmd in commands]
        for proc in procs:
            output = proc.communicate(timeout=30)
            self.assertEqual(proc.returncode, 0, output)
        for name, hosts in [("AGENTS.md", ["codex", "opencode"]), ("CLAUDE.md", ["claude-code"]),
                            ("GEMINI.md", ["gemini"])]:
            text = (self.cwd / name).read_text()
            self.assertEqual(text.count("<!-- BEGIN 24-billys -->"), 1)
            for host in hosts:
                self.assertIn("BILLY_HOST=" + host, text)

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
