"""Migration and identity regressions. All host data, projects and HOME are synthetic."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
from unittest.mock import patch

from support import BillyCase, PLUGIN

sys.path.insert(0, str(PLUGIN / 'scripts'))
import scope
import sessions
import session_viewer
import store


class Storage(BillyCase):
    def setUp(self):
        super().setUp()
        self.env.update(USERPROFILE=str(self.temp), BILLY_CODEX_RPC_DISABLE="1", PYTHONUTF8="1",
                        BILLY_CLAUDE_DIR=str(self.temp / "claude"), BILLY_CODEX_DIR=str(self.temp / "codex"))
        for ids, markers in scope.HOST_ENV.values():
            for key in ids + markers:
                self.env.pop(key, None)
        env = patch.dict(os.environ, self.env, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.ctx = scope.enable(root=self.cwd)

    def test_no_splicing_host_and_id(self):
        with patch.dict(os.environ, CLAUDECODE="1", CODEX_THREAD_ID="cx"):
            self.assertEqual((scope.detect_host(), scope.detect_sid()), ("cli", ""))
            self.assertEqual(scope.detect_sid("claude-code"), "")
            self.assertEqual(scope.detect_sid("codex"), "cx")
            with patch.dict(os.environ, BILLY_SID="orphan"):
                self.assertEqual(scope.detect_sid(), "")
            with patch.dict(os.environ, BILLY_HOST="claude-code", CLAUDE_SESSION_ID="cc"):
                self.assertEqual(scope.detect_sid(), "cc")
                with patch.dict(os.environ, BILLY_SID="pinned"):
                    self.assertEqual(scope.detect_sid("codex"), "cx")
                    self.assertEqual(scope.detect_sid(), "pinned")
        with patch.dict(os.environ, GEMINI_SESSION_ID="g"):
            self.assertEqual((scope.detect_host(), scope.detect_sid()), ("gemini", "g"))

    def test_host_collision_parent_and_pages(self):
        ctx = self.ctx
        with store.database(ctx.directory) as db:
            for host in ("claude-code", "codex"):
                sessions.record(ctx, db, "same", "one", {"topic": host}, host=host)
            detail = session_viewer.session_detail(ctx, db, "same", host="codex", include_transcript=False)
            self.assertEqual([r["topic"] for r in detail["turns"]], ["codex"])
            with self.assertRaisesRegex(scope.Error, "ambiguous_session"):
                sessions.show(ctx, db, "same")
            with self.assertRaisesRegex(scope.Error, "ambiguous_session"):
                sessions.skip(ctx, db, "same", "two")
            with self.assertRaisesRegex(scope.Error, "not_found"):
                sessions.show(ctx, db, "same", host="gemini")
            with self.assertRaisesRegex(scope.Error, "not_found"):
                session_viewer.session_detail(ctx, db, "same", host="gemini")
            for i in range(25):
                sessions.seen(ctx, db, f"s{i}", host="codex", parent_sid="same")
            page = sessions.list_sessions(ctx, db, host="codex", offset=20, limit=20)
            self.assertEqual((page["total"], len(page["sessions"])), (26, 6))
            detail = session_viewer.session_detail(ctx, db, "same", host="codex", subagent="s1",
                                                   include_transcript=False)
            self.assertEqual((detail["sid"], detail["parent_sid"], detail["turns"]), ("s1", "same", []))
            with self.assertRaises(scope.Error):
                session_viewer.session_detail(ctx, db, "same", host="codex", reader="unknown")

    def test_mismatched_transcript_and_child_without_billy_data(self):
        ctx = self.ctx
        root = self.temp / "logs"
        os.environ["BILLY_CODEX_DIR"] = str(root)
        folder = root / "sessions"
        folder.mkdir(parents=True)

        def write(name, sid, cwd, parent=""):
            payload = {"id": sid, "cwd": str(cwd)}
            if parent:
                payload["source"] = {"subagent": {"thread_spawn": {"parent_thread_id": parent}}}
            (folder / name).write_text(json.dumps({"type": "session_meta", "payload": payload}) + "\n")

        with store.database(ctx.directory) as db:
            sessions.record(ctx, db, "same", "one", {"topic": "parent"}, host="codex")
            sessions.seen(ctx, db, "same", host="claude-code")
            write("rollout-same2.jsonl", "same2", self.cwd)
            write("rollout-same.jsonl", "same", self.temp)
            def detail(**kw):
                return session_viewer.session_detail(ctx, db, "same", **kw)
            self.assertEqual(detail(host="codex")["transcript"]["status"], "unavailable")
            write("rollout-same.jsonl", "same", self.cwd)
            self.assertEqual(detail(host="claude-code")["transcript"]["status"], "unavailable")
            write("rollout-child.jsonl", "child", self.cwd, "same")
            write("rollout-foreign.jsonl", "foreign", self.temp, "same")
            child = detail(host="codex", subagent="child")
            self.assertEqual([s["id"] for s in child["subagents"]], ["child"])
            self.assertEqual((child["turns"], child["has_records"], child["sid"]), ([], False, "child"))
            sessions.skip(ctx, db, "child", "1", host="codex")
            with patch.object(session_viewer, "_parse_codex_jsonl") as parse:
                hidden = detail(host="codex", subagent="child")
                parse.assert_not_called()
                self.assertEqual(hidden["transcript"]["status"], "unavailable")

    def test_migration_restore_move_and_fork(self):
        ctx = self.ctx
        source = sqlite3.connect(ctx.db_path)
        self.addCleanup(source.close)
        source.executescript("PRAGMA journal_mode=WAL; PRAGMA user_version=2;" + store.V2_SCHEMA)
        source.execute("INSERT INTO sessions(project,host,sid) VALUES(?, 'codex', 'A')", (ctx.project,))
        source.execute("""INSERT INTO memories(id,project,owner,conclusion,nonce,visibility)
                          VALUES('old',?,'alice','test','n','shared')""", (ctx.project,))
        source.execute("INSERT INTO memory_grants VALUES('old','bob')")
        source.commit()
        self.assertTrue(store.preflight(ctx)["needs_migration"])
        with store.database(ctx.directory) as db:
            original_id = store.project_id(ctx, db)
            self.assertEqual(db.execute("SELECT reader FROM memory_grants").fetchone()[0], "bob")
            self.assertEqual(db.execute("SELECT count(*) FROM tasks").fetchone()[0], 0)
        source.close()
        with store.database(ctx.directory) as db:
            self.assertEqual(store.project_id(ctx, db), original_id)
        copies = store.preflight(ctx)["backups"]
        self.assertEqual(len(copies), 1)
        self.assertEqual(store.restore(ctx, copies[0])["version"], 2)
        self.assertEqual(store.preflight(ctx)["version"], 2)
        with store.database(ctx.directory) as db:
            restored_id = store.project_id(ctx, db)
            self.assertEqual(sessions.show(ctx, db, "A")["host"], "codex")
        self.cwd.rename(self.temp / "moved")
        moved = scope.resolve(self.temp / "moved")
        with store.database(moved.directory) as db:
            self.assertEqual(store.project_id(moved, db), restored_id)
            self.assertEqual(db.execute("SELECT project FROM memories").fetchone()[0], moved.project)
        clone = scope.resolve(shutil.copytree(self.temp / "moved", self.temp / "clone"))
        with store.database(clone.directory) as db:
            self.assertNotEqual(store.project_id(clone, db), restored_id)
            self.assertEqual(sessions.show(clone, db, "A")["host"], "codex")
            self.assertEqual(db.execute("SELECT forked_from FROM projects").fetchone()[0], restored_id)

    def test_future_database_and_foreign_restore_rejected(self):
        ctx = self.ctx
        db = sqlite3.connect(ctx.db_path)
        db.execute("PRAGMA user_version=9999")
        db.close()
        with self.assertRaisesRegex(scope.Error, "unsupported_database_version"), store.database(ctx.directory):
            self.fail("A newer database must not be opened")
        self.assertFalse(store.preflight(ctx)["supported"])
        with self.assertRaises(scope.Error):
            store.restore(ctx, self.temp / "other.db")

    def test_failed_upgrade_keeps_original_schema_and_records(self):
        ctx = self.ctx
        db = sqlite3.connect(ctx.db_path)
        db.executescript("PRAGMA user_version=2;" + store.V2_SCHEMA)
        db.execute("INSERT INTO sessions(project,host,sid) VALUES(?, 'codex', 'pending')", (ctx.project,))
        db.commit()
        db.close()
        with patch.object(store, "_reconcile", side_effect=RuntimeError("interrupted")):
            with self.assertRaisesRegex(RuntimeError, "interrupted"), store.database(ctx.directory):
                self.fail("migration should fail before yielding")
        db = sqlite3.connect(ctx.db_path)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(db.execute("SELECT sid FROM sessions").fetchone()[0], "pending")
        self.assertFalse(db.execute("SELECT name FROM sqlite_master WHERE name='projects'").fetchone())
        self.assertNotIn("source", {r[1] for r in db.execute("PRAGMA table_info(sessions)")})

    def test_read_permissions_and_paging(self):
        import roles
        ctx = self.ctx
        roles.master(ctx)
        with store.database(ctx.directory) as db:
            sessions.seen(ctx, db, "child", host="codex", parent_sid="parent")
            for host in ("codex", "claude-code"):
                db.executemany("""INSERT INTO memories
                    (id,project,owner,conclusion,nonce,source_host,source_sid,visibility)
                    VALUES(?,?,'other',?,?,?,'child',?)""",
                    [(host + str(i), ctx.project, str(i), host + str(i), host,
                      "private" if i == 1 else "public") for i in range(104)])
                db.executemany("""INSERT INTO handoffs
                    (project,from_role,to_role,task_title,summary,source_host,source_sid,created_at)
                    VALUES(?,'other','role_billy','Design','ok',?,'child','')""",
                    [(ctx.project, host)] * 45)
            detail = session_viewer.session_detail(ctx, db, "parent", host="codex", subagent="child",
                                                   reader="role_billy", offset=40, limit=10,
                                                   include_transcript=False)
            self.assertEqual((detail["totals"]["memories"], detail["isolated_memories"]), (103, 1))
            self.assertEqual((detail["totals"]["handoffs"], len(detail["handoffs"])), (45, 5))
            self.assertEqual(len(detail["memories"]), 10)
            for item in detail["memories"] + detail["handoffs"]:
                self.assertEqual(item["source_host"], "codex")
            self.assertEqual(sessions.list_sessions(ctx, db, query="Design")["total"], 1)

    def test_global_projects_have_distinct_identity_after_restore(self):
        left = scope.global_scope(str(self.cwd))
        right = scope.global_scope(str(self.temp / "right"))
        with store.database(left.directory, project=left.project) as db:
            left_id = store.project_id(left, db)
            sessions.seen(left, db, "same", host="codex")
        with store.database(right.directory, project=right.project) as db:
            right_id = store.project_id(right, db)
            self.assertNotEqual(right_id, left_id)
            self.assertEqual(sessions.list_sessions(right, db)["total"], 0)
        snap = store.backup(left)
        with store.database(right.directory, project=right.project) as db:
            sessions.seen(right, db, "same", host="codex")
        receipt = store.restore(left, snap["path"])
        self.assertTrue(Path(receipt["previous_backup"]).is_file())
        with store.database(right.directory, project=right.project) as db:
            self.assertEqual(store.project_id(left, db), left_id)
            self.assertEqual(store.project_id(right, db), right_id)
            self.assertEqual(sessions.list_sessions(right, db)["total"], 0)
            self.assertEqual(sessions.list_sessions(left, db)["total"], 1)

    def test_turn_replay_per_participant_and_explicit_execution(self):
        import roles
        ctx = self.ctx
        roles.master(ctx)
        with store.database(ctx.directory) as db:
            rid = sessions.ensure_role(ctx, db, occupation="测试")["id"]
            def report(role, result="passed", execution_id=""):
                action = dict(role_id=role, action="test", result=result, basis="observed")
                return sessions.record(ctx, db, "shared", "turn-1", dict(actions=[action]),
                                       host="codex", execution_id=execution_id)["applied"]
            self.assertTrue(report(rid))
            self.assertFalse(report(rid))
            self.assertTrue(report("role_billy"))
            self.assertTrue(report(rid, execution_id="repeat"))
            with self.assertRaisesRegex(scope.Error, "conflicting_replay"):
                report(rid, "failed", execution_id="repeat")
            actions = sessions.show(ctx, db, "shared", host="codex")["actions"]
            self.assertEqual([a["role_id"] for a in actions], [rid, "role_billy", rid])

    def test_gemini_requires_full_native_id_and_project(self):
        ctx = self.ctx
        root = self.temp / "gemini"
        folder = root / "proj/chats"
        folder.mkdir(parents=True)
        os.environ["BILLY_GEMINI_DIR"] = str(root)
        log = folder / "session-abc.json"
        with store.database(ctx.directory) as db:
            sessions.seen(ctx, db, "abc", host="gemini")
            for sid, cwd, expected in (("abc-extra", self.cwd, "unavailable"),
                                       ("abc", self.temp, "unavailable"),
                                       ("abc", self.cwd, "available")):
                log.write_text(json.dumps({"sessionId": sid, "cwd": str(cwd),
                    "messages": [{"role": "user", "text": "test"}]}))
                actual = session_viewer.session_detail(ctx, db, "abc", host="gemini")
                self.assertEqual(actual["transcript"]["status"], expected)

    def test_hook_identity_on_both_hosts(self):
        from support import HOOKS
        for directory, host in ((".claude", "claude-code"), (".codex", "codex")):
            event = {"hook_event_name": "UserPromptSubmit", "session_id": "child",
                     "parent_session_id": "root", "turn_id": "t1", "cwd": str(self.cwd),
                     "transcript_path": str(self.temp / directory / "session.jsonl")}
            raw = self.process(HOOKS / "observe.py", [], event)
            context = json.loads(raw.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertEqual(json.loads(context.splitlines()[-1])["host"], host)
            event["hook_event_name"] = "Stop"
            self.assertEqual(json.loads(self.process(HOOKS / "observe.py", [], event).stdout), {})
            with store.database(self.ctx.directory) as db:
                rec = sessions.show(self.ctx, db, "child", host=host)
                self.assertEqual((rec["parent_sid"], rec["source"]), ("root", "hook"))
                self.assertEqual(rec["turns"][0]["turn"], "t1")
                self.assertEqual(rec["turns"][0]["state"], "pending")

    def test_init_gitignore_preserves_user_rules(self):
        path = self.ctx.directory / ".gitignore"
        self.assertIn(b"billy.db", path.read_bytes().splitlines())
        path.write_bytes(b"mine/\r\nmore")
        scope.enable(root=self.cwd)
        first = path.read_bytes()
        self.assertTrue(first.startswith(b"mine/\r\nmore\r\n"))
        self.assertIn(b"/backups/\r\n", first)
        scope.enable(root=self.cwd)
        self.assertEqual(first, path.read_bytes())

    def test_no_new_parent_on_skip_and_no_cycles(self):
        ctx = self.ctx
        with store.database(ctx.directory) as db:
            sessions.skip(ctx, db, "skipped", "turn", host="codex")
            receipt = sessions.record(ctx, db, "skipped", "turn", {"topic": "discard"},
                                      host="codex", parent_sid="discard")
            self.assertFalse(receipt["applied"])
            self.assertEqual(sessions.list_sessions(ctx, db)["total"], 1)
            self.assertEqual(sessions.show(ctx, db, "skipped")["parent_sid"], "")
            sessions.seen(ctx, db, "B", host="codex", parent_sid="A")
            sessions.seen(ctx, db, "C", host="codex", parent_sid="B")
            with self.assertRaisesRegex(scope.Error, "invalid_session_parent"):
                sessions.seen(ctx, db, "A", host="codex", parent_sid="C")
            with self.assertRaisesRegex(scope.Error, "conflicting_session_parent"):
                sessions.seen(ctx, db, "B", host="codex", parent_sid="D")
            self.assertFalse(db.execute("SELECT 1 FROM sessions WHERE sid='D'").fetchone())
