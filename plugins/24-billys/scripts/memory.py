import json
from uuid import uuid4
import roles
from scope import Error
from store import reindex, search_mode


def required(value):
    if not isinstance(value, str) or not value.strip():
        raise Error("expected_nonempty_text")
    return value


def put(ctx, db, owner, conclusion, key, conditions="", tags=(), visibility="private"):
    roles.show(ctx, owner)
    required(conclusion)
    required(key)
    if not isinstance(tags, (list, tuple)) or any(not isinstance(t, str) for t in tags):
        raise Error("invalid_tags")
    existing = db.execute("SELECT id FROM memories WHERE project=? AND owner=? AND nonce=?",
                          (ctx.project, owner, key)).fetchone()
    if existing:
        return {"id": existing[0]}
    mid = "mem_" + uuid4().hex
    db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?)",
               (mid, ctx.project, owner, conclusion, conditions, json.dumps(tags, ensure_ascii=False), visibility, key))
    reindex(db, mid)
    return {"id": mid}


def managed(ctx, db, id):
    row = db.execute("SELECT rowid AS rid,* FROM memories WHERE id=? AND project IN (?, '*')",
                     (id, ctx.project)).fetchone()
    if not row:
        raise Error("not_found")
    return row


def share(ctx, db, id, readers):
    managed(ctx, db, id)
    if not isinstance(readers, list):
        raise Error("invalid_readers")
    for reader in set(readers):
        roles.show(ctx, reader)
    db.execute("UPDATE memories SET visibility=? WHERE id=?", ("shared" if readers else "private", id))
    db.execute("DELETE FROM memory_grants WHERE memory_id=?", (id,))
    db.executemany("INSERT INTO memory_grants VALUES(?,?)", [(id, r) for r in set(readers)])
    return {"id": id}


VISIBLE = """project IN (?, '*') AND (owner=? OR visibility='public' OR
    (visibility='shared' AND EXISTS(SELECT 1 FROM memory_grants WHERE memory_id=m.id AND reader=?)))"""
COLUMNS = "m.id,owner,conclusion,conditions,tags,visibility"


def item(row):
    return dict(dict(row), tags=json.loads(row["tags"]))


def get(ctx, db, id, reader):
    roles.show(ctx, reader)
    row = db.execute(f"SELECT {COLUMNS} FROM memories m WHERE {VISIBLE} AND m.id=?",
                     (ctx.project, reader, reader, id)).fetchone()
    if row is None:
        raise Error("not_found")
    return {"item": item(row)}


def search(ctx, db, query, reader):
    roles.show(ctx, reader)
    required(query)
    where = "instr(conclusion,?)>0 OR instr(conditions,?)>0"
    params = [query, query]
    if len(query) >= 3 and search_mode(db) == "fts5_trigram":
        where = "m.rowid IN (SELECT rowid FROM memory_fts WHERE memory_fts MATCH ?)"
        params = ['"' + query.replace('"', '""') + '"']
    rows = db.execute(f"""SELECT {COLUMNS} FROM memories m WHERE {VISIBLE}
        AND (m.id=? OR EXISTS(SELECT 1 FROM json_each(tags) WHERE value=?) OR {where})
        ORDER BY (m.id=?) DESC, m.rowid DESC LIMIT 30""",
        (ctx.project, reader, reader, query, query, *params, query))
    return {"items": [item(r) for r in rows]}


COMMANDS = {"memory.put": put, "memory.share": share, "memory.get": get, "memory.search": search}
