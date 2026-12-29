#!/usr/bin/env python3
"""Synthetic long-horizon regression and independent CLI stress. No real host data."""
from __future__ import annotations

import argparse
import concurrent.futures
import itertools
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import quality

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/24-billys/scripts"))
import memory
import roles
import routing
import scope
import store
import tasks
import workflow

HOSTS = ("codex", "claude-code", "antigravity", "gemini", "cursor")
QUERY = "帮我调整登录页的表单间距"


@dataclass(frozen=True)
class Size:
    roles: int = 5
    tasks: int = 100
    memories: int = 100
    hosts: int = 1
    days: int = 7
    workers: int = 1


def cases():
    base = Size()
    yield "baseline", base
    for key, values in (("roles", [10, 24, 50]), ("tasks", [1000, 10000]), ("memories", [1000, 10000, 50000]),
                        ("hosts", [3, 5]), ("days", [30, 180]), ("workers", [5, 10, 20])):
        for value in values:
            yield f"{key}={value}", replace(base, **{key: value})
    yield "combined", Size(50, 10000, 50000, 5, 180, 20)


def latency(values):
    return [round(statistics.median(values), 2), round(sorted(values)[math.ceil(len(values)*.95)-1], 2)]


def create_fixture(root, size):
    ctx = scope.enable(root=root, host="codex")
    cards = [roles.master(ctx), roles.ensure(ctx, occupation="前端工程师")]
    for index in range(size.roles - len(cards)):
        cards.append(roles.ensure(ctx, occupation=f"模块{index}工程师"))
    now = datetime.now(timezone.utc)
    stamps = [(now - timedelta(days=i)).isoformat() for i in range(1, size.days + 1)]
    ids = [c["id"] for c in cards]
    with store.database(ctx.directory, project=ctx.project) as db:
        # Bulk fixture load bypasses command validation. All measured work uses normal APIs.
        template = tasks.create(ctx, db, ids[1], "历史用例")
        details = db.execute("SELECT details FROM tasks WHERE id=?", (template["id"],)).fetchone()[0]
        db.execute("DELETE FROM tasks WHERE id=?", (template["id"],))
        db.executemany("""INSERT INTO tasks(id,project,context_id,role_id,title,status,host,sid,created_at,updated_at,details)
                        VALUES(?,?,?,?,?,'delivered',?,?,?,?,?)""",
                       ((f"task_{i}", ctx.project, f"context_{i}", ids[i % size.roles], f"历史模块 {i}",
                         HOSTS[i % size.hosts], f"sid_{i}", stamps[i % size.days], stamps[i % size.days], details)
                        for i in range(size.tasks)))
        db.executemany("""INSERT INTO memories(id,project,owner,conclusion,nonce,visibility,
                        source_host,source_sid,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                       ((f"mem_{i}", ctx.project, ids[i % size.roles], f"批次 {i} 订单幂等检查", str(i),
                         "public" if i % 4 == 0 else "private", HOSTS[i % size.hosts], f"sid_{i % size.tasks}",
                         stamps[i % size.days], stamps[i % size.days]) for i in range(size.memories-2)))
        db.execute("INSERT OR REPLACE INTO settings VALUES('fts_dirty','1')")
        memory.put(ctx, db, ids[2], "登录页表单间距 private sentinel", importance=5)
        mid = memory.put(ctx, db, ids[1], "登录页的表单间距统一为 16px")["id"]
        mode = store.search_mode(db)
    return ctx, ids[1], mid, mode


def cli_round(root, host, rid, i):
    sid = f"stress-{i}"
    title = f"{QUERY} #{i}"

    def command(*args):
        start = time.perf_counter()
        proc = subprocess.run([sys.executable, str(ROOT / "billy"), "--host", host, "--json", *args],
                              capture_output=True, text=True, cwd=root, timeout=90)
        if proc.returncode:
            raise RuntimeError(proc.stdout + proc.stderr)
        return json.loads(proc.stdout), (time.perf_counter()-start)*1000

    packet, begin = command("brief", rid, "--task", title, "--sid", sid, "--mode", "light")
    finish = ["finish", rid, "--task", title, "--sid", sid, "--outcome", f"result-{i}",
              "--execution-id", packet["execution_id"], "--deliverable", f"src/module-{i}.tsx"]
    result, end = command(*finish)
    repeat, _ = command(*finish)
    return dict(packet=packet, begin=begin, end=end,
                correct=(result["task_id"] == packet["task_id"] == repeat["task_id"] and
                         result["execution_id"] == packet["execution_id"] == repeat["execution_id"]))


def run_case(root, name, size, iterations):
    root.mkdir()
    ctx, rid, mid, mode = create_fixture(root, size)
    elapsed = {"route": [], "brief": []}
    errors = 0
    lengths = []
    with store.database(ctx.directory, project=ctx.project) as db:
        prior = None
        for i in range(iterations):
            start = time.perf_counter()
            rec = routing.route(ctx, db, QUERY)["recommendation"]
            elapsed["route"].append((time.perf_counter()-start)*1000)
            start = time.perf_counter()
            packet = workflow.brief(ctx, db, rid, QUERY, mode="light", sid=f"local-{i}", related_id=prior)
            prior = packet["task_id"]
            elapsed["brief"].append((time.perf_counter()-start)*1000)
            lengths.append(packet["estimated_tokens"])
            errors += int(rec["role_id"] != rid or packet["memory_ids"] != [mid] or mid not in packet["brief_markdown"])
            workflow.finish(ctx, db, rid, QUERY, outcome="done", execution_id=packet["execution_id"])
    with concurrent.futures.ThreadPoolExecutor(max_workers=size.workers) as pool:
        results = list(pool.map(lambda i: cli_round(root, HOSTS[i % size.hosts], rid, i), range(size.workers)))
    with store.database(ctx.directory, project=ctx.project) as db:
        for i, result in enumerate(results):
            packet = result["packet"]
            item = tasks.show(ctx, db, packet["task_id"])
            valid = (result["correct"] and packet["memory_ids"] == [mid] and
                     item["host"] == HOSTS[i % size.hosts] and item["sid"] == f"stress-{i}" and
                     item["deliverables"] == [f"src/module-{i}.tsx"] and item["outcome"] == f"result-{i}" and
                     item["status"] == "delivered" and item["feedback"] == "unknown" and len(item["executions"]) == 1)
            errors += int(not valid)
        total, delivered = db.execute("SELECT count(*),sum(status='delivered') FROM tasks").fetchone()
        errors += int(total != delivered or total != size.tasks + iterations + size.workers)
        errors += int(db.execute("SELECT count(*) FROM executions").fetchone()[0] != iterations + size.workers)
        errors += int(db.execute("PRAGMA quick_check").fetchone()[0] != "ok")
        errors += int(db.execute("PRAGMA foreign_key_check").fetchone() is not None)
    return dict(name=name, size=vars(size), search=mode, errors=errors,
                route=latency(elapsed["route"]), brief=latency(elapsed["brief"]),
                cli_brief=latency([r["begin"] for r in results]), cli_finish=latency([r["end"] for r in results]),
                max_estimated_tokens=max(lengths), sqlite_kib=round(ctx.db_path.stat().st_size/1024))


def recovery(root):
    root.mkdir()
    ctx = scope.enable(root=root, host="codex")
    roles.master(ctx)
    rid = roles.ensure(ctx, occupation="前端工程师")["id"]
    failures = []
    with store.database(ctx.directory, project=ctx.project) as db:
        for i, (origin, target) in enumerate(itertools.permutations(HOSTS, 2)):
            before, after = replace(ctx, host=origin), replace(ctx, host=target)
            file = f"src/payment-{i}.tsx"
            title = f"支付按钮改蓝 {i}"
            packet = workflow.brief(before, db, rid, title, sid=f"prior-{i}", criteria="保持对比度")
            tid = packet["task_id"]
            workflow.finish(before, db, rid, title, "蓝色按钮", sid=f"prior-{i}", execution_id=packet["execution_id"],
                            deliverables=[file], next_action="复测移动端", verification="passed")
            rec = routing.route(after, db, "昨天那个按钮，再蓝一点", files=[file])["recommendation"]
            resumed = tasks.resume(after, db, task_id=rec.get("related_id"))["tasks"][0]
            if not (rec.get("related_id") == tid and rec.get("role_id") == rid and rec.get("mode") == "light"
                    and resumed["title"] == title and resumed["deliverables"] == [file] and
                    resumed["criteria"] == "保持对比度" and resumed["next_action"] == "复测移动端" and
                    resumed["feedback"] == "unknown" and resumed["host"] == origin):
                failures.append([origin, target])
    return dict(samples=20, failures=failures)


def run(iterations):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        # Keep only the process environment needed for running Python on each OS.
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "TMPDIR", "LANG") if k in os.environ}
        env.update(HOME=temp, USERPROFILE=temp, BILLY_HOME=str(root / "home"), BILLY_CODEX_RPC_DISABLE="1",
                   PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        with patch.dict(os.environ, env, clear=True):
            rows = []
            for i, (name, size) in enumerate(cases()):
                row = run_case(root / str(i), name, size, iterations)
                rows.append(row)
                print(name, row["brief"], "errors", row["errors"], file=sys.stderr, flush=True)
            return dict(python=platform.python_version(), platform=platform.system(), iterations=iterations,
                        rows=rows, recovery=recovery(root / "recovery"), quality=quality.evaluate())


def report(data):
    lines = [
        "# v3 本地规模与恢复验证",
        "",
        "在仓库根目录执行 `python3 benchmarks/validate_scale.py --report benchmarks/SCALE.md`。"
        "单独核对固定标签可执行 `python3 benchmarks/quality.py`。所有工作区、角色卡和数据库都在临时目录。",
        "",
        f"本轮使用 {data['platform']}、Python {data['python']}、{data['rows'][0]['search']}。"
        f"每档进程内跑 {data['iterations']} 轮路由、轻量简报和收尾。另有与并发数相同的独立工作者，"
        "每位分别启动三个 Python 进程，调用简报、收尾和原样重放。每个进程走实际 CLI 入口和项目锁。"
        "单工作者档的 CLI 仅测一次，不能据此判断尾部延迟。",
        "",
        "## 分档结果",
        "",
        "基准档有 5 个角色、100 项任务、100 条记忆、1 个宿主标签、7 天时间跨度和 1 路 CLI。"
        "单变量各档只改列出的维度。组合档同时使用 50 个角色、1 万项任务、5 万条记忆、5 种宿主、180 天跨度和 20 路 CLI。"
        "历史样本用批量 SQL 填充，时间跨度按历史时间戳模拟。成本不含批量造数。每个工作者都以相同角色接不同订单。",
        "",
        "耗时单位为毫秒，每格依次列中位数和 P95（向上取整的顺序统计量）。简报取进程内最大估算 Token 数。"
        "空间统计关闭连接后的 SQLite 主文件，不含 Markdown、宿主记录和临时日志。",
        "",
        "| 档位 | 路由 | 简报 | CLI 简报 | CLI 收尾 | 简报估算 | SQLite KiB | 错误 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in data["rows"]:
        pairs = [f"{row[k][0]:.2f} / {row[k][1]:.2f}" for k in ("route", "brief", "cli_brief", "cli_finish")]
        lines.append("| " + " | ".join([row["name"], *pairs, str(row["max_estimated_tokens"]),
                                        str(row["sqlite_kib"]), str(row["errors"])]) + " |")
    recovery = data["recovery"]
    samples = recovery["samples"]
    total = sum(r["size"]["workers"] for r in data["rows"])
    lines.extend([
        "",
        f"{total} 个独立 CLI 工作流，合计 {3*total} 次调用。校验实际注入的 ID、任务 ID、执行 ID、宿主、SID、"
        "交付物、结果、反馈未知、每任务一次执行、重放回执、任务总数、SQLite 快速检查和外键完整性。"
        "错误列为断言失败计数。CLI 收尾耗时仅计首次执行。",
        "",
        "## 模拟跨宿主与固定标注",
        "",
        f"跨宿主模拟恢复 {samples-len(recovery['failures'])}/{samples}。"
        "codex、claude-code、antigravity、gemini 和 cursor 两两有向切换，提供文件线索，"
        "检查关联交付、原负责人、标题、文件、验收条件、下一步和反馈状态。全程使用模拟标签，未接入原生会话。",
        "",
        "| synthetic-v1 组别 | 命中 |",
        "|---|---:|",
    ])
    for group, item in data["quality"]["routing"].items():
        lines.append(f"| {group} | {item['correct']}/{item['samples']} |")
    simple = data["quality"]["simple"]
    lines.extend(["", f"简单任务误派 {len(simple['errors'])}/{simple['samples']}。下表按实际进入简报的 ID 计数。",
                  "", "| 检索模式 | 关键经验 | 无关 | 过期或越权 |", "|---|---:|---:|---:|"])
    for mode, item in data["quality"]["recall"].items():
        lines.append(f"| {mode} | {item['hits']}/{item['samples']} | {item['irrelevant']} | {item['expired_or_private']} |")
    lines.extend([
        "",
        "## 发现与限制",
        "",
        "最初的标注实验中，“检查”和“重试”导致两条弱相关经验进入简报。压力样例还发现，"
        "工单编号 #0 会命中“批次 0”。现有回归覆盖强词组优先、混合文本中的孤立数字、权限和过期限制。"
        "首轮压力样例中，5 万条记忆的简报约 171 毫秒，主要开销来自重复子串扫描。"
        "FTS5 可用且命中足够强的词组时，先按行号和置顶索引筛选。其余情况保留子串降级。",
        "",
        "时间分布、干扰记忆和任务标题均为合成固定样本。上述优化也使用了这些样本，结果只适合作为回归依据。"
        "实际项目语言、超多宽泛命中、宿主兼容性、长期偏好遵守率与模型费用需要独立验证。",
    ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    data = run(max(1, args.iterations))
    if args.report:
        args.report.write_text(report(data), encoding="utf8")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    if any(r["errors"] for r in data["rows"]) or data["recovery"]["failures"]:
        raise SystemExit(1)
