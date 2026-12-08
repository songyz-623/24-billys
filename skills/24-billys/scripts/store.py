"""SQLite WAL + FTS5 storage engine for 24 Billys v2."""
from __future__ import annotations

import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from scope import Error

SCHEMA_VERSION = 2

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    project TEXT NOT NULL,
    owner TEXT NOT NULL,
    conclusion TEXT NOT NULL,
    conditions TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '[]',
    category TEXT NOT NULL DEFAULT 'fact'
        CHECK(category IN ('preference','decision','pitfall','fact','pattern')),
    portability TEXT NOT NULL DEFAULT 'project'
        CHECK(portability IN ('project','portable')),
    importance INTEGER NOT NULL DEFAULT 3 CHECK(importance BETWEEN 1 AND 5),
    visibility TEXT NOT NULL DEFAULT 'private'
        CHECK(visibility IN ('private','shared','public')),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK(status IN ('active','superseded','archived')),
    superseded_by TEXT,
    source_host TEXT NOT NULL DEFAULT 'cli',
    source_sid TEXT NOT NULL DEFAULT '',
    access_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT '',
    nonce TEXT NOT NULL,
    UNIQUE(project, owner, nonce)
);
CREATE INDEX IF NOT EXISTS idx_memories_lookup
    ON memories(project, status, visibility, owner, importance DESC);

CREATE TABLE IF NOT EXISTS decisions (
    memory_id TEXT PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS trait_sources (
    trait_key TEXT NOT NULL,
    memory_id TEXT REFERENCES decisions(memory_id) ON DELETE CASCADE,
    PRIMARY KEY(trait_key, memory_id)
);

CREATE TABLE IF NOT EXISTS memory_grants (
    memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE,
    reader TEXT NOT NULL,
    PRIMARY KEY(memory_id, reader)
);
CREATE INDEX IF NOT EXISTS idx_memory_grants_reader ON memory_grants(reader);

CREATE TABLE IF NOT EXISTS handoffs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project TEXT NOT NULL,
    from_role TEXT NOT NULL,
    to_role TEXT NOT NULL,
    task_title TEXT NOT NULL,
    summary TEXT NOT NULL,
    deliverables TEXT NOT NULL DEFAULT '[]',
    decisions TEXT NOT NULL DEFAULT '[]',
    risks TEXT NOT NULL DEFAULT '[]',
    next_action TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending','accepted','done','cancelled')),
    source_host TEXT NOT NULL DEFAULT 'cli',
    source_sid TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_handoffs_inbox
    ON handoffs(project, to_role, status, id DESC);

CREATE TABLE IF NOT EXISTS sessions (
    ident INTEGER PRIMARY KEY,
    project TEXT NOT NULL,
    host TEXT NOT NULL DEFAULT 'cli',
    sid TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT '',
    UNIQUE(project, host, sid)
);

CREATE TABLE IF NOT EXISTS turns (
    ident INTEGER PRIMARY KEY,
    session INTEGER REFERENCES sessions(ident) ON DELETE CASCADE,
    turn TEXT NOT NULL,
    state TEXT NOT NULL,
    position INTEGER,
    topic TEXT DEFAULT '',
    outcome TEXT DEFAULT '',
    UNIQUE(session, turn)
);

CREATE TABLE IF NOT EXISTS growth (
    session INTEGER REFERENCES sessions(ident) ON DELETE CASCADE,
    role_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    ability_key TEXT NOT NULL,
    PRIMARY KEY(session, role_id, kind, ability_key)
);

CREATE TABLE IF NOT EXISTS revision_undo (
    turn INTEGER REFERENCES turns(ident) ON DELETE CASCADE,
    memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE,
    old_conclusion TEXT NOT NULL,
    old_conditions TEXT NOT NULL,
    PRIMARY KEY(turn, memory_id)
);

CREATE TABLE IF NOT EXISTS actions (
    turn INTEGER REFERENCES turns(ident) ON DELETE CASCADE,
    role_id TEXT NOT NULL,
    action TEXT NOT NULL,
    result TEXT NOT NULL,
    basis TEXT CHECK(basis IN ('observed','inferred'))
);

CREATE TABLE IF NOT EXISTS links (
    turn INTEGER REFERENCES turns(ident) ON DELETE CASCADE,
    memory_id TEXT REFERENCES memories(id) ON DELETE CASCADE,
    kind TEXT CHECK(kind IN ('formed','verified','used','revised')),
    PRIMARY KEY(turn, memory_id, kind)
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project TEXT NOT NULL,
    host TEXT NOT NULL DEFAULT 'cli',
    kind TEXT NOT NULL,
    role_id TEXT NOT NULL DEFAULT '',
    payload TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_project ON events(project, id DESC);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS file_cleanup (
    kind TEXT,
    target TEXT,
    PRIMARY KEY(kind, target)
);
"""


def _configure_connection(db: sqlite3.Connection) -> None:
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=5000")
    try:
        db.execute("PRAGMA journal_mode=WAL")
    except sqlite3.OperationalError:
        pass
    db.execute("PRAGMA synchronous=NORMAL")


@contextmanager
def database(directory: Path):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    db_file = directory / "billy.db"
    with closing(sqlite3.connect(db_file, timeout=10)) as db:
        _configure_connection(db)
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise Error("unsupported_database_version")
        db.executescript(SCHEMA)
        db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        with db:
            yield db


def _fts_body(conclusion: str, conditions: str, tags: str) -> str:
    return f"{conclusion}\n{conditions}\n{tags}"


def search_mode(db: sqlite3.Connection) -> str:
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
        db.execute(
            """INSERT INTO memory_fts(rowid, body)
               SELECT rowid, conclusion || char(10) || conditions || char(10) || tags
               FROM memories"""
        )
        db.execute("INSERT OR REPLACE INTO settings VALUES('fts_dirty', '0')")
    return "fts5_trigram"


def reindex(db: sqlite3.Connection, memory_id: str, old_rowid: int | None = None) -> None:
    mode = search_mode(db)
    if mode == "substring":
        db.execute("INSERT OR REPLACE INTO settings VALUES('fts_dirty', '1')")
        return
    if old_rowid is not None:
        db.execute("DELETE FROM memory_fts WHERE rowid=?", (old_rowid,))
    row = db.execute(
        "SELECT rowid, conclusion, conditions, tags FROM memories WHERE id=?",
        (memory_id,),
    ).fetchone()
    if row:
        db.execute(
            "INSERT OR REPLACE INTO memory_fts(rowid, body) VALUES(?, ?)",
            (row["rowid"], _fts_body(row["conclusion"], row["conditions"], row["tags"])),
        )
