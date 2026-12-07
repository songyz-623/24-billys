import json
import os

from support import BillyCase


class HostScoping(BillyCase):
    def test_existing_codex_project_and_same_role_and_turn_on_each_host(self):
        self.env.pop("BILLY_HOST", None)
        original = self.cwd / ".billy/skills/24-billys"
        self.assertEqual(self.enable()["skill_dir"], str(original))
        codex_role = self.role("测试")
        self.call("session.record", sid="one", turn="1", report={"outcome": "Codex 原有记录"})
        legacy = original.with_name("billy")
        original.rename(legacy)

        for host in ("claude-code", "opencode", "gemini"):
            with self.subTest(host=host):
                self.env["BILLY_HOST"] = host
                self.assertEqual(self.call("status"), {"error": "scope_disabled"})
                directory = self.cwd / ".billy/hosts" / host / "skills/24-billys"
                self.assertEqual(self.enable()["skill_dir"], str(directory))
                self.assertEqual([r["name"] for r in self.call("role.list")["roles"]], ["比利"])
                self.assertEqual(self.call("session.show", sid="one"), {"error": "not_found"})
                self.assertNotEqual(self.role("测试"), codex_role)
                self.call("session.record", sid="one", turn="1", report={"outcome": host})
                self.assertEqual(self.call("session.show", sid="one")["outcome"], host)
                self.assertTrue((directory / "memory.sqlite3").is_file())
                self.assertTrue(legacy.is_dir())

        self.env["BILLY_HOST"] = "codex"
        self.assertEqual(self.call("status")["skill_dir"], str(original))
        self.assertEqual(self.call("role.show", id=codex_role)["name"], "测试")
        self.assertEqual(self.call("session.show", sid="one")["outcome"], "Codex 原有记录")
        self.assertFalse(legacy.exists())

    def test_global_roles_and_sessions_belong_to_the_enabling_host(self):
        for host in ("claude-code", "codex"):
            self.env["BILLY_HOST"] = host
            self.assertEqual(self.call("status"), {"error": "scope_disabled"})
            directory = self.temp / "data" / host / "skills/24-billys"
            self.assertEqual(self.enable("global")["skill_dir"], str(directory))
            self.assertEqual(self.call("role.list")["active_count"], 1)
            self.assertTrue(self.call("role.ensure", name="销售")["created"])
            self.assertTrue(self.call("session.record", sid="S", turn="T",
                                      report={"outcome": host})["applied"])
        self.env["BILLY_HOST"] = "claude-code"
        self.assertEqual(self.call("session.show", sid="S")["outcome"], "claude-code")

    def test_project_promotion_targets_only_the_current_hosts_global_library(self):
        self.env["BILLY_HOST"] = "codex"
        self.enable("global")
        self.env["BILLY_HOST"] = "opencode"
        self.enable("global")
        self.enable()
        memory = self.call("memory.put", owner="role_billy", key="quote", conclusion="复核报价")
        promoted = self.call("memory.promote", id=memory["id"], role_name="销售", general_method="复核总价")
        self.cwd = self.temp / "another project"
        self.cwd.mkdir()
        query = dict(id=promoted["id"], reader=promoted["role_id"])
        self.assertEqual(self.call("memory.get", **query)["item"]["conclusion"], "复核总价")
        self.env["BILLY_HOST"] = "codex"
        self.assertEqual(self.call("memory.get", **query), {"error": "not_found"})
        self.assertEqual([r["name"] for r in self.call("role.list")["roles"]], ["比利"])

    def test_non_codex_history_never_starts_codex(self):
        binary = self.temp / "codex"
        binary.write_text('#!/bin/sh\necho started >> "$HOME/codex-invocations"\n')
        binary.chmod(0o700)
        self.env["PATH"] = str(self.temp) + os.pathsep + self.env["PATH"]
        self.env["BILLY_HOST"] = "opencode"
        self.enable()
        self.call("session.seen", sid="known-on-both")
        self.assertEqual(self.call("history.list", root=str(self.cwd)),
                         {"state": "unavailable", "sessions": [], "next_cursor": None})
        self.assertEqual(self.call("history.source", sid="known-on-both"),
                         {"state": "unavailable", "excerpt": [], "next_cursor": None})
        self.assertFalse((self.temp / "codex-invocations").exists())

    def test_codex_hook_binds_to_codex_under_a_different_shell_host(self):
        event = dict(hook_event_name="UserPromptSubmit", cwd=str(self.cwd), session_id="S", turn_id="T")
        self.env["BILLY_HOST"] = "gemini"
        self.enable()
        hook = self.plugin / "hooks/observe.py"
        self.assertEqual(json.loads(self.process(hook, [], event).stdout), {})
        self.env["BILLY_HOST"] = "codex"
        codex_dir = self.enable()["skill_dir"]
        self.env["BILLY_HOST"] = "gemini"
        context = json.loads(self.process(hook, [], event).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(codex_dir, context)
        self.assertIn("BILLY_HOST=codex", context)
        self.assertFalse(self.call("status")["events_seen"])
        self.assertEqual(self.call("session.show", sid="S"), {"error": "not_found"})
        self.env["BILLY_HOST"] = "codex"
        self.assertTrue(self.call("status")["events_seen"])
        self.assertEqual(self.call("session.show", sid="S")["turns"][0]["state"], "pending")

    def test_invalid_host_cannot_select_a_path_or_fall_back_to_codex(self):
        for host in ("", "../codex", "/tmp", "claude/code", "Codex", "."):
            with self.subTest(host=host):
                self.env["BILLY_HOST"] = host
                self.assertEqual(self.enable(), {"error": "invalid_host"})
        self.assertFalse((self.temp / "data").exists())
        self.assertFalse((self.cwd / ".billy").exists())
