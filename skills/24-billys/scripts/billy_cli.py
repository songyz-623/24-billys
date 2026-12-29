#!/usr/bin/env python3
"""24 Billys v3 unified dual-mode CLI.

Supports BOTH:
1. Ergonomic CLI subcommands (for humans & modern coding agents):
     billy init / status / route / brief / finish / persona / memory / handoff / skill / session / dashboard / migrate-v1
2. Structured JSON-stdin protocol (100% deterministic for hooks & scripts):
     printf '{"occupation":"设计师"}' | python3 billy_cli.py role.ensure
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

# Ensure sibling scripts are importable regardless of invocation path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import codex_history
import handoffs
import lifecycle
import memory
import role_skills
import roles
import scope
import sessions
import skill_cards
import store
import workflow
import tasks
from version import VERSION

ROLE_OPS = {
    "role.list": roles.listing,
    "role.show": roles.show,
    "role.edit": roles.edit,
    "role.state": roles.state,
    "role.personality": roles.set_personality,
    "role.rename": roles.rename,
}
ROLE_DB_OPS = {
    "role.export": roles.export_bundle,
    "role.import": roles.import_bundle,
}


def execute(op: str, data: dict, *, cwd: str | None = None, host: str | None = None) -> dict:
    """Core deterministic operation dispatcher with BILLY_READER RBAC guard."""
    reader = os.environ.get("BILLY_READER")
    if reader:
        if op in ("memory.get", "memory.search", "memory.list") and data.get("reader", reader) == reader:
            data = dict(data, reader=reader)
        elif op == "workflow.brief" and data.get("role") == reader:
            pass
        elif op not in ("role.show", "skill.open") or data.get("id") != reader:
            raise scope.Error("not_authorized")

    data = dict(data)
    if op == "scope.enable":
        root = Path(data.get("root", cwd or str(Path.cwd())))
        existing = any((root / ".billy" / name).exists() for name in ("config.json", "billy.db", "roles"))
        ctx = scope.enable(
            mode=data.get("mode", "project"),
            root=data.get("root", cwd or str(Path.cwd())),
            host=host or data.get("host"),
            split_mode=data.get("split_mode"),
            style=data.get("style"),
            lang=data.get("lang"),
        )
    else:
        try:
            ctx = scope.resolve(cwd=cwd, host=host)
        except scope.Error as exc:
            if op == "doctor" and str(exc) == "scope_disabled":
                import diagnostics

                return diagnostics.inspect(host=host)
            raise

    catalog = {
        "skill.search": role_skills.search,
        "skill.acquire": role_skills.acquire,
        "skill.scan": role_skills.scan,
    }
    if op in catalog:
        with scope.locked(skill_cards.directory(ctx)):
            return catalog[op](ctx, **data)

    with scope.locked(ctx.directory):
        if op == "doctor":
            import diagnostics

            return diagnostics.inspect(ctx)
        if op in ("db.backup", "db.restore", "db.preflight"):
            return {"db.backup": store.backup, "db.restore": store.restore, "db.preflight": store.preflight}[
                op
            ](ctx, **data)
        scope.materialize(ctx)
        roles.master(ctx)
        with store.database(ctx.directory, project=ctx.project) as db:
            lifecycle.recover(ctx, db)
            if host and op in ("session.show", "session.skip", "session.list"):
                data.setdefault("host", host)
            origin = data.get("source_host") or data.get("host") or ctx.host
            sid = (
                data.get("sid")
                or data.get("source_sid")
                or data.get("origin_sid")
                or scope.detect_sid(origin)
            )
            turn = data.get("turn") or os.environ.get("BILLY_TURN", "")
            if op in (
                "role.ensure",
                "role.learn",
                "role.reflect",
                "role.edit",
                "role.personality",
                "role.import",
                "memory.correct",
                "memory.adopt",
                "memory.promote",
                "memory.consolidate",
                "memory.put",
                "handoff.create",
                "task.update",
                "task.create",
                "workflow.abort",
                "skill.draft",
                "skill.promote",
            ) and workflow.skipped(ctx, db, sid, origin, turn):
                return {"skipped": True, "applied": False}
            if op == "project.scan" and data.get("apply") and workflow.skipped(ctx, db, sid, origin, turn):
                return {"skipped": True, "applied": False}
            if op in ("workflow.finish", "workflow.brief", "workflow.abort"):
                data.setdefault("turn", turn)
                if not data["turn"]:
                    data["turn"] = turn
            if op in ("memory.put", "handoff.create"):
                data.pop("turn", None)
            if op == "handoff.create":
                data["source_sid"] = sessions.attach(ctx, db, sid=data.get("source_sid", ""), host=origin)
            if op in ("role.learn", "role.ensure"):
                data.pop("turn", None)
            if op == "task.create":
                data["sid"] = sessions.attach(ctx, db, sid=data.get("sid", ""), host=origin)
            if op in tasks.COMMANDS:
                result = tasks.COMMANDS[op](ctx, db, **data)
                if op == "workflow.resume":
                    result["lang"] = scope.load_config(ctx)["lang"]
                return result
            if op == "scope.enable":
                mig = lifecycle.migrate_v1(ctx, db) if data.get("migrate_v1", True) else {"migrated": False}
                import project_scan

                onboarding = project_scan.onboard(ctx, db, existing=existing)
                return {
                    "project_id": store.project_id(ctx, db),
                    "onboarding": onboarding,
                    "billy_dir": str(ctx.directory),
                    "skill_dir": str(ctx.directory),
                    "project": ctx.project,
                    "project_key": ctx.project,
                    "host": ctx.host,
                    "config": scope.load_config(ctx),
                    "v1_migration": mig,
                }
            if op == "scope.config":
                return {"config": scope.save_config(ctx, data) if data else scope.load_config(ctx)}
            if op == "status":
                observed = db.execute(
                    "SELECT 1 FROM settings WHERE key=?", ("events:" + ctx.project,)
                ).fetchone()
                role_info = roles.listing(ctx)
                mem_count = db.execute(
                    "SELECT count(*) FROM memories WHERE project=? AND status='active'",
                    (ctx.project,),
                ).fetchone()[0]
                return {
                    "billy_dir": str(ctx.directory),
                    "skill_dir": str(ctx.directory),
                    "project": ctx.project,
                    "project_key": ctx.project,
                    "host": ctx.host,
                    "config": scope.load_config(ctx),
                    "search_mode": store.search_mode(db),
                    "events_seen": bool(observed),
                    "active_roles": role_info["active_count"],
                    "dormant_roles": role_info["dormant_count"],
                    "active_memories": mem_count,
                    "pending_handoffs": db.execute(
                        "SELECT count(*) FROM handoffs WHERE project=? AND status IN ('pending','accepted')",
                        (ctx.project,),
                    ).fetchone()[0],
                    "project_id": store.project_id(ctx, db),
                    "version": VERSION,
                    "skill_drafts": len(role_skills.list_drafts(ctx)["drafts"]),
                }
            if op == "project.scan":
                import project_scan

                return project_scan.scan_project(ctx, db, **data)
            if op in workflow.COMMANDS:
                result = workflow.COMMANDS[op](ctx, db, **data)
                if op in ("workflow.route", "workflow.abort"):
                    result["lang"] = scope.load_config(ctx)["lang"]
                if op == "workflow.finish" and result.get("abilities_learned"):
                    db.commit()
                    lifecycle.recover(ctx, db)
                return result
            if op in handoffs.COMMANDS:
                return handoffs.COMMANDS[op](ctx, db, **data)
            if op in codex_history.COMMANDS:
                return codex_history.COMMANDS[op](ctx, db, **data)
            if op in lifecycle.COMMANDS:
                return lifecycle.COMMANDS[op](ctx, db, **data)
            if op in role_skills.COMMANDS:
                return role_skills.COMMANDS[op](ctx, **data)
            if op in ROLE_OPS:
                return ROLE_OPS[op](ctx, **data)
            if op in ROLE_DB_OPS:
                return ROLE_DB_OPS[op](ctx, db, **data)
            if op in sessions.COMMANDS:
                return sessions.COMMANDS[op](ctx, db, **data)
            if op in memory.COMMANDS:
                return memory.COMMANDS[op](ctx, db, **data)
            raise scope.Error("unknown_operation: " + op)


def _format_human(op: str, result: dict) -> str:
    """Compact human/LLM-friendly Markdown formatting when --json is not requested."""
    from cli_text import labels

    cfg = result.get("config", {})
    tr = labels(result.get("lang") or cfg.get("lang"), result.get("role_name", "") or result.get("task", ""))
    if result.get("skipped") and op != "session.skip":
        return "Skipped"
    if op == "scope.enable":
        return f"24 Billys {VERSION} · {result['project']}\n" + _format_human(
            "project.scan", result["onboarding"]
        )
    if op == "doctor":
        lines = [
            f"24 Billys {VERSION} · {tr['runtime']} · {result['runtime']}",
            f"Python {result['python']} · SQLite {result['sqlite']} · {result['search_mode']}",
            f"{tr['project']} · {result['project'] or '—'} · {result['host']} · SID {result['sid_detected']} · Hooks {result['hooks']}",
        ]
        lines.extend(f"- {k} · {v}" for k, v in result["entries"].items())
        for k in ("cli", "check_versions", "database", "attention", "pending_card_writes"):
            if result.get(k):
                lines.append(f"{k} · " + json.dumps(result[k], ensure_ascii=False))
        return "\n".join(lines)
    if op == "workflow.resume":
        lines = [f"24 Billys · {tr['tasks']} {result['total']}"]
        for entries in result["groups"].values():
            for item in entries[:5]:
                lines.append(
                    f"- [{item['status']} · {item['activity']}] {item['role_name']} · {item['title']} ({item['id']})"
                )
                for detail in [
                    item["criteria"],
                    item["outcome"],
                    *item["decisions"],
                    *item["deliverables"],
                    *item["remaining"],
                    item["next_action"],
                ]:
                    if detail:
                        lines.append("  " + detail)
        for h in result["handoffs"][:5]:
            lines.append(
                f"- #{h['id']} → {h['to_role']} · {h['task_title']} · {h['next_action'] or h['summary']}"
            )
        if result["total"] > sum(min(5, len(x)) for x in result["groups"].values()):
            lines.append("… billy task list --limit 100 --offset 0")
        return "\n".join(lines)
    if op == "project.scan":
        lines = [
            f"### {tr['scan']} · {result['mode']} · {result['files_scanned']}",
            f"- {tr['stack']} · {', '.join(result['stack']) or '—'} · {result['consensus']['state']}",
            f"- {tr['history']} · {len(result['history']['sessions'])} · billy scan --json",
        ]
        if result["truncated"]:
            lines.append("⚠ truncated")
        if result["proposals"]:
            lines.append("#### " + tr["team"])
        for p in result["proposals"]:
            ev = ", ".join(p["evidence"][:3])
            lines.append(f"- **{p['occupation']}** [{p['action']}] (`{ev}`) — {p['scope_do']}")
        if result["proposed_memory"]:
            lines.append(f"- {tr['shared']} · {result['proposed_memory']}")
        for key, entries in (
            ("untrusted_excerpts", result["review"]["untrusted_excerpts"]),
            ("previews", result["history"]["previews"]),
            ("imported", result["history"]["imported"]),
        ):
            if entries:
                lines.append(key + " · " + json.dumps(entries, ensure_ascii=False))
        if result["applied"]:
            lines.append(
                f"- {tr['team']} + " + (", ".join(r["name"] for r in result["created_roles"]) or "0")
            )
        elif result["mode"] != "empty":
            lines.append("→ `billy scan --apply` · `--only`")
        return "\n".join(lines)
    if op == "workflow.brief":
        return result["brief_markdown"].rstrip()
    if op == "workflow.abort":
        return f"{tr['stopped']} · {result['role_name']} ({result['role_id']}) · {result.get('reason', '')}"
    if op == "workflow.dashboard":
        return "\n".join(
            [result["markdown"].rstrip()]
            + [result[k] for k in ("markdown_path", "html_path") if result.get(k)]
        )
    if op == "workflow.route":
        rec = result["recommendation"]
        lines = [
            f"### {tr['route']} · {rec['decision']} · {rec['role_name']} ({rec['role_id']})",
            rec["reason"],
        ]
        for key in (
            "mode",
            "confidence",
            "occupation",
            "task_id",
            "context_id",
            "related_id",
            "files",
            "subtasks",
        ):
            if rec.get(key):
                lines.append(f"- {key} · {rec[key]}")
        for alt in result.get("related_tasks", []):
            lines.append(f"- {alt['title']} · {alt['id']}")
        for h in result["pending_handoffs"]:
            lines.append(f"- #{h['id']} {h['from']} → {h['to']} · {h['title']}")
        return "\n".join(lines)
    if op == "status":
        return (
            f"24 Billys {VERSION} · {result['project']} · {result['host']}\n"
            f"{result['billy_dir']} | {tr['search']} · {result['search_mode']} | {cfg['split_mode']}\n"
            f"{tr['roles']} {result['active_roles']} | {tr['asleep']} {result['dormant_roles']} | "
            f"{tr['memories']} {result['active_memories']} | {tr['inbox']} {result['pending_handoffs']} | {tr['drafts']} {result['skill_drafts']}"
        )
    if op == "role.list":
        lines = [f"活跃角色: {result['active_count']} | 休眠角色: {result['dormant_count']}"]
        for r in result["roles"]:
            sk = f" | 技能: {', '.join(r['skills'])}" if r["skills"] else ""
            lines.append(f"- {r['name']} ({r['id']}) [{r['status']}]{sk}")
        return "\n".join(lines)
    return json.dumps(result, ensure_ascii=False, indent=2)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="billy", description="24 Billys v3 — 项目级多角色、记忆交接与技能管理引擎"
    )
    p.add_argument("--version", action="version", version="24 Billys " + VERSION)
    p.add_argument("--project", default=None, help="项目根目录（默认自动向上查找）")
    p.add_argument("--host", default=None, help="宿主名称标记（如 antigravity/claude-code/codex/trae/cli）")
    p.add_argument("--json", dest="as_json", action="store_true", help="强制输出原始 JSON")
    sub = p.add_subparsers(dest="cmd")

    # init / status / config / migrate-v1
    sp = sub.add_parser("init", help="在当前项目初始化 24 Billys v3")
    sp.add_argument("--mode", choices=("project", "global"), default="project")
    sp.add_argument("--split-mode", choices=("ask", "auto"), default=None)
    sp.add_argument("--style", choices=("pragmatic", "balanced", "immersive"), default=None)
    sp.add_argument("--lang", default=None, help="语言偏好 (auto|en|zh-CN|zh-TW|ja|ko|es|tr|ru|vi)")
    sp.add_argument("--no-migrate", action="store_true")

    sub.add_parser("doctor", help="Inspect runtime, version, hooks and database without migrating")
    for action in ("preflight", "backup", "restore"):
        sp = sub.add_parser(action)
        if action == "restore":
            sp.add_argument("path")
    sp = sub.add_parser("resume", help="Review work without re-running tasks")
    sp.add_argument("--role")
    sp.add_argument("--task", dest="task_id")
    sp.add_argument("--context-id")

    def creation_flags(parser):
        parser.add_argument("--parent-id")
        parser.add_argument("--related-id")
        parser.add_argument("--context-id")
        parser.add_argument("--depends-on", action="append", dest="dependencies", default=[])
        parser.add_argument("--criteria", default="")
        parser.add_argument("--require-check", action="store_true")
        parser.add_argument("--require-review", action="store_true")
        parser.add_argument("--route-reason", default="")
        parser.add_argument("--kind", choices=("work", "change", "correction", "redo"), default="work")

    subtask = sub.add_parser("task").add_subparsers(dest="subcmd", required=True)
    sp = subtask.add_parser("create")
    sp.add_argument("role")
    sp.add_argument("title")
    creation_flags(sp)
    sp = subtask.add_parser("list")
    sp.add_argument("--role")
    sp.add_argument("--limit", type=int, default=100)
    sp.add_argument("--offset", type=int, default=0)
    sp.add_argument("--context-id")
    subtask.add_parser("show").add_argument("task_id")
    sp = subtask.add_parser("update")
    sp.add_argument("task_id")
    sp.add_argument("--role")
    sp.add_argument("--criteria")
    sp.add_argument("--feedback", choices=tasks.FEEDBACK)
    sp.add_argument("--approve", action="store_true")
    sp.add_argument("--archived", action=argparse.BooleanOptionalAction, default=None)
    sp.add_argument("--status", choices=("paused", "cancelled"))
    sp.add_argument("--reason", default="")
    sub.add_parser("status", help="查看当前项目比利状态")

    sp = sub.add_parser("config", help="查看或修改项目配置")
    sp.add_argument("--split-mode", choices=("ask", "auto"), default=None)
    sp.add_argument("--style", choices=("pragmatic", "balanced", "immersive"), default=None)
    sp.add_argument("--lang", default=None, help="语言偏好 (auto|en|zh-CN|zh-TW|ja|ko|es|tr|ru|vi)")
    sp.add_argument("--budget", type=int, default=None)
    sp.add_argument("--max-roles", type=int, default=None)
    sp.add_argument(
        "--spotlight-timeout", type=int, default=None, help="聚光灯超时自动撤灯分钟数（默认 30，0 关闭）"
    )

    sub.add_parser("migrate-v1", help="将旧版 v1 数据无损迁移到当前项目统一库")

    # Project scan (zero-LLM-cost static analysis & specialist team proposal)
    sp = sub.add_parser("scan", help="项目扫描：零 Token 扫描技术栈并提议专属角色团队（加 --apply 确认建队）")
    sp.add_argument("--apply", action="store_true", help="按扫描提案一键创建角色并写入项目技术栈共享记忆")
    sp.add_argument(
        "--only", action="append", default=None, help="仅创建指定角色名（支持逗号分隔或重复传参）"
    )
    sp.add_argument(
        "--max", dest="max_roles", type=int, default=4, help="最多提议的角色数量（默认 4，上限 8）"
    )

    sp.add_argument("--history-host")
    sp.add_argument("--history-sid", action="append", dest="history_sids", default=[])
    sp.add_argument("--consent", action="store_true")
    sp.add_argument("--import-summary", action="append", dest="import_summaries", default=[])
    sp.add_argument("--review-budget", type=int, default=0)

    # Core 3-step workflow: route / brief / finish
    sp = sub.add_parser("route", help="零成本分析任务并给出唤醒/分裂建议")
    sp.add_argument("--task", "-t", required=True, help="用户任务描述")

    sp.add_argument("--role")
    sp.add_argument("--task-id")
    sp.add_argument("--context-id")
    sp.add_argument("--file", dest="files", action="append", default=[])
    sp.add_argument("--sid", default="")
    sp.add_argument("--resumable", action="store_true")

    sp = sub.add_parser("brief", help="为指定角色组装控预算、干净隔离的 Subagent 开工简报")
    sp.add_argument("role", help="角色名或角色 ID")
    sp.add_argument("--task", "-t", required=True, help="本次具体任务")
    sp.add_argument("--handoff", type=int, default=None, help="指定承接的交接单 ID")
    sp.add_argument("--budget", type=int, default=None, help="软 Token 预算")

    sp.add_argument("--sid", default="")
    sp.add_argument("--parent-sid", default="")
    sp.add_argument("--turn", default="")
    sp.add_argument("--task-id")
    sp.add_argument("--mode", choices=("light", "isolated", "direct", "continue"), default="isolated")
    creation_flags(sp)

    sp = sub.add_parser("finish", help="角色退场一键收尾：写交接单、提炼总结记忆、记录来源对话 ID")
    sp.add_argument("role", help="角色名或角色 ID")
    sp.add_argument("--task", "-t", required=True, help="完成的任务主题")
    sp.add_argument("--outcome", "-o", required=True, help="交付结果摘要")
    sp.add_argument("--to", default=None, help="下一棒接收角色（名或 ID）")
    sp.add_argument("--deliverable", action="append", default=[], help="交付物路径/说明（可重复）")
    sp.add_argument("--decision", action="append", default=[], help="本轮关键决定摘要（可重复）")
    sp.add_argument("--risk", action="append", default=[], help="风险或未完成项（可重复）")
    sp.add_argument("--next-action", default="", help="给下一棒的建议动作")
    sp.add_argument("--remember", action="append", default=[], help="新增私有总结记忆（可重复）")
    sp.add_argument("--remember-shared", action="append", default=[], help="新增项目共享总结记忆（可重复）")
    sp.add_argument("--learn", action="append", default=[], help="沉淀到角色卡的新方法（可重复）")
    sp.add_argument("--complete-handoff", type=int, default=None, help="标记已完成的入站交接单 ID")
    sp.add_argument("--sid", default="", help="宿主 Agent 对话 ID（溯源指针）")
    sp.add_argument("--turn", default="", help="宿主轮次 ID（可选）")

    sp.add_argument("--execution-id")
    sp.add_argument("--task-id")
    sp.add_argument("--related-id")
    sp.add_argument("--context-id")
    sp.add_argument("--parent-sid", default="")
    sp.add_argument("--verification", choices=tasks.CHECKS, default="unverified")
    sp.add_argument("--evidence", default="")
    sp.add_argument("--remaining", action="append", default=[])
    sp.add_argument(
        "--status", choices=("delivered", "paused", "blocked", "failed", "cancelled"), default="delivered"
    )
    sp = sub.add_parser("abort", help="撤灯/取消未完成的并行在岗任务（异常断流兜底）")
    sp.add_argument("role", help="角色名或角色 ID")
    sp.add_argument("--reason", "-r", default="", help="撤灯原因（可选）")

    sp.add_argument("--execution-id")
    sp.add_argument("--task-id")
    sp.add_argument("--sid", default="")
    sp.add_argument("--turn", default="")
    # dashboard
    sp = sub.add_parser("dashboard", help="生成项目比利团队可视化看板（Markdown / HTML）")
    sp.add_argument("--out-md", default=None, help="导出 Markdown 路径")
    sp.add_argument("--out-html", default=None, help="导出独立 HTML 看板路径")

    # ui (live Spotlight visualizer — single-port multi-project Hub)
    sp = sub.add_parser(
        "ui", help="启动零依赖「聚光灯（The Spot）」单端口多项目实时看板（默认 9871/<项目名>）"
    )
    sp.add_argument("--port", type=int, default=None, help="本地监听端口（默认 9871，多项目复用同一端口）")
    sp.add_argument("--host-addr", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    sp.add_argument("--demo", action="store_true", help="启动隔离的跨宿主交互演练沙箱（不污染当前项目）")
    sp.add_argument("--no-open", action="store_true", help="仅启动服务，不自动打开浏览器")
    sp.add_argument("--foreground", action="store_true", help="在前台运行服务（不转为后台常驻）")
    sp.add_argument("--stop", action="store_true", help="停止后台运行的聚光灯看板服务")

    # persona
    per = sub.add_parser("persona", help="角色全生命周期管理")
    psub = per.add_subparsers(dest="subcmd", required=True)
    psub.add_parser("list", help="列出全部角色")

    s = psub.add_parser("show", help="查看角色详情")
    s.add_argument("role")

    s = psub.add_parser("create", help="创建或复用职业角色")
    s.add_argument("occupation", help="职业或稳定职能名，如 设计师 / 后端 / 测试")
    s.add_argument("--background", default="")
    s.add_argument("--personality", default=None)
    s.add_argument("--do", dest="scope_do", default="")
    s.add_argument("--dont", dest="scope_dont", default="")
    s.add_argument("--ability", action="append", default=[])
    s.add_argument("--trigger", action="append", default=None)
    s.add_argument("--model-hint", choices=("inherit", "fast", "strong"), default="inherit")
    s.add_argument(
        "--avatar", default="", help="可选像素形象代号或部件组合，如 designer 或 beret+glasses+quill"
    )
    s.add_argument("--turn")
    s.add_argument("--origin-sid", default=None)

    s = psub.add_parser("edit", help="调教角色背景、边界或触发词")
    s.add_argument("role")
    s.add_argument("--background", default=None)
    s.add_argument("--do", dest="scope_do", default=None)
    s.add_argument("--dont", dest="scope_dont", default=None)
    s.add_argument("--trigger", action="append", default=None)
    s.add_argument("--model-hint", choices=("inherit", "fast", "strong"), default=None)
    s.add_argument("--avatar", default=None, help="设置或清空像素形象代号/部件组合")

    s = psub.add_parser("personality", help="直接设置角色性格")
    s.add_argument("role")
    s.add_argument("text")

    s = psub.add_parser("rename", help="保 ID 重命名角色职业")
    s.add_argument("role")
    s.add_argument("new_name")

    s = psub.add_parser("learn", help="给角色追加通用能力方法")
    s.add_argument("role")
    s.add_argument("ability")
    s.add_argument("--turn")
    s.add_argument("--sid", default=None)

    s = psub.add_parser("sleep", help="休眠角色（不删记忆，暂停自动路由）")
    s.add_argument("role")

    s = psub.add_parser("wake", help="唤醒休眠角色")
    s.add_argument("role")

    s = psub.add_parser("merge", help="融合两个重叠角色并迁移全部记忆与技能")
    s.add_argument("source", help="被融合的源角色")
    s.add_argument("target", help="保留的目标角色")

    s = psub.add_parser("delete-preview", help="预览删除角色对私有/共享记忆的影响")
    s.add_argument("role")

    s = psub.add_parser("delete", help="删除角色（可指定保留的共享记忆 ID）")
    s.add_argument("role")
    s.add_argument("--keep-shared", action="append", default=[])

    s = psub.add_parser("export", help="将成熟角色与可携带偏好记忆导出到全局库")
    s.add_argument("role")
    s.add_argument("--dest", default=None)
    s.add_argument("--preview", action="store_true")
    s.add_argument("--include-memory", dest="include_memories", action="append")

    s = psub.add_parser("import", help="从全局库或文件导入成熟角色到当前项目")
    s.add_argument("source", help="角色名或 JSON 路径")
    s.add_argument("--as", dest="occupation", default=None)

    # memory
    mem = sub.add_parser("memory", help="总结性记忆管理")
    msub = mem.add_subparsers(dest="subcmd", required=True)

    s = msub.add_parser("add", help="写入一条总结性记忆")
    s.add_argument("owner", help="归属角色名或 ID")
    s.add_argument("conclusion", help="精炼结论")
    s.add_argument("--conditions", default="")
    s.add_argument("--tag", action="append", default=[])
    s.add_argument("--visibility", choices=("private", "shared", "public"), default="private")
    s.add_argument("--category", choices=memory.VALID_CATEGORIES, default="fact")
    s.add_argument("--portability", choices=memory.VALID_PORTABILITY, default="project")
    s.add_argument("--importance", type=int, default=3)
    s.add_argument("--sid", default="")
    s.add_argument("--supersedes", default=None)

    s.add_argument("--scope", choices=("user", "project", "role", "task"))
    s.add_argument("--task-id")
    s.add_argument("--expires-at")
    s.add_argument("--turn")
    s = msub.add_parser("explain")
    s.add_argument("reader")
    s.add_argument("--id")
    s.add_argument("--query", default="")
    s.add_argument("--task-id")
    s = msub.add_parser("correct")
    s.add_argument("id")
    s.add_argument("conclusion")
    s = msub.add_parser("freeze")
    s.add_argument("id")
    s.add_argument("--unfreeze", action="store_false", dest="frozen")
    s = msub.add_parser("adopt")
    s.add_argument("id")
    s.add_argument("--task-id", required=True)
    msub.add_parser("candidates").add_argument("--role")
    s = msub.add_parser("search", help="按角色权限多词检索记忆")
    s.add_argument("reader", help="读者角色名或 ID")
    s.add_argument("query", help="检索关键词（支持多词空格分隔）")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--category", default=None)
    s.add_argument("--include-inactive", action="store_true")
    s.add_argument("--task-id")

    s = msub.add_parser("list", help="列出角色可见记忆")
    s.add_argument("reader")
    s.add_argument("--scope", dest="scope_filter", choices=("all", "private", "shared"), default="all")
    s.add_argument("--limit", type=int, default=30)

    s = msub.add_parser("share", help="将私有记忆精准授权给指定同事")
    s.add_argument("id")
    s.add_argument("readers", nargs="*")

    s = msub.add_parser("supersede", help="用新记忆覆盖标记旧记忆为已替代")
    s.add_argument("old_id")
    s.add_argument("new_id")

    s = msub.add_parser("forget", help="彻底遗忘一条记忆")
    s.add_argument("id")

    s = msub.add_parser("consolidate", help="检查冗余记忆或合并压缩多条记忆")
    s.add_argument("owner")
    s.add_argument("--replace", action="append", default=[])
    s.add_argument("--summary", default=None)
    s.add_argument("--importance", type=int, default=4)

    # handoff
    ho = sub.add_parser("handoff", help="跨角色交接单管理")
    hsub = ho.add_subparsers(dest="subcmd", required=True)

    s = hsub.add_parser("list", help="列出交接单")
    s.add_argument("--to", dest="to_role", default=None)
    s.add_argument("--from", dest="from_role", default=None)
    s.add_argument("--status", choices=handoffs.VALID_STATUSES, default=None)

    s = hsub.add_parser("show", help="查看交接单详情")
    s.add_argument("id", type=int)

    s = hsub.add_parser("create", help="创建交接单")
    s.add_argument("--from", dest="from_role", required=True)
    s.add_argument("--to", dest="to_role", required=True)
    s.add_argument("--task", required=True)
    s.add_argument("--summary", required=True)
    s.add_argument("--deliverable", action="append", default=[])
    s.add_argument("--decision", action="append", default=[])
    s.add_argument("--risk", action="append", default=[])
    s.add_argument("--next-action", default="")
    s.add_argument("--sid", default="")

    s.add_argument("--turn")
    for act in ("accept", "done", "cancel"):
        s = hsub.add_parser(act, help=f"标记交接单为 {act}")
        s.add_argument("id", type=int)

    # skill
    sk = sub.add_parser("skill", help="技能扫描、绑定与自生成闭环管理")
    ssub = sk.add_subparsers(dest="subcmd", required=True)

    s = ssub.add_parser("scan", help="扫描全主流宿主与本项目已安装技能")
    s.add_argument("--query", default="")

    s = ssub.add_parser("search", help="搜索外部技能源（local/marketplace/skills.sh/github）")
    s.add_argument("query")
    s.add_argument("--source", choices=("local", "marketplace", "skills.sh", "github"), default="local")
    s.add_argument("--repo", default=None)

    s = ssub.add_parser("acquire", help="获取并校验开源技能包快照")
    s.add_argument("candidate")

    s = ssub.add_parser("bind", help="将本机/项目 SKILL.md 直接绑定到指定角色")
    s.add_argument("role")
    s.add_argument("entry")

    s = ssub.add_parser("unbind", help="解绑角色身上的技能")
    s.add_argument("role")
    s.add_argument("name")

    s = ssub.add_parser("draft", help="为项目生成新技能草稿（.billy/skills/_drafts/<slug>/SKILL.md）")
    s.add_argument("slug", help="技能英文短横线代号，如 ui-audit")
    s.add_argument("--description", "-d", required=True)
    s.add_argument("--body", "-b", default=None, help="正文内容（不传则从 stdin 读取）")
    s.add_argument("--by", dest="created_by", default="role_billy")
    s.add_argument("--bind-hint", default=None)

    ssub.add_parser("drafts", help="列出待转正的技能草稿")

    s = ssub.add_parser("promote", help="将草稿技能转正并绑定到角色")
    s.add_argument("slug")
    s.add_argument("--bind", action="append", default=None)

    # session
    se = sub.add_parser("session", help="会话溯源与跳过回滚")
    sesub = se.add_subparsers(dest="subcmd", required=True)
    s = sesub.add_parser("list")
    s.add_argument("--query", default="")
    s.add_argument("--limit", type=int, default=50)
    s.add_argument("--offset", type=int, default=0)
    s = sesub.add_parser("skip", help="跳过并回滚当前轮次（用户说“这段别记”）")
    s.add_argument("sid")
    s.add_argument("turn")
    s = sesub.add_parser("show", help="查看某次会话的分工摘要")
    s.add_argument("sid")
    s = sesub.add_parser("joint", help="查询多角色协作过的会话")
    s.add_argument("roles", nargs="+")

    return p


def _dispatch_cli(args: argparse.Namespace) -> tuple[str, dict]:
    cmd = args.cmd

    def options():
        return {
            k: v
            for k, v in vars(args).items()
            if k not in ("cmd", "subcmd", "project", "as_json", "host") and v is not None
        }

    if cmd == "doctor":
        return cmd, {}
    if cmd in ("preflight", "backup", "restore"):
        return "db." + cmd, options()
    if cmd == "task":
        return "task." + args.subcmd, options()
    if cmd == "resume":
        return "workflow.resume", options()
    if cmd == "session" and args.subcmd == "list":
        return "session.list", options()
    if cmd == "init":
        data = {"mode": args.mode, "root": args.project or str(Path.cwd()), "migrate_v1": not args.no_migrate}
        if args.split_mode:
            data["split_mode"] = args.split_mode
        if args.style:
            data["style"] = args.style
        if args.lang:
            data["lang"] = args.lang
        return "scope.enable", data
    if cmd == "status":
        return "status", {}
    if cmd == "config":
        data = {}
        if args.split_mode:
            data["split_mode"] = args.split_mode
        if args.style:
            data["style"] = args.style
        if args.lang:
            data["lang"] = args.lang
        if args.budget is not None:
            data["brief_budget_tokens"] = args.budget
        if args.max_roles is not None:
            data["max_active_roles"] = args.max_roles
        if args.spotlight_timeout is not None:
            data["spotlight_timeout_minutes"] = args.spotlight_timeout
        return "scope.config", data
    if cmd == "migrate-v1":
        return "scope.migrate_v1", {}
    if cmd == "scan":
        return "project.scan", {
            "apply": args.apply,
            "only": args.only,
            "max_roles": args.max_roles,
            "history_host": args.history_host,
            "history_sids": args.history_sids,
            "consent": args.consent,
            "import_summaries": args.import_summaries,
            "review_budget": args.review_budget,
        }
    if cmd == "route":
        return "workflow.route", options()
    if cmd == "brief":
        params = options()
        params["handoff_id"] = params.pop("handoff", None)
        params["budget_tokens"] = params.pop("budget", None)
        if args.task_id and params.get("kind") == "work":
            params.pop("kind")
        return "workflow.brief", params
    if cmd == "finish":
        return "workflow.finish", {
            "role": args.role,
            "task": args.task,
            "outcome": args.outcome,
            "to_role": args.to,
            "deliverables": args.deliverable,
            "decisions_summary": args.decision,
            "risks": args.risk,
            "next_action": args.next_action,
            "remember": args.remember,
            "remember_shared": args.remember_shared,
            "abilities_learned": args.learn,
            "execution_id": args.execution_id,
            "task_id": args.task_id,
            "related_id": args.related_id,
            "context_id": args.context_id,
            "parent_sid": args.parent_sid,
            "status": args.status,
            "verification": args.verification,
            "evidence": args.evidence,
            "remaining": args.remaining,
            "complete_handoff_id": args.complete_handoff,
            "sid": args.sid,
            "turn": args.turn,
        }
    if cmd == "abort":
        return "workflow.abort", options()
    if cmd == "dashboard":
        return "workflow.dashboard", {"out_md": args.out_md, "out_html": args.out_html}
    if cmd == "persona":
        sc = args.subcmd
        if sc == "list":
            return "role.list", {}
        if sc == "show":
            return "role.show", {"id": args.role}
        if sc == "create":
            return "role.ensure", {
                "occupation": args.occupation,
                "background": args.background,
                "personality": args.personality,
                "scope_do": args.scope_do,
                "scope_dont": args.scope_dont,
                "abilities": args.ability,
                "triggers": args.trigger,
                "model_hint": args.model_hint,
                "avatar": args.avatar,
                "origin_sid": args.origin_sid,
                "turn": args.turn,
            }
        if sc == "edit":
            return "role.edit", {
                "id": args.role,
                "background": args.background,
                "scope_do": args.scope_do,
                "scope_dont": args.scope_dont,
                "triggers": args.trigger,
                "model_hint": args.model_hint,
                "avatar": args.avatar,
            }
        if sc == "personality":
            return "role.personality", {"id": args.role, "personality": args.text}
        if sc == "rename":
            return "role.rename", {"id": args.role, "name": args.new_name}
        if sc == "learn":
            return "role.learn", {
                "id": args.role,
                "ability": args.ability,
                "sid": args.sid,
                "turn": args.turn,
            }
        if sc == "sleep":
            return "role.state", {"id": args.role, "status": "dormant"}
        if sc == "wake":
            return "role.state", {"id": args.role, "status": "active"}
        if sc == "merge":
            return "role.merge", {"source": args.source, "target": args.target}
        if sc == "delete-preview":
            return "role.delete_preview", {"id": args.role}
        if sc == "delete":
            return "role.delete", {"id": args.role, "keep_shared": args.keep_shared}
        if sc == "export":
            return "role.export", {
                "id": args.role,
                "dest": args.dest,
                "preview": args.preview,
                "include_memories": args.include_memories,
            }
        if sc == "import":
            return "role.import", {"source": args.source, "occupation": args.occupation}
    if cmd == "memory":
        sc = args.subcmd
        if sc in ("explain", "correct", "freeze", "adopt", "candidates"):
            return "memory." + sc, options()
        if sc == "add":
            return "memory.put", {
                "owner": args.owner,
                "conclusion": args.conclusion,
                "conditions": args.conditions,
                "tags": args.tag,
                "visibility": args.visibility,
                "category": args.category,
                "portability": args.portability,
                "importance": args.importance,
                "source_sid": args.sid,
                "supersedes": args.supersedes,
                **{k: v for k, v in options().items() if k in ("task_id", "scope", "expires_at", "turn")},
            }
        if sc == "search":
            return "memory.search", {
                "reader": args.reader,
                "query": args.query,
                "limit": args.limit,
                "category": args.category,
                "include_inactive": args.include_inactive,
                "task_id": args.task_id,
            }
        if sc == "list":
            return "memory.list", {
                "reader": args.reader,
                "scope_filter": args.scope_filter,
                "limit": args.limit,
            }
        if sc == "share":
            return "memory.share", {"id": args.id, "readers": args.readers}
        if sc == "supersede":
            return "memory.supersede", {"old_id": args.old_id, "new_id": args.new_id}
        if sc == "forget":
            return "memory.forget", {"id": args.id}
        if sc == "consolidate":
            return "memory.consolidate", {
                "owner": args.owner,
                "replace_ids": args.replace or None,
                "summary_conclusion": args.summary,
                "importance": args.importance,
            }
    if cmd == "handoff":
        sc = args.subcmd
        if sc == "list":
            return "handoff.list", {
                "to_role": args.to_role,
                "from_role": args.from_role,
                "status": args.status,
            }
        if sc == "show":
            return "handoff.show", {"id": args.id}
        if sc == "create":
            return "handoff.create", {
                "from_role": args.from_role,
                "to_role": args.to_role,
                "task_title": args.task,
                "summary": args.summary,
                "deliverables": args.deliverable,
                "decisions": args.decision,
                "risks": args.risk,
                "next_action": args.next_action,
                "source_sid": args.sid,
                "turn": args.turn,
            }
        return f"handoff.{sc}", {"id": args.id}
    if cmd == "skill":
        sc = args.subcmd
        if sc == "scan":
            return "skill.scan", {"query": args.query}
        if sc == "search":
            return "skill.search", {"query": args.query, "source": args.source, "repo": args.repo}
        if sc == "acquire":
            return "skill.acquire", {"candidate": args.candidate}
        if sc == "bind":
            return "skill.bind", {"id": args.role, "entry": args.entry}
        if sc == "unbind":
            return "skill.unbind", {"id": args.role, "name": args.name}
        if sc == "draft":
            body = args.body if args.body is not None else sys.stdin.read()
            return "skill.draft", {
                "slug": args.slug,
                "description": args.description,
                "body": body,
                "created_by": args.created_by,
                "role_bind_hint": args.bind_hint,
            }
        if sc == "drafts":
            return "skill.drafts", {}
        if sc == "promote":
            return "skill.promote", {"slug": args.slug, "bind_roles": args.bind}
    if cmd == "session":
        sc = args.subcmd
        if sc == "skip":
            return "session.skip", {"sid": args.sid, "turn": args.turn}
        if sc == "show":
            return "session.show", {"sid": args.sid}
        if sc == "joint":
            return "session.joint", {"roles": args.roles}
    raise scope.Error("invalid_command")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    # Mode 2: Direct JSON-stdin protocol (e.g., `python3 billy_cli.py role.ensure` or piped `status`)
    is_json_op = len(argv) == 1 and (
        ("." in argv[0] and not argv[0].startswith("-")) or (argv[0] == "status" and not sys.stdin.isatty())
    )
    if is_json_op:
        raw = sys.stdin.read()
        if argv[0] != "status" or raw.strip().startswith("{"):
            try:
                data = json.loads(raw or "{}")
                if not isinstance(data, dict):
                    raise scope.Error("invalid_request")
                result = execute(argv[0], data)
            except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as error:
                print(json.dumps({"error": str(error)}, ensure_ascii=False))
                return 1
            print(json.dumps(result, ensure_ascii=False))
            return 0

    # Allow --json anywhere in argv (before or after subcommands)
    force_json = False
    if "--json" in argv:
        force_json = True
        argv = [a for a in argv if a != "--json"]

    # Mode 1: Ergonomic CLI subcommands
    parser = _build_parser()
    if not argv:
        parser.print_help()
        return 0
    try:
        args = parser.parse_args(argv)
        if not args.cmd:
            parser.print_help()
            return 0
        if args.cmd == "ui":
            import ui_server

            return ui_server.serve(
                cwd=args.project,
                host=args.host,
                bind_host=args.host_addr,
                port=args.port if args.port is not None else ui_server.DEFAULT_PORT,
                strict_port=args.port is not None,
                demo=args.demo,
                open_browser=not args.no_open,
                foreground=args.foreground,
                stop=args.stop,
            )
        op, data = _dispatch_cli(args)
        result = execute(op, data, cwd=args.project, host=args.host)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as error:
        if force_json:
            print(json.dumps({"error": str(error)}, ensure_ascii=False))
        else:
            print(f"24 Billys error: {error}", file=sys.stderr)
        return 1

    if force_json or args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(_format_human(op, result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
