from pathlib import Path

from support import BillyCase


class RoleNaming(BillyCase):
    def legacy_prototype(self):
        card = self.call("role.ensure", name="交互设计师", abilities=["导出线框图"], origin_sid="project-a")
        path = Path(card["path"])
        legacy = path.with_name("交互原型.md")
        legacy.write_text(path.read_text().replace("交互设计师", "交互原型")
                          + "\n## 手记\n在交互原型上验证手势。\n")
        path.unlink()
        return card["id"], legacy

    def test_prototype_task_reuses_designer_without_new_birth(self):
        self.enable()
        designer = self.call("role.ensure", name="设计师", abilities=["线框设计"], origin_sid="first")
        for label in ("生成交互原型", "生成原型", "交互原型"):
            with self.subTest(label=label):
                card = self.call("role.ensure", name=label, origin_sid="later")
                self.assertEqual(card.get("id"), designer["id"])
                self.assertFalse(card["created"])
                self.assertEqual(card["abilities"], ["线框设计"])
        self.assertEqual([x["sid"] for x in self.call("role.history", id=designer["id"])["growth"]], ["first"])
        self.assertEqual(self.call("role.list")["active_count"], 2)

    def test_prototype_task_creates_designer_and_only_occupations_are_registered(self):
        self.enable()
        self.assertEqual(self.call("role.ensure", name="生成交互原型").get("name"), "设计师")
        for label in ("整理季度报告", "产品设计", "渠道报价单", "Build billing dashboard"):
            with self.subTest(label=label):
                self.assertEqual(self.call("role.ensure", name=label).get("error"), "role_occupation_required")
        for occupation in ("古籍修复师", "星图校勘"):
            with self.subTest(occupation=occupation):
                card = self.call("role.ensure", occupation=occupation)
                self.assertEqual(card.get("name"), occupation)
                self.assertEqual(self.call("role.ensure", name=occupation)["id"], card["id"])
        self.assertEqual(self.call("role.ensure", occupation="整理季度报告").get("error"), "role_occupation_required")
        self.assertEqual(self.call("role.list")["active_count"], 4)

    def test_rename_repairs_only_identity_labels_and_reuses_private_history(self):
        self.enable()
        rid, legacy = self.legacy_prototype()
        before = legacy.read_text()
        report = dict(actions=[dict(role_id=rid, action="验证手势", result="完成", basis="observed")],
                      new_memories=[dict(owner=rid, key="gesture", conclusion="按单手范围排布按钮")])
        mid = self.call("session.record", sid="project-a", turn="1", report=report)["memory_ids"][0]
        needs_repair = self.call("role.ensure", name="生成交互原型")
        self.assertIn(rid, needs_repair.get("error", ""))
        self.assertEqual(self.call("role.list")["active_count"], 2)
        for _ in range(2):
            repaired = self.call("role.rename", id=rid, name="设计师")
            self.assertEqual(repaired.get("id"), rid)
        target = Path(repaired["path"])
        self.assertEqual(target.name, "设计师.md")
        self.assertFalse(legacy.exists())
        self.assertEqual(target.read_text(), before.replace("name: 交互原型", "name: 设计师", 1)
                         .replace("# 交互原型\n", "# 设计师\n", 1))
        self.assertEqual(self.call("role.ensure", name="生成交互原型")["id"], rid)
        self.assertEqual(self.call("memory.get", id=mid, reader=rid)["item"]["conclusion"], "按单手范围排布按钮")
        self.assertIn("error", self.call("memory.get", id=mid, reader="role_billy"))
        self.assertEqual(self.call("session.show", sid="project-a")["actions"][0]["name"], "设计师")
        self.assertEqual(self.call("memory.history", id=mid)["links"][0]["kind"], "formed")
        self.assertEqual(self.call("role.history", id=rid)["growth"][0]["kind"], "born")

    def test_rename_collision_preserves_both_cards_and_master_is_protected(self):
        self.enable()
        designer = self.call("role.ensure", name="设计师")
        rid, legacy = self.legacy_prototype()
        before = [Path(designer["path"]).read_bytes(), legacy.read_bytes()]
        self.assertIn("error", self.call("role.rename", id=rid, name="设计师"))
        self.assertIn("error", self.call("role.rename", id="role_billy", name="策展人"))
        self.assertIn("error", self.call("role.rename", id=rid, name="比利"))
        self.assertEqual([Path(designer["path"]).read_bytes(), legacy.read_bytes()], before)
        self.assertEqual(self.call("role.ensure", name="交互原型").get("id"), designer["id"])

    def test_promote_experience_to_a_custom_profession(self):
        self.enable()
        rid = self.call("role.ensure", occupation="星图校勘")["id"]
        mid = self.call("memory.put", owner=rid, key="sky", conclusion="核对星表坐标")["id"]
        promoted = self.call("memory.promote", id=mid, role_name="星图校勘", general_method="交叉核对")
        self.assertIn("role_id", promoted)

    def test_real_job_title_can_share_a_task_verb(self):
        self.enable()
        for title in ("制作人", "生成模型工程师"):
            with self.subTest(title=title):
                self.assertEqual(self.call("role.ensure", name=title).get("name"), title)
