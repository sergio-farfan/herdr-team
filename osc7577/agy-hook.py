#!/usr/bin/env python3
# ==============================================================================
#  Title        : Antigravity CLI OSC 7577 hook
#  File         : osc7577/agy-hook.py
#  Description  : PreInvocation hook that reports how to resume an agy conversation over OSC 7577
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-03
#  Updated      : 2026-12-05
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
"""Antigravity CLI (agy) hook on PreInvocation: report `agy --conversation <id>` plus session flags over OSC 7577.
Sergio Farfan, 3 December 2026. Block "herdr-osc7577" in ~/.gemini/config/hooks.json. agy expects a JSON object on
stdout, so every path prints {}. Reports through osc7577-relaunch, so a resumed agy is reported again at once."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import osc7577 as o

KEEP = {"--model": 1, "--effort": 1, "--mode": 1, "--project": 1, "--agent": 1, "--settings": 1,
        "--remote-agent": 0}
DROP = {"--continue": 0, "-c": 0, "--conversation": 1, "--prompt-interactive": 1, "--new-project": 0,
        "--remote-control": 0}
STOP = {"update", "help", "login", "logout"}
LAST = {"sid": None}

def main():
    if not o.active():
        return
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else {}
    sid = data.get("conversationId")
    cwd = data.get("cwd") or os.getcwd()
    if not isinstance(sid, str) or not sid:
        return
    pid = o.find_owner({"agy"})
    argv = o.exact_argv(pid) if pid else None
    if not argv or os.path.basename(argv[0]) != "agy":
        return
    flags = o.filter_flags(argv[1:], KEEP, DROP, never={"-p", "--prompt"}, stop_subcommands=STOP)
    if flags is None:
        return
    relaunch = os.path.join(os.path.dirname(os.path.realpath(__file__)), "osc7577-relaunch")
    o.send(pid, [relaunch, "agy", "--conversation", sid] + flags, cwd)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    print("{}")
