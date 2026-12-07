import io
import json
from pathlib import Path
import sys
from unittest.mock import patch
import zipfile

from support import BillyCase, PLUGIN
sys.path.insert(0, str(PLUGIN / "scripts"))
import role_skills
import scope
import skill_sources


class GithubSkills(BillyCase):
    def setUp(self):
        super().setUp()
        self.ctx = scope.Scope(self.temp / "state", str(self.cwd), False)
        self.commit = "a" * 40
        self.tree = "b" * 40
        self.sources = {
            "LICENSE": "SPDX-License-Identifier: MIT",
            "skills/check-quote/SKILL.md": "---\nname: check-quote\ndescription: audit\n---\n",
            "skills/check-quote/scripts/check.py": "print('demo')",
            "skills/unrelated/file.txt": "must stay outside package",
        }
        self.urls = []

    def network(self, url, **kwargs):
        self.urls.append(url)
        if url.startswith("https://skills.sh/api/search?"):
            return json.dumps({"skills": [{"name": "Quote audit", "skillId": "check-quote",
                "source": "demo/skills", "installs": 124}]}).encode()
        if "/search/repositories?" in url:
            return json.dumps({"items": [{"full_name": "demo/skills", "stargazers_count": 15}]}).encode()
        if url.endswith("commits/HEAD"):
            return json.dumps({"sha": self.commit, "commit": {"tree": {"sha": self.tree}}}).encode()
        if "/git/trees/" in url:
            return json.dumps({"tree": [{"path": path, "mode": "100644"} for path in self.sources]}).encode()
        if url == "https://codeload.github.com/demo/skills/zip/" + self.commit:
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as bundle:
                for name, content in self.sources.items():
                    bundle.writestr("archive/" + name, content)
            return stream.getvalue()
        raise AssertionError(url)

    def test_pinned_github_search_license_and_sidecars(self):
        self.sources["skills/check-quote/.DS_Store"] = "Finder"
        with patch.object(skill_sources, "request", self.network):
            found = role_skills.search(self.ctx, "check quote", source="github")
            self.assertEqual(len(found["candidates"]), 1)
            candidate = found["candidates"][0]
            self.assertEqual(candidate["stars"], 15)
            item = role_skills.acquire(self.ctx, candidate["candidate"])
        self.assertEqual(item["license"], "MIT")
        self.assertEqual(item["version"], self.commit)
        files = Path(item["entry"]).parent
        self.assertTrue((files / "scripts/check.py").is_file())
        self.assertTrue(next((files / ".billy-licenses").rglob("LICENSE")).is_file())
        self.assertFalse(any(files.rglob("file.txt")))
        self.assertFalse(any(files.rglob(".DS_Store")))

    def test_public_market_search_and_acquire_only_the_selected_package(self):
        with patch.object(skill_sources, "request", self.network):
            results = role_skills.search(self.ctx, "quote audit", source="skills.sh")
            self.assertEqual(len(self.urls), 1)
            pick = results["candidates"][0]
            self.assertEqual(pick["installs"], 124)
            package = role_skills.acquire(self.ctx, pick["candidate"])
            self.assertEqual(package["version"], self.commit)
            self.assertEqual(package["catalog"], "https://skills.sh/demo/skills/check-quote")
            self.assertEqual(package["license"], "MIT")
            direct = role_skills.search(self.ctx, "check-quote", "github", "demo/skills")
            same = role_skills.acquire(self.ctx, direct["candidates"][0]["candidate"])
            self.assertEqual(same["package"], package["package"])

    def test_skill_license_overrides_root_and_dangerous_archive_rejected(self):
        with patch.object(skill_sources, "request", self.network):
            candidate = role_skills.search(self.ctx, "check", "github", "demo/skills")["candidates"][0]["candidate"]
            self.sources["skills/check-quote/LICENSE.txt"] = "For personal use only"
            with self.assertRaisesRegex(scope.Error, "open_license_unverified"):
                role_skills.acquire(self.ctx, candidate)
            del self.sources["skills/check-quote/LICENSE.txt"]
            self.sources["skills/check-quote/../surprise"] = "no"
            with self.assertRaisesRegex(scope.Error, "invalid_package_path"):
                role_skills.acquire(self.ctx, candidate)
            self.assertFalse(any(self.ctx.directory.rglob("manifest.json")))

    def test_remote_outage_keeps_role_available(self):
        with patch.object(skill_sources, "request", side_effect=scope.Error("source_unavailable")):
            result = role_skills.search(self.ctx, "audit", "github", "demo/skills")
            self.assertEqual(result["candidates"], [])
            self.assertIn("source_unavailable", result["errors"][0])
        self.enable()
        self.assertEqual(self.call("role.ensure", name="销售")["skills"], [])
