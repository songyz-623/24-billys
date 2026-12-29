#!/usr/bin/env python3
"""Fixed synthetic labels v1. Run python3 benchmarks/quality.py from a clean checkout."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/24-billys/scripts"))
import memory
import roles
import routing
import scope
import store
import workflow

# Expected owners are sets. Collaboration must recover both owners.
LABELS = {
    "zh": [
        ("把支付页按钮改蓝", "前端工程师"), ("调整表单间距", "前端工程师"),
        ("新增数据库字段", "后端工程师"), ("实现登录鉴权", "后端工程师"),
        ("数据库系统设计", "架构师"), ("画登录页原型", "设计师"),
        ("完善回归测试", "测试"), ("优化部署流水线", "运维"), ("重构脚本", "工程师"),
        ("检查需求优先级", "产品经理"),
    ],
    "en": [
        ("Build a CLI", "工程师"), ("Fix the Python bug", "工程师"),
        ("Change form layout", "前端工程师"), ("Add a database migration", "后端工程师"),
        ("Review system architecture", "架构师"), ("Update the visual palette", "设计师"),
        ("Add regression tests", "测试"), ("Review Docker deployment", "运维"),
        ("Refresh the product roadmap", "产品经理"), ("Implement an API", "后端工程师"),
    ],
    "short": [
        ("改按钮", "前端工程师"), ("配色", "设计师"), ("查缓存", "后端工程师"),
        ("SQL", "后端工程师"), ("CSS", "前端工程师"), ("pytest", "测试"),
    ],
    "cross_domain": [
        ("同时开发前端页面与后端接口", "前端工程师 后端工程师"),
        ("设计原型并补充测试", "设计师 测试"),
        ("Add API and regression tests", "后端工程师 测试"),
        ("Prototype and deployment", "设计师 运维"),
    ],
}
SIMPLE = ["谢谢", "早安", "换行一下", "Linux", "改个标点", "小结", "ok", "hello", "typo", "rename this"]
NOTES = [
    ("登录页的表单间距统一为 16px", "帮我调整登录页的表单间距"),
    ("数据库迁移需要可回滚", "Review database migration"),
    ("接口超时重试最多两次", "API retry policy"),
    ("夜间主题的按钮颜色为灰蓝", "Button color"),
    ("缓存必须包含租户标识", "cache isolation"),
    ("部署前检查灰度比例", "deployment checklist"),
    ("日志脱敏必须覆盖手机号", "请检查日志脱敏"),
    ("测试样例使用固定时钟", "Use a fixed clock for tests"),
    ("导出文件使用 UTF-8", "调整导出文件编码"),
    ("保留订单幂等键", "订单幂等重试"),
]


def evaluate():
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"HOME": tmp, "USERPROFILE": tmp, "BILLY_HOME": tmp + "/data"}, clear=True):
        root = Path(tmp) / "workspace"
        root.mkdir()
        ctx = scope.enable(root=root, host="codex")
        roles.master(ctx)
        assignments = {name for group in LABELS.values() for _, names in group for name in names.split()}
        for name in sorted(assignments):
            roles.ensure(ctx, occupation=name)
        with store.database(ctx.directory, project=ctx.project) as db:
            counts = {}
            for group, cases in LABELS.items():
                misses = []
                for query, label in cases:
                    result = routing.route(ctx, db, query)["recommendation"]
                    actual = {t["role_name"] for t in result.get("subtasks", [result])}
                    if actual != set(label.split()):
                        misses.append(dict(query=query, expected=label, got=sorted(actual)))
                counts[group] = dict(samples=len(cases), correct=len(cases)-len(misses), misses=misses)
            false_positives = [q for q in SIMPLE if routing.route(ctx, db, q)["recommendation"]["decision"]
                               not in ("billy_direct", "summon")]
            rid = roles.show(ctx, "前端工程师")["id"]
            ids = [memory.put(ctx, db, rid, note)["id"] for note, _ in NOTES]
            expired = memory.put(ctx, db, rid, "登录页表单间距 4px", expires_at="2000-01-01T00:00Z")["id"]
            foreign = memory.put(ctx, db, "设计师", "登录页表单间距 2px")["id"]
            recall = {}
            for mode in ("auto", "substring"):
                with patch.dict(os.environ, BILLY_SEARCH_MODE=mode):
                    misses, irrelevant, invalid = [], 0, 0
                    for mid, (_, query) in zip(ids, NOTES):
                        result = workflow.brief(ctx, db, rid, query, mode="light")
                        injected = set(result["memory_ids"])
                        if mid not in injected or mid not in result["brief_markdown"]:
                            misses.append(query)
                        irrelevant += len(injected - {mid, expired, foreign})
                        invalid += len(injected & {expired, foreign})
                    recall[mode] = dict(samples=len(ids), hits=len(ids)-len(misses), misses=misses,
                                        irrelevant=irrelevant, expired_or_private=invalid)
            return dict(labels="synthetic-v1", routing=counts, simple=dict(samples=len(SIMPLE), errors=false_positives),
                        recall=recall)


if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
