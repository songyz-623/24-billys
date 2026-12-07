import hashlib
from pathlib import Path
import re

import memory
import roles
import role_skills
import scope
import store


def recover(ctx, db):
    pending = db.execute("SELECT kind,target FROM file_cleanup").fetchall()
    if not pending:
        return
    for kind, target in pending:
        if kind == "role":
            role_skills.delete_trials(ctx, target)
        for card in roles.cards(ctx):
            path = Path(card["path"])
            if kind == "role" and card["id"] == target:
                path.unlink()
            elif kind == "trait":
                roles.remove_trait(card, target)
            elif kind == "pin" and target in card["memory_index"]:
                raw = path.read_text()
                marker = re.search(r"(?m)^## 记忆索引\s*?\n", raw)
                if marker:
                    start = marker.end()
                    end = raw.find("\n## ", start)
                    end = len(raw) if end < 0 else end
                    cleaned = raw[start:end].replace(target, "（经验已删除）")
                    scope.atomic(path, raw[:start] + cleaned + raw[end:])
        db.execute("DELETE FROM file_cleanup WHERE kind=? AND target=?", (kind, target))
    db.commit()


def remove_memory(db, id):
    old = db.execute("SELECT rowid FROM memories WHERE id=?", (id,)).fetchone()
    if old:
        traits = [r[0] for r in db.execute("SELECT trait_key FROM trait_sources WHERE memory_id=?", (id,))]
        db.execute("DELETE FROM memories WHERE id=?", (id,))
        for key in traits:
            if not db.execute("SELECT 1 FROM trait_sources WHERE trait_key=?", (key,)).fetchone():
                db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('trait',?)", (key,))
        store.reindex(db, id, old[0])
        db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('pin',?)", (id,))


def forget(ctx, db, id):
    memory.managed(ctx, db, id)
    remove_memory(db, id)
    db.commit()
    recover(ctx, db)
    return {"deleted": True}


def preview(ctx, db, id):
    roles.show(ctx, id)
    if id == roles.MASTER:
        raise scope.Error("main_role")
    rows = list(db.execute("SELECT id,visibility FROM memories WHERE owner=? ORDER BY rowid", (id,)))
    return {"private_count": sum(r["visibility"] == "private" for r in rows),
            "shared_ids": [r["id"] for r in rows if r["visibility"] != "private"]}


def delete(ctx, db, id, keep_shared):
    impact = preview(ctx, db, id)
    if not isinstance(keep_shared, list) or not set(keep_shared).issubset(impact["shared_ids"]):
        raise scope.Error("invalid_shared_selection")
    for row in db.execute("SELECT id FROM memories WHERE owner=?", (id,)).fetchall():
        mid = row[0]
        if mid in keep_shared:
            db.execute("UPDATE memories SET owner=?,nonce=? WHERE id=?", (roles.MASTER, "retained:"+mid, mid))
        else:
            remove_memory(db, mid)
    db.execute("DELETE FROM memory_grants WHERE reader=?", (id,))
    db.execute("INSERT OR IGNORE INTO file_cleanup VALUES('role',?)", (id,))
    db.commit()
    recover(ctx, db)
    return {"deleted": True}


def promote(ctx, db, id, general_method, role_name):
    memory.managed(ctx, db, id)
    dest = scope.global_scope("*")
    key = hashlib.sha256((id + "\0" + general_method).encode()).hexdigest()

    def save(connection):
        role = roles.ensure(dest, occupation=role_name)
        mid = memory.put(dest, connection, role["id"], general_method, key, visibility="public")["id"]
        return {"id": mid, "role_id": role["id"]}

    if dest.directory == ctx.directory:
        return save(db)
    with scope.locked(dest.directory):
        scope.materialize(dest)
        roles.master(dest)
        with store.database(dest.directory) as connection:
            recover(dest, connection)
            return save(connection)


COMMANDS = {"memory.forget": forget, "role.delete": delete,
            "role.delete_preview": preview, "memory.promote": promote}
