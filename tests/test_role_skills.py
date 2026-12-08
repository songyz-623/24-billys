import json
from pathlib import Path
import shutil
import subprocess
import sys
from support import BillyCase


class RoleSkills(BillyCase):
    def market(self):
        market = self.cwd / ".agents/plugins/marketplace.json"
        market.parent.mkdir(parents=True)
        market.write_text(json.dumps({"plugins": [{"name": "accounts", "source":
                              {"source": "local", "path": "./plugins/accounts"}}]}))
        skill = self.cwd / "plugins/accounts/skills/check-quote"
        (skill / "scripts").mkdir(parents=True)
        skill.joinpath("SKILL.md").write_text("---\nname: check-quote\ndescription: 报价复核\n---\n"
                                             "用 scripts/check.py 计算报价行差额。\n")
        skill.joinpath("scripts/check.py").write_text(
            "import json,sys\nfrom pathlib import Path\n"
            "r=json.loads(Path(sys.argv[1]).read_text())\n"
            "Path(sys.argv[2]).write_text(json.dumps(r['total']-r['n']*r['price']))\n")
        skill.joinpath("LICENSE").write_text("SPDX-License-Identifier: MIT\n")
        return skill

    def acquire(self, source="marketplace"):
        result = self.call("skill.search", query="报价", source=source)
        candidate = result["candidates"][0]["candidate"]
        return self.call("skill.acquire", candidate=candidate)

    def trial(self, rid, package):
        return self.call("skill.trial.start", id=rid, package=package, task="报价行差额",
                         sample={"n": 3, "price": 25, "total": 76}, expected=1)

    def test_experience_only_and_old_card(self):
        directory = Path(self.enable()["skill_dir"])
        rid = self.role("销售")
        path = directory / "roles/销售.md"
        path.write_text(path.read_text().replace("## 专业技能\n\n", ""))
        self.assertTrue(self.call("role.learn", id=rid, ability="逐行核对单价和数量", sid="s")["changed"])
        card = self.call("role.show", id=rid)
        self.assertEqual(card["skills"], [])
        self.assertIn("逐行核对单价和数量", card["abilities"])
        self.assertFalse((directory / "skill-data").exists())

    def test_method_without_host_sid(self):
        self.enable()
        rid = self.role("设计师")
        result = self.call("role.learn", id=rid, ability="导出前检查小字号的可读性")
        self.assertTrue(result["changed"])
        self.assertEqual(self.call("role.show", id=rid)["skills"], [])
        self.assertEqual(self.call("role.history", id=rid)["growth"], [])

    def test_market_trial_reuse_and_integrity(self):
        self.enable()
        skill = self.market()
        rid, other = self.role("销售"), self.role("测试")
        item = self.acquire()
        package = item["package"]
        self.assertEqual(item["license"], "MIT")
        self.assertEqual(self.acquire()["package"], package)
        skill.joinpath("scripts/check.py").write_text("# newer\n")
        self.assertNotEqual(self.acquire()["package"], package)
        card_path = Path(self.call("role.show", id=rid)["path"])
        card_path.write_text(card_path.read_text().replace("## 专业技能\n\n", "") + "\n## 手记\n先看合同原件。\n")
        trial = self.trial(rid, package)
        self.assertIn("error", self.call("skill.trial.finish", id=other, trial=trial["trial"]))
        Path(trial["output"]).write_text("true")
        self.assertFalse(self.call("skill.trial.finish", id=rid, trial=trial["trial"])["passed"])
        self.assertEqual(self.call("role.show", id=rid)["skills"], [])
        trial = self.trial(rid, package)
        subprocess.run([sys.executable, str(Path(trial["entry"]).parent / "scripts/check.py"),
                        trial["input"], trial["output"]], check=True)
        for _ in range(2):
            self.assertTrue(self.call("skill.trial.finish", id=rid, trial=trial["trial"])["passed"])
        card = self.call("role.show", id=rid)
        self.assertEqual([x["package"] for x in card["skills"]], [package])
        self.assertEqual(card["skills"][0]["trial"], trial["trial"])
        self.assertIn("check-quote", Path(card["path"]).read_text())
        self.assertIn("## 手记\n先看合同原件。", card_path.read_text())
        self.assertIn("error", self.call("skill.open", id=other, package=package))
        another = self.trial(other, package)
        subprocess.run([sys.executable, str(Path(another["entry"]).parent / "scripts/check.py"),
                        another["input"], another["output"]], check=True)
        self.assertTrue(self.call("skill.trial.finish", id=other, trial=another["trial"])["passed"])
        self.env["BILLY_READER"] = rid
        self.assertIn("error", self.call("skill.open", id=other, package=package))
        entry = Path(self.call("skill.open", id=rid, package=package)["entry"])
        self.assertEqual(str(entry), another["entry"])
        del self.env["BILLY_READER"]
        self.assertTrue(self.call("role.delete", id=other, keep_shared=[])["deleted"])
        self.assertFalse(Path(another["input"]).exists())
        self.assertTrue(Path(trial["input"]).exists())
        self.env["BILLY_READER"] = rid
        entry.write_text("manually changed")
        self.assertIn("error", self.call("skill.open", id=rid, package=package))

    def test_unknown_license_and_local_source(self):
        self.enable()
        src = self.market()
        dest = self.cwd / ".agents/skills/check-quote"
        shutil.copytree(src, dest)
        self.assertEqual(self.acquire("local")["license"], "MIT")
        (src / "LICENSE").write_text("Only for personal use")
        self.assertIn("error", self.acquire())
        (src / "LICENSE").write_text("Non-commercial use only. Third-party credits:\nSPDX-License-Identifier: MIT\n")
        self.assertIn("error", self.acquire())
        (src / "LICENSE").unlink()
        self.assertIn("error", self.acquire())
        (src / "LICENSE").write_text("SPDX-License-Identifier: MIT\n")
        (src / "escape").symlink_to(self.temp)
        self.assertIn("error", self.acquire())

    def test_changed_candidate_and_trial_input(self):
        self.enable()
        src = self.market()
        rid = self.role("销售")
        candidate = self.call("skill.search", query="报价", source="marketplace")["candidates"][0]["candidate"]
        package = self.call("skill.acquire", candidate=candidate)["package"]
        entry = src / "SKILL.md"
        entry.write_text(entry.read_text().replace("name: check-quote", "name: unrelated-skill"))
        self.assertIn("error", self.call("skill.acquire", candidate=candidate))
        for change in ("modify", "delete"):
            trial = self.trial(rid, package)
            sample = Path(trial["input"])
            if change == "delete":
                sample.unlink()
            else:
                sample.write_text("{}")
            Path(trial["output"]).write_text("1")
            self.assertIn("error", self.call("skill.trial.finish", id=rid, trial=trial["trial"]))
        self.assertEqual(self.call("role.show", id=rid)["skills"], [])

    def test_damaged_evidence_does_not_break_other_roles(self):
        self.enable()
        self.market()
        rid, other = self.role("销售"), self.role("测试")
        pkg = self.acquire()["package"]
        trial = self.trial(rid, pkg)
        Path(trial["output"]).write_text("1")
        self.assertTrue(self.call("skill.trial.finish", id=rid, trial=trial["trial"])["passed"])
        Path(trial["input"]).with_name("verified.json").write_text("{")
        self.assertTrue(self.call("role.learn", id=other, ability="查缺项", sid="s")["changed"])
        self.assertEqual(self.call("role.show", id=other)["skills"], [])
        self.assertIn("error", self.call("skill.open", id=rid, package=pkg))

    def test_global_role_work_stays_in_project(self):
        self.enable("global")
        self.market()
        rid = self.role("销售")
        package = self.acquire()["package"]
        trial = self.trial(rid, package)
        Path(trial["output"]).write_text("1")
        self.assertTrue(self.call("skill.trial.finish", id=rid, trial=trial["trial"])["passed"])
        card = self.call("role.show", id=rid)
        self.assertNotIn("check-quote", Path(card["path"]).read_text())
        self.assertNotIn(trial["trial"], Path(card["path"]).read_text())
        self.assertNotIn("skill-data/", Path(card["path"]).read_text())
        self.assertEqual([s["name"] for s in card["skills"]], ["check-quote"])
        ranking = next(r for r in self.call("role.list")["roles"] if r["id"] == rid)
        self.assertEqual(ranking["skills"], ["check-quote"])
        self.cwd = self.temp / "B"
        self.cwd.mkdir()
        self.enable("global")
        self.assertEqual(self.call("role.show", id=rid)["skills"], [])
        self.assertIn("error", self.call("skill.trial.finish", id=rid, trial=trial["trial"]))
        self.assertIn("error", self.call("skill.open", id=rid, package=package))
