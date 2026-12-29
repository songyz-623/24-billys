"""Deterministic role and work selection. A suggestion never dispatches or creates a task."""
from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache

import handoffs
import memory
import roles
import scope

# The first name is also the suggested occupation. Match occupations separately from work.
DOMAINS = {
    "frontend": ("前端 前端工程师 前端开发工程师 前端开发 frontend frontend-engineer frontend-developer",
                 "前端 页面 按钮 登录页 表单 提交逻辑 组件 样式 布局 间距 前端交互 react vue html css frontend button form component layout tsx jsx"),
    "backend": ("后端 后端工程师 后端开发工程师 服务端 后端开发 backend backend-engineer backend-developer",
                "后端 服务端 数据库 数据模型 查询 接口 鉴权 缓存 队列 并发 迁移脚本 backend database sql api migration fastapi django sqlite postgres"),
    "designer": ("设计师 设计 视觉设计师 UI设计师 designer ui-designer product-designer",
                 "视觉 原型 配色 排版 审美 交互设计 设计稿 设计规范 图标 ui ux visual prototype typography palette wireframe figma"),
    "architect": ("架构师 architect software-architect", "架构 系统设计 技术选型 模块拆分 重构方案 扩展性 architecture architect scalability"),
    "qa": ("测试 测试工程师 QA 测试员 tester qa-engineer", "测试 回归 验证 用例 压测 复现 qa test tests testing pytest regression e2e vitest"),
    "devops": ("运维 运维工程师 devops devops-engineer", "部署 容器 运维 流水线 回滚 docker ci deploy deployment kubernetes k8s terraform"),
    "product": ("产品经理 产品 pm product-manager", "产品规划 产品方案 需求 用户故事 路线图 prd roadmap requirements"),
    "data": ("数据分析师 数据科学家 算法工程师 data-scientist data-analyst", "指标分析 数据分析 机器学习 数据清洗 pandas analytics ml"),
    "mobile": ("移动端 移动端工程师 mobile-engineer", "移动端 安卓 原生应用 android ios flutter"),
    "docs": ("文档 技术写作 技术作家 technical-writer", "文档 使用手册 教程 documentation readme docs"),
    "engineer": ("工程师 研发 全栈 全栈工程师 开发 engineer developer software-engineer",
                 "代码 修复 开发 实现 脚本 重构 报错 编程 命令行 cli python bug fix implement code refactor build"),
}


@lru_cache(maxsize=512)
def _pattern(word):
    return re.compile(r"(?<![a-z0-9_])" + re.escape(word) + r"(?![a-z0-9_])")


def matches(word, text):
    word = word.casefold()
    return bool(word and (_pattern(word).search(text) if word.isascii() else word in text))


def domains(text):
    text = text.casefold()
    found = {key: [w for w in words.split() if matches(w, text)] for key, (_, words) in DOMAINS.items()}
    if re.search(r"(?:设计.{0,4}(?:登录页|页面|首页)|(?:登录页|页面|首页)设计|ui design)", text):
        found["designer"].append("页面设计")
    if found["designer"] and not re.search("实现|开发|代码|组件|css|react|implement", text):
        found["frontend"] = []
    if found["architect"]:
        found["backend"] = []
    return {key: words for key, words in found.items() if words}


def role_domains(card):
    name = re.sub(r"[\s_-]+", "", card["name"].casefold())
    for key, (aliases, _) in DOMAINS.items():
        if name in (a.replace("-", "").casefold() for a in aliases.split()):
            return {key}
    signals = domains(" ".join([card["scope_do"], *card["triggers"]]))
    return {key for key, hits in signals.items() if len(hits) >= 2 or hits[0] in card["triggers"]}


def _recent(ctx, db, task, work, task_id, context_id, files, sid):
    import tasks

    history = tasks.list_tasks(ctx, db, task_id=task_id, context_id=context_id,
                               limit=100 if not files else 10000)["tasks"]
    follow = re.search(r"继续|接着|昨天|那个|刚才|上次|之前|再|一点|改蓝|重做|还是|还要|改成|\b(continue|resume|again|yesterday|that|previous)\b", task)
    words = set(memory._tokenize_query(task))
    related = []
    counts = Counter()
    for t in history:
        if task_id and t["id"] != task_id or context_id and t["context_id"] != context_id:
            continue
        title = t["title"].casefold()
        prior = domains(title)
        shared = work.keys() & prior.keys()
        recent = memory._recency_score(t["updated_at"])
        if recent >= .5 and t["role_id"] == roles.MASTER:
            counts.update(shared)
        by_file = any(f and (f in files or f.casefold() in task) for f in t["deliverables"])
        overlap = words.intersection(memory._tokenize_query(title))
        same_session = bool(sid and sid == t.get("sid") and ctx.host == t.get("host"))
        unfinished = t["status"] in ("running", "pending", "blocked", "paused")
        change = work.keys() - {"engineer"}
        if not (task_id or context_id or by_file):
            if change and not change.intersection(prior) and not (follow and not prior):
                continue
            if not (len(overlap) >= 2 or title == task or follow or shared and unfinished or same_session and shared):
                continue
            if recent < .2 and not overlap and not same_session:
                continue
        score = (20 * bool(task_id or context_id) + 12 * by_file + 5 * same_session
                 + min(4, len(overlap)) + 3 * unfinished + 4 * recent + 2 * bool(shared))
        related.append((score, t))
    if (task_id or context_id) and not related:
        raise scope.Error("task_not_found")
    return sorted(related, key=lambda p: p[0], reverse=True), counts


def route(ctx, db, task, role=None, task_id=None, context_id=None, files=None, sid=None, resumable=False):
    text = memory.required(task).casefold()
    cfg = scope.load_config(ctx)
    cards = roles.cards(ctx)
    pending = handoffs.listing(ctx, db, status="pending", limit=50)["handoffs"]
    named = roles.show(ctx, role) if role else next((c for c in cards if c["id"] in text or
        re.search(r"(?:^|@|请|让|找|交给)" + re.escape(c["name"].casefold()) + r"(?:$|[，,：: ]|来|负责|帮)", text)), None)
    work = domains(text)
    sid = sid or scope.detect_sid(ctx.host)
    related, counts = _recent(ctx, db, text, work, task_id, context_id, files or [], sid)
    previous = related[0][1] if related else None
    parallel = len(work) >= 2 and re.search(r"并行|同时|以及|和|并|与|、|\band\b|\+", text)
    scored = []
    for card in cards:
        if card["status"] != "active":
            continue
        rid = card["id"]
        inbox = [h for h in pending if h["to_role"] == rid]
        keys = role_domains(card)
        signals = []
        score = 0
        if named == card:
            score += 100
            signals.append("named")
        if previous and previous["role_id"] == rid and rid != roles.MASTER:
            score += 20
            signals.append("task:" + previous["id"])
        if rid != roles.MASTER:
            for domain in sorted(keys & work.keys()):
                hits = work[domain]
                score += (3 if domain == "engineer" else 7) + min(len(hits), 3)
                signals.append(domain + ":" + ",".join(hits))
            for trig in card["triggers"]:
                if trig.casefold() in {"设计", "design", "数据", "分析", "模型", "ui", "ux"}:
                    continue
                if matches(trig, text) and (not keys or not work or keys.intersection(work)):
                    signals.append("trigger:" + trig)
                    score += 1.5
            if any(matches(ab, text) for ab in card["abilities"] if len(ab) >= 2):
                signals.append("ability")
                score += 1.5
            if score and inbox:
                score += .5
                signals.append("handoff")
            if "engineer" in keys and {"backend", "frontend"}.intersection(work):
                score += 2
                signals.append("implementation")
        conflict = any(matches(w, card["scope_dont"].casefold()) for key, group in work.items()
                       if named or not parallel or key in keys for w in group)
        if conflict:
            signals.append("scope_conflict")
            score -= 12
        scored.append(dict(id=rid, name=card["name"], score=score, signals=signals, domains=sorted(keys),
                           scope_do=card["scope_do"], scope_dont=card["scope_dont"],
                           skills=[s["name"] for s in card["skills"]], pending_handoffs=[h["id"] for h in inbox]))
    scored.sort(key=lambda x: x["score"], reverse=True)
    best = scored[0]
    master = next(c for c in scored if c["id"] == roles.MASTER)
    if best["score"] <= 0:
        best = master
    decision = "summon" if best != master else "billy_direct"
    complex_work = bool(re.search(r"独立|完整|并行|重构|系统设计|架构|全面|\b(refactor|architecture|comprehensive)\b", text) or len(text) > 100)
    mode = "direct" if best == master else ("isolated" if complex_work else "light")
    reason = ", ".join(best["signals"]) or "没有明确的专业归属，比利直接处理。"
    extra = {}
    if previous and previous["role_id"] == best["id"]:
        new = previous["status"] in ("delivered", "cancelled") or re.search(r"重做|\bredo\b", text)
        extra.update(context_id=previous["context_id"], files=previous["deliverables"],
                     task_id=None if new else previous["id"], related_id=previous["id"] if new else None)
        if not new and previous["status"] in ("paused", "blocked", "failed"):
            decision = "resume"
        if not new and resumable and previous.get("host") == ctx.host and previous.get("sid") and (
                not sid or sid == previous.get("sid")):
            mode = "continue"

    team = []
    if not named and parallel:
        for key in sorted(work.keys() - {"engineer"}):
            member = next((c for c in scored if key in c["domains"] and c["score"] > 0 and c != master), None)
            if member and member["id"] not in [t["role_id"] for t in team]:
                team.append(dict(role_id=member["id"], role_name=member["name"], domain=key, mode="isolated"))
    if len(team) > 1:
        decision, mode = "collaborate", "isolated"
        extra["subtasks"] = team
        extra["collaborators"] = [t["role_name"] for t in team]
    elif best == master and not named and work:
        key = max(work, key=lambda k: (k != "engineer", len(work[k])))
        limit = cfg.get("max_active_roles", 0)
        if (not limit or len(scored) < limit) and (complex_work or len(work[key]) >= 2
                or counts[key] >= 2 or re.search(r"开发|实现|编写|设计|搭建|\b(build|implement|design)\b", text)):
            decision = "propose_split" if cfg["split_mode"] == "ask" else "auto_split"
            extra.update(occupation=DOMAINS[key][0].split()[0], requires_confirmation=decision == "propose_split")
            reason = f"{key}: {', '.join(work[key])} (recent: {counts[key]})"
    tied = related and len(related) > 1 and abs(related[0][0] - related[1][0]) < .05 and (
        related[0][1]["context_id"] != related[1][1]["context_id"])
    if (named and named["status"] != "active" or "scope_conflict" in best["signals"]
            or not named and decision != "collaborate" and (tied or (
                len(scored) > 1 and best["score"] > 0 and scored[1]["score"] == best["score"]))):
        reason = "请确认要继续的任务或可用负责人。"
        decision, mode = "clarify", "direct"
        extra = {"requires_confirmation": True}
        best = master
    confidence = .35 if decision == "clarify" else (.95 if named or previous else .8)
    recommendation = dict(decision=decision, mode=mode, role_id=best["id"], role_name=best["name"],
                          reason=reason, confidence=confidence, **extra)
    return dict(task=task, split_mode=cfg["split_mode"], recommendation=recommendation, candidates=scored,
                related_tasks=[dict(id=t["id"], title=t["title"], role_id=t["role_id"], context_id=t["context_id"])
                               for _, t in related[:5]],
                dormant_roles=[dict(id=c["id"], name=c["name"]) for c in cards if c["status"] == "dormant"],
                pending_handoffs=[{"id": h["id"], "from": h["from_name"], "to": h["to_name"], "title": h["task_title"]}
                                  for h in pending[:5]])
