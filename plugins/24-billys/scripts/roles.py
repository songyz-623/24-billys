"""Markdown is the authoritative role registry."""
import hashlib
import re
import secrets
import unicodedata
from pathlib import Path
from uuid import uuid4
from scope import Error, atomic
import skill_cards

MASTER = "role_billy"
# Older callers supply a generic name. Recognize job titles and common function names;
# the occupation argument lets callers explicitly name any other professional function.
ROLE_ENDING = re.compile(r"(?:师|员|官|人|家|者|工|顾问|经理|总监|主管|助理|专员|代表|编辑|"
                         r"\b(?:designer|engineer|analyst|manager|editor|lead|specialist|coordinator))$", re.I)
FUNCTION_NAMES = {"比利", "销售", "测试", "运营", "运维", "产品", "研发", "采购", "财务", "会计",
                  "法务", "客服", "人事", "行政", "审计", "市场", "商务", "策划", "开发"}
PROTOTYPE_TASK = re.compile(r"(?:生成|制作|绘制|输出|设计|搭建)?(?:一个|一份)?(?:交互)?原型(?:图)?")
REQUEST_PREFIX = re.compile(r"^(?:帮我|请帮|创建|完成|提交|(?:build|generate|produce|write|create)\s)", re.I)
TASK_OR_ARTIFACT = re.compile(r"^(?:生成|制作|撰写|编写|输出|整理)|"
                              r"(?:原型图?|报告|方案|清单|报价单|文档|脚本|流程图|说明书)$|^产品设计$")
TRAIT_MARKER = re.compile(r" <!-- billy-trait:([0-9a-f]{64}) -->$")
BIRTH_DEFAULTS = (
    "意见不同时，我先把对方最担心的那件事问清楚。要是我想错了，我会直说。",
    "我喜欢先动手试一个小例子。看见结果以后，哪怕和我猜的相反，也好商量。",
    "大家都点头时，我通常会多问一句：我们漏听了谁的意见？",
    "我说话比较直。被我挑过毛病的东西，如果改好了，我也想亲口说一声好。",
    "事情催得越急，我越想把最要紧的那一步说短一点，留点时间给人想。",
)


def clean_personality(text):
    return "\n".join(TRAIT_MARKER.sub("", line) for line in text.splitlines()).strip()


def validate_personality(text):
    if not isinstance(text, str) or not text.strip() or re.search(r"(?m)^## ", text) or "<!-- billy-" in text:
        raise Error("invalid_personality")
    return text.strip()


def write_personality(path, text):
    raw = path.read_text()
    match = re.search(r"(?ms)^## 性格[ \t]*\n.*?(?=^## |\Z)", raw)
    section = "## 性格\n" + text.strip() + "\n\n"
    if match:
        raw = raw[:match.start()] + section + raw[match.end():]
    elif "\n## 记忆索引\n" in raw:
        raw = raw.replace("\n## 记忆索引\n", "\n" + section + "## 记忆索引\n", 1)
    else:
        raw = raw.rstrip() + "\n\n" + section
    atomic(path, raw)


def set_personality(scope, id, personality):
    path = Path(show(scope, id)["path"])
    text = validate_personality(personality)
    retained = {}
    for line in path.read_text().splitlines():
        marker = TRAIT_MARKER.search(line)
        if marker:
            visible = line[:marker.start()]
            if trait_key(id, visible) == marker[1]:
                retained[visible] = line
    # The public representation omits internal markers. Restore them only on unchanged lines.
    write_personality(path, "\n".join(retained.pop(line, line) for line in text.splitlines()))
    return read_card(path, scope)


def trait_key(role_id, trait):
    return hashlib.sha256((role_id + "\0" + trait).encode()).hexdigest()


def add_trait(card, trait, key):
    path = Path(card["path"])
    raw = path.read_text()
    if f"<!-- billy-trait:{key} -->" in raw:
        return
    match = re.search(r"(?ms)^## 性格[ \t]*\n(.*?)(?=^## |\Z)", raw)
    base = match.group(1).strip() if match else ""
    write_personality(path, f"{base}\n\n{trait} <!-- billy-trait:{key} -->")


def remove_trait(card, key):
    path = Path(card["path"])
    raw = path.read_text()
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


def read_card(path, scope=None):
    raw = path.read_text()
    header, separator, body = raw.removeprefix("---\n").partition("\n---\n")
    if not separator:
        raise Error("invalid_role_file")
    fields = dict(line.split(": ", 1) for line in header.splitlines() if ": " in line)
    for key in ("id", "name", "status"):
        if not fields.get(key):
            raise Error("invalid_role_file")
    parts = re.split(r"(?m)^## (.+)\n", body)
    sections = dict(zip(parts[1::2], parts[2::2]))
    return dict(id=fields["id"], name=fields["name"], status=fields["status"], path=str(path),
                background=sections.get("背景", "").strip(),
                abilities=[v[2:] for v in sections.get("能力", "").splitlines() if v.startswith("- ")],
                personality=clean_personality(sections.get("性格", "")),
                skills=skill_cards.bindings(scope, sections.get("专业技能", ""), fields["id"]),
                memory_index=sections.get("记忆索引", "").strip())


def cards(scope):
    return [read_card(p, scope) for p in sorted((scope.directory / "roles").glob("*.md"))]


def show(scope, id):
    for card in cards(scope):
        if card["id"] == id:
            return card
    raise Error("not_found")


def clean_name(name):
    if not isinstance(name, str):
        raise Error("invalid_role_name")
    name = unicodedata.normalize("NFC", name.strip())
    if not name or len(name) > 80 or name[0] == "." or any(c in '/\\:' or not c.isprintable() for c in name):
        raise Error("invalid_role_name")
    return name


def occupation_name(name, *, declared=False, registered=False):
    if PROTOTYPE_TASK.fullmatch(name):
        return "设计师"
    if REQUEST_PREFIX.match(name):
        raise Error("role_occupation_required")
    if name in FUNCTION_NAMES or ROLE_ENDING.search(name):
        return name
    if (declared or registered) and not TASK_OR_ARTIFACT.search(name):
        return name
    raise Error("role_occupation_required")


def ensure(scope, name=None, background="", abilities=(), origin_sid=None, personality=None, occupation=None):
    if occupation is not None and name is not None:
        raise Error("provide_one_role_name")
    name = clean_name(occupation if occupation is not None else name)
    existing = cards(scope)
    name = occupation_name(name, declared=occupation is not None, registered=any(c["name"] == name for c in existing))
    for card in existing:
        if card["name"] == name:
            return dict(card, created=False)
    if name == "设计师":
        legacy = [card["id"] for card in existing if PROTOTYPE_TASK.fullmatch(card["name"])]
        if legacy:
            raise Error("role_rename_required: " + ", ".join(legacy))
    id = MASTER if name == "比利" else "role_" + uuid4().hex
    path = scope.directory / "roles" / (name + ".md")
    if path.exists():
        raise Error("role_filename_conflict")
    if scope.global_roles and name != "比利":
        background = f"作为全局{name}参与工作；项目经历可在相应项目中查询。"
    elif origin_sid:
        background += f"\n\n来源会话：{origin_sid}"
    if personality is None:
        personality = ("我想先听清每个人在意什么。意见打架时，我会把分歧摊开，再拿个主意。"
                       if id == MASTER else secrets.choice(BIRTH_DEFAULTS))
    personality = validate_personality(personality)
    lines = "\n".join("- " + x for x in abilities)
    atomic(path, f"---\nid: {id}\nname: {name}\nstatus: active\n---\n\n# {name}\n\n## 背景\n{background}\n\n## 能力\n{lines}\n\n## 专业技能\n\n## 性格\n{personality}\n\n## 记忆索引\n私有空间：{id}\n")
    return dict(read_card(path, scope), created=True)


def rename(scope, id, name):
    if id == MASTER:
        raise Error("main_role")
    name = occupation_name(clean_name(name), declared=True)
    card = show(scope, id)
    path = Path(card["path"])
    target = path.with_name(name + ".md")
    for other in cards(scope):
        if other["id"] != id and other["name"] == name:
            raise Error("role_name_conflict: " + other["id"])
    if target != path and (target.exists() or target.is_symlink()):
        raise Error("role_filename_conflict")
    # Move the single card first. If the header write is interrupted, retry by stable ID.
    if path != target:
        path.rename(target)
    if card["name"] != name:
        header, body = target.read_text().split("\n---\n", 1)
        header = re.sub(r"(?m)^name: .*?$", lambda _: "name: " + name, header, count=1)
        title = r"^(\n*)# " + re.escape(card["name"]) + r"(?=\n|$)"
        body = re.sub(title, lambda m: m[1] + "# " + name, body, count=1)
        atomic(target, header + "\n---\n" + body)
    return read_card(target, scope)


def master(scope):
    return ensure(scope, "比利", "主人格，负责日常任务与工作协调。", ["选角、归纳、协调。"])


def state(scope, id, status):
    if status not in ("active", "dormant") or (id == MASTER and status == "dormant"):
        raise Error("invalid_status")
    path = Path(show(scope, id)["path"])
    header, body = path.read_text().split("\n---\n", 1)
    atomic(path, re.sub(r"(?m)^status: .*?$", "status: " + status, header) + "\n---\n" + body)
    return {"id": id, "status": status}


def learn(scope, id, ability):
    card = show(scope, id)
    if not isinstance(ability, str) or not ability.strip() or ability.splitlines() != [ability]:
        raise Error("invalid_ability")
    if ability in card["abilities"]:
        return {"changed": False}
    path = Path(card["path"])
    raw = path.read_text()
    match = re.search(r"(?m)^## 能力\n", raw)
    if match:
        raw = raw[:match.end()] + "- " + ability + "\n" + raw[match.end():]
    else:
        raw += "\n## 能力\n- " + ability + "\n"
    atomic(path, raw)
    return {"changed": True}


def listing(scope):
    rows = [dict(id=c["id"], name=c["name"], status=c["status"], abilities=c["abilities"],
                 skills=[skill["name"] for skill in c["skills"]]) for c in cards(scope)]
    return {"roles": rows, "active_count": sum(c["status"] == "active" for c in rows),
            "dormant_count": sum(c["status"] == "dormant" for c in rows)}
