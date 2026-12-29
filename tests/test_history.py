import os
from pathlib import Path
from support import BillyCase

FAKE = """#!/usr/bin/env python3
import json, os, sys
root = os.getcwd()
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg: continue
    params = msg["params"]
    method = msg["method"]
    if method == "initialize": result = {}
    elif method == "thread/list":
        if params["archived"]: data = [("Z",root)]; cursor = None
        elif params.get("cursor"): data = [("B",root+"/child")]; cursor = None
        else: data = [("A",root),("X",root+"-other")]; cursor = "p2"
        result = {"data":[{"id":i,"cwd":p,"name":"主题"} for i,p in data],"nextCursor":cursor}
    elif method == "thread/read":
        if params["threadId"] == "deleted":
            print(json.dumps({"id":msg["id"],"error":{"code":-1}}),flush=True)
            continue
        result = {"thread":{"id":params["threadId"],"cwd":root if params["threadId"]!="X" else root+"-other"}}
    elif method == "thread/turns/list":
        result = {"data":[{"id":"1","items":[{"type":"agentMessage","text":"下周交给销售"}]}],"nextCursor":None}
    print(json.dumps({"id":msg["id"],"result":result}),flush=True)
"""


def install_fake_codex(directory, env, program=FAKE):
    binary = directory / "codex"
    binary.write_text(program, encoding="utf8")
    binary.chmod(0o700)
    if os.name == "nt":
        binary.with_suffix(".cmd").write_text('@python "%~dp0codex" %*\n', encoding="utf8")
    env["PATH"] = str(directory) + os.pathsep + env["PATH"]


class History(BillyCase):
    def test_scoped_archive_and_source(self):
        self.enable()
        install_fake_codex(self.temp, self.env)
        ids, cursor = [], None
        for _ in range(5):
            page = self.call("history.list", root=str(self.cwd), cursor=cursor)
            ids.extend(s["sid"] for s in page["sessions"])
            cursor = page["next_cursor"]
            if cursor is None: break
        self.assertEqual(ids, ["A", "B", "Z"])
        self.assertEqual(self.call("history.source", sid="X")["error"], "not_authorized")
        self.assertEqual(self.call("history.source", sid="deleted")["state"], "unavailable")
        self.assertIn("下周交给销售", str(self.call("history.source", sid="A", turn="1")["excerpt"]))
        self.call("session.skip", sid="A", turn="1")
        self.assertEqual(self.call("history.source", sid="A", turn="1")["excerpt"], [])
        self.env["BILLY_READER"] = "role_billy"
        self.assertEqual(self.call("history.source", sid="A")["error"], "not_authorized")
