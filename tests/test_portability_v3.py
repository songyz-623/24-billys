"""Exercise the packaged runtime, stock v2.4.2 when available, and offline moves."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from support import BillyCase, PLUGIN, ROOT

sys.path.insert(0, str(PLUGIN / "scripts"))
import adapters
import scope
from version import VERSION


class Portability(BillyCase):
    def setUp(self):
        super().setUp()
        self.env.update(USERPROFILE=str(self.temp), PYTHONUTF8="1", BILLY_CODEX_RPC_DISABLE="1",
                        BILLY_CODEX_DIR=str(self.temp / "codex"))
        self.guide = b"# Rules\n\nKeep this local guidance intact.\n"
        (self.cwd / "AGENTS.md").write_bytes(self.guide)

    @property
    def runtime(self):
        return self.cwd / ".billy/runtime/scripts/billy_cli.py"

    def install(self, *flags, source=ROOT):
        p = self.process(source / "install.py", ["--project", str(self.cwd), *flags], {})
        self.assertEqual(p.returncode, 0, (p.stderr, p.stdout))

    def invoke(self, *args, **data):
        p = self.process(self.runtime, list(args), data)
        self.assertEqual(p.returncode, 0, (p.stderr, p.stdout))
        return json.loads(p.stdout)

    def test_adapters_workflow_in_installed_runtime(self):
        self.install("--agents", "all")
        for host, adapter in adapters.ADAPTERS.items():
            with self.subTest(host=host):
                for path in (adapter.instruction_file, adapter.dedicated_rule_file):
                    if path:
                        self.assertIn(adapter.display_name, (self.cwd / path).read_text(encoding="utf8"))
                if adapter.project_skill_dir:
                    stub = self.cwd / adapter.project_skill_dir / "SKILL.md"
                    self.assertIn("billy-runtime-cli", stub.read_text(encoding="utf8"))
                self.env.update(BILLY_HOST=host)
                if host in scope.HOST_ENV:
                    self.env[scope.HOST_ENV[host][0][0]] = "fixture"
                else:
                    self.env["BILLY_SID"] = "fixture"
                role = self.invoke("role.ensure", occupation="测试")["id"]
                task = "Check " + host
                brief = self.invoke("workflow.brief", role=role, task=task)
                self.invoke("workflow.finish", role=role, task=task, outcome="done",
                            execution_id=brief["execution_id"], turn="test-turn")
                summary = self.invoke("session.show", sid="fixture")
                self.assertEqual(summary["host"], host)
                self.assertEqual(len(summary["actions"]), 1)
                self.assertEqual(summary["actions"][0]["role_id"], role)
                self.assertEqual(self.invoke("workflow.resume", task_id=brief["task_id"])["tasks"][0]["status"],
                                 "delivered")
                self.env.pop("BILLY_SID", None)
                if host in scope.HOST_ENV:
                    self.env.pop(scope.HOST_ENV[host][0][0])

    def test_fresh_home_restore_uninstall_and_reinstall(self):
        self.install("--agents", "codex", "claude-code")
        self.env.update(BILLY_HOST="codex")
        identity = self.invoke("status")["project_id"]
        role = self.invoke("role.ensure", occupation="测试")["id"]
        mid = self.invoke("memory.put", owner=role, conclusion="Retain across moves")["id"]
        run = self.invoke("workflow.brief", role=role, task="Verify bundle", sid="parent")
        snap = self.invoke("backup", "--json")
        self.invoke("memory.put", owner=role, conclusion="newer than backup")
        self.assertEqual(self.invoke("status")["active_memories"], 2)
        # Emulate a second machine. Only the project bundle travels. The original path goes offline.
        other = self.temp / "second home"
        other.mkdir()
        shutil.copytree(self.cwd, other / "project")
        self.cwd.rename(self.temp / "offline")
        self.cwd = other / "project"
        self.env.update(HOME=str(other), USERPROFILE=str(other), BILLY_HOME=str(other / "home"),
                        BILLY_HOST="claude-code")
        receipt = self.invoke("restore", Path(snap["path"]).name, "--json")
        self.assertTrue(receipt["restored"])
        self.assertTrue(Path(receipt["previous_backup"]).is_file())
        self.assertEqual(self.invoke("status")["project_id"], identity)
        self.assertEqual(self.invoke("status")["active_memories"], 1)
        self.assertEqual(self.invoke("memory.get", id=mid, reader=role)["item"]["conclusion"],
                         "Retain across moves")
        resumed = self.invoke("workflow.resume", task_id=run["task_id"])
        self.assertEqual(resumed["suggested"]["id"], run["task_id"])
        self.invoke("workflow.finish", task="Verify bundle", role=role, outcome="ok",
                    execution_id=run["execution_id"], sid="child", turn="t")
        self.install("--uninstall")
        self.assertFalse(self.runtime.exists())
        self.assertEqual((self.cwd / "AGENTS.md").read_bytes(), self.guide)
        self.assertTrue((self.cwd / ".billy/billy.db").is_file())
        self.assertTrue((self.cwd / ".billy/backups" / Path(snap["path"]).name).is_file())
        self.install("--agents", "codex")
        self.assertEqual(self.invoke("status")["project_id"], identity)
        self.assertEqual(self.invoke("role.show", id=role)["name"], "测试")
        self.assertEqual(self.invoke("memory.get", id=mid, reader=role)["item"]["id"], mid)

    def test_stock_v242_upgrade_and_old_writer_rejection(self):
        if not shutil.which("git") or subprocess.run(
            ["git", "show-ref", "--quiet", "--verify", "refs/tags/v2.4.2"], cwd=ROOT,
            capture_output=True, env=self.env,
        ).returncode:
            self.skipTest("requires local release tag v2.4.2, see docs/DATA.md")
        archive = subprocess.check_output(
            ["git", "archive", "--format=tar", "refs/tags/v2.4.2", "install.py", "skills/24-billys"],
            cwd=ROOT, env=self.env,
        )
        old = self.temp / "release"
        with tarfile.open(fileobj=io.BytesIO(archive)) as files:
            for member in files:
                if not member.isfile():
                    continue
                path = old / member.name
                self.assertTrue(path.resolve().is_relative_to(old))
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(files.extractfile(member).read())
        self.install("--agents", "codex", source=old)
        old_cli = old / "skills/24-billys/scripts/billy_cli.py"
        self.env.update(BILLY_HOST="codex")
        owner = self.invoke("role.ensure", occupation="测试")["id"]
        mid = self.invoke("memory.put", owner=owner, conclusion="keep me", source_sid="legacy")["id"]
        self.invoke("memory.share", id=mid, readers=["role_billy"])
        handoff = self.invoke("handoff.create", from_role=owner, to_role="role_billy",
                              task_title="Before upgrade", summary="legacy", source_sid="legacy")["handoff"]["id"]
        before = self.call("db.preflight")
        self.assertEqual(before["version"], 2)
        self.assertTrue(before["needs_migration"])
        self.assertEqual(before["backups"], [])
        self.install("--agents", "codex")
        self.assertIn(VERSION, self.process(self.runtime, ["--version"], {}).stdout)
        after = self.invoke("preflight", "--json")
        self.assertEqual((after["version"], len(after["backups"])), (3, 1))
        self.assertEqual(self.invoke("memory.get", id=mid, reader="role_billy")["item"]["id"], mid)
        self.assertEqual(self.invoke("handoff.show", id=handoff)["handoff"]["source_sid"], "legacy")
        self.assertEqual(self.invoke("session.show", sid="legacy")["host"], "codex")
        self.assertEqual(self.invoke("task.list")["tasks"], [])
        rejected = self.process(old_cli, ["memory.put"], dict(owner=owner, conclusion="must not land"))
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(json.loads(rejected.stdout)["error"], "unsupported_database_version")
        self.assertEqual(self.invoke("status")["active_memories"], 1)
        self.invoke("restore", after["backups"][0], "--json")
        rollback = self.process(old_cli, ["memory.get"], dict(id=mid, reader="role_billy"))
        self.assertEqual(json.loads(rollback.stdout)["item"]["conclusion"], "keep me")
        self.assertEqual(self.invoke("preflight", "--json")["version"], 2)
