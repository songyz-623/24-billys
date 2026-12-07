from pathlib import Path
from support import BillyCase


class Personalities(BillyCase):
    def test_birth_edit_and_legacy_cards(self):
        work = Path(self.enable()["skill_dir"])
        master = self.call("role.show", id="role_billy")
        self.assertTrue(master["personality"])
        tester = self.call("role.ensure", name="测试", personality="心软，会替新人多走一步。")
        rid = tester["id"]
        self.assertEqual(tester["personality"], "心软，会替新人多走一步。")
        self.call("role.ensure", name="测试", personality="不相关的新设定")
        self.call("role.state", id=rid, status="dormant")
        self.call("role.state", id=rid, status="active")
        self.env["BILLY_READER"] = rid
        self.assertEqual(self.call("role.show", id=rid)["personality"], tester["personality"])
        self.assertEqual(self.call("role.show", id="role_billy")["error"], "not_authorized")
        del self.env["BILLY_READER"]
        card = work / "roles/测试.md"
        card.write_text(card.read_text().replace("## 性格\n" + tester["personality"] + "\n\n", ""))
        self.assertEqual(self.call("role.show", id=rid)["personality"], "")
        self.call("role.personality", id=rid, personality="先让别人把话说完。")
        self.assertEqual(self.call("role.show", id=rid)["personality"], "先让别人把话说完。")
        self.cwd = self.temp/"other"
        self.cwd.mkdir()
        self.enable()
        other = self.call("role.ensure", name="测试", personality="拿不准的时候会当面问。")
        self.assertNotEqual(other["personality"], tester["personality"])

    def decision(self, rid, sid, reason="能立刻撤回"):
        report = {"topic":"今晚发布", "outcome":"仅内部发布",
                  "decisions":[dict(owner=rid, key=sid+"/1/decision", subject="发布",
                                    stance="想等回归结果", choice="同意内部试用",
                                    reason=reason, conditions="仅内部、可撤回")]}
        return self.call("session.record", sid=sid, turn="1", report=report)["memory_ids"][0]

    def test_private_decisions_and_forgetting_sources(self):
        self.enable()
        base = "直率，也愿意听人讲完。"
        tester = self.call("role.ensure", name="测试", personality=base)
        rid = tester["id"]
        sales = self.role("销售")
        a = self.decision(rid, "A")
        self.assertIn("能立刻撤回",self.call("memory.get", reader=rid, id=a)["item"]["conclusion"])
        self.assertEqual(self.call("memory.search", reader=sales, query="撤回")["items"], [])
        self.call("session.record", sid="B", turn="1", report=dict(outcome="反对全量发布",
                            links=[{"memory_id":a,"kind":"used"}]))
        self.assertEqual([l["sid"] for l in self.call("memory.history",id=a)["links"]],["A","B"])
        b = self.decision(rid, "C")
        trait = "能亲手把开关拨回来，我就愿意让大家先试。"
        self.assertIn("error",self.call("role.reflect",id=sales,trait=trait,sources=[a]))
        for sources in [[a],[a,b]]:
            self.assertTrue(self.call("role.reflect",id=rid,trait=trait,sources=sources)["applied"])
        self.assertEqual(self.call("role.show",id=rid)["personality"].count(trait),1)
        self.call("memory.forget",id=a)
        self.assertIn(trait, self.call("role.show",id=rid)["personality"])
        self.call("memory.forget",id=b)
        self.assertEqual(self.call("role.show",id=rid)["personality"],base)

    def test_manual_edit_of_growth_survives_forget(self):
        self.enable()
        r = self.call("role.ensure", name="设计师")
        a = self.decision(r["id"],"A")
        self.call("role.reflect",id=r["id"],trait="先试一个样品。",sources=[a])
        card = Path(r["path"])
        card.write_text(card.read_text().replace("先试一个样品。","我手改：给新人也留一份。"))
        self.call("memory.forget",id=a)
        self.assertIn("我手改",self.call("role.show",id=r["id"])["personality"])

    def test_editing_base_retains_provenance_of_untouched_lines(self):
        self.enable()
        r = self.call("role.ensure", name="测试", personality="会主动多问一句。")
        a = self.decision(r["id"], "A")
        self.call("role.reflect", id=r["id"], trait="可撤回的小范围发布可以先试。", sources=[a])
        current = self.call("role.show", id=r["id"])["personality"]
        self.call("role.personality", id=r["id"], personality=current.replace("多问一句", "先听完"))
        self.call("memory.forget", id=a)
        self.assertEqual(self.call("role.show", id=r["id"])["personality"], "会主动先听完。")

    def test_legacy_card_first_learned_trait_is_reversible(self):
        self.enable()
        r = self.call("role.ensure",name="测试")
        path = Path(r["path"])
        path.write_text(path.read_text().replace("## 性格\n" + r["personality"] + "\n\n", ""))
        mid = self.decision(r["id"],"A")
        self.call("role.reflect", id=r["id"], trait="有人值守时我愿意先试。", sources=[mid])
        self.assertIn("先试",self.call("role.show",id=r["id"])["personality"])
        self.call("memory.forget",id=mid)
        self.assertEqual(self.call("role.show",id=r["id"])["personality"],"")

    def test_global_character_does_not_copy_project_dispute(self):
        self.enable("global")
        rid = self.role("测试")
        a = self.decision(rid, "A", "客户甲的退款约定")
        self.assertFalse(self.call("role.reflect", id=rid,trait="客户甲的退款约定",sources=[a])["applied"])
        self.cwd = self.temp/"other"
        self.cwd.mkdir()
        self.assertNotIn("客户甲", self.call("role.show",id=rid)["personality"])
        self.assertEqual(self.call("memory.get",reader=rid,id=a)["error"],"not_found")
