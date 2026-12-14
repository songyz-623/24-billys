"""Tests for zero-dependency 'billy scan' project analysis, team proposal, and idempotent apply."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from support import BillyCase, ROOT


class ProjectScanTests(BillyCase):
    def run_cli(self, args):
        return subprocess.run(
            [sys.executable, str(ROOT / "billy"), *args],
            text=True, capture_output=True, cwd=self.cwd, env=self.env,
        )

    def test_fullstack_dry_run_then_selective_and_idempotent_apply(self):
        root = Path(self.cwd)
        (root / "package.json").write_text(json.dumps({
            "name": "demo-app",
            "dependencies": {"react": "^18.0.0", "tailwindcss": "^3.4.0"},
            "devDependencies": {"vitest": "^1.0.0"},
            "scripts": {"test": "vitest"},
        }), encoding="utf8")
        (root / "pyproject.toml").write_text('[project]\ndependencies = ["fastapi", "pytest"]\n', encoding="utf8")
        (root / "src" / "components").mkdir(parents=True)
        (root / "src" / "components" / "App.tsx").write_text("export const App = () => null;\n", encoding="utf8")
        (root / "src" / "components" / "Nav.tsx").write_text("export const Nav = () => null;\n", encoding="utf8")
        (root / "api").mkdir()
        (root / "api" / "main.py").write_text("from fastapi import FastAPI\n", encoding="utf8")
        (root / "tests").mkdir()
        (root / "tests" / "test_api.py").write_text("def test_ok(): pass\n", encoding="utf8")
        (root / "Dockerfile").write_text("FROM python:3.11-slim\n", encoding="utf8")
        # Noise inside node_modules MUST be ignored
        (root / "node_modules" / "fake-ml").mkdir(parents=True)
        (root / "node_modules" / "fake-ml" / "train.ipynb").write_text("{}", encoding="utf8")

        self.assertEqual(self.run_cli(["init", "--lang", "zh-CN"]).returncode, 0)

        # 1. Dry-run scan proposes tailored specialists without mutating .billy/
        dry = self.run_cli(["--json", "scan", "--max", "5"])
        self.assertEqual(dry.returncode, 0, dry.stderr)
        data = json.loads(dry.stdout)
        self.assertFalse(data["applied"])
        self.assertIn("React", data["stack"])
        self.assertIn("FastAPI", data["stack"])
        self.assertNotIn("Data / ML", data["stack"])  # node_modules ignored
        proposed = {p["occupation"] for p in data["proposals"]}
        self.assertTrue({"前端", "后端", "测试"}.issubset(proposed))
        # Dry-run MUST NOT create any roles beyond Billy
        listed = json.loads(self.run_cli(["--json", "persona", "list"]).stdout)
        self.assertEqual(listed["active_count"], 1)

        # 2. Selective --apply --only creates ONLY requested specialists + shared stack memory
        app1 = self.run_cli(["--json", "scan", "--apply", "--only", "前端,后端"])
        self.assertEqual(app1.returncode, 0, app1.stderr)
        res1 = json.loads(app1.stdout)
        self.assertTrue(res1["applied"])
        self.assertEqual({r["name"] for r in res1["created_roles"]}, {"前端", "后端"})
        self.assertIsNotNone(res1["saved_memory_id"])

        # 3. Re-running full --apply is idempotent: skips existing 前端/后端, creates remaining, updates single stack memory
        app2 = self.run_cli(["--json", "scan", "--apply", "--max", "4"])
        self.assertEqual(app2.returncode, 0, app2.stderr)
        res2 = json.loads(app2.stdout)
        self.assertTrue({"前端", "后端"}.issubset(set(res2["skipped_existing"])))
        self.assertEqual(res2["saved_memory_id"], res1["saved_memory_id"])

    def test_single_layer_python_cli_stays_restrained_and_supports_english(self):
        root = Path(self.cwd)
        (root / "cli.py").write_text("print('hi')\n", encoding="utf8")
        (root / "core.py").write_text("def run(): return 1\n", encoding="utf8")
        (root / "tests").mkdir()
        (root / "tests" / "test_core.py").write_text("def test_run(): assert True\n", encoding="utf8")

        self.assertEqual(self.run_cli(["init", "--lang", "en"]).returncode, 0)
        res = json.loads(self.run_cli(["--json", "scan"]).stdout)
        names = [p["occupation"] for p in res["proposals"]]
        self.assertEqual(names, ["Engineer", "QA Engineer"])

        # Human-readable output smoke check
        human = self.run_cli(["scan"])
        self.assertEqual(human.returncode, 0)
        self.assertIn("Project Scan Report", human.stdout)
        self.assertIn("billy scan --apply", human.stdout)
