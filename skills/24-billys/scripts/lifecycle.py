"""Crash recovery, safe deletion, persona fusion (merge), memory promotion, and non-destructive v1 migration."""
from __future__ import annotations

import hashlib
import re
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import memory
import role_skills
import roles
import scope
import sessions
import skill_cards
import store


def recover(ctx: scope.Scope, db) -> None:
    learning = db.execute("SELECT role_id, ability FROM pending_learning ORDER BY rowid").fetchall()
    for rid, ability in learning:
        roles.learn(ctx, rid, ability)
        db.execute("DELETE FROM pending_learning WHERE role_id=? AND ability=?", (rid, ability))
    if learning:
        db.commit()
    pending = db.execute("SELECT kind, target FROM file_cleanup").fetchall()
    if not pending:
        return
    for kind, target in pending:
        if kind == "role":
            role_skills.delete_trials(ctx, target)
        for card in roles.cards(ctx):
            path = Path(card["path"])
            if kind == "role" and card["id"] == target:
                path.unlink(missing_ok=True)
            elif kind == "trait":
                roles.remove_trait(card, target)
            elif kind == "pin" and target in card["memory_index"]:
                raw = path.read_text(encoding="utf8")
                marker = re.search(r"(?m)^## 记忆索引\s*?\n", raw)
                if marker:
                    start = marker.end()
                    end = raw.find("\n## ", start)
                    end = len(raw) if end < 0 else end
                    cleaned = raw[start:end].replace(target, "（经验已删除）")
                    scope.atomic(path, raw[:start] + cleaned + raw[end:])
        db.execute("DELETE FROM file_cleanup WHERE kind=? AND target=?", (kind, target))
    db.commit()


def remove_memory(db, id: str) -> None:
    old = db.execute("SELECT rowid FROM memories WHERE id=?", (id,)).fetchone()
    if old:
        traits = [r[0] for r in db.execute("SELECT trait_key FROM trait_sources WHERE memory_id=?", (id,))]
        db.execute("UPDATE memories SET superseded_by=NULL WHERE superseded_by=?", (id,))
        db.execute("DELETE FROM memories WHERE id=?", (id,))
        for key in traits:
            if not db.execute("SELECT 1 FROM trait_sources WHERE trait_key=?", (key,)).fetchone():
                db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('trait', ?)", (key,))
        store.reindex(db, id, old[0])
        db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('pin', ?)", (id,))


def forget(ctx: scope.Scope, db, id: str) -> dict:
    memory.managed(ctx, db, id)
    remove_memory(db, id)
    db.commit()
    recover(ctx, db)
    return {"deleted": True, "id": id}


def preview(ctx: scope.Scope, db, id: str) -> dict:
    card = roles.show(ctx, id)
    role_id = card["id"]
    if role_id == roles.MASTER:
        raise scope.Error("main_role")
    rows = list(db.execute("SELECT id, visibility FROM memories WHERE owner=? ORDER BY rowid", (role_id,)))
    return {
        "id": role_id,
        "name": card["name"],
        "private_count": sum(r["visibility"] == "private" for r in rows),
        "shared_ids": [r["id"] for r in rows if r["visibility"] != "private"],
    }


def delete(ctx: scope.Scope, db, id: str, keep_shared: list[str] = ()) -> dict:
    impact = preview(ctx, db, id)
    role_id = impact["id"]
    if db.execute("SELECT 1 FROM tasks WHERE role_id=? AND status NOT IN ('delivered','cancelled')",(role_id,)).fetchone():
        raise scope.Error("reassign_active_tasks_first")
    keep_list = list(keep_shared)
    if not set(keep_list).issubset(impact["shared_ids"]):
        raise scope.Error("invalid_shared_selection")
    for row in db.execute("SELECT id FROM memories WHERE owner=?", (role_id,)).fetchall():
        mid = row["id"]
        if mid in keep_list:
            db.execute("UPDATE memories SET owner=?, nonce=? WHERE id=?", (roles.MASTER, "retained:" + mid, mid))
        else:
            remove_memory(db, mid)
    db.execute("DELETE FROM memory_grants WHERE reader=?", (role_id,))
    if memory._meta_exists(db):
        db.execute("DELETE FROM memory_events_v1 WHERE reader=?", (role_id,))
    db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('role', ?)", (role_id,))
    sessions.log_event(ctx, db, "delete", role_id, {"name": impact["name"], "kept_shared": len(keep_list)})
    db.commit()
    recover(ctx, db)
    return {"deleted": True, "id": role_id}


def merge(ctx: scope.Scope, db, source: str, target: str) -> dict:
    """Fuse two overlapping personas: migrate abilities, triggers, skills, memories, grants, handoffs, and history."""
    src_card = roles.show(ctx, source)
    dst_card = roles.show(ctx, target)
    src_id, dst_id = src_card["id"], dst_card["id"]
    if src_id == roles.MASTER:
        raise scope.Error("main_role")
    if src_id == dst_id:
        raise scope.Error("cannot_merge_same_role")

    # 1. Merge abilities, triggers, and skills into target card
    for ab in src_card["abilities"]:
        roles.learn(ctx, dst_id, ab)
    merged_triggers = list(dict.fromkeys(dst_card["triggers"] + src_card["triggers"]))
    roles.edit(ctx, dst_id, triggers=merged_triggers)
    for binding in src_card["skills"]:
        skill_cards.attach(ctx, roles.show(ctx, dst_id), binding)

    # 2. Reassign memories cleanly (avoiding nonce conflicts)
    moved_memories = 0
    for row in db.execute("SELECT id, nonce, project FROM memories WHERE owner=?", (src_id,)).fetchall():
        new_nonce = row["nonce"]
        conflict = db.execute(
            "SELECT 1 FROM memories WHERE project=? AND owner=? AND nonce=?",
            (row["project"], dst_id, new_nonce),
        ).fetchone()
        if conflict:
            new_nonce = f"merged:{src_id}:{row['id']}"
        db.execute("UPDATE memories SET owner=?, nonce=?, updated_at=? WHERE id=?",
                   (dst_id, new_nonce, scope.now_iso(), row["id"]))
        moved_memories += 1

    # 3. Transfer grants, handoffs, actions, growth
    for row in db.execute("SELECT memory_id FROM memory_grants WHERE reader=?", (src_id,)).fetchall():
        db.execute("INSERT OR IGNORE INTO memory_grants VALUES(?, ?)", (row["memory_id"], dst_id))
    db.execute("DELETE FROM memory_grants WHERE reader=?", (src_id,))
    if memory._meta_exists(db):
        db.execute("UPDATE OR IGNORE memory_events_v1 SET reader=? WHERE reader=?", (dst_id, src_id))
        db.execute("DELETE FROM memory_events_v1 WHERE reader=?", (src_id,))
    db.execute("UPDATE handoffs SET from_role=? WHERE from_role=?", (dst_id, src_id))
    db.execute("UPDATE handoffs SET to_role=? WHERE to_role=?", (dst_id, src_id))
    db.execute("UPDATE tasks SET role_id=? WHERE role_id=?", (dst_id,src_id))
    db.execute("UPDATE executions SET role_id=? WHERE role_id=?", (dst_id,src_id))
    db.execute("UPDATE actions SET role_id=? WHERE role_id=?", (dst_id, src_id))
    for row in db.execute("SELECT session, kind, ability_key FROM growth WHERE role_id=?", (src_id,)).fetchall():
        db.execute("INSERT OR IGNORE INTO growth VALUES(?, ?, ?, ?)",
                   (row["session"], dst_id, row["kind"], row["ability_key"]))
    db.execute("DELETE FROM growth WHERE role_id=?", (src_id,))

    # 4. Schedule source card deletion
    db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('role', ?)", (src_id,))
    sessions.log_event(ctx, db, "merge", dst_id, {
        "source_id": src_id, "source_name": src_card["name"],
        "target_name": dst_card["name"], "moved_memories": moved_memories,
    })
    db.commit()
    recover(ctx, db)
    return {
        "merged": True,
        "source_id": src_id,
        "target_id": dst_id,
        "target_name": dst_card["name"],
        "moved_memories": moved_memories,
    }


def promote(ctx: scope.Scope, db, id: str, general_method: str, role_name: str) -> dict:
    memory.managed(ctx, db, id)
    dest = scope.global_scope("*")
    key = hashlib.sha256((id + "\0" + general_method).encode("utf8")).hexdigest()

    def save(connection):
        role = roles.ensure(dest, occupation=role_name)
        mid = memory.put(
            dest, connection, role["id"], general_method, key,
            visibility="public", portability="portable", importance=4,
        )["id"]
        return {"id": mid, "role_id": role["id"]}

    if dest.directory == ctx.directory:
        return save(db)
    with scope.locked(dest.directory):
        scope.materialize(dest)
        roles.master(dest)
        with store.database(dest.directory) as connection:
            recover(dest, connection)
            return save(connection)


def _discover_v1_dirs(project_root: Path) -> list[tuple[str, Path]]:
    found = []
    billy_dir = project_root / ".billy"
    for candidate in (billy_dir / "skills" / "24-billys", billy_dir / "skills" / "billy"):
        if (candidate / "memory.sqlite3").is_file() or (candidate / "roles").is_dir():
            found.append(("codex", candidate))
            break
    hosts_dir = billy_dir / "hosts"
    if hosts_dir.is_dir():
        for host_dir in sorted(hosts_dir.iterdir()):
            if not host_dir.is_dir():
                continue
            for candidate in (host_dir / "skills" / "24-billys", host_dir / "skills" / "billy"):
                if (candidate / "memory.sqlite3").is_file() or (candidate / "roles").is_dir():
                    found.append((host_dir.name, candidate))
                    break
    return found


def migrate_v1(ctx: scope.Scope, db) -> dict:
    """Non-destructively import v1 .billy/skills/24-billys and .billy/hosts/* into unified v3 .billy/."""
    if ctx.global_roles:
        return {"migrated": False, "reason": "global_scope_skipped", "imported_roles": 0, "imported_memories": 0}
    sources = _discover_v1_dirs(Path(ctx.project))
    if not sources:
        return {"migrated": False, "sources": [], "imported_roles": 0, "imported_memories": 0}

    imported_roles = 0
    imported_memories = 0
    imported_sessions = 0
    ts = scope.now_iso()

    for host_name, src_dir in sources:
        # 1. Copy role Markdown cards if not already present (preserving role IDs!)
        src_roles = src_dir / "roles"
        if src_roles.is_dir():
            for md in sorted(src_roles.glob("*.md")):
                target = ctx.roles_dir / md.name
                if not target.exists():
                    shutil.copy2(md, target)
                    imported_roles += 1

        # 2. Import SQLite rows non-destructively
        old_db_path = src_dir / "memory.sqlite3"
        if not old_db_path.is_file():
            continue
        with closing(sqlite3.connect(old_db_path)) as old_db:
            old_db.row_factory = sqlite3.Row
            for row in old_db.execute("SELECT * FROM memories").fetchall():
                exists = db.execute("SELECT 1 FROM memories WHERE id=?", (row["id"],)).fetchone()
                if exists:
                    continue
                nonce = row["nonce"]
                conflict = db.execute(
                    "SELECT 1 FROM memories WHERE project=? AND owner=? AND nonce=?",
                    (ctx.project, row["owner"], nonce),
                ).fetchone()
                if conflict:
                    nonce = f"v1:{host_name}:{row['id']}"
                db.execute(
                    """INSERT INTO memories(
                           id, project, owner, conclusion, conditions, tags, category, portability,
                           importance, visibility, status, superseded_by, source_host, source_sid,
                           access_count, created_at, updated_at, nonce
                       ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        row["id"], ctx.project, row["owner"], row["conclusion"], row["conditions"],
                        row["tags"], "fact", "project", 3, row["visibility"], "active", None,
                        host_name, "", 0, ts, ts, nonce,
                    ),
                )
                store.reindex(db, row["id"])
                imported_memories += 1

            for row in old_db.execute("SELECT memory_id FROM decisions").fetchall():
                db.execute("INSERT OR IGNORE INTO decisions VALUES(?)", (row["memory_id"],))
                db.execute("UPDATE memories SET category='decision', importance=4 WHERE id=?", (row["memory_id"],))

            for row in old_db.execute("SELECT trait_key, memory_id FROM trait_sources").fetchall():
                db.execute("INSERT OR IGNORE INTO trait_sources VALUES(?, ?)", (row["trait_key"], row["memory_id"]))

            for row in old_db.execute("SELECT memory_id, reader FROM memory_grants").fetchall():
                db.execute("INSERT OR IGNORE INTO memory_grants VALUES(?, ?)", (row["memory_id"], row["reader"]))

            session_map = {}
            for row in old_db.execute("SELECT ident, sid FROM sessions").fetchall():
                sk = sessions.session_key(ctx, db, row["sid"], create=True, host=host_name)
                session_map[row["ident"]] = sk
                imported_sessions += 1

            turn_map = {}
            for row in old_db.execute("SELECT * FROM turns").fetchall():
                new_sk = session_map.get(row["session"])
                if new_sk is None:
                    continue
                db.execute(
                    "INSERT OR IGNORE INTO turns(session, turn, state, position, topic, outcome) VALUES(?,?,?,?,?,?)",
                    (new_sk, row["turn"], row["state"], row["position"], row["topic"], row["outcome"]),
                )
                found = db.execute("SELECT ident FROM turns WHERE session=? AND turn=?",
                                   (new_sk, row["turn"])).fetchone()
                if found:
                    turn_map[row["ident"]] = found["ident"]

            for row in old_db.execute("SELECT * FROM actions").fetchall():
                new_tid = turn_map.get(row["turn"])
                if new_tid is not None:
                    db.execute("INSERT INTO actions VALUES(?,?,?,?,?)",
                               (new_tid, row["role_id"], row["action"], row["result"], row["basis"]))

            for row in old_db.execute("SELECT * FROM links").fetchall():
                new_tid = turn_map.get(row["turn"])
                if new_tid is not None:
                    db.execute("INSERT OR IGNORE INTO links VALUES(?,?,?)",
                               (new_tid, row["memory_id"], row["kind"]))

            for row in old_db.execute("SELECT * FROM growth").fetchall():
                new_sk = session_map.get(row["session"])
                if new_sk is not None:
                    db.execute("INSERT OR IGNORE INTO growth VALUES(?,?,?,?)",
                               (new_sk, row["role_id"], row["kind"], row["ability_key"]))

    sessions.log_event(ctx, db, "migrate_v1", "", {
        "sources": [str(p) for _, p in sources],
        "imported_roles": imported_roles,
        "imported_memories": imported_memories,
    })
    return {
        "migrated": True,
        "sources": [str(p) for _, p in sources],
        "imported_roles": imported_roles,
        "imported_memories": imported_memories,
        "imported_sessions": imported_sessions,
    }


COMMANDS = {
    "memory.forget": forget,
    "role.delete": delete,
    "role.delete_preview": preview,
    "role.merge": merge,
    "memory.promote": promote,
    "scope.migrate_v1": migrate_v1,
}
