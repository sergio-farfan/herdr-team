#!/usr/bin/env python3
# ==============================================================================
#  Title        : Codex OSC 7577 hook
#  File         : osc7577/codex-session-start.py
#  Description  : SessionStart hook that reports how to resume a Codex session over OSC 7577
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.1
#  Created      : 2026-12-03
#  Updated      : 2026-12-26
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
"""Codex SessionStart hook: report `codex resume <session id>` plus session flags over OSC 7577.
Sergio Farfan, 3 December 2026. Installed in ~/.codex/hooks.json; Codex runs it only after you approve it with /hooks.
Codex 0.180.0 (seen on Linux) does not give hooks OSC7577_TOKEN, so this does nothing there: use codex-resumable."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osc7577 as o

KEEP = {"-m": 1, "--model": 1, "-s": 1, "--sandbox": 1, "-a": 1, "--ask-for-approval": 1,
        "-c": 1, "--config": 1, "-p": 1, "--profile": 1, "--enable": 1, "--disable": 1,
        "-C": 1, "--cd": 1, "--add-dir": 1, "--no-daemon": 0, "--search": 0, "--no-alt-screen": 0,
        "--oss": 0, "--local-provider": 1, "--dangerously-bypass-approvals-and-sandbox": 0}
DROP = {"--last": 0, "--all": 0, "-i": "many", "--image": "many"}
STOP = {"exec", "e", "review", "login", "logout", "mcp", "mcp-server", "app-server", "completion",
        "sandbox", "debug", "apply", "a", "cloud", "fork", "help", "features"}

def main():
    if not o.active():
        return
    data = json.load(sys.stdin)
    sid = data.get("session_id") or os.environ.get("CODEX_THREAD_ID")
    cwd = data.get("cwd") or os.getcwd()
    if not sid:
        return
    pid = o.find_owner({"codex"})
    argv = o.exact_argv(pid) if pid else None
    if not argv or os.path.basename(argv[0]) != "codex":
        return
    args = argv[1:]
    if args and args[0] == "resume":      # already a resumed session: drop the old id or --last
        args = args[1:]
        if args and not args[0].startswith("-"):
            args = args[1:]
    flags = o.filter_flags(args, KEEP, DROP, stop_subcommands=STOP)
    if flags is None:
        return
    # resume through codex-resumable, so the resumed Codex is reported again at once (its next
    # SessionStart hook would only fire on its next turn)
    wrapper = os.path.join(os.path.dirname(os.path.abspath(__file__)), "codex-resumable")
    o.send(pid, [wrapper, "resume", sid] + flags, cwd)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
