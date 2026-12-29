"""Human-readable Markdown role cards with occupation guard, boundaries, traits, merge, and export/import."""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import unicodedata
from pathlib import Path
from uuid import uuid4

import skill_cards
from scope import Error, Scope, atomic, library_dir, load_config, now_iso

MASTER = "role_billy"

ROLE_ENDING = re.compile(
    r"(?:师|员|官|人|家|者|工|顾问|经理|总监|主管|助理|专员|代表|编辑|"
    r"\b(?:designer|engineer|architect|analyst|manager|editor|lead|specialist|coordinator|reviewer|tester|pm|qa|devops))$",
    re.I,
)
FUNCTION_NAMES = {
    "比利", "销售", "测试", "运营", "运维", "产品", "研发", "采购", "财务", "会计",
    "法务", "客服", "人事", "行政", "审计", "市场", "商务", "策划", "开发", "设计",
    "前端", "后端", "全栈", "数据", "算法", "安全", "文档", "增长",
}
PROTOTYPE_TASK = re.compile(r"(?:生成|制作|绘制|输出|设计|搭建)?(?:一个|一份)?(?:交互)?原型(?:图)?")
REQUEST_PREFIX = re.compile(r"^(?:帮我|请帮|创建|完成|提交|(?:build|generate|produce|write|create)\s)", re.I)
TASK_OR_ARTIFACT = re.compile(
    r"^(?:生成|制作|撰写|编写|输出|整理)|"
    r"(?:原型图?|报告|方案|清单|报价单|文档|脚本|流程图|说明书)$|^产品设计$"
)
TRAIT_MARKER = re.compile(r" <!-- billy-trait:([0-9a-f]{64}) -->$")

BIRTH_DEFAULTS = (
    "意见不同时，我先把对方最担心的那件事问清楚。要是我想错了，我会直说。",
    "我喜欢先动手试一个小例子。看见结果以后，哪怕和我猜的相反，也好商量。",
    "大家都点头时，我通常会多问一句：我们漏听了谁的意见？",
    "我说话比较直。被我挑过毛病的东西，如果改好了，我也想亲口说一声好。",
    "事情催得越急，我越想把最要紧的那一步说短一点，留点时间给人想。",
)

DEFAULT_TRIGGERS = {
    "比利": ["统筹", "调度", "分工", "综合", "协调"],
    "设计师": ["设计", "ui", "ux", "视觉", "交互", "排版", "配色", "原型", "审美", "布局", "css"],
    "产品经理": ["需求", "prd", "范围", "验收", "用户故事", "规划", "优先级", "产品"],
    "架构师": ["架构", "系统设计", "选型", "模块", "接口设计", "性能", "扩展性"],
    "工程师": ["代码", "实现", "修复", "bug", "重构", "脚本", "api", "开发"],
    "前端": ["前端", "react", "vue", "html", "css", "组件", "页面", "交互实现"],
    "后端": ["后端", "数据库", "sql", "接口", "服务端", "并发", "鉴权", "缓存"],
    "测试": ["测试", "qa", "用例", "回归", "边界", "验证", "复现", "发布检查"],
    "安全审计员": ["安全", "漏洞", "权限", "注入", "越权", "审计", "合规"],
    "销售": ["报价", "客户", "合同", "商务", "话术", "复盘"],
}

DEFAULT_ABILITIES = {
    "比利": ["任务拆解与路由", "角色分裂与生命周期管理", "跨角色交接汇总"],
    "设计师": ["信息架构与交互流程梳理", "界面布局与视觉规范设计", "可交互原型产出与走查"],
    "产品经理": ["需求拆解与范围界定", "用户故事与验收标准编写", "优先级排期与方案评审"],
    "架构师": ["系统架构与模块边界设计", "技术选型与性能权衡", "接口契约与重构方案评审"],
    "工程师": ["功能模块实现与调试", "问题定位与根因修复", "代码重构与质量把关"],
    "前端": ["页面组件与交互状态实现", "响应式布局与样式还原", "前端性能与兼容性排查"],
    "后端": ["服务端接口与业务逻辑实现", "数据建模与查询优化", "并发安全与鉴权控制"],
    "测试": ["测试计划与边界用例设计", "缺陷复现与回归验证", "上线前质量风险把关"],
    "安全审计员": ["权限边界与越权风险排查", "输入校验与注入漏洞审计", "依赖与供应链安全检查"],
    "销售": ["目标客群痛点与卖点提炼", "冷启动推广渠道与转化策划", "客户异议处理与增长复盘"],
}


def _default_background(name: str, scope_do: str) -> str:
    if scope_do.strip():
        return f"因本项目专项需要而分裂出的{name}，聚焦于{scope_do.strip().rstrip('。.')}。"
    return f"因本项目专项工作需要而分裂出的{name}，负责该领域的独立分析与高质量交付。"


def _default_abilities(name: str, scope_do: str) -> list[str]:
    if scope_do.strip():
        parts = [
            p.strip(" 。.；;，,")
            for p in re.split(r"[、，,;；\n]+", scope_do.strip())
            if p.strip(" 。.；;，,")
        ]
        if parts:
            return parts[:5]
    return list(DEFAULT_ABILITIES.get(name, [f"{name}领域的专项分析与交付"]))


def clean_personality(text: str) -> str:
    return "\n".join(TRAIT_MARKER.sub("", line) for line in text.splitlines()).strip()


def validate_personality(text: str) -> str:
    if not isinstance(text, str) or not text.strip() or re.search(r"(?m)^## ", text) or "<!-- billy-" in text:
        raise Error("invalid_personality")
    return text.strip()


def trait_key(role_id: str, trait: str) -> str:
    return hashlib.sha256((role_id + "\0" + trait).encode("utf8")).hexdigest()


def _replace_section(raw: str, heading: str, body: str, before_headings: tuple[str, ...] = ()) -> str:
    pattern = r"(?ms)^## " + re.escape(heading) + r"[ \t]*\n.*?(?=^## |\Z)"
    section = f"## {heading}\n{body.strip()}\n\n"
    match = re.search(pattern, raw)
    if match:
        return raw[:match.start()] + section + raw[match.end():]
    for target in before_headings:
        anchor = f"\n## {target}\n"
        if anchor in raw:
            return raw.replace(anchor, "\n" + section + f"## {target}\n", 1)
    return raw.rstrip() + "\n\n" + section


def write_personality(path: Path, text: str) -> None:
    raw = path.read_text(encoding="utf8")
    updated = _replace_section(raw, "性格", text, before_headings=("记忆索引",))
    atomic(path, updated)


def set_personality(ctx: Scope, id: str, personality: str) -> dict:
    card = show(ctx, id)
    path = Path(card["path"])
    text = validate_personality(personality)
    retained = {}
    for line in path.read_text(encoding="utf8").splitlines():
        marker = TRAIT_MARKER.search(line)
        if marker:
            visible = line[:marker.start()]
            if trait_key(card["id"], visible) == marker[1]:
                retained[visible] = line
    write_personality(path, "\n".join(retained.pop(line, line) for line in text.splitlines()))
    return read_card(path, ctx)


def add_trait(card: dict, trait: str, key: str) -> None:
    path = Path(card["path"])
    raw = path.read_text(encoding="utf8")
    if f"<!-- billy-trait:{key} -->" in raw:
        return
    match = re.search(r"(?ms)^## 性格[ \t]*\n(.*?)(?=^## |\Z)", raw)
    base = match.group(1).strip() if match else ""
    new_text = f"{base}\n\n{trait} <!-- billy-trait:{key} -->" if base else f"{trait} <!-- billy-trait:{key} -->"
    write_personality(path, new_text)


def remove_trait(card: dict, key: str) -> None:
    path = Path(card["path"])
    raw = path.read_text(encoding="utf8")
    marker = f" <!-- billy-trait:{key} -->"
    if marker not in raw:
        return
    lines = []
    for line in raw.splitlines(keepends=True):
        if line.rstrip("\r\n").endswith(marker):
            content = line.rstrip("\r\n")[:-len(marker)]
            if trait_key(card["id"], content) == key:
                continue
            line = line.replace(marker, "")
        lines.append(line)
    atomic(path, "".join(lines))


def _parse_boundaries(text: str) -> tuple[str, str]:
    scope_do, scope_dont = "", ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- 负责：") or stripped.startswith("- Do:"):
            scope_do = stripped.split("：", 1)[-1].split(":", 1)[-1].strip()
        elif stripped.startswith("- 边界：") or stripped.startswith("- 不负责：") or stripped.startswith("- Don't:"):
            scope_dont = stripped.split("：", 1)[-1].split(":", 1)[-1].strip()
    return scope_do, scope_dont


def _format_boundaries(scope_do: str, scope_dont: str) -> str:
    lines = []
    if scope_do.strip():
        lines.append(f"- 负责：{scope_do.strip()}")
    if scope_dont.strip():
        lines.append(f"- 不负责：{scope_dont.strip()}")
    return "\n".join(lines)


def _parse_triggers(raw_val: str, name: str) -> list[str]:
    if raw_val:
        try:
            parsed = json.loads(raw_val)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except ValueError:
            return [x.strip() for x in raw_val.split(",") if x.strip()]
    return list(DEFAULT_TRIGGERS.get(name, [name]))


def read_card(path: Path, ctx: Scope | None = None) -> dict:
    raw = path.read_text(encoding="utf8")
    header, separator, body = raw.removeprefix("---\n").partition("\n---\n")
    if not separator:
        raise Error("invalid_role_file")
    fields = dict(line.split(": ", 1) for line in header.splitlines() if ": " in line)
    for key in ("id", "name", "status"):
        if not fields.get(key):
            raise Error("invalid_role_file")
    parts = re.split(r"(?m)^## (.+)\n", body)
    sections = dict(zip(parts[1::2], parts[2::2]))
    scope_do, scope_dont = _parse_boundaries(sections.get("边界", ""))
    return {
        "id": fields["id"].strip(),
        "name": fields["name"].strip(),
        "status": fields["status"].strip(),
        "triggers": _parse_triggers(fields.get("triggers", ""), fields["name"].strip()),
        "model_hint": fields.get("model_hint", "inherit").strip() or "inherit",
        "avatar": fields.get("avatar", "").strip(),
        "path": str(path),
        "background": sections.get("背景", "").strip(),
        "abilities": [v[2:].strip() for v in sections.get("能力", "").splitlines() if v.startswith("- ")],
        "scope_do": scope_do,
        "scope_dont": scope_dont,
        "personality": clean_personality(sections.get("性格", "")),
        "skills": skill_cards.bindings(ctx, sections.get("专业技能", ""), fields["id"].strip()),
        "memory_index": sections.get("记忆索引", "").strip(),
    }


def cards(ctx: Scope) -> list[dict]:
    if not ctx.roles_dir.is_dir():
        return []
    return [read_card(p, ctx) for p in sorted(ctx.roles_dir.glob("*.md"))]


def resolve_role(ctx: Scope, ref: str) -> dict:
    """Resolve a role by exact ID or display name (case-insensitive)."""
    if not isinstance(ref, str) or not ref.strip():
        raise Error("not_found")
    needle = unicodedata.normalize("NFC", ref.strip())
    all_cards = cards(ctx)
    for card in all_cards:
        if card["id"] == needle:
            return card
    for card in all_cards:
        if card["name"] == needle or card["name"].casefold() == needle.casefold():
            return card
    raise Error("not_found")


def show(ctx: Scope, id: str) -> dict:
    return resolve_role(ctx, id)


def clean_name(name: str) -> str:
    if not isinstance(name, str):
        raise Error("invalid_role_name")
    name = unicodedata.normalize("NFC", name.strip())
    if not name or len(name) > 80 or name[0] == "." or any(c in "/\\:" or not c.isprintable() for c in name):
        raise Error("invalid_role_name")
    return name


def occupation_name(name: str, *, declared: bool = False, registered: bool = False) -> str:
    if PROTOTYPE_TASK.fullmatch(name):
        return "设计师"
    if REQUEST_PREFIX.match(name):
        raise Error("role_occupation_required")
    if name in FUNCTION_NAMES or ROLE_ENDING.search(name):
        return name
    if (declared or registered) and not TASK_OR_ARTIFACT.search(name):
        return name
    raise Error("role_occupation_required")


def ensure(
    ctx: Scope,
    name: str | None = None,
    background: str = "",
    abilities: list[str] | tuple[str, ...] = (),
    origin_sid: str | None = None,
    personality: str | None = None,
    occupation: str | None = None,
    scope_do: str = "",
    scope_dont: str = "",
    triggers: list[str] | tuple[str, ...] | None = None,
    model_hint: str = "inherit",
    avatar: str = "",
) -> dict:
    if occupation is not None and name is not None:
        raise Error("provide_one_role_name")
    resolved_name = clean_name(occupation if occupation is not None else (name or ""))
    existing = cards(ctx)
    resolved_name = occupation_name(
        resolved_name,
        declared=occupation is not None,
        registered=any(c["name"] == resolved_name for c in existing),
    )
    for card in existing:
        if card["name"] == resolved_name:
            return dict(card, created=False)
    if resolved_name == "设计师":
        legacy = [card["id"] for card in existing if PROTOTYPE_TASK.fullmatch(card["name"])]
        if legacy:
            raise Error("role_rename_required: " + ", ".join(legacy))

    role_id = MASTER if resolved_name == "比利" else "role_" + uuid4().hex
    path = ctx.roles_dir / (resolved_name + ".md")
    if path.exists():
        raise Error("role_filename_conflict")

    if ctx.global_roles and resolved_name != "比利":
        resolved_bg = f"作为全局{resolved_name}参与工作；项目经历可在相应项目中查询。"
    else:
        resolved_bg = background.strip() if isinstance(background, str) and background.strip() else _default_background(resolved_name, scope_do)
        # Origin stays in SQLite growth records. Markdown cards can be tracked by Git.

    cleaned_abilities = [str(x).strip() for x in abilities if str(x).strip()]
    if not cleaned_abilities:
        cleaned_abilities = _default_abilities(resolved_name, scope_do)

    if personality is None:
        if load_config(ctx).get("style") == "immersive":
            personality = ("我想先听清每个人在意什么。意见打架时，我会把分歧摊开，再拿个主意。"
                           if role_id == MASTER else secrets.choice(BIRTH_DEFAULTS))
        else:
            personality = ("先明确交付目标与分工，再汇总结果和未决事项。" if role_id == MASTER
                           else f"从{resolved_name}的职责出发，用证据说明取舍、风险与验证结果。")
    personality = validate_personality(personality)

    trigger_list = (
        [str(t).strip() for t in triggers if str(t).strip()]
        if triggers is not None
        else list(DEFAULT_TRIGGERS.get(resolved_name, [resolved_name]))
    )
    if resolved_name not in trigger_list:
        trigger_list.insert(0, resolved_name)

    if model_hint not in ("inherit", "fast", "strong"):
        raise Error("invalid_model_hint")
    cleaned_avatar = avatar.strip() if isinstance(avatar, str) else ""
    if cleaned_avatar and not re.fullmatch(r"[a-zA-Z0-9_+\-:]{1,64}", cleaned_avatar):
        raise Error("invalid_avatar")

    abilities_block = "\n".join("- " + x for x in cleaned_abilities)
    boundary_block = _format_boundaries(scope_do, scope_dont)
    triggers_json = json.dumps(trigger_list, ensure_ascii=False)
    avatar_line = f"avatar: {cleaned_avatar}\n" if cleaned_avatar else ""

    content = (
        f"---\n"
        f"id: {role_id}\n"
        f"name: {resolved_name}\n"
        f"status: active\n"
        f"triggers: {triggers_json}\n"
        f"model_hint: {model_hint}\n"
        f"{avatar_line}"
        f"---\n\n"
        f"# {resolved_name}\n\n"
        f"## 背景\n{resolved_bg}\n\n"
        f"## 能力\n{abilities_block}\n\n"
        f"## 边界\n{boundary_block}\n\n"
        f"## 专业技能\n\n"
        f"## 性格\n{personality}\n\n"
        f"## 记忆索引\n私有空间：{role_id}\n"
    )
    atomic(path, content)
    return dict(read_card(path, ctx), created=True)


def edit(
    ctx: Scope,
    id: str,
    background: str | None = None,
    scope_do: str | None = None,
    scope_dont: str | None = None,
    triggers: list[str] | None = None,
    model_hint: str | None = None,
    avatar: str | None = None,
) -> dict:
    card = show(ctx, id)
    path = Path(card["path"])
    raw = path.read_text(encoding="utf8")
    header, sep, body = raw.partition("\n---\n")
    if not sep:
        raise Error("invalid_role_file")

    if triggers is not None:
        cleaned = [str(t).strip() for t in triggers if str(t).strip()]
        tjson = json.dumps(cleaned, ensure_ascii=False)
        if re.search(r"(?m)^triggers: .*?$", header):
            header = re.sub(r"(?m)^triggers: .*?$", lambda _: "triggers: " + tjson, header, count=1)
        else:
            header = header + "\ntriggers: " + tjson
    if model_hint is not None:
        if model_hint not in ("inherit", "fast", "strong"):
            raise Error("invalid_model_hint")
        if re.search(r"(?m)^model_hint: .*?$", header):
            header = re.sub(r"(?m)^model_hint: .*?$", lambda _: "model_hint: " + model_hint, header, count=1)
        else:
            header = header + "\nmodel_hint: " + model_hint
    if avatar is not None:
        cleaned_avatar = avatar.strip()
        if cleaned_avatar and not re.fullmatch(r"[a-zA-Z0-9_+\-:]{1,64}", cleaned_avatar):
            raise Error("invalid_avatar")
        if re.search(r"(?m)^avatar: .*?$", header):
            if cleaned_avatar:
                header = re.sub(r"(?m)^avatar: .*?$", lambda _: "avatar: " + cleaned_avatar, header, count=1)
            else:
                header = re.sub(r"(?m)\n?^avatar: .*?$", "", header, count=1)
        elif cleaned_avatar:
            header = header + "\navatar: " + cleaned_avatar

    updated = header + sep + body
    if background is not None:
        updated = _replace_section(updated, "背景", background, before_headings=("能力",))
    if scope_do is not None or scope_dont is not None:
        new_do = card["scope_do"] if scope_do is None else scope_do
        new_dont = card["scope_dont"] if scope_dont is None else scope_dont
        updated = _replace_section(
            updated, "边界", _format_boundaries(new_do, new_dont),
            before_headings=("专业技能", "性格", "记忆索引"),
        )
    atomic(path, updated)
    return read_card(path, ctx)


def rename(ctx: Scope, id: str, name: str) -> dict:
    card = show(ctx, id)
    if card["id"] == MASTER:
        raise Error("main_role")
    new_name = occupation_name(clean_name(name), declared=True)
    path = Path(card["path"])
    target = path.with_name(new_name + ".md")
    for other in cards(ctx):
        if other["id"] != card["id"] and other["name"] == new_name:
            raise Error("role_name_conflict: " + other["id"])
    if target != path and (target.exists() or target.is_symlink()):
        raise Error("role_filename_conflict")
    if path != target:
        path.rename(target)
    if card["name"] != new_name:
        header, body = target.read_text(encoding="utf8").split("\n---\n", 1)
        header = re.sub(r"(?m)^name: .*?$", lambda _: "name: " + new_name, header, count=1)
        title = r"^(\n*)# " + re.escape(card["name"]) + r"(?=\n|$)"
        body = re.sub(title, lambda m: m[1] + "# " + new_name, body, count=1)
        atomic(target, header + "\n---\n" + body)
    return read_card(target, ctx)


def master(ctx: Scope) -> dict:
    return ensure(
        ctx,
        "比利",
        background="主人格，负责理解需求、调度最合适的角色进入聚光灯、把控交接质量。",
        abilities=["任务拆解与路由", "角色分裂与生命周期管理", "跨角色交接汇总"],
        scope_do="日常轻量事务、任务路由、角色协调与最终验收汇报。",
        scope_dont="不越俎代庖替代已存在的专业角色深度执行复杂专项工作。",
    )


def state(ctx: Scope, id: str, status: str) -> dict:
    card = show(ctx, id)
    if status not in ("active", "dormant") or (card["id"] == MASTER and status == "dormant"):
        raise Error("invalid_status")
    path = Path(card["path"])
    header, body = path.read_text(encoding="utf8").split("\n---\n", 1)
    atomic(path, re.sub(r"(?m)^status: .*?$", "status: " + status, header) + "\n---\n" + body)
    return {"id": card["id"], "name": card["name"], "status": status}


def learn(ctx: Scope, id: str, ability: str) -> dict:
    card = show(ctx, id)
    if not isinstance(ability, str) or not ability.strip() or ability.splitlines() != [ability]:
        raise Error("invalid_ability")
    ability = ability.strip()
    if ability in card["abilities"]:
        return {"changed": False, "id": card["id"]}
    path = Path(card["path"])
    raw = path.read_text(encoding="utf8")
    match = re.search(r"(?m)^## 能力[ \t]*\n", raw)
    if match:
        raw = raw[:match.end()] + "- " + ability + "\n" + raw[match.end():]
    else:
        raw += "\n## 能力\n- " + ability + "\n"
    atomic(path, raw)
    return {"changed": True, "id": card["id"]}


def listing(ctx: Scope) -> dict:
    rows = [
        {
            "id": c["id"],
            "name": c["name"],
            "status": c["status"],
            "triggers": c["triggers"],
            "scope_do": c["scope_do"],
            "scope_dont": c["scope_dont"],
            "abilities": c["abilities"],
            "skills": [s["name"] for s in c["skills"]],
            "model_hint": c["model_hint"],
        }
        for c in cards(ctx)
    ]
    return {
        "roles": rows,
        "active_count": sum(c["status"] == "active" for c in rows),
        "dormant_count": sum(c["status"] == "dormant" for c in rows),
    }


def export_bundle(ctx: Scope, db, id: str, dest: str | None = None, preview=False, include_memories=None) -> dict:
    """Explicitly portable methods only. Personal notes, role prose and project paths stay local."""
    import memory
    card = show(ctx, id)
    rows = db.execute(
        """SELECT id, conclusion, conditions, tags, category, importance
           FROM memories
           WHERE project=? AND owner=? AND status='active' AND portability='portable'
           ORDER BY importance DESC, rowid DESC""",
        (ctx.project, card["id"]),
    ).fetchall()
    info = memory.details(ctx, db, (r["id"] for r in rows))
    rows = [r for r in rows if info[r["id"]]["scope"] in ("user", "role")
            and not info[r["id"]]["expires_at"] and r["category"] in ("pattern", "preference")]
    if include_memories is not None:
        if set(include_memories).difference(r["id"] for r in rows):
            raise Error("memory_not_portable")
        rows = [r for r in rows if r["id"] in include_memories]
    bundle = {
        "format": "24-billys-persona-v2",
        "exported_at": now_iso(),
        "name": card["name"],
        "model_hint": card["model_hint"],
        "skill_names": [s["name"] for s in card["skills"]],
        "portable_memories": [
            {
                "conclusion": r["conclusion"],
                "conditions": r["conditions"],
                "tags": json.loads(r["tags"]),
                "category": r["category"],
                "importance": r["importance"],
            }
            for r in rows
        ],
    }
    if preview:
        return {"exported": False, "preview": bundle, "portable_memory_count": len(rows),
                "memory_ids": [r["id"] for r in rows]}
    target = Path(dest).expanduser().resolve() if dest else (library_dir() / f"{card['name']}.json")
    atomic(target, json.dumps(bundle, ensure_ascii=False, indent=2) + "\n")
    return {"exported": True, "path": str(target), "portable_memory_count": len(rows), "name": card["name"]}


def import_bundle(ctx: Scope, db, source: str, occupation: str | None = None) -> dict:
    """Import a persona bundle from ~/.billy/library/<name>.json or a file path into current project."""
    import memory as mem_mod

    candidate = Path(source).expanduser()
    if not candidate.is_file():
        candidate = library_dir() / (source if source.endswith(".json") else f"{source}.json")
    if not candidate.is_file():
        raise Error("bundle_not_found")
    bundle = json.loads(candidate.read_text(encoding="utf8"))
    if bundle.get("format") != "24-billys-persona-v2":
        raise Error("invalid_persona_bundle")

    target_name = occupation or bundle["name"]
    card = ensure(
        ctx,
        occupation=target_name,
        background=bundle.get("background", ""),
        abilities=bundle.get("abilities", []),
        personality=bundle.get("personality"),
        scope_do=bundle.get("scope_do", ""),
        scope_dont=bundle.get("scope_dont", ""),
        triggers=bundle.get("triggers"),
        model_hint=bundle.get("model_hint", "inherit"),
    )
    imported_memories = 0
    for idx, entry in enumerate(bundle.get("portable_memories", [])):
        key = "imported:" + hashlib.sha256(
            f"{card['id']}:{entry['conclusion']}:{idx}".encode("utf8")
        ).hexdigest()[:24]
        stored = mem_mod.put(
            ctx,
            db,
            owner=card["id"],
            conclusion=entry["conclusion"],
            key=key,
            conditions=entry.get("conditions", ""),
            tags=entry.get("tags", []),
            visibility="private",
            category=entry.get("category", "preference"),
            portability="portable",
            importance=entry.get("importance", 4),
        )
        imported_memories += int(stored["created"])
    return {
        "imported": True,
        "role": card,
        "imported_memories": imported_memories,
        "recommended_skills": bundle.get("skill_names", []),
    }
