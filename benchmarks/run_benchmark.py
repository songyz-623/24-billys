#!/usr/bin/env python3
"""Reproducible, zero-dependency benchmark for 24 Billys v3.

Measures three verifiable dimensions in an isolated temporary workspace:
1. Context Token Savings: Single-Window Carryover & Flat All-Memory Dump vs. `billy brief` (RBAC + FTS5).
2. Private Memory Isolation & Scaling: Cross-role leakage rate and brief size as project memories grow (20 -> 200).
3. Local Engine Overhead: Wall-clock latency (median / p95) of route, brief, finish, abort, and scan (all 0 LLM tokens).

Usage:
    python3 benchmarks/run_benchmark.py
    python3 benchmarks/run_benchmark.py --json
    python3 benchmarks/run_benchmark.py --out-md benchmarks/RESULTS.md
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "24-billys" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import memory  # noqa: E402
import project_scan  # noqa: E402
import roles  # noqa: E402
import scope  # noqa: E402
import store  # noqa: E402
import workflow  # noqa: E402


def approx_tokens(text: str) -> int:
    """Consistent cross-language token estimator matching workflow._approx_tokens."""
    return workflow._approx_tokens(text)


# Realistic 4-persona engineering team
TEAM_SPECS = (
    {
        "occupation": "Designer",
        "background": "Product & UI/UX designer focused on calm, high-contrast interfaces and accessible flows.",
        "personality": "Opinionated about visual hierarchy, tactile spacing, and WCAG AA contrast.",
        "scope_do": "Design tokens, interaction flows, empty states, and visual specs",
        "scope_dont": "Never modify backend SQL schemas or deployment scripts",
        "abilities": ["Design systems & typography scales", "Interactive prototype specs", "WCAG AA audits"],
        "triggers": ["design", "ui", "ux", "layout", "theme", "css", "tokens"],
    },
    {
        "occupation": "Architect",
        "background": "Systems architect specializing in deterministic data models, SQLite WAL, and API contracts.",
        "personality": "Prefers boring, deterministic schemas over clever abstractions.",
        "scope_do": "Database schemas, API contracts, timezone/concurrency invariants, and failure boundaries",
        "scope_dont": "Never tweak CSS styling or marketing copy",
        "abilities": ["SQLite WAL & FTS5 indexing", "API contract design", "Zero-downtime migrations"],
        "triggers": ["architecture", "schema", "api", "database", "sqlite", "contract"],
    },
    {
        "occupation": "Engineer",
        "background": "Pragmatic full-stack engineer shipping minimal-dependency, well-tested features.",
        "personality": "Writes small focused diffs and proves every fix with a failing test first.",
        "scope_do": "Implement API endpoints, UI components, and unit tests",
        "scope_dont": "Never change product scope without Architect or Designer sign-off",
        "abilities": ["Python & TypeScript implementation", "Deterministic unit testing", "Performance tuning"],
        "triggers": ["code", "implement", "fix", "bug", "endpoint", "refactor"],
    },
    {
        "occupation": "QA",
        "background": "Adversarial QA engineer focused on boundary fuzzing, DST edge cases, and release gates.",
        "personality": "Skeptical until edge cases pass deterministically under strict assertions.",
        "scope_do": "Regression matrices, boundary fuzzing, bug reproduction, and release checklists",
        "scope_dont": "Never silently patch production code without filing a handoff",
        "abilities": ["Boundary & timezone testing", "Concurrency race reproduction", "Release verification"],
        "triggers": ["test", "qa", "regression", "edge case", "verify", "audit"],
    },
)

STAGE_TEMPLATES = (
    (
        "Designer",
        "Architect",
        "Design module {i} UI tokens and keyboard navigation layout",
        "Shipped obsidian-navy surface tokens, 44px touch targets, and focus-ring hierarchy for module {i}.",
        "Designer private preference #{i}: avoid neon purple gradients; keep module {i} cards under 3 lines with 16px rhythm.",
        "Shared UI spec #{i}: all primary buttons in module {i} enforce 44x44px hit area and WCAG AA >= 4.5:1 contrast.",
        "src/styles/module_{i}_tokens.css",
    ),
    (
        "Architect",
        "Engineer",
        "Define module {i} SQLite schema, WAL indexing, and API contract",
        "Locked deterministic SQLite table schema and idempotent JSON API contract for module {i}.",
        "Architect private note #{i}: keep WAL autocheckpoint at 1000 pages and avoid nested triggers on module {i} bulk writes.",
        "Shared API contract #{i}: module {i} endpoints return ISO-8601 UTC timestamps paired with original IANA timezone IDs.",
        "docs/rfc/module_{i}_schema.md",
    ),
    (
        "Engineer",
        "QA",
        "Implement module {i} backend endpoint, UI component, and unit tests",
        "Implemented module {i} API and UI view with 14 passing unit tests and p95 latency under 12ms.",
        "Engineer private habit #{i}: run unittest under both TZ=UTC and TZ=America/Los_Angeles before finalizing module {i}.",
        "Shared impl fact #{i}: module {i} evaluates recurring windows lazily in 30-day chunks to cap memory usage.",
        "src/module_{i}/handler.py",
    ),
    (
        "QA",
        "Designer",
        "Verify module {i} boundary edge cases, DST transitions, and regression matrix",
        "Verified module {i} regression suite; caught and logged DST spring-forward boundary pitfall.",
        "QA private fuzz seed #{i}: seed 0x24B{i:02X} reproduces overlapping multi-day range rendering in module {i}.",
        "Shared pitfall #{i}: non-existent 02:30 local wall time on DST spring-forward must shift forward to 03:00 in module {i}.",
        "tests/test_module_{i}_regression.py",
    ),
)

# Typical raw working transcript + tool output per engineering turn (~1,400 tokens)
SIMULATED_RAW_TURN_TOKENS = 1400


def bench_context_relay(total_turns: int = 20) -> dict:
    """Compare per-turn and cumulative prompt tokens across 20 multi-role turns."""
    with tempfile.TemporaryDirectory(prefix="billy-bench-relay-") as td:
        proj = Path(td) / "bench-app"
        proj.mkdir()
        ctx = scope.Scope(proj / ".billy", str(proj), False, "cli")
        scope.materialize(ctx)
        roles.master(ctx)

        role_ids: dict[str, str] = {}
        all_role_cards_text = []
        for spec in TEAM_SPECS:
            card = roles.ensure(ctx, **spec)
            role_ids[spec["occupation"]] = card["id"]
            all_role_cards_text.append(
                f"## {spec['occupation']}\nBackground: {spec['background']}\n"
                f"Personality: {spec['personality']}\nDo: {spec['scope_do']}\nDon't: {spec['scope_dont']}\n"
                f"Abilities: {'; '.join(spec['abilities'])}"
            )
        all_cards_tokens = approx_tokens("\n\n".join(all_role_cards_text))

        all_memories_blob: list[str] = []
        all_handoffs_blob: list[str] = []
        cumulative_single_window = 0
        cumulative_flat_dump = 0
        cumulative_billy = 0
        checkpoints: dict[int, dict] = {}
        last_handoff_id: int | None = None

        with store.database(ctx.directory) as db:
            for turn in range(1, total_turns + 1):
                occ, next_occ, task_tpl, out_tpl, priv_tpl, pub_tpl, deliv_tpl = STAGE_TEMPLATES[(turn - 1) % 4]
                rid = role_ids[occ]
                next_rid = role_ids[next_occ]
                task = task_tpl.format(i=turn)
                outcome = out_tpl.format(i=turn)
                priv_note = priv_tpl.format(i=turn)
                pub_note = pub_tpl.format(i=turn)
                deliv = deliv_tpl.format(i=turn)

                # 1. 24 Billys: isolated brief (RBAC + FTS5 + token budget)
                b_res = workflow.brief(ctx, db, rid, task, handoff_id=last_handoff_id)
                billy_tok = b_res["estimated_tokens"]

                # 2. Baseline A: Single-window carryover (all role instructions + all prior raw turns + current task)
                single_win_tok = all_cards_tokens + (turn - 1) * SIMULATED_RAW_TURN_TOKENS + approx_tokens(task)

                # 3. Baseline B: Flat All-Memory Dump (fresh window, but dumps all role cards + all memories + all handoffs)
                flat_dump_tok = (
                    all_cards_tokens
                    + approx_tokens("\n".join(all_memories_blob))
                    + approx_tokens("\n".join(all_handoffs_blob))
                    + approx_tokens(task)
                )

                cumulative_single_window += single_win_tok
                cumulative_flat_dump += flat_dump_tok
                cumulative_billy += billy_tok

                if turn in (1, 5, 10, 20, total_turns):
                    checkpoints[turn] = {
                        "turn": turn,
                        "role": occ,
                        "single_window_tokens": single_win_tok,
                        "flat_dump_tokens": flat_dump_tok,
                        "billy_brief_tokens": billy_tok,
                        "savings_vs_single_window_pct": round((1 - billy_tok / max(single_win_tok, 1)) * 100, 1),
                        "savings_vs_flat_dump_pct": round((1 - billy_tok / max(flat_dump_tok, 1)) * 100, 1),
                    }

                # Finish turn & persist distilled private + public memories + structured handoff
                f_res = workflow.finish(
                    ctx,
                    db,
                    role=rid,
                    task=task,
                    outcome=outcome,
                    to_role=next_rid,
                    deliverables=[deliv],
                    risks=[f"Verify edge case #{turn} under negative UTC offset"],
                    next_action=f"Pick up {deliv} and continue module {turn + 1}",
                    remember=[{"conclusion": priv_note, "tags": [occ.lower(), f"mod{turn}"], "importance": 4}],
                    remember_shared=[{"conclusion": pub_note, "tags": ["shared", f"mod{turn}"], "importance": 4}],
                    complete_handoff_id=last_handoff_id,
                )
                last_handoff_id = f_res["created_handoff"]["id"] if f_res.get("created_handoff") else None
                all_memories_blob.append(f"[{occ}|private] {priv_note}")
                all_memories_blob.append(f"[{occ}|public] {pub_note}")
                all_handoffs_blob.append(f"#{last_handoff_id} {occ}->{next_occ}: {task} | {outcome} | {deliv}")

        return {
            "total_turns": total_turns,
            "simulated_raw_turn_tokens": SIMULATED_RAW_TURN_TOKENS,
            "checkpoints": [checkpoints[k] for k in sorted(checkpoints)],
            "cumulative": {
                "single_window_tokens": cumulative_single_window,
                "flat_dump_tokens": cumulative_flat_dump,
                "billy_brief_tokens": cumulative_billy,
                "savings_vs_single_window_pct": round((1 - cumulative_billy / max(cumulative_single_window, 1)) * 100, 1),
                "savings_vs_flat_dump_pct": round((1 - cumulative_billy / max(cumulative_flat_dump, 1)) * 100, 1),
            },
        }


def bench_isolation_and_scaling() -> dict:
    """Measure cross-role private memory isolation (RBAC) and brief-size stability from 20 to 200 memories."""
    rows = []
    for total_mems in (20, 60, 120, 200):
        with tempfile.TemporaryDirectory(prefix=f"billy-bench-scale-{total_mems}-") as td:
            proj = Path(td) / "scale-app"
            proj.mkdir()
            ctx = scope.Scope(proj / ".billy", str(proj), False, "cli")
            scope.materialize(ctx)
            roles.master(ctx)
            rids = {s["occupation"]: roles.ensure(ctx, **s)["id"] for s in TEAM_SPECS}

            other_private_markers: list[str] = []
            flat_lines: list[str] = []
            with store.database(ctx.directory) as db:
                occs = list(rids.keys())
                for idx in range(total_mems):
                    occ = occs[idx % len(occs)]
                    rid = rids[occ]
                    is_private = (idx % 3) != 0  # ~67% private, ~33% public
                    vis = "private" if is_private else "public"
                    marker = f"SECRET_{occ.upper()}_{idx:03d}" if is_private else f"PUBLIC_{idx:03d}"
                    text = f"{marker}: Architectural or workflow guideline #{idx} for {occ} handling module validation and caching."
                    memory.put(
                        ctx,
                        db,
                        owner=rid,
                        conclusion=text,
                        tags=[occ.lower(), "caching", "validation"],
                        visibility=vis,
                        category="pattern",
                        importance=4 if (idx % 5 == 0) else 3,
                    )
                    flat_lines.append(text)
                    if is_private and occ != "Engineer":
                        other_private_markers.append(marker)

                brief_res = workflow.brief(
                    ctx,
                    db,
                    rids["Engineer"],
                    "Implement caching and validation endpoint for module release",
                )
                md = brief_res["brief_markdown"]
                leaked = sum(1 for m in other_private_markers if m in md)
                flat_tok = approx_tokens("\n".join(flat_lines))
                billy_tok = brief_res["estimated_tokens"]
                rows.append({
                    "total_memories": total_mems,
                    "other_roles_private_count": len(other_private_markers),
                    "leaked_private_count": leaked,
                    "isolation_pct": round((1 - leaked / max(len(other_private_markers), 1)) * 100, 1),
                    "flat_memory_dump_tokens": flat_tok,
                    "billy_brief_tokens": billy_tok,
                    "token_reduction_pct": round((1 - billy_tok / max(flat_tok, 1)) * 100, 1),
                })
    return {"scaling_rows": rows}


def bench_latency(iterations: int = 20) -> dict:
    """Measure real local wall-clock latency (median & p95 ms) for core zero-LLM-token commands."""
    with tempfile.TemporaryDirectory(prefix="billy-bench-lat-") as td:
        proj = Path(td) / "lat-app"
        proj.mkdir()
        ctx = scope.Scope(proj / ".billy", str(proj), False, "cli")
        scope.materialize(ctx)
        roles.master(ctx)
        rids = {s["occupation"]: roles.ensure(ctx, **s)["id"] for s in TEAM_SPECS}

        with store.database(ctx.directory) as db:
            # Seed 40 memories so FTS5 queries run against a realistic index
            for i in range(40):
                occ = TEAM_SPECS[i % 4]["occupation"]
                memory.put(
                    ctx,
                    db,
                    owner=rids[occ],
                    conclusion=f"Guideline #{i}: keep SQLite WAL queries indexed and UI contrast WCAG AA compliant.",
                    tags=["sqlite", "ui", f"item{i}"],
                    visibility="private" if i % 2 == 0 else "public",
                    importance=4 if i < 6 else 3,
                )

            def _measure(fn) -> dict:
                samples = []
                for _ in range(iterations):
                    t0 = time.perf_counter()
                    fn()
                    samples.append((time.perf_counter() - t0) * 1000.0)
                samples.sort()
                p95_idx = min(len(samples) - 1, int(len(samples) * 0.95))
                return {
                    "median_ms": round(statistics.median(samples), 2),
                    "p95_ms": round(samples[p95_idx], 2),
                    "llm_tokens": 0,
                }

            route_stats = _measure(lambda: workflow.route(ctx, db, "Implement SQLite API endpoint with tests"))
            runs = []
            brief_stats = _measure(lambda: runs.append(workflow.brief(
                ctx, db, rids["Engineer"], "Implement SQLite API endpoint"
            )["execution_id"]))
            abort_stats = _measure(lambda: workflow.abort(ctx, db, rids["Engineer"], reason="bench", execution_id=runs.pop()))
            finish_stats = _measure(lambda: workflow.finish(
                ctx,
                db,
                role=rids["Engineer"],
                task="Implement SQLite API endpoint",
                outcome="Shipped endpoint with unit tests",
                to_role=rids["QA"],
            ))

        # Also measure real zero-token `billy scan` on the 24-billys repository itself (read-only)
        scan_samples = []
        with tempfile.TemporaryDirectory(prefix="billy-bench-scan-") as sd:
            scan_ctx = scope.Scope(Path(sd) / ".billy", str(ROOT), False, "cli")
            scope.materialize(scan_ctx)
            roles.master(scan_ctx)
            with store.database(scan_ctx.directory) as sdb:
                for _ in range(min(10, iterations)):
                    t0 = time.perf_counter()
                    scan_res = project_scan.scan_project(scan_ctx, sdb, apply=False)
                    scan_samples.append((time.perf_counter() - t0) * 1000.0)
        scan_samples.sort()
        scan_stats = {
            "median_ms": round(statistics.median(scan_samples), 2),
            "p95_ms": round(scan_samples[min(len(scan_samples) - 1, int(len(scan_samples) * 0.95))], 2),
            "files_scanned": scan_res["files_scanned"],
            "llm_tokens": 0,
        }

    return {
        "iterations": iterations,
        "ops": {
            "workflow.route": route_stats,
            "workflow.brief": brief_stats,
            "workflow.finish": finish_stats,
            "workflow.abort": abort_stats,
            "project.scan (repo)": scan_stats,
        },
    }


def format_markdown(report: dict) -> str:
    env = report["environment"]
    relay = report["context_relay"]
    cum = relay["cumulative"]
    iso = report["isolation_and_scaling"]
    lat = report["latency"]

    lines = [
        "# 24 Billys Reproducible Benchmark Results",
        "",
        f"- **Environment**: Python `{env['python']}` on `{env['platform']}` (`{env['machine']}`)",
        "- **Dependencies**: Zero third-party packages (Python stdlib + SQLite WAL/FTS5 only)",
        "These are character-based prompt estimates. They exclude coordination, full transcripts, caching, retries and model usage. Actual cost is unknown.",
        "",
        "- **Reproduce locally**: `python3 benchmarks/run_benchmark.py`",
        "",
        f"## 1. Context Token Savings ({relay['total_turns']}-Turn Multi-Role Relay)",
        "",
        f"Simulates 4 specialists (`Designer`, `Architect`, `Engineer`, `QA`) collaborating across {relay['total_turns']} rounds "
        f"(assuming ~{relay['simulated_raw_turn_tokens']:,} raw working tokens/turn in a single-window baseline, "
        "plus 1 private + 1 public distilled memory and 1 structured handoff per turn).",
        "",
        "| Turn | Active Role | Single-Window Carryover | Flat All-Memory Dump | **24 Billys (`brief`)** | Saved vs. Single-Window | Saved vs. Flat Dump |",
        "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cp in relay["checkpoints"]:
        lines.append(
            f"| #{cp['turn']} | {cp['role']} | {cp['single_window_tokens']:,} tok | "
            f"{cp['flat_dump_tokens']:,} tok | **{cp['billy_brief_tokens']:,} tok** | "
            f"**{cp['savings_vs_single_window_pct']}%** | **{cp['savings_vs_flat_dump_pct']}%** |"
        )
    lines.extend([
        f"| **{relay['total_turns']}-Turn Total** | **4-Role Team** | **{cum['single_window_tokens']:,} tok** | "
        f"**{cum['flat_dump_tokens']:,} tok** | **{cum['billy_brief_tokens']:,} tok** | "
        f"**{cum['savings_vs_single_window_pct']}%** | **{cum['savings_vs_flat_dump_pct']}%** |",
        "",
        "## 2. Cross-Role Private Memory Isolation & Scaling (20 -> 200 Memories)",
        "",
        "Measures how `billy brief` scales for `Engineer` as total project memories grow (67% private across 4 roles, 33% team-public):",
        "",
        "| Total Memories | Other Roles' Private Notes | Cross-Role Leakage | RBAC Isolation | Flat Dump Tokens | **24 Billys Brief** | Token Reduction |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in iso["scaling_rows"]:
        lines.append(
            f"| {r['total_memories']} | {r['other_roles_private_count']} | {r['leaked_private_count']} | "
            f"**{r['isolation_pct']}%** | {r['flat_memory_dump_tokens']:,} tok | "
            f"**{r['billy_brief_tokens']:,} tok** | **{r['token_reduction_pct']}%** |"
        )
    lines.extend([
        "",
        f"## 3. Local Engine Overhead ({lat['iterations']} Iterations, Zero LLM Calls)",
        "",
        "| Operation | Median Latency | p95 Latency | LLM Tokens Used |",
        "| :--- | ---: | ---: | ---: |",
    ])
    for op_name, stats in lat["ops"].items():
        extra = f" ({stats['files_scanned']} files)" if "files_scanned" in stats else ""
        lines.append(
            f"| `{op_name}`{extra} | **{stats['median_ms']} ms** | {stats['p95_ms']} ms | **{stats['llm_tokens']}** |"
        )
    lines.append("")
    return "\n".join(lines)


def run_all(*, turns: int = 20, iterations: int = 20) -> dict:
    return {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.system(),
            "machine": platform.machine(),
        },
        "context_relay": bench_context_relay(total_turns=turns),
        "isolation_and_scaling": bench_isolation_and_scaling(),
        "latency": bench_latency(iterations=iterations),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run reproducible 24 Billys v3 benchmarks.")
    parser.add_argument("--turns", type=int, default=20, help="Number of relay turns to simulate (default: 20)")
    parser.add_argument("--iterations", type=int, default=20, help="Latency benchmark iterations (default: 20)")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output raw JSON")
    parser.add_argument("--out-md", default=None, help="Optional path to write Markdown results")
    args = parser.parse_args(argv)

    report = run_all(turns=args.turns, iterations=args.iterations)
    if args.out_md:
        out_path = Path(args.out_md).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(format_markdown(report), encoding="utf8")

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
