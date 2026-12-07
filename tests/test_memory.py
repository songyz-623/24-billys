from support import BillyCase


class Memory(BillyCase):
    def test_sharing_and_fallback(self):
        self.enable("global")
        owner, reader, sales = map(self.role, ["后端工程师", "测试", "销售"])
        payload = dict(owner=owner, conclusion="订单支付超时后检查订单", conditions="发货场景",
                       tags=["回归"], visibility="private", key="A:1:经验")
        mid = self.call("memory.put", **payload)["id"]
        self.assertEqual(self.call("memory.put", **payload)["id"], mid)
        self.assertEqual(self.call("memory.get", id=mid, reader=reader)["error"], "not_found")
        self.call("memory.share", id=mid, readers=[reader])
        for mode in ("auto", "substring"):
            self.env["BILLY_SEARCH_MODE"] = mode
            for word in ("超时", "支付超时", "回归", mid):
                found = self.call("memory.search", query=word, reader=reader)["items"]
                self.assertEqual([r["id"] for r in found], [mid])
            self.assertEqual(self.call("memory.search", query="支付超时", reader=sales)["items"], [])
        self.call("memory.share", id=mid, readers=[])
        self.assertEqual(self.call("memory.get", id=mid, reader=reader)["error"], "not_found")
        self.call("memory.share", id=mid, readers=[reader])
        self.cwd = self.temp / "project B"
        self.cwd.mkdir()
        self.assertEqual(self.call("memory.get", id=mid, reader=reader)["error"], "not_found")

    def test_write_without_extension_then_restore(self):
        self.enable()
        owner = self.role("测试")
        self.env["BILLY_SEARCH_MODE"] = "substring"
        self.assertEqual(self.call("status")["search_mode"], "substring")
        mid = self.call("memory.put", owner=owner, conclusion="发布回归检查", key="1", visibility="public")["id"]
        del self.env["BILLY_SEARCH_MODE"]
        self.assertIn(self.call("status")["search_mode"], ["fts5_trigram", "substring"])
        self.assertEqual(self.call("memory.search", reader="role_billy", query="回归检查")["items"][0]["id"], mid)
        self.env["BILLY_READER"] = "role_billy"
        self.assertEqual(self.call("memory.get", reader=owner, id=mid)["error"], "not_authorized")
