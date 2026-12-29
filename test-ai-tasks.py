#!/usr/bin/env python3
"""Checks of ai-tasks against a made-up home folder.

    python3 test-ai-tasks.py
"""
import importlib.machinery
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
home = tempfile.mkdtemp()
os.environ["HOME"] = home
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("ai_tasks", HERE + "/ai-tasks")
ai = importlib.util.module_from_spec(importlib.util.spec_from_loader("ai_tasks", loader))
loader.exec_module(ai)
ai.shutil.which = lambda name: None      # no herdr, no real agents: only what is made up here
ai.processes = lambda: []


def put(path, data):
    path = f"{home}/{path}"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(data if isinstance(data, str) else json.dumps(data))
    return path


def session(status, job=None):
    put(f".claude/sessions/{os.getpid()}.json",
        {"pid": os.getpid(), "sessionId": "s1", "jobId": "j1" if job else None, "name": "A session",
         "status": status, "statusUpdatedAt": 1})
    if job:
        put(".claude/jobs/j1/state.json", job)
    return ai.snapshot()


# Percentages, as real tools print them.
out = lambda text: ai.percent(put("out", text))
assert out("model.gguf:  45%|####5     | 14.1G/33.1G [20:00<25:00, 12.5MB/s]") == 0.45
assert out("10%\r20%\r\x1b[32m30.5%\x1b[0m\r") == 0.305
assert out("[ 12/40] Building CXX object") == 0.3
assert out("nothing to see") is None and ai.percent(home + "/absent") is None
assert out("  % Total    % Received % Xferd  Average Speed\n                 Dload  Upload\n\n"
           "  0      0   0      0   0      0      0      0                              0\r"
           " 49 28.60M  49 14.29M   0      0  6.49M      0   00:04   00:02   00:02  6.49M\r") == 0.49   # curl

# A pace, a time left, a stall, and a second stage starting over.
t = ai.Track()
for at, v in ((0, 0.1), (60, 0.2), (120, 0.3)):
    t.add(at, v)
assert t.eta(120) == 420 and t.eta(150) == 390
assert t.eta(120 + ai.STALL + 1) == -1
t.add(130, 0.05)
assert not t.grew and t.eta(131) == -1

# A figure that never moves is not a progress bar.
ai.percent = lambda path: 0.82
assert ai.measure("cov", None, 0, None, "x") == {} == ai.measure("cov", None, 60, None, "x")

# Sessions.
assert ai.snapshot()["mood"] == "sleep"
s = session("busy", {"state": "working", "detail": "**Reading** the `code`"})
assert s["mood"] == "work" and s["rows"][0]["detail"] == "Reading the code"
ai.seen.update(at=time.time() + 60, list=[
    {"agent": "claude", "agent_status": "blocked", "pane_id": "p1", "agent_session": {"value": "s1"}},
    {"agent": "codex", "agent_status": "working", "pane_id": "p2", "terminal_title_stripped": "Fix it"},
    {"agent": "pi", "agent_status": "idle", "pane_id": "p3", "terminal_title_stripped": "~"}])
s = session("busy", {"state": "working"})
assert [(r["name"], r["state"]) for r in s["rows"]] == [("A session", "ask"), ("Fix it", "busy"), ("Pi", "idle")]
ai.seen["list"] = []
s = session("idle", {"state": "blocked", "tempo": "blocked", "needs": "Which port?"})
assert s["mood"] == "ask" and s["rows"][0]["detail"] == "Which port?"
s = session("idle", {"state": "working", "tempo": "blocked", "needs": ai.NOT_STARTED})
assert s["mood"] == "sleep"
stamp = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
s = session("idle", {"state": "done", "tempo": "idle", "output": {"result": "Shipped"}, "updatedAt": stamp})
assert s["mood"] == "sleep" and (s["rows"][0]["state"], s["rows"][0]["detail"]) == ("done", "Shipped")
s = session("idle", {"state": "done", "tempo": "idle", "updatedAt": "2020-01-01T00:00:00.000Z"})
assert s["rows"] == []      # finished long ago

# Codex: the log it holds open, read as it grows.
stampz = lambda ago: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - ago))
event = lambda ago, kind, **b: json.dumps({"timestamp": stampz(ago), "type": kind, "payload": b}, separators=(",", ":")) + "\n"
sid = "01a2bf3b-8e8b-7921-a673-ef6faffbf615"
codexlog = open(put(f".codex/sessions/rollout-2026-12-29T00-38-01-{sid}.jsonl",
                    event(90, "turn_context", model="gpt-x") +
                    event(90, "response_item", type="message", role="user", content=[{"text": "<environment>"}]) +
                    event(90, "response_item", type="message", role="user", content=[{"text": "Fix the build"}]) +
                    event(90, "event_msg", type="task_started")), "a")
ai.seen["procs"] = [(str(os.getpid()), "codex", ["/usr/bin/codex"])]
row = lambda who: next(r for r in session("idle")["rows"] if r["who"].startswith(who))
r = row("Codex")
assert (r["name"], r["who"], r["state"]) == ("Fix the build", "Codex · gpt-x", "busy") and time.time() * 1000 - r["since"] > 80_000
codexlog.write(event(1, "event_msg", type="task_complete", last_agent_message="Fixed.")[:40])
codexlog.flush()
assert row("Codex")["state"] == "busy"       # half a line is not read as one
codexlog.write(event(1, "event_msg", type="task_complete", last_agent_message="Fixed.")[40:])
codexlog.flush()
assert (row("Codex")["state"], row("Codex")["detail"]) == ("done", "Fixed.")
ai.seen["list"] = [{"agent": "codex", "agent_status": "blocked", "pane_id": "p2", "agent_session": {"value": sid}}]
assert row("Codex")["state"] == "ask" and len([r for r in session("idle")["rows"] if "Codex" in r["who"]]) == 1
ai.seen["list"] = []

# Hermes: its database, on a model running here.
os.makedirs(home + "/.hermes")
db = sqlite3.connect(home + "/.hermes/state.db", isolation_level=None)
db.execute("create table sessions (id, title, model, billing_base_url, source, started_at, ended_at)")
db.execute("create table messages (id integer primary key, session_id, role, finish_reason, timestamp, content, tool_name)")
db.execute("insert into sessions values ('h1', 'Tidy up', 'qwen', 'http://127.0.0.1:8092/v1', 'cli', 1, null)")
say = lambda role, finish, text, tool=None: db.execute("insert into messages values (null, 'h1', ?, ?, ?, ?, ?)", (role, finish, time.time(), text, tool))
ai.seen["procs"] = [("1", "hermes", ["python3", "-I", "-c", "import os"]), ("2", "hermes", ["python3", "-m", "hermes_cli.main", "gateway", "run"])]
put(".hermes/config.yaml", "model:\n  default: qwen\n  base_url: http://127.0.0.1:8092/v1\nproviders:\n  x:\n    base_url: http://elsewhere\n")
assert (row("Hermes")["who"], row("Hermes")["state"]) == ("Hermes · qwen, on this laptop", "idle")      # nothing said yet
say("user", None, "tidy up")
ai.seen["procs"] = [("1", "hermes", ["python3", "-c", "import os", "update"])]
assert not [r for r in session("idle")["rows"] if "Hermes" in r["who"]]      # updating is not an open session
ai.seen["procs"] = [("1", "hermes", ["python3", "-I", "-c", "import os"])]
assert (row("Hermes")["who"], row("Hermes")["state"]) == ("Hermes · qwen, on this laptop", "busy")
say("assistant", "tool_calls", "")
say("tool", None, "ok", "terminal")
assert row("Hermes")["detail"] == "Used terminal"
say("assistant", "stop", "All tidy")
assert (row("Hermes")["state"], row("Hermes")["detail"]) == ("done", "All tidy")
ai.seen["procs"] = []

# A watched download, named after a background task, then finished and tidied away.
part = put("part", "x" * 400)
fan = {"state": "working", "tempo": "active", "fan": [{"id": "t1", "label": "raw command", "startedAt": int(time.time() * 1000) - 60000}]}
put(".claude/projects/p/s1.jsonl", "\n".join(json.dumps(x, separators=(",", ":")) for x in (
    {"message": {"content": [{"type": "tool_use", "id": "u1", "input": {"command": "hf download", "description": "Download the model"}}]}},
    {"message": {"content": [{"type": "tool_result", "tool_use_id": "u1", "content": "running in background with ID: t1."}]}},
    {"message": {"content": [{"type": "tool_result", "tool_use_id": "u2", "content": "a later line that mentions ID: t1"}]}})))
subprocess.run([HERE + "/ai-tasks", "watch", "t1", "1000", part], check=True)
task = session("idle", fan)["rows"][0]["tasks"][0]
assert task["label"] == "Download the model" and task["pct"] == 0.4 and 85 <= task["eta"] <= 95, task
subprocess.run([HERE + "/ai-tasks", "watch", "loose", "400", part], check=True)
session("idle", fan)
assert not os.path.exists(ai.WATCH + "/loose.json")

# It goes when the island does.
p = subprocess.run(["sh", "-c", f"'{HERE}/ai-tasks' >/dev/null 2>&1 & echo $!; sleep 1"], capture_output=True, text=True)
time.sleep(5)
assert not os.path.exists(f"/proc/{p.stdout.strip()}"), "left running after its parent went"
print("ok")
