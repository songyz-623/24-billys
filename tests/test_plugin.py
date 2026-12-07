import json
from pathlib import Path
import shutil
from support import BillyCase, ROOT


class Installed(BillyCase):
    def test_install_upgrade_and_intersect_sessions(self):
        market = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        source = ROOT / market["plugins"][0]["source"]["path"]
        self.plugin = self.temp / "installed plugins" / "24-billys"
        shutil.copytree(source, self.plugin)
        self.assertEqual(json.loads((self.plugin / ".codex-plugin/plugin.json").read_text())["name"], "24-billys")
        hook = json.loads((self.plugin / "hooks/hooks.json").read_text())["hooks"]["UserPromptSubmit"]
        self.assertIn('"${PLUGIN_ROOT}/hooks/observe.py"', hook[0]["hooks"][0]["command"])
        work = Path(self.enable()["skill_dir"])
        backend, tester = self.role("后端工程师"), self.role("测试")
        actions = [dict(role_id=r, action=a, result="完成", basis="observed")
                   for r,a in [(backend,"定位重复通知"),(tester,"补回归用例")]]
        mid = self.call("session.record", sid="A", turn="1", report=dict(topic="重复发货",outcome="已修复",
            actions=actions, new_memories=[dict(owner=backend,key="A/1/1",conclusion="订单号去重")]))["memory_ids"][0]
        self.call("session.record",sid="B",turn="2",report=dict(topic="新渠道",outcome="已使用",
                  links=[dict(memory_id=mid,kind="used")]))
        self.call("session.record",sid="C",turn="3",report=dict(topic="下周交给销售"))
        card = work / "roles/测试.md"
        with card.open("a") as f:
            f.write("\n## 用户补充\n留存\n")
        before = card.read_bytes()
        shutil.copytree(source,self.plugin,dirs_exist_ok=True)
        self.enable()
        self.assertEqual(card.read_bytes(),before)
        self.assertEqual(self.call("session.joint", roles=[backend,tester])["sessions"], ["A"])
        self.assertEqual([(r["sid"],r["kind"]) for r in self.call("memory.history",id=mid)["links"]],
                         [("A","formed"),("B","used")])
        self.assertEqual(self.call("session.show",sid="C")["actions"], [])
