import os
import sqlite3
from contextlib import closing, contextmanager
from scope import Error

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
 id TEXT PRIMARY KEY, project TEXT NOT NULL, owner TEXT NOT NULL,
 conclusion TEXT NOT NULL, conditions TEXT NOT NULL, tags TEXT NOT NULL,
 visibility TEXT NOT NULL CHECK(visibility IN ('private','shared','public')),
 nonce TEXT NOT NULL, UNIQUE(project,owner,nonce));
CREATE TABLE IF NOT EXISTS decisions (
 memory_id TEXT PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS trait_sources (
 trait_key TEXT NOT NULL, memory_id TEXT REFERENCES decisions(memory_id) ON DELETE CASCADE,
 PRIMARY KEY(trait_key,memory_id));
CREATE TABLE IF NOT EXISTS memory_grants (
 memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE, reader TEXT NOT NULL,
 PRIMARY KEY(memory_id,reader));
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS file_cleanup(kind TEXT, target TEXT, PRIMARY KEY(kind,target));
CREATE TABLE IF NOT EXISTS sessions (
 ident INTEGER PRIMARY KEY, project TEXT NOT NULL, sid TEXT NOT NULL, UNIQUE(project,sid));
CREATE TABLE IF NOT EXISTS turns (
 ident INTEGER PRIMARY KEY, session INTEGER REFERENCES sessions(ident), turn TEXT NOT NULL,
 state TEXT NOT NULL, position INTEGER, topic TEXT DEFAULT '', outcome TEXT DEFAULT '',
 UNIQUE(session,turn));
CREATE TABLE IF NOT EXISTS growth (
 session INTEGER REFERENCES sessions(ident), role_id TEXT NOT NULL, kind TEXT NOT NULL,
 ability_key TEXT NOT NULL, PRIMARY KEY(session,role_id,kind,ability_key));
CREATE TABLE IF NOT EXISTS revision_undo (
 turn INTEGER REFERENCES turns(ident), memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE,
 old_conclusion TEXT NOT NULL, old_conditions TEXT NOT NULL, PRIMARY KEY(turn,memory_id));
CREATE TABLE IF NOT EXISTS actions (
 turn INTEGER REFERENCES turns(ident), role_id TEXT NOT NULL, action TEXT NOT NULL,
 result TEXT NOT NULL, basis TEXT CHECK(basis IN ('observed','inferred')));
CREATE TABLE IF NOT EXISTS links (
 turn INTEGER REFERENCES turns(ident), memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE,
 kind TEXT CHECK(kind IN ('formed','verified','used','revised')), PRIMARY KEY(turn,memory_id,kind));
"""


@contextmanager
def database(directory):
    with closing(sqlite3.connect(directory / "memory.sqlite3", timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > 1:
            raise Error("unsupported_database_version")
        db.executescript(SCHEMA)
        db.execute("PRAGMA user_version=1")
        with db:
            yield db


def search_mode(db):
    if os.environ.get("BILLY_SEARCH_MODE") == "substring":
        return "substring"
    try:
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(body, tokenize='trigram')")
        db.execute("SELECT rowid FROM memory_fts LIMIT 0")
    except sqlite3.OperationalError as exc:
        if not any(word in str(exc).lower() for word in ("module", "tokenizer", "fts5")):
            raise
        return "substring"
    dirty = db.execute("SELECT value FROM settings WHERE key='fts_dirty'").fetchone()
    if not dirty or dirty[0] == "1":
        db.execute("DELETE FROM memory_fts")
        db.execute("""INSERT INTO memory_fts(rowid,body)
                      SELECT rowid,conclusion || char(10) || conditions FROM memories""")
        db.execute("INSERT OR REPLACE INTO settings VALUES('fts_dirty','0')")
    return "fts5_trigram"


def reindex(db, memory_id, old_rowid=None):
    mode = search_mode(db)
    if mode == "substring":
        db.execute("INSERT OR REPLACE INTO settings VALUES('fts_dirty','1')")
        return
    if old_rowid is not None:
        db.execute("DELETE FROM memory_fts WHERE rowid=?", (old_rowid,))
    row = db.execute("SELECT rowid, conclusion || char(10) || conditions FROM memories WHERE id=?",
                     (memory_id,)).fetchone()
    if row:
        db.execute("INSERT OR REPLACE INTO memory_fts(rowid,body) VALUES(?,?)", tuple(row))
