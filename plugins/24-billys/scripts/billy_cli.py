"""Public Billy command line. Each invocation consumes one UTF-8 JSON object."""
import json
import sqlite3
import sys

import os
import roles
import role_skills
import skill_cards
import scope
import memory
import store
import sessions
import lifecycle
import codex_history

ROLE_OPS = {"role.list": roles.listing, "role.show": roles.show, "role.state": roles.state,
            "role.personality": roles.set_personality, "role.rename": roles.rename}


def execute(op, data):
    reader = os.environ.get("BILLY_READER")
    if reader:
        if op in ("memory.get", "memory.search") and data.get("reader", reader) == reader:
            data = dict(data, reader=reader)
        elif op not in ("role.show", "skill.open") or data.get("id") != reader:
            raise scope.Error("not_authorized")
    if op == "scope.enable":
        ctx = scope.enable(**data)
    else:
        ctx = scope.resolve()
    catalog = {"skill.search": role_skills.search, "skill.acquire": role_skills.acquire}
    if op in catalog:
        with scope.locked(skill_cards.directory(ctx)):
            return catalog[op](ctx, **data)
    with scope.locked(ctx.directory):
        scope.materialize(ctx)
        roles.master(ctx)
        with store.database(ctx.directory) as db:
            lifecycle.recover(ctx, db)
            if op in codex_history.COMMANDS:
                return codex_history.COMMANDS[op](ctx, db, **data)
            if op in lifecycle.COMMANDS:
                return lifecycle.COMMANDS[op](ctx, db, **data)
            if op == "scope.enable":
                return {"skill_dir": str(ctx.directory), "project_key": ctx.project}
            if op == "status":
                observed = db.execute("SELECT 1 FROM settings WHERE key=?", ("events:" + ctx.project,)).fetchone()
                return {"skill_dir": str(ctx.directory), "project_key": ctx.project,
                        "search_mode": store.search_mode(db), "events_seen": bool(observed)}
            if op in role_skills.COMMANDS:
                return role_skills.COMMANDS[op](ctx, **data)
            if op in ROLE_OPS:
                return ROLE_OPS[op](ctx, **data)
            if op in sessions.COMMANDS:
                return sessions.COMMANDS[op](ctx, db, **data)
            if op in memory.COMMANDS:
                return memory.COMMANDS[op](ctx, db, **data)
            raise scope.Error("unknown_operation")


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
        if not isinstance(data, dict) or len(sys.argv) != 2:
            raise scope.Error("invalid_request")
        result = execute(sys.argv[1], data)
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
