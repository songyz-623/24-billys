"""Zero-dependency static project scanner & specialist team proposer ('billy scan')."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import i18n
import memory
import role_skills
import roles
import scope
import sessions
import routing
import store

IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".billy", ".idea", ".vscode", ".next", ".nuxt", ".svelte-kit",
    ".turbo", ".cache", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv", "venv",
    "env", "__pycache__", "node_modules", "dist", "build", "out", "target", "vendor",
    "coverage", "Pods", ".gradle", ".dart_tool", ".terraform",
}

MAX_SCAN_DEPTH = 4
MAX_FILES_VISITED = 2500
MAX_READ_BYTES = 32768

FRONTEND_DEPS = {
    "react", "react-dom", "next", "vue", "nuxt", "svelte", "@sveltejs/kit", "astro",
    "@angular/core", "solid-js", "vite", "tailwindcss", "preact", "lit",
}
DESIGN_DEPS = {
    "tailwindcss", "@storybook/react", "@storybook/vue3", "storybook", "radix-ui",
    "@radix-ui/react-dialog", "framer-motion", "styled-components", "shadcn-ui",
}
BACKEND_JS_DEPS = {
    "express", "fastify", "@nestjs/core", "koa", "hono", "@trpc/server",
    "prisma", "@prisma/client", "drizzle-orm", "typeorm", "sequelize", "mongoose", "pg", "mysql2", "ioredis",
}
MOBILE_DEPS = {"react-native", "expo", "@capacitor/core", "@ionic/react"}
TEST_JS_DEPS = {"vitest", "jest", "@playwright/test", "playwright", "cypress", "mocha", "@testing-library/react"}
DATA_PY_DEPS = {"pandas", "numpy", "torch", "pytorch", "tensorflow", "scikit-learn", "transformers", "dbt-core", "polars"}
BACKEND_PY_DEPS = {"fastapi", "django", "flask", "starlette", "tornado", "aiohttp", "sqlalchemy", "sqlmodel", "celery", "alembic"}
TEST_PY_DEPS = {"pytest", "playwright", "hypothesis", "tox", "nox"}


def _safe_read(path: Path) -> str:
    try:
        with path.open("rb") as f:
            return f.read(MAX_READ_BYTES).decode("utf8", errors="ignore")
    except OSError:
        return ""


def _parse_package_json(path: Path) -> tuple[set[str], dict[str, str]]:
    raw = _safe_read(path)
    if not raw:
        return set(), {}
    try:
        data = json.loads(raw)
    except ValueError:
        return set(), {}
    if not isinstance(data, dict):
        return set(), {}
    deps: set[str] = set()
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        blk = data.get(section)
        if isinstance(blk, dict):
            deps.update(str(k).lower() for k in blk)
    scripts = data.get("scripts") if isinstance(data.get("scripts"), dict) else {}
    return deps, {str(k): str(v) for k, v in scripts.items()}


def _parse_py_deps(text: str) -> set[str]:
    low = text.lower()
    found: set[str] = set()
    for pkg in (BACKEND_PY_DEPS | DATA_PY_DEPS | TEST_PY_DEPS | {"pydantic", "uvicorn", "gunicorn"}):
        if re.search(r"(?<![a-z0-9_-])" + re.escape(pkg) + r"(?![a-z0-9_-])", low):
            found.add(pkg)
    return found


def _collect_signals(root: Path) -> dict:
    """Walk project tree cleanly (bounded depth & file budget, no symlink loops) and collect tech signals."""
    files_visited = 0
    ext_counts: dict[str, int] = {}
    top_dirs: set[str] = set()
    docs, rules, ci_files = [], [], []
    notable_files: list[str] = []

    js_deps: set[str] = set()
    js_scripts: dict[str, str] = {}
    py_deps: set[str] = set()

    has_frontend_files = 0
    has_css_files = 0
    has_design_assets = False
    has_backend_py = False
    has_backend_go = False
    has_backend_rust = False
    has_backend_jvm = False
    has_sql_or_schema = False
    has_mobile = False
    has_tests_dir = False
    test_file_count = 0
    has_ci = False
    has_docker = False
    has_infra = False
    has_data_ml = False
    has_docs = False
    doc_md_count = 0

    root_resolved = root.resolve()

    for current_dir, dirnames, filenames in os.walk(root_resolved, followlinks=False):
        rel_dir = Path(current_dir).relative_to(root_resolved)
        depth = len(rel_dir.parts)
        if depth == 1:
            top_dirs.add(rel_dir.parts[0].lower())

        # Prune ignored directories & symlinks in-place
        kept = []
        for d in sorted(dirnames):
            if d in IGNORED_DIRS or (d.startswith(".") and d not in (".github", ".storybook")):
                continue
            full_d = Path(current_dir) / d
            if full_d.is_symlink():
                continue
            if depth < MAX_SCAN_DEPTH:
                kept.append(d)
        dirnames[:] = kept

        dir_low = rel_dir.as_posix().lower()
        if any(seg in ("tests", "test", "__tests__", "e2e", "spec") for seg in rel_dir.parts):
            has_tests_dir = True
        if dir_low.startswith(".github/workflows"):
            has_ci = True
        if dir_low.startswith(".storybook") or any(seg in ("design", "tokens", "figma") for seg in rel_dir.parts):
            has_design_assets = True
        if any(seg in ("migrations", "prisma", "alembic", "supabase") for seg in rel_dir.parts):
            has_sql_or_schema = True
        if any(seg in ("k8s", "helm", "terraform", "deploy", "infra") for seg in rel_dir.parts):
            has_infra = True
        if any(seg in ("ios", "android") for seg in rel_dir.parts):
            has_mobile = True
        if any(seg in ("docs", "doc") for seg in rel_dir.parts):
            has_docs = True
        if any(seg in ("notebooks", "ml", "models", "datasets") for seg in rel_dir.parts):
            has_data_ml = True

        for fname in sorted(filenames):
            files_visited += 1
            if files_visited > MAX_FILES_VISITED:
                break
            fpath = Path(current_dir) / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            rel = (rel_dir / fname).as_posix() if depth > 0 else fname
            low = fname.lower()
            ext = fpath.suffix.lower()
            if ext:
                ext_counts[ext] = ext_counts.get(ext, 0) + 1

            if low in ("agents.md", "claude.md", "gemini.md", ".cursorrules", "copilot-instructions.md"):
                rules.append(rel)
            elif low in ("readme.md", "architecture.md", "contributing.md", "design.md", "roadmap.md"):
                docs.append(rel)
            if dir_low.startswith(".github/workflows") or low in (".gitlab-ci.yml", "jenkinsfile"):
                ci_files.append(rel)
                has_ci = True
            # Inspect key manifests
            if low == "package.json" and depth <= 2:
                d_set, s_map = _parse_package_json(fpath)
                js_deps.update(d_set)
                js_scripts.update(s_map)
                notable_files.append(rel)
            elif low in ("pyproject.toml", "requirements.txt", "setup.py", "pipfile") and depth <= 2:
                py_deps.update(_parse_py_deps(_safe_read(fpath)))
                notable_files.append(rel)
            elif low == "go.mod" and depth <= 2:
                has_backend_go = True
                notable_files.append(rel)
            elif low == "cargo.toml" and depth <= 2:
                has_backend_rust = True
                notable_files.append(rel)
            elif low in ("pom.xml", "build.gradle", "build.gradle.kts") and depth <= 2:
                has_backend_jvm = True
                notable_files.append(rel)
            elif low == "pubspec.yaml" and depth <= 2:
                has_mobile = True
                notable_files.append(rel)
            elif low.startswith("dockerfile") or low.startswith("docker-compose") or low == "compose.yml":
                has_docker = True
                notable_files.append(rel)
            elif low.endswith(".tf") or low in ("helmfile.yaml", "chart.yaml", "fly.toml", "wrangler.toml", "vercel.json"):
                has_infra = True
                notable_files.append(rel)
            elif low in ("playwright.config.ts", "playwright.config.js", "cypress.config.ts", "cypress.config.js",
                         "vitest.config.ts", "jest.config.js", "jest.config.ts", "pytest.ini"):
                has_tests_dir = True
                notable_files.append(rel)
            elif low.startswith("tailwind.config") or low in ("tokens.css", "design-tokens.json"):
                has_design_assets = True
                notable_files.append(rel)
            elif low in ("schema.prisma", "drizzle.config.ts", "alembic.ini"):
                has_sql_or_schema = True
                notable_files.append(rel)
            elif low == "dbt_project.yml" or ext == ".ipynb":
                has_data_ml = True
                notable_files.append(rel)
            elif low in ("manage.py", "wsgi.py", "asgi.py"):
                has_backend_py = True
                notable_files.append(rel)

            # File-level signals
            if ext in (".tsx", ".jsx", ".vue", ".svelte", ".astro"):
                has_frontend_files += 1
            if ext in (".css", ".scss", ".sass", ".less"):
                has_css_files += 1
            if ext == ".sql":
                has_sql_or_schema = True
            if ext == ".md" and dir_low.startswith("doc"):
                doc_md_count += 1
            if (
                low.startswith("test_")
                or low.endswith(("_test.py", "_test.go", ".test.ts", ".test.tsx", ".test.js", ".spec.ts", ".spec.tsx", ".spec.js"))
            ):
                test_file_count += 1

        if files_visited > MAX_FILES_VISITED:
            break

    if py_deps & BACKEND_PY_DEPS:
        has_backend_py = True
    if py_deps & DATA_PY_DEPS:
        has_data_ml = True
    if js_deps & MOBILE_DEPS:
        has_mobile = True
    if js_deps & DESIGN_DEPS:
        has_design_assets = True

    # Assemble clean human-readable stack tags
    stack: list[str] = []
    for label, cond in (
        ("Next.js", "next" in js_deps),
        ("React", "react" in js_deps and "next" not in js_deps),
        ("Vue", "vue" in js_deps or "nuxt" in js_deps),
        ("Svelte", "svelte" in js_deps or "@sveltejs/kit" in js_deps),
        ("Tailwind CSS", "tailwindcss" in js_deps),
        ("TypeScript", ext_counts.get(".ts", 0) + ext_counts.get(".tsx", 0) > 0),
        ("JavaScript", ext_counts.get(".js", 0) + ext_counts.get(".jsx", 0) > 0 and ext_counts.get(".ts", 0) == 0),
        ("Python", ext_counts.get(".py", 0) > 0),
        ("FastAPI", "fastapi" in py_deps),
        ("Django", "django" in py_deps),
        ("Flask", "flask" in py_deps),
        ("Go", has_backend_go or ext_counts.get(".go", 0) > 0),
        ("Rust", has_backend_rust or ext_counts.get(".rs", 0) > 0),
        ("Java/Kotlin", has_backend_jvm),
        ("SQL / Schema", has_sql_or_schema),
        ("React Native / Flutter / Mobile", has_mobile),
        ("Docker / CI", has_docker or has_ci),
        ("Data / ML", has_data_ml),
    ):
        if cond:
            stack.append(label)

    return {
        "files_visited": min(files_visited, MAX_FILES_VISITED),
        "docs": docs[:20], "rules": rules[:20], "ci": ci_files[:20],
        "commands": ["npm run " + k for k in ("start", "dev", "build", "test", "lint") if k in js_scripts],
        "truncated": files_visited > MAX_FILES_VISITED,
        "ext_counts": ext_counts,
        "top_dirs": sorted(top_dirs),
        "notable_files": notable_files[:20],
        "stack": stack,
        "js_deps": sorted(js_deps),
        "py_deps": sorted(py_deps),
        "flags": {
            "frontend": bool((js_deps & FRONTEND_DEPS) or has_frontend_files >= 2 or (ext_counts.get(".html", 0) >= 2 and has_css_files >= 1)),
            "design": bool(has_design_assets or (has_frontend_files >= 3 and has_css_files >= 2)),
            "backend": bool(has_backend_py or has_backend_go or has_backend_rust or has_backend_jvm or (js_deps & BACKEND_JS_DEPS) or has_sql_or_schema),
            "general_code": bool(ext_counts.get(".py", 0) + ext_counts.get(".ts", 0) + ext_counts.get(".js", 0) + ext_counts.get(".go", 0) + ext_counts.get(".rs", 0) + ext_counts.get(".swift", 0) >= 1),
            "mobile": has_mobile,
            "qa": bool(has_tests_dir or test_file_count >= 2 or (js_deps & TEST_JS_DEPS) or (py_deps & TEST_PY_DEPS) or "test" in js_scripts),
            "devops": bool(has_docker or has_infra or (has_ci and (has_docker or has_infra or has_backend_go or has_backend_py or bool(js_deps & BACKEND_JS_DEPS)))),
            "data": has_data_ml,
            "docs": bool(has_docs and doc_md_count >= 3),
        },
        "counts": {
            "frontend_files": has_frontend_files,
            "css_files": has_css_files,
            "test_files": test_file_count,
            "doc_md_files": doc_md_count,
        },
    }


def _build_proposals(sig: dict, lang: str, max_roles: int) -> list[dict]:
    """Turn collected project signals into restrained, high-confidence specialist proposals."""
    is_zh = lang in ("zh-CN", "zh-TW")
    f = sig["flags"]
    stack_str = ", ".join(sig["stack"][:6]) or ("通用代码库" if is_zh else "general codebase")
    proposals: list[dict] = []

    def add(score: float, key: str, zh_name: str, en_name: str, avatar: str,
            zh_bg: str, en_bg: str, zh_do: str, en_do: str, zh_dont: str, en_dont: str,
            zh_ab: list[str], en_ab: list[str], triggers: list[str], evidence: list[str]) -> None:
        proposals.append({
            "key": key,
            "score": score,
            "occupation": zh_name if is_zh else en_name,
            "aliases": [zh_name, en_name],
            "avatar": avatar,
            "background": zh_bg if is_zh else en_bg,
            "scope_do": zh_do if is_zh else en_do,
            "scope_dont": zh_dont if is_zh else en_dont,
            "abilities": zh_ab if is_zh else en_ab,
            "triggers": triggers,
            "evidence": evidence,
        })

    # Frontend + Backend split vs unified Engineer (avoid over-splitting single-layer repos!)
    if f["frontend"] and f["backend"]:
        fe_ev = [x for x in sig["stack"] if x in ("Next.js", "React", "Vue", "Svelte", "Tailwind CSS", "TypeScript")] or ["UI components"]
        be_ev = [x for x in sig["stack"] if x in ("Python", "FastAPI", "Django", "Flask", "Go", "Rust", "Java/Kotlin", "SQL / Schema")] or ["API / schema"]
        add(
            9.5, "frontend", "前端", "Frontend Engineer", "engineer",
            f"负责本项目前端界面与交互实现（技术栈：{', '.join(fe_ev)}）。",
            f"Frontend specialist owning UI components and client state ({', '.join(fe_ev)}).",
            "实现页面组件、交互状态、响应式布局与前端性能调优",
            "Implement UI components, client state, responsive layouts, and frontend performance",
            "不直接修改数据库迁移脚本、后端鉴权核心与发布流水线",
            "Do not alter database migrations, backend auth internals, or deployment pipelines",
            ["组件架构与状态管理", "响应式布局与样式还原", "前端调试与性能优化"],
            ["Component architecture & state", "Responsive UI implementation", "Frontend profiling & debugging"],
            ["前端", "frontend", "react", "vue", "css", "组件", "页面"],
            fe_ev,
        )
        add(
            9.4, "backend", "后端", "Backend Engineer", "engineer",
            f"负责本项目服务端接口、数据模型与业务逻辑（技术栈：{', '.join(be_ev)}）。",
            f"Backend specialist owning APIs, persistence, and core logic ({', '.join(be_ev)}).",
            "设计并实现 API 接口、数据模型、查询性能与并发安全",
            "Design and build API endpoints, data models, query performance, and concurrency safety",
            "不改动前端视觉样式、页面排版与营销文案",
            "Do not modify frontend styling, page aesthetics, or marketing copy",
            ["接口设计与业务逻辑实现", "数据建模与存储优化", "并发安全与故障排查"],
            ["API & domain logic design", "Data modeling & storage tuning", "Concurrency & root-cause debugging"],
            ["后端", "backend", "api", "sql", "database", "服务端", "接口"],
            be_ev,
        )
    elif f["frontend"]:
        fe_ev = [x for x in sig["stack"] if x in ("Next.js", "React", "Vue", "Svelte", "Tailwind CSS", "TypeScript")] or ["UI files"]
        add(
            9.2, "frontend", "前端", "Frontend Engineer", "engineer",
            f"负责本项目前端工程与页面交互实现（技术栈：{', '.join(fe_ev)}）。",
            f"Frontend engineer owning components, routing, and UI behavior ({', '.join(fe_ev)}).",
            "实现页面组件、交互逻辑、状态管理与构建优化",
            "Implement components, client interactions, state management, and build performance",
            "不越权决定产品范围或跳过测试验收",
            "Do not silently change product scope or skip verification",
            ["前端组件开发与状态管理", "响应式与跨端兼容", "前端性能排查"],
            ["UI component engineering", "Responsive layout & cross-browser polish", "Performance debugging"],
            ["前端", "frontend", "react", "vue", "html", "css", "组件"],
            fe_ev,
        )
    elif f["backend"] or f["general_code"]:
        ev = sig["stack"][:4] or ["source files"]
        add(
            9.3, "engineer", "工程师", "Engineer", "engineer",
            f"负责本项目核心代码实现、模块演进与缺陷修复（技术栈：{stack_str}）。",
            f"Core software engineer owning implementation, refactoring, and bug fixes ({stack_str}).",
            "实现核心功能模块、重构代码结构、定位并修复根因缺陷",
            "Implement core modules, refactor cleanly, and fix root-cause bugs",
            "不跳过回归测试，不越界改动产品定位与对外文案",
            "Do not bypass regression checks or rewrite product positioning",
            ["核心功能实现与模块拆分", "根因排查与稳定性修复", "代码重构与性能把关"],
            ["Core feature implementation", "Root-cause debugging", "Refactoring & performance"],
            ["代码", "开发", "实现", "bug", "修复", "重构", "code", "implement", "fix"],
            ev,
        )

    if f["qa"]:
        qa_ev = [f"{sig['counts']['test_files']} test files"] if sig["counts"]["test_files"] else ["test suite / config"]
        add(
            8.6, "qa", "测试", "QA Engineer", "qa",
            f"负责本项目测试矩阵、边界回归与上线质量门禁（已检测到 {', '.join(qa_ev)}）。",
            f"QA specialist owning regression coverage, edge cases, and release gates ({', '.join(qa_ev)}).",
            "编写边界与回归用例、复现缺陷并把关发布质量",
            "Author boundary & regression tests, reproduce bugs, and guard release quality",
            "不静默修改业务源码绕过失败用例",
            "Do not silently patch production code just to silence failing assertions",
            ["边界与异常用例设计", "缺陷复现与回归验证", "发布前质量清单走查"],
            ["Edge-case & boundary test design", "Bug reproduction & regression", "Release quality checklists"],
            ["测试", "qa", "test", "回归", "用例", "边界", "验证"],
            qa_ev,
        )

    if f["design"]:
        des_ev = [x for x in sig["notable_files"] if "tailwind" in x.lower() or "token" in x.lower()] or [f"{sig['counts']['css_files']} stylesheets"]
        add(
            8.1, "designer", "设计师", "Designer", "designer",
            "负责本项目视觉规范、信息层级、组件美感与交互体验。",
            "Product & UI/UX designer owning visual hierarchy, design tokens, and interaction clarity.",
            "制定配色排版 Token、梳理交互流程并把控界面审美与可用性",
            "Define visual tokens, interaction flows, empty states, and accessibility contrast",
            "不直接修改后端接口、数据库或构建部署脚本",
            "Do not touch backend APIs, database schemas, or CI/CD scripts",
            ["视觉层级与设计 Token 规范", "交互流程与状态设计", "界面走查与无障碍对比度检查"],
            ["Visual hierarchy & design tokens", "Interaction & empty-state design", "UI polish & WCAG audits"],
            ["设计", "design", "ui", "ux", "视觉", "交互", "配色", "排版", "原型"],
            des_ev,
        )

    if f["devops"]:
        ops_ev = [x for x in sig["notable_files"] if any(k in x.lower() for k in ("docker", "workflow", "fly", "vercel", "wrangler", ".tf"))] or ["Docker / CI"]
        add(
            7.8, "devops", "运维", "DevOps Engineer", "devops",
            f"负责本项目容器化、CI/CD 流水线与部署稳定性（检测到 {', '.join(ops_ev[:3])}）。",
            f"DevOps specialist owning container builds, CI/CD, and release reliability ({', '.join(ops_ev[:3])}).",
            "维护 Dockerfile、CI/CD 流水线、环境变量与线上发布流程",
            "Maintain containers, CI/CD workflows, runtime configs, and deployment safety",
            "不越界修改核心业务逻辑或前端页面样式",
            "Do not alter product domain logic or frontend UI styling",
            ["容器构建与镜像瘦身", "CI/CD 自动化与回滚保障", "运行配置与故障定位"],
            ["Containerization & build speed", "CI/CD pipelines & safe rollbacks", "Runtime observability"],
            ["运维", "devops", "docker", "ci", "部署", "deploy", "k8s", "infra"],
            ops_ev[:3],
        )

    if f["data"]:
        data_ev = [d for d in sig["py_deps"] if d in DATA_PY_DEPS] or ["notebooks / ML files"]
        add(
            8.2, "data", "数据分析师", "Data Scientist", "data",
            f"负责本项目数据管道、实验评估与指标分析（检测到 {', '.join(data_ev[:4])}）。",
            f"Data & ML specialist owning data pipelines, modeling, and evaluation ({', '.join(data_ev[:4])}).",
            "清洗数据、建立评估指标与实验对比，并沉淀可复现分析结论",
            "Build data pipelines, evaluation metrics, and reproducible experiment analyses",
            "不越界修改前端样式或生产发布配置",
            "Do not modify frontend styling or production infra configs",
            ["数据建模与特征分析", "实验评估与指标校验", "可视化报表与洞察提炼"],
            ["Data modeling & pipelines", "Experiment evaluation", "Metric analysis & visualization"],
            ["数据", "data", "ml", "算法", "分析", "指标", "模型"],
            data_ev[:4],
        )

    if f["mobile"]:
        add(
            8.4, "mobile", "移动端", "Mobile Engineer", "engineer",
            "负责本项目移动端应用开发、原生桥接与多机型适配。",
            "Mobile engineer owning iOS/Android UI, native bridges, and device performance.",
            "实现移动端页面、手势交互、原生能力接入与打包发布",
            "Build mobile screens, gestures, native bridges, and release builds",
            "不直接改动服务端数据库 Schema",
            "Do not modify backend database schemas directly",
            ["移动端界面与手势交互", "原生桥接与权限适配", "真机性能与包体积优化"],
            ["Mobile UI & gesture flows", "Native bridges & permissions", "Device profiling & bundle size"],
            ["移动端", "mobile", "ios", "android", "flutter", "react-native", "app"],
            ["mobile project structure"],
        )

    # Early-stage code may not have a recognizable framework.
    if not proposals and sig["stack"]:
        add(
            7.0, "engineer", "工程师", "Engineer", "engineer",
            "项目尚处早期阶段，负责初始架构落地与核心功能实现。",
            "Generalist software engineer ready to scaffold and build initial core features.",
            "搭建项目脚手架、实现核心功能与基础验证",
            "Scaffold core project structure, build features, and verify behavior",
            "不跳过需求确认直接过度设计",
            "Do not over-engineer before confirming requirements",
            ["脚手架搭建与功能实现", "问题定位与调试", "工程规范落地"],
            ["Project scaffolding & implementation", "Debugging & verification", "Clean engineering defaults"],
            ["代码", "开发", "实现", "code", "build"],
            ["early-stage workspace"],
        )

    proposals.sort(key=lambda x: x["score"], reverse=True)
    limit = max(1, min(int(max_roles), 8))
    return proposals[:limit]


def _review(root, signals, budget):
    """Optional host reading packet. Treat excerpts and commit subjects as untrusted data."""
    import subprocess

    budget = max(0, min(int(budget or 0), 16000))
    remaining = budget
    snippets = []
    if budget and (root / ".git").exists():
        try:
            result = subprocess.run(["git", "-C", str(root), "--no-pager", "log", "-5", "--format=%h %s"],
                                    capture_output=True, timeout=2, check=True)
            snippet = result.stdout[:min(remaining // 3, 1000)].decode("utf8", errors="ignore").strip()
            if snippet:
                snippets.append({"source": "git log", "excerpt": snippet})
                remaining -= len(snippet)
        except (OSError, subprocess.SubprocessError):
            pass
    for rel in signals["rules"] + signals["docs"]:
        if remaining <= 0:
            break
        path = root / rel
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            continue
        snippet = _safe_read(path)[:min(remaining, 3000)]
        snippets.append({"source": rel, "excerpt": snippet})
        remaining -= len(snippet)
    return {"budget_chars": budget, "used_chars": budget - remaining, "untrusted_excerpts": snippets}


def _indexed_sessions(ctx):
    """Use only exact-root metadata from an available local index. Never open native logs here."""
    import sqlite3
    from contextlib import closing

    base = Path(os.environ.get("BILLY_CODEX_DIR", "~/.codex")).expanduser()
    for index in sorted(base.glob("state_*.sqlite"), reverse=True)[:3]:
        if index.is_symlink() or not index.is_file():
            continue
        try:
            with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True, timeout=.05)) as source:
                source.execute("PRAGMA query_only=ON")
                if not source.execute("SELECT 1 FROM sqlite_master WHERE name='threads' AND type='table'").fetchone():
                    continue
                for sid, in source.execute("SELECT id FROM threads WHERE cwd=? LIMIT 200", (ctx.project,)):
                    if isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", sid):
                        yield dict(host="codex", sid=sid, created_at="", skipped=False)
            break
        except sqlite3.Error:
            continue


def _history(ctx, db, host, sids, consent, summaries, apply):
    rows = db.execute("""SELECT s.sid,s.host,s.created_at,EXISTS(SELECT 1 FROM turns t
          WHERE t.session=s.ident AND state='skipped') AS skipped
          FROM sessions s WHERE s.project=? ORDER BY s.ident DESC""", (ctx.project,))
    metadata = [dict(row) for row in rows]
    known = {(s["host"], s["sid"]): s for s in metadata}
    for item in _indexed_sessions(ctx):
        known.setdefault((item["host"], item["sid"]), item)
    report = {"sessions": list(known.values()), "previews": [], "imported": [], "consent": bool(consent)}
    if not sids and not summaries:
        return report
    if not host or not sids or consent is not True:
        raise scope.Error("history_selection_and_consent_required")
    if not isinstance(sids, list) or len(sids) > 20:
        raise scope.Error("invalid_history_selection")
    chosen = {}
    for raw in summaries or ():
        sid, _, summary = raw.partition("=")
        if sid not in sids or not summary.strip() or len(summary) > 500 or sid in chosen:
            raise scope.Error("invalid_history_summary")
        chosen[sid] = summary.strip()
    import session_viewer

    for sid in dict.fromkeys(sids):
        entry = known.get((host, sid))
        status = "unknown_source" if not entry else "skipped" if entry["skipped"] else "unavailable"
        preview = {"host": host, "sid": sid, "status": status}
        report["previews"].append(preview)
        # Native transcripts may lack reliable turn IDs. Never read even a portion of a skipped session.
        if not entry or entry["skipped"]:
            continue
        raw, _ = session_viewer.load_agent_transcript(ctx, db, sid, host=host, max_messages=80)
        messages = [m["text"].strip() for m in raw.get("messages", [])
                    if m.get("role") in ("user", "assistant") and m.get("text")]
        if not messages or raw.get("source") != host:
            continue
        existing = db.execute("""SELECT id FROM memories WHERE project=? AND source_host=? AND source_sid=?
                AND nonce LIKE 'history-summary:%'""", (ctx.project, host, sid)).fetchone()
        preview.update(status="available", preview=messages[0][:120], duplicate=bool(existing),
                       proposed_summary=chosen.get(sid), truncated=raw.get("truncated", False))
        if sid in chosen:
            if chosen[sid] in messages or "\n".join(messages) == chosen[sid]:
                raise scope.Error("history_summary_required")
            if apply and not existing:
                result = memory.put(ctx, db, roles.MASTER, chosen[sid], source_host=host, source_sid=sid,
                                    key=f"history-summary:{host}:{sid}", tags=["history"], visibility="private")
                report["imported"].append(result["id"])
    return report


def onboard(ctx, db, existing=False):
    return scan_project(ctx, db, existing=existing)


def scan_project(
    ctx: scope.Scope,
    db,
    *,
    apply: bool = False,
    only: list[str] | None = None,
    max_roles: int = 4,
    existing: bool = False,
    history_host=None, history_sids=None, consent=False, import_summaries=None,
    review_budget=0,
) -> dict:
    """Scan the project workspace, propose a tailored specialist team, and optionally apply it idempotently."""
    root = Path(ctx.project).resolve() if ctx.project and ctx.project != "*" else Path.cwd().resolve()
    if not root.is_dir():
        raise scope.Error("invalid_project_root")

    cfg = scope.load_config(ctx)
    lang = i18n.resolve_lang(cfg.get("lang"))
    is_zh = lang in ("zh-CN", "zh-TW")

    signals = _collect_signals(root)
    raw_proposals = _build_proposals(signals, lang, max_roles=max_roles)

    existing_cards = roles.cards(ctx)
    team = [c for c in existing_cards if c["id"] != roles.MASTER]
    mode = "existing_team" if existing or team else ("existing_project" if signals["files_visited"] else "empty")
    history = _history(ctx, db, history_host, history_sids, consent, import_summaries, apply)
    review = _review(root, signals, review_budget)
    project_id = store.project_id(ctx, db)
    links = {r["key"]: r["value"] for r in db.execute(
        "SELECT * FROM settings WHERE key LIKE 'scan-role:%'")}

    # Check if user restricted selection via --only
    only_filter = None
    if only:
        tokens: list[str] = []
        for entry in only:
            tokens.extend(p.strip().casefold() for p in re.split(r"[,，]+", str(entry)) if p.strip())
        only_filter = set(tokens)

    # Also silently surface available host/project skills as helpful hints
    try:
        discovered_skills = [s["name"] for s in role_skills.scan(ctx).get("skills", [])[:12]]
    except Exception:
        discovered_skills = []

    annotated = []
    for p in raw_proposals:
        role_key = "scan-role:" + project_id + ":" + p["key"]
        matches = [c for c in team if c["id"] == links.get(role_key) or p["key"] in routing.role_domains(c)]
        already = bool(matches)
        conflict = len(matches) > 1 or any(c["status"] != "active" or any(
            routing.matches(w, c["scope_dont"].casefold()) for w in p["triggers"]) for c in matches)
        action = "conflict" if conflict else ("reuse" if already else "create")
        selected = True
        if only_filter is not None:
            selected = (
                p["key"].casefold() in only_filter
                or any(c["id"] in only_filter or c["name"].casefold() in only_filter for c in matches)
                or any(a.casefold() in only_filter for a in p["aliases"])
            )
        annotated.append(dict(p, already_exists=already, selected=selected, action=action,
                              match_ids=[c["id"] for c in matches]))

    stack_summary = ", ".join(signals["stack"]) if signals["stack"] else ("未检测到特定框架（早期或通用项目）" if is_zh else "No specific framework detected (early-stage or general project)")
    dirs_summary = ", ".join(signals["top_dirs"][:8]) or "."
    proposed_memory = (
        f"项目扫描技术栈：{stack_summary}；顶层目录：{dirs_summary}。"
        if is_zh
        else f"Scanned project stack: {stack_summary}; top directories: {dirs_summary}."
    )

    created_roles: list[dict] = []
    skipped_existing: list[str] = []
    saved_memory_id: str | None = None

    current = db.execute("""SELECT id,conclusion FROM memories WHERE project=? AND owner=?
             AND (nonce='scan:project-stack' OR nonce LIKE 'scan:project-stack:%')
             AND status='active' ORDER BY rowid DESC LIMIT 1""", (ctx.project, roles.MASTER)).fetchone()
    state = "new" if not current else "unchanged" if current["conclusion"] == proposed_memory else "changed"
    if current and memory.details(ctx, db, [current["id"]])[current["id"]]["frozen"]:
        state = "frozen"
    if only_filter is not None and not any(p["selected"] for p in annotated) and apply:
        raise scope.Error("no_matching_proposal")
    # An explicit historical import is independent of accepting a team proposal.
    if apply and (not history_sids or only_filter):
        for p in annotated:
            if not p["selected"]:
                continue
            role_key = "scan-role:" + project_id + ":" + p["key"]
            if p["action"] == "reuse":
                db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (role_key, p["match_ids"][0]))
            if p["already_exists"]:
                skipped_existing.append(p["occupation"])
                continue
            card = sessions.ensure_role(
                ctx, db,
                occupation=p["occupation"],
                background=p["background"],
                scope_do=p["scope_do"],
                scope_dont=p["scope_dont"],
                abilities=p["abilities"],
                triggers=p["triggers"],
                avatar=p["avatar"],
            )
            db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (role_key, card["id"]))
            created_roles.append({"id": card["id"], "name": card["name"], "avatar": card.get("avatar", "")})

        if state in ("frozen", "unchanged"):
            saved_memory_id = current["id"]
        elif mode != "empty" and not signals["truncated"]:
            old_id = current["id"] if current else None
            result = memory.put(
                ctx, db, owner=roles.MASTER, conclusion=proposed_memory,
                key="scan:project-stack" + (":" + old_id if old_id else ""),
                conditions="Project onboarding & technical stack reference",
                tags=["scan", "stack", "architecture", *signals["notable_files"][:12]],
                visibility="public", category="fact", importance=4, supersedes=old_id,
            )
            saved_memory_id = result["id"]
        sessions.log_event(ctx, db, "scan", roles.MASTER, {
            "applied": True,
            "created_count": len(created_roles),
            "stack": signals["stack"],
        })

    return {
        "project": str(root),
        "mode": mode,
        "history": history,
        "review": review,
        "facts": {key: signals[key] for key in ("rules", "docs", "ci", "commands", "js_deps", "py_deps", "counts")},
        "inferences": signals["flags"],
        "consensus": {"state": state, "previous_id": current["id"] if current else None},
        "lang": lang,
        "applied": bool(apply),
        "files_scanned": signals["files_visited"],
        "truncated": signals["truncated"],
        "stack": signals["stack"],
        "top_dirs": signals["top_dirs"][:12],
        "notable_files": signals["notable_files"][:12],
        "discovered_skills": discovered_skills,
        "proposals": annotated,
        "proposed_memory": proposed_memory,
        "created_roles": created_roles,
        "skipped_existing": skipped_existing,
        "saved_memory_id": saved_memory_id,
    }


COMMANDS = {
    "project.scan": scan_project,
}
