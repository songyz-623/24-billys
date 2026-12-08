"""Core v2 tests: unified cross-host team, multi-term memory ranking, supersede/consolidate,
persona boundaries/merge/export/import, and non-destructive v1 migration."""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path

from support import BillyCase, ROOT


class V2CoreTests(BillyCase):
    def run_cli(self, args, *, host=None, extra_env=None):
        env = dict(self.env)
        if host:
            env["BILLY_HOST"] = host
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(ROOT / "billy"), *args],
            text=True, capture_output=True, cwd=self.cwd, env=env,
        )

    def test_cross_host_shares_single_project_team_and_tracks_provenance(self):
        self.assertEqual(self.run_cli(["init", "--split-mode", "ask"], host="antigravity").returncode, 0)
        # Create Designer from Antigravity
        r1 = self.run_cli([
            "--json", "persona", "create", "设计师",
            "--do", "负责UI视觉与交互规范",
            "--dont", "不改后端代码与数据库",
            "--personality", "偏极简克制，重视信息层级",
        ], host="antigravity")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        designer_id = json.loads(r1.stdout)["id"]

        # Record a private memory from Antigravity with conversation ID
        m1 = self.run_cli([
            "--json", "memory", "add", "设计师", "用户偏好浅灰中性配色，反感大面积紫色渐变",
            "--tag", "配色", "--tag", "视觉", "--category", "preference",
            "--portability", "portable", "--importance", "5", "--sid", "agy_conv_001",
        ], host="antigravity")
        self.assertEqual(m1.returncode, 0, m1.stderr)
        mem_id = json.loads(m1.stdout)["id"]

        # Switch to Claude Code and Trae — MUST see the EXACT SAME Designer and memory!
        r2 = self.run_cli(["--json", "persona", "show", "设计师"], host="claude-code")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        card = json.loads(r2.stdout)
        self.assertEqual(card["id"], designer_id)
        self.assertIn("不改后端代码", card["scope_dont"])

        s = self.run_cli(["--json", "memory", "search", "设计师", "登录 配色 渐变"], host="trae")
        self.assertEqual(s.returncode, 0, s.stderr)
        items = json.loads(s.stdout)["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], mem_id)
        self.assertEqual(items[0]["source_host"], "antigravity")
        self.assertEqual(items[0]["source_sid"], "agy_conv_001")

        # RBAC check: Engineer cannot read Designer's private memory under BILLY_READER
        eng = json.loads(self.run_cli(["--json", "persona", "create", "工程师"], host="codex").stdout)["id"]
        denied = self.run_cli(
            ["--json", "memory", "search", eng, "配色"],
            host="codex", extra_env={"BILLY_READER": eng},
        )
        self.assertEqual(denied.returncode, 0)
        self.assertEqual(json.loads(denied.stdout)["items"], [])

        # Share specifically with Engineer -> now visible!
        self.assertEqual(self.run_cli(["memory", "share", mem_id, eng], host="codex").returncode, 0)
        allowed = self.run_cli(
            ["--json", "memory", "search", eng, "配色"],
            host="codex", extra_env={"BILLY_READER": eng},
        )
        self.assertEqual(len(json.loads(allowed.stdout)["items"]), 1)

    def test_memory_supersede_and_consolidate(self):
        self.enable()
        eng = self.role("工程师")
        m_old = self.call("memory.put", owner=eng, conclusion="API 统一走 REST 风格", tags=["api"], importance=4)["id"]
        m_new = self.call("memory.put", owner=eng, conclusion="API 全面迁移至 GraphQL", tags=["api"], importance=5, supersedes=m_old)["id"]

        # Active search returns ONLY new memory, not superseded old one
        res = self.call("memory.search", reader=eng, query="API")
        ids = [x["id"] for x in res["items"]]
        self.assertIn(m_new, ids)
        self.assertNotIn(m_old, ids)

        # History still records superseded_by chain
        hist = self.call("memory.history", id=m_old)
        self.assertEqual(hist["status"], "superseded")
        self.assertEqual(hist["superseded_by"], m_new)

        # Consolidate two fragmented notes into one crisp pattern
        f1 = self.call("memory.put", owner=eng, conclusion="单测要加 --runInBand", tags=["test"], importance=2)["id"]
        f2 = self.call("memory.put", owner=eng, conclusion="测试前清理 .cache 目录", tags=["test"], importance=2)["id"]
        cons = self.call(
            "memory.consolidate", owner=eng, replace_ids=[f1, f2],
            summary_conclusion="运行单测前清理 .cache 并使用 --runInBand", importance=4,
        )
        self.assertEqual(set(cons["superseded_ids"]), {f1, f2})
        active_ids = [x["id"] for x in self.call("memory.list", reader=eng)["items"]]
        self.assertIn(cons["new_id"], active_ids)
        self.assertNotIn(f1, active_ids)
        self.assertNotIn(f2, active_ids)

    def test_persona_merge_and_cross_project_export_import(self):
        self.enable()
        fe = self.call("role.ensure", occupation="前端", scope_do="写组件", abilities=["React布局"])["id"]
        des = self.call("role.ensure", occupation="设计师", scope_do="视觉设计", abilities=["色板设计"])["id"]
        m_priv = self.call(
            "memory.put", owner=fe, conclusion="按钮最小点击热区 44px",
            portability="portable", category="preference", importance=5,
        )["id"]
        m_proj = self.call(
            "memory.put", owner=des, conclusion="本项目品牌主色为 #1E293B",
            portability="project", category="fact", importance=4,
        )["id"]

        # Merge 前端 into 设计师
        merged = self.call("role.merge", source=fe, target=des)
        self.assertTrue(merged["merged"])
        self.assertEqual(merged["moved_memories"], 1)
        # Source role is gone; Designer now owns the migrated memory and ability
        self.assertIn("error", self.call("role.show", id=fe))
        des_card = self.call("role.show", id=des)
        self.assertIn("React布局", des_card["abilities"])
        des_mems = [x["id"] for x in self.call("memory.list", reader=des)["items"]]
        self.assertIn(m_priv, des_mems)
        self.assertIn(m_proj, des_mems)

        # Export Designer to global library (ONLY portable memories exported!)
        exp = self.call("role.export", id=des)
        self.assertTrue(exp["exported"])
        self.assertEqual(exp["portable_memory_count"], 1)

        # Import Designer into a brand-new Project B
        proj_b = self.temp / "project_B"
        proj_b.mkdir()
        self.cwd = proj_b
        self.enable()
        imp = self.call("role.import", source="设计师")
        self.assertTrue(imp["imported"])
        self.assertEqual(imp["imported_memories"], 1)
        b_mems = self.call("memory.list", reader=imp["role"]["id"])["items"]
        self.assertEqual(len(b_mems), 1)
        self.assertIn("44px", b_mems[0]["conclusion"])

    def test_v1_non_destructive_migration(self):
        # Construct realistic v1 layout with both codex and claude-code silos
        v1_codex = self.cwd / ".billy/skills/24-billys"
        v1_claude = self.cwd / ".billy/hosts/claude-code/skills/24-billys"
        for host_dir, role_id, role_name, mem_id, mem_text in (
            (v1_codex, "role_11111111111111111111111111111111", "设计师", "mem_aaa", "旧版设计师记忆"),
            (v1_claude, "role_22222222222222222222222222222222", "后端", "mem_bbb", "旧版Claude后端记忆"),
        ):
            (host_dir / "roles").mkdir(parents=True)
            (host_dir / "roles" / f"{role_name}.md").write_text(
                f"---\nid: {role_id}\nname: {role_name}\nstatus: active\n---\n\n# {role_name}\n\n## 背景\nv1迁移\n\n## 能力\n- 测试能力\n\n## 专业技能\n\n## 性格\n稳重\n\n## 记忆索引\n私有空间：{role_id}\n",
                encoding="utf8",
            )
            db = sqlite3.connect(host_dir / "memory.sqlite3")
            db.executescript("""
                CREATE TABLE memories(id TEXT PRIMARY KEY, project TEXT, owner TEXT, conclusion TEXT, conditions TEXT, tags TEXT, visibility TEXT, nonce TEXT);
                CREATE TABLE decisions(memory_id TEXT PRIMARY KEY);
                CREATE TABLE trait_sources(trait_key TEXT, memory_id TEXT);
                CREATE TABLE memory_grants(memory_id TEXT, reader TEXT);
                CREATE TABLE sessions(ident INTEGER PRIMARY KEY, project TEXT, sid TEXT);
                CREATE TABLE turns(ident INTEGER PRIMARY KEY, session INTEGER, turn TEXT, state TEXT, position INTEGER, topic TEXT, outcome TEXT);
                CREATE TABLE actions(turn INTEGER, role_id TEXT, action TEXT, result TEXT, basis TEXT);
                CREATE TABLE links(turn INTEGER, memory_id TEXT, kind TEXT);
                CREATE TABLE growth(session INTEGER, role_id TEXT, kind TEXT, ability_key TEXT);
            """)
            db.execute(
                "INSERT INTO memories VALUES(?,?,?,?,?,?,?,?)",
                (mem_id, str(self.cwd), role_id, mem_text, "", '["旧记忆"]', "private", "k1"),
            )
            db.commit()
            db.close()

        res = self.enable()
        self.assertTrue(res["v1_migration"]["migrated"])
        self.assertEqual(res["v1_migration"]["imported_roles"], 2)
        self.assertEqual(res["v1_migration"]["imported_memories"], 2)

        # Verify both roles and both memories exist in unified v2 DB
        m_des = self.call("memory.search", reader="设计师", query="设计师记忆")["items"]
        m_be = self.call("memory.search", reader="后端", query="后端记忆")["items"]
        self.assertEqual(len(m_des), 1)
        self.assertEqual(len(m_be), 1)
        self.assertEqual(m_des[0]["source_host"], "codex")
        self.assertEqual(m_be[0]["source_host"], "claude-code")
        # Non-destructive: old v1 files are untouched
        self.assertTrue((v1_codex / "memory.sqlite3").exists())

    def test_persona_create_never_leaves_empty_background_or_abilities(self):
        self.assertEqual(self.run_cli(["init"]).returncode, 0)
        # Case 1: Only --do provided (simulating an agent omitting --background and --ability)
        r1 = self.run_cli([
            "--json", "persona", "create", "设计师",
            "--do", "梳理信息架构与交互流程、规划界面布局、产出可交互原型",
            "--dont", "不改后端接口",
        ])
        self.assertEqual(r1.returncode, 0, r1.stderr)
        c1 = json.loads(r1.stdout)
        self.assertTrue(c1["background"].strip())
        self.assertIn("梳理信息架构与交互流程", c1["abilities"])
        self.assertGreaterEqual(len(c1["abilities"]), 2)

        # Case 2: Bare occupation name only
        r2 = self.run_cli(["--json", "persona", "create", "销售"])
        self.assertEqual(r2.returncode, 0, r2.stderr)
        c2 = json.loads(r2.stdout)
        self.assertTrue(c2["background"].strip())
        self.assertTrue(c2["abilities"])


if __name__ == "__main__":
    unittest.main()
