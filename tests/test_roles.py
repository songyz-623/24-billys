from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from support import BillyCase


class Roles(BillyCase):
    def test_roles_scope_and_concurrency(self):
        global_dir = self.enable("global")["skill_dir"]
        local = self.enable()["skill_dir"]
        self.assertNotEqual(global_dir, local)
        self.assertEqual(self.call("role.list")["active_count"], 1)
        with ThreadPoolExecutor(2) as pool:
            ids = list(pool.map(self.role, ["测试", "测试"]))
        self.assertEqual(ids[0], ids[1])
        card = Path(local, "roles/测试.md")
        card.write_text(card.read_text() + "\n## 自定义\n我的验收方法\n")
        self.assertEqual(self.role("测试"), ids[0])
        self.call("role.state", id=ids[0], status="dormant")
        self.assertEqual(self.call("role.list")["dormant_count"], 1)
        self.call("role.state", id=ids[0], status="active")
        self.assertIn("我的验收方法", card.read_text())
        self.assertIn("error", self.call("role.ensure", name="../越界"))
        self.cwd = self.cwd / "nested"
        self.cwd.mkdir()
        self.assertEqual(self.call("role.list")["active_count"], 2)
        self.cwd = self.temp
        self.assertEqual(self.call("role.list")["active_count"], 1)

    def check_skill_rename(self, mode):
        initial = Path(self.enable(mode)["skill_dir"])
        rid = self.role("销售")
        mid = self.call("memory.put", owner=rid, key="offer", conclusion="核对折扣")["id"]
        legacy = initial.parent / "billy"
        if initial != legacy:
            initial.rename(legacy)
        guide = legacy / "SKILL.md"
        guide.write_text("---\nname: billy\ndescription: 我的指引\n---\n\n我的自定义偏好。\n")
        with ThreadPoolExecutor(2) as pool:
            statuses = list(pool.map(lambda _: self.call("status"), range(2)))
        expected = legacy.parent / "24-billys"
        self.assertEqual([s["skill_dir"] for s in statuses], [str(expected)] * 2)
        self.assertFalse(legacy.exists())
        self.assertIn("name: 24-billys\n", (expected / "SKILL.md").read_text())
        self.assertIn("我的自定义偏好。", (expected / "SKILL.md").read_text())
        self.assertEqual(self.call("role.show", id=rid)["name"], "销售")
        self.assertEqual(self.call("memory.get", id=mid, reader=rid)["item"]["conclusion"], "核对折扣")

    def test_project_skill_rename(self):
        self.check_skill_rename("project")

    def test_global_skill_rename(self):
        self.check_skill_rename("global")

    def test_global_origin_stays_scoped(self):
        self.enable("global")
        r = self.call("role.ensure", name="销售", background="客户甲价格100", abilities=["跟进"],
                      origin_sid="secret-A")
        self.assertNotIn("secret-A", Path(r["path"]).read_text())
        self.assertNotIn("客户甲", Path(r["path"]).read_text())
