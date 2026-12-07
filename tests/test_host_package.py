import os
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
from support import BillyCase, ROOT, PLUGIN


@unittest.skipUnless(shutil.which("codex"), "requires the local Codex CLI")
class HostPackage(BillyCase):
    def test_installed_plugin_registers_skill_and_three_hooks(self):
        marketplace = self.cwd / "market"
        shutil.copytree(ROOT / ".agents", marketplace / ".agents")
        shutil.copytree(PLUGIN, marketplace / "plugins/24-billys", ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        config = self.temp / "codex"
        config.mkdir()
        with patch.dict(os.environ, {"CODEX_HOME": str(config), "BILLY_HOME": str(self.temp / "data")}):
            for args in (["marketplace","add",str(marketplace)], ["add","24-billys@billy-local"]):
                subprocess.run(["codex","plugin",*args],check=True,cwd=marketplace,capture_output=True,timeout=20)
            with patch.object(sys, "path", [str(PLUGIN/"scripts"), *sys.path]):
                from codex_history import host
                with host() as rpc:
                    registered = rpc("hooks/list", {"cwds":[str(marketplace)]})["data"][0]["hooks"]
                    names = rpc("skills/list", {"cwds":[str(marketplace)]})["data"][0]["skills"]
            observed = {h["eventName"] for h in registered if h["pluginId"] == "24-billys@billy-local"}
            self.assertEqual(observed, {"userPromptSubmit", "sessionStart", "stop"})
            self.assertEqual([s["name"] for s in names if s.get("pluginId") == "24-billys@billy-local" and s["enabled"]], ["24-billys:24-billys"])
