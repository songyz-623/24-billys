"""Offline release rehearsal with the real Codex CLI, v2.4.2 and committed HEAD."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPO = "songyz-623/24-billys"
MARKET = "billy-local"
PLUGIN = "24-billys@" + MARKET
OLD = "2.4.2"


class Upgrade(unittest.TestCase):
    def test_marketplace_upgrade_and_rollback(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name).resolve()
        codex = home / "codex"
        repo = home / "rehearsal.git"
        project = home / "example project"
        project.mkdir()
        codex.mkdir()
        # Only child processes see the temporary Git source and Codex settings.
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(codex),
                   BILLY_HOME=str(home / "data"), BILLY_HOST="codex", CODEX_THREAD_ID="fixture",
                   BILLY_CODEX_RPC_DISABLE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
                   GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{repo.as_uri()}.insteadOf",
                   GIT_CONFIG_VALUE_0=f"https://github.com/{REPO}.git", GIT_ALLOW_PROTOCOL="file")

        def call(*args, payload=None):
            result = subprocess.run(args, env=env, cwd=project, capture_output=True,
                                    input=json.dumps(payload or {}), encoding="utf8")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            return result.stdout.strip()

        def plugin(*args):
            return json.loads(call("codex", "plugin", *args, "--json"))

        def installed(version):
            entry, = plugin("list", "-m", MARKET)["installed"]
            self.assertEqual(entry["pluginId"], PLUGIN)
            self.assertTrue(entry["installed"] and entry["enabled"])
            self.assertEqual(entry["version"], version)
            self.assertEqual(entry["marketplaceSource"]["sourceType"], "git")
            cli = codex / "plugins/cache" / MARKET / "24-billys" / version / "skills/24-billys/scripts/billy_cli.py"
            self.assertTrue(cli.is_file())
            return lambda *args, **data: json.loads(call(sys.executable, cli, *args, payload=data))

        print(call("codex", "--version"))
        call("git", "clone", "--bare", "--no-hardlinks", ROOT, repo)
        head = call("git", "-C", repo, "rev-parse", "HEAD")
        version = json.loads(call("git", "-C", repo, "show", "HEAD:.codex-plugin/plugin.json"))["version"]
        self.assertNotEqual(version, OLD)
        call("git", "-C", repo, "update-ref", "refs/heads/main", "v" + OLD + "^{}")
        plugin("marketplace", "add", REPO, "--ref", "main")
        plugin("add", PLUGIN)
        old = installed(OLD)
        old("scope.enable", mode="project", root=str(project))
        owner = old("role.ensure", occupation="测试")["id"]
        mid = old("memory.put", owner=owner, conclusion="retain", source_sid="legacy")["id"]
        old("memory.share", id=mid, readers=["role_billy"])
        hid = old("handoff.create", from_role=owner, to_role="role_billy", task_title="Before",
                  summary="carry over", source_sid="legacy")["handoff"]["id"]
        old("workflow.brief", role=owner, task="QA")
        old("workflow.finish", role=owner, task="QA", sid="legacy", turn="1", outcome="done")

        local = project / ".billy"
        files = [local / "config.json", *(local / "roles").glob("*.md")]
        cards = {f: f.read_bytes() for f in files}
        tables = ("sessions", "turns", "actions", "events", "memories", "handoffs", "memory_grants", "settings")

        def contents(path):
            db = sqlite3.connect(Path(path).as_uri() + "?mode=ro", uri=True)
            try:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
                self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
                return {t: db.execute(f"SELECT {fields[t]} FROM {t}").fetchall() for t in tables}
            finally:
                db.close()

        database = local / "billy.db"
        db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        try:
            fields = {t: ",".join('"' + c[1] + '"' for c in db.execute(f"PRAGMA table_info({t})"))
                      for t in tables}
        finally:
            db.close()
        original = contents(database)
        self.assertTrue(all(original.values()))
        call("git", "-C", repo, "update-ref", "refs/heads/main", head)
        self.assertFalse(plugin("marketplace", "upgrade", MARKET)["errors"])
        new = installed(version)
        self.assertEqual(new("preflight", "--json")["version"], 2)
        snapshot = new("backup", "--json")["path"]
        new("status")
        migrated = new("preflight", "--json")
        self.assertEqual(migrated["version"], 3)
        self.assertEqual(len(migrated["backups"]), 2)
        new("status")
        self.assertEqual(new("preflight", "--json")["backups"], migrated["backups"])
        # Reading a memory increments access_count. Compare raw rows first.
        for path in [database, *migrated["backups"]]:
            rows = contents(path)
            for table in tables:
                self.assertCountEqual(rows[table], original[table], table)
        for f in files:
            self.assertEqual(f.read_bytes(), cards[f])
        self.assertEqual(new("session.show", sid="legacy")["actions"][0]["role_id"], owner)
        self.assertEqual(new("memory.get", id=mid, reader="role_billy")["item"]["conclusion"], "retain")
        self.assertEqual(new("handoff.show", id=hid)["handoff"]["source_sid"], "legacy")
        self.assertFalse(new("task.list")["tasks"])
        self.assertTrue(new("restore", Path(snapshot).name, "--json")["restored"])
        self.assertEqual(new("preflight", "--json")["version"], 2)
        self.assertEqual(contents(database), original)
        plugin("marketplace", "remove", MARKET)
        plugin("marketplace", "add", REPO, "--ref", "v" + OLD)
        plugin("add", PLUGIN)
        restored = installed(OLD)
        self.assertEqual(restored("memory.get", id=mid, reader="role_billy")["item"]["conclusion"], "retain")
        self.assertEqual(restored("handoff.show", id=hid)["handoff"]["source_sid"], "legacy")
        print(f"{OLD} -> {version} ({head[:8]}) -> {OLD}")


if __name__ == "__main__":
    unittest.main()
