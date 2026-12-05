#!/usr/bin/env python3
# ==============================================================================
#  Title        : Grok OSC 7577 hook
#  File         : osc7577/grok-session-start.py
#  Description  : SessionStart hook that reports how to resume a Grok session over OSC 7577
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-03
#  Updated      : 2026-12-05
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
"""Grok SessionStart hook: report `grok --resume <session id>` plus session flags over OSC 7577.
Sergio Farfan, 3 December 2026. Installed as its own file in ~/.grok/hooks/ (Grok merges every
~/.grok/hooks/*.json); acts only in herdr-core terminals with a token."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import osc7577 as o

KEEP = {"-m": 1, "--model": 1, "--effort": 1, "--permission-mode": 1, "--yolo": 0,
        "--dangerously-skip-permissions": 0, "--add-dir": 1, "--no-memory": 0}
DROP = {"-r": "optional", "--resume": "optional", "-c": 0, "--continue": 0, "-s": 1, "--session-id": 1,
        "--fork-session": 0}
NEVER = {"-p", "--print"}

def main():
    if not o.active():
        return
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else {}
    ev = data.get("hook_event_name") or data.get("hookEventName")
    if ev not in (None, "session_start", "SessionStart", "sessionStart"):
        return
    sid = os.environ.get("GROK_SESSION_ID") or data.get("session_id") or data.get("sessionId")
    cwd = data.get("cwd") or os.getcwd()
    if not sid:
        return
    pid = o.find_owner({"grok", "agent-host"})
    argv = o.exact_argv(pid) if pid else None
    if not argv or os.path.basename(argv[0]) not in ("grok", "agent-host"):
        open(os.path.expanduser("~/bin/herdr/osc7577/grok-hook.log"), "a").write("no owner/argv pid=%s argv=%s\n" % (pid, argv))
        return
    flags = o.filter_flags(argv[1:], KEEP, DROP, never=NEVER)
    if flags is None:
        return
    # through osc7577-relaunch, so the resumed Grok is reported again at once
    o.send(pid, [os.path.join(os.path.dirname(os.path.realpath(__file__)), "osc7577-relaunch"), "grok", "--resume", sid] + flags, cwd)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        open(os.path.expanduser("~/bin/herdr/osc7577/grok-hook.log"), "a").write("error %r\n" % (e,))
