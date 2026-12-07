from support import BillyCase


class Sessions(BillyCase):
    def test_graph_replay_and_order(self):
        self.enable()
        backend, tester = self.role("后端工程师"), self.role("测试")
        actions = [dict(role_id=rid, action=act, result="已完成", basis="observed")
                   for rid, act in [(backend, "定位根因"), (tester, "补回归用例")]]
        memory = dict(owner=backend, key="A1", conclusion="先查订单号")
        late = dict(topic="修复", outcome="已发布", actions=[], links=[], turn_order=2)
        early = dict(topic="重复发货", outcome="查明原因", actions=actions,
                     new_memories=[memory], turn_order=1)
        self.call("session.record", sid="A", turn="t2", report=late)
        report = self.call("session.record", sid="A", turn="t1", report=early)
        mid = report["memory_ids"][0]
        self.assertFalse(self.call("session.record", sid="A", turn="t1", report=early)["applied"])
        self.call("session.record", sid="B", turn="b", report=dict(topic="新渠道", outcome="完成",
                  links=[dict(memory_id=mid, kind="used")]))
        self.call("session.record", sid="C", turn="c", report=dict(topic="下周交给销售", outcome="已安排"))
        self.assertEqual(self.call("session.joint", roles=[backend, tester])["sessions"], ["A"])
        self.assertEqual(self.call("session.show", sid="A")["outcome"], "已发布")
        self.assertEqual(self.call("session.show", sid="A")["links"][0]["memory_id"], mid)
        self.assertEqual(len(self.call("role.history", id=tester)["actions"]), 1)
        self.assertEqual([r["kind"] for r in self.call("memory.history", id=mid)["links"]], ["formed", "used"])
        self.assertEqual(self.call("session.show", sid="C")["actions"], [])
        self.assertEqual(self.call("session.seen", sid="D")["state"], "indexed")

    def test_invalid_batch_rolls_back(self):
        self.enable()
        data = dict(topic="x", outcome="y", new_memories=[dict(owner="role_billy", key="y", conclusion="孤立经验")],
                    links=[dict(memory_id="invalid", kind="wrong")])
        self.assertIn("error", self.call("session.record", sid="A", turn="1", report=data))
        self.assertEqual(self.call("memory.search", reader="role_billy", query="孤立")["items"], [])
