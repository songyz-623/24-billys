"""Smoke & invariant tests for the reproducible 24 Billys benchmark suite."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks" / "run_benchmark.py"


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_json_output_and_core_invariants(self):
        res = subprocess.run(
            [sys.executable, str(BENCH), "--turns", "10", "--iterations", "5", "--json"],
            text=True,
            capture_output=True,
            cwd=str(ROOT),
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)

        # 1. Context token savings vs single-window & flat dump
        cum = data["context_relay"]["cumulative"]
        self.assertGreater(cum["savings_vs_single_window_pct"], 80.0)
        self.assertGreater(cum["savings_vs_flat_dump_pct"], 30.0)

        # 2. Zero cross-role private memory leakage at every memory scale (20 -> 200)
        rows = data["isolation_and_scaling"]["scaling_rows"]
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["leaked_private_count"], 0)
            self.assertEqual(row["isolation_pct"], 100.0)
        # At 200 memories, brief stays compact with >80% reduction vs flat dump
        self.assertGreater(rows[-1]["token_reduction_pct"], 80.0)

        # 3. All core operations use 0 LLM tokens and complete fast locally
        for op_stats in data["latency"]["ops"].values():
            self.assertEqual(op_stats["llm_tokens"], 0)
            self.assertLess(op_stats["median_ms"], 500.0)


if __name__ == "__main__":
    unittest.main()
