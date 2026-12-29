from pathlib import Path
from contextlib import closing
import sqlite3
from support import BillyCase


class Lifecycle(BillyCase):
    def test_delete_recover_and_pins(self):
        work = Path(self.enable()["skill_dir"])
        owner, reader = self.role("测试"), self.role("设计师")
        def add(key):
            return self.call("memory.put", owner=owner, conclusion="用例" + key, key=key)["id"]
        private, shared, lost = map(add, ["私有", "保留", "忘记"])
        self.call("memory.share", id=shared, readers=[reader])
        reader_card = work / "roles/设计师.md"
        with reader_card.open("a") as f:
            f.write(f"- {lost}（置顶）\n\n## 自定义\n注释\n")
        self.call("memory.forget", id=lost)
        self.assertNotIn(lost, reader_card.read_text())
        self.assertIn("注释", reader_card.read_text())
        self.assertEqual(self.call("role.delete_preview", id=owner)["shared_ids"], [shared])
        # Replay the durable file-cleanup phase of an interrupted delete on the next command.
        original = (work / "roles/测试.md").read_text()
        self.assertTrue(self.call("role.delete", id=owner, keep_shared=[shared])["deleted"])
        (work / "roles/测试.md").write_text(original)
        with closing(sqlite3.connect(work / "billy.db")) as db, db:
            db.execute("INSERT INTO file_cleanup(kind,target) VALUES('role',?)", (owner,))
        new_id = self.role("测试")
        self.assertNotEqual(new_id, owner)
        self.assertEqual(self.call("memory.get", reader=new_id, id=private)["error"], "not_found")
        self.assertEqual(self.call("memory.get", reader=reader, id=shared)["item"]["owner"], "role_billy")
        self.assertEqual(self.call("memory.search", reader=new_id, query="私有")["items"], [])

    def test_promote_without_source(self):
        self.enable("global")
        self.enable()
        owner = self.role("测试")
        mid = self.call("memory.put", owner=owner, key="1", conclusion="客户甲用例")["id"]
        args = dict(id=mid, general_method="每次先复现", role_name="测试")
        promoted = self.call("memory.promote", **args)
        self.assertEqual(promoted, self.call("memory.promote", **args))
        self.cwd = self.temp / "other"
        self.cwd.mkdir()
        self.assertEqual(self.call("memory.history", id=promoted["id"])["links"], [])
        self.assertEqual(self.call("memory.get", id=promoted["id"], reader=promoted["role_id"])["item"]["conclusion"], "每次先复现")
