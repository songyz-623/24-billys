"""SQLite WAL + FTS5 storage engine for 24 Billys."""
from __future__ import annotations

import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

import tasks
from scope import Error, Scope, now_iso

SCHEMA_VERSION = 3
PROJECT_TABLES = ("memories", "handoffs", "sessions", "events", "tasks", "executions")

V2_SCHEMA = """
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


SESSION_COLUMNS = {
    "parent_sid": "TEXT NOT NULL DEFAULT ''",
    "source": "TEXT NOT NULL DEFAULT 'legacy'",
    "last_activity_at": "TEXT NOT NULL DEFAULT ''",
}

SCHEMA = V2_SCHEMA.replace(
    "    UNIQUE(project, host, sid)",
    "".join(f"    {name} {spec},\n" for name, spec in SESSION_COLUMNS.items())
    + "    UNIQUE(project, host, sid)",
) + """
CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    forked_from TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS turn_reports (
    turn INTEGER REFERENCES turns(ident) ON DELETE CASCADE,
    report_key TEXT NOT NULL,
    digest TEXT NOT NULL,
    PRIMARY KEY(turn, report_key)
);
CREATE INDEX IF NOT EXISTS idx_session_sid ON sessions(project, sid);
CREATE INDEX IF NOT EXISTS idx_memory_sid ON memories(project, source_host, source_sid);
CREATE INDEX IF NOT EXISTS idx_handoff_sid ON handoffs(project, source_host, source_sid);
""" + tasks.SCHEMA


def _version(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def _readonly(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)


def preflight(ctx: Scope) -> dict:
    """Inspect before dispatch enters database(), including for unsupported versions."""
    path = ctx.db_path
    version, integrity = 0, "missing"
    if path.is_file():
        with closing(_readonly(path)) as db:
            version = _version(db)
            integrity = db.execute("PRAGMA quick_check").fetchone()[0]
    return {
        "path": str(path), "version": version, "target_version": SCHEMA_VERSION,
        "needs_migration": path.is_file() and version < SCHEMA_VERSION,
        "supported": version <= SCHEMA_VERSION, "integrity": integrity,
        "backups": sorted(str(p) for p in (ctx.directory / "backups").glob("billy-*.db")),
    }


def _snapshot(directory: Path, db) -> dict:
    """Consistent SQLite snapshot including the committed WAL. Never copy live files."""
    folder = directory / "backups"
    if folder.is_symlink():
        raise Error("invalid_backup_directory")
    folder.mkdir(exist_ok=True, mode=0o700)
    if not (folder / ".gitignore").exists():
        with (folder / ".gitignore").open("x", encoding="utf8") as ignore:
            ignore.write("*\n")
    version = _version(db)
    stamp = now_iso().replace(":", "")
    target = folder / f"billy-{stamp}-v{version}-{uuid4().hex}.db"
    tmp = target.with_suffix(".tmp")
    try:
        with closing(sqlite3.connect(tmp)) as snapshot:
            db.backup(snapshot)
            snapshot.execute("PRAGMA journal_mode=DELETE")
            if snapshot.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise Error("invalid_backup")
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
    return {"path": str(target), "version": version}


def backup(ctx: Scope) -> dict:
    if not ctx.db_path.is_file():
        raise Error("not_found")
    with closing(_readonly(ctx.db_path)) as db:
        return _snapshot(ctx.directory, db)


def restore(ctx: Scope, path: str) -> dict:
    """Called under the scope lock before opening the runtime. Restores SQLite only."""
    folder = ctx.directory / "backups"
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = folder / candidate
    if (folder.is_symlink() or candidate.is_symlink() or candidate.resolve().parent != folder.resolve()
            or not candidate.match("billy-*.db") or not candidate.is_file()):
        raise Error("invalid_backup")
    with closing(_readonly(candidate)) as snapshot:
        version = _version(snapshot)
        tables = {r[0] for r in snapshot.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if (version > SCHEMA_VERSION or not {"memories", "sessions", "handoffs"} <= tables
                or snapshot.execute("PRAGMA quick_check").fetchone()[0] != "ok"
                or snapshot.execute("PRAGMA foreign_key_check").fetchone()):
            raise Error("invalid_backup")
        previous = backup(ctx)["path"] if ctx.db_path.is_file() else None
        with closing(sqlite3.connect(ctx.db_path, timeout=10)) as dest:
            snapshot.backup(dest)
    return {"restored": True, "version": version, "previous_backup": previous}


def _register(db, path: str) -> str:
    row = db.execute("SELECT project_id FROM projects WHERE path=?", (path,)).fetchone()
    if row:
        return row[0]
    key = "project_" + uuid4().hex
    db.execute("INSERT INTO projects(project_id,path) VALUES(?,?)", (key, path))
    return key


def project_id(ctx: Scope, db) -> str:
    return _register(db, ctx.project)


def _reconcile(db, directory: Path, project: str | None):
    """Only a project-local DB represents a single movable team. Global scopes stay isolated."""
    if directory.name != ".billy":
        if project:
            _register(db, project)
        return
    current = str(directory.parent.resolve())
    rows = list(db.execute("SELECT project_id, path FROM projects"))
    if not rows:
        _register(db, current)
        return
    if any(path == current for _, path in rows):
        return
    if len(rows) != 1:
        raise Error("ambiguous_project")
    key, old = rows[0]
    # An extant original and a different DB mean a fork, even if the history was copied.
    original = Path(old) / ".billy" / "billy.db"
    if original.is_file() and not original.samefile(directory / "billy.db"):
        db.execute("UPDATE projects SET project_id=?, forked_from=? WHERE path=?",
                   ("project_" + uuid4().hex, key, old))
    for table in PROJECT_TABLES:
        db.execute(f"UPDATE {table} SET project=? WHERE project=?", (current, old))
    db.execute("UPDATE settings SET key=? WHERE key=?", ("events:" + current, "events:" + old))
    db.execute("UPDATE projects SET path=? WHERE path=?", (current, old))


def _upgrade(db, directory, project):
    existing = bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1").fetchone())
    if existing:
        _snapshot(directory, db)
    # executescript commits pending transactions. Begin inside it so all DDL and
    # project reconciliation roll back together on any error.
    db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
    cols = {r[1] for r in db.execute("PRAGMA table_info(sessions)")}
    for name, spec in SESSION_COLUMNS.items():
        if name not in cols:
            db.execute(f"ALTER TABLE sessions ADD COLUMN {name} {spec}")
    if existing:
        for table in PROJECT_TABLES:
            for (path,) in db.execute(f"SELECT DISTINCT project FROM {table} WHERE project<>'*'"):
                _register(db, path)
        # Legacy sources are useful evidence, but never imply a historical task.
        for table in ("memories", "handoffs"):
            db.execute(f"""INSERT OR IGNORE INTO sessions(project,host,sid,created_at,last_activity_at)
                SELECT project,source_host,source_sid,min(created_at),max(created_at)
                FROM {table} WHERE source_sid<>'' GROUP BY project,source_host,source_sid""")
        db.execute("UPDATE sessions SET last_activity_at=created_at WHERE last_activity_at=''")
    _reconcile(db, directory, project)
    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")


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
def database(directory: Path, *, project: str | None = None):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    db_file = directory / "billy.db"
    with closing(sqlite3.connect(db_file, timeout=10)) as db:
        version = _version(db)
        if version > SCHEMA_VERSION:
            raise Error("unsupported_database_version")
        _configure_connection(db)
        with db:
            if version < SCHEMA_VERSION:
                _upgrade(db, directory, project)
            else:
                _reconcile(db, directory, project)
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
