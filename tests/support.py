import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "skills/24-billys"
HOOKS = ROOT / "hooks"

HOST_ENV_KEYS = (
    "BILLY_HOST", "BILLY_TURN", "TRAE_SESSION_ID", "HERMES_SESSION_ID", "KIMI_SESSION_ID",
    "BILLY_SID",
    "ANTIGRAVITY_CONVERSATION_ID",
    "ANTIGRAVITY_HOME",
    "CLAUDECODE",
    "CLAUDE_CODE_ENTRYPOINT",
    "CLAUDE_SESSION_ID",
    "CLAUDE_CODE_SESSION_ID",
    "CODEX_THREAD_ID",
    "CODEX_CI",
    "OPENCODE",
    "OPENCODE_SESSION_ID",
    "TRAE_IDE",
    "HERMES_HOME",
    "KIMI_CODE",
    "CURSOR_TRACE_ID",
    "CURSOR_SESSION_ID",
    "GEMINI_CLI",
    "GEMINI_SESSION_ID",
)


class BillyCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name).resolve()
        self.cwd = self.temp / "project A"
        self.cwd.mkdir()
        clean_env = {k: v for k, v in os.environ.items() if k not in HOST_ENV_KEYS}
        self.env = dict(
            clean_env,
            HOME=str(self.temp),
            USERPROFILE=str(self.temp),
            BILLY_HOME=str(self.temp / "data"),
            PYTHONDONTWRITEBYTECODE="1",
        )
        self.plugin = PLUGIN

    def process(self, path, args, payload):
        return subprocess.run(
            [sys.executable, str(path), *args],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            cwd=self.cwd,
            env=self.env,
        )

    def call(self, op, **payload):
        p = self.process(self.plugin / "scripts/billy_cli.py", [op], payload)
        self.assertTrue(p.stdout, p.stderr)
        value = json.loads(p.stdout)
        if p.returncode and "error" not in value:
            self.fail((value, p.stderr))
        return value

    def enable(self, mode="project"):
        return self.call("scope.enable", mode=mode, root=str(self.cwd))

    def role(self, name):
        return self.call("role.ensure", name=name, background="工作中形成", abilities=["验收"])["id"]
