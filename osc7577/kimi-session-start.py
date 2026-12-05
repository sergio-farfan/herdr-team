#!/usr/bin/env python3
# ==============================================================================
#  Title        : Kimi Code OSC 7577 hook
#  File         : osc7577/kimi-session-start.py
#  Description  : SessionStart hook that reports how to resume a Kimi Code session over OSC 7577
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-03
#  Updated      : 2026-12-05
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
"""Kimi Code SessionStart hook: report `kimi --session <id>` plus session flags over OSC 7577.
Sergio Farfan, 3 December 2026. Listed in ~/.kimi-code/config.toml between the herdr-osc7577 markers;
acts only in herdr-core terminals with a token."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import osc7577 as o

KEEP = {"-m": 1, "--model": 1, "-y": 0, "--yolo": 0, "--auto": 0, "--skills-dir": 1, "--add-dir": 1}
# --agent and --agent-file only start a new session; --plan is a start mode
DROP = {"-S": "optional", "--session": "optional", "-c": 0, "--continue": 0,
        "--agent": 1, "--agent-file": 1, "--plan": 0}
NEVER = {"-p", "--prompt", "--output-format"}
STOP = {"export", "fork", "session", "vis", "import-sessions", "upgrade", "update", "help"}

def main():
    if not o.active():
        return
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else {}
    sid = data.get("session_id")
    cwd = data.get("cwd") or os.getcwd()
    if not isinstance(sid, str) or not sid:
        return
    hc_term = None
    import subprocess, shutil
    hc = shutil.which("hc") or os.path.expanduser("~/.local/bin/hc")
    t = json.loads(subprocess.run([hc, "get", os.environ["HC_TERMINAL_ID"], "--json"], capture_output=True, text=True).stdout or "{}")
    # Kimi renames its process to "kimi-code" and blanks its argv, so the owner is the terminal's
    # foreground process and the flags come from the command line the terminal was started with
    names = ("kimi", "kimi-code")
    fg = t.get("foreground") or {}
    owner = fg.get("pid") if os.path.basename((fg.get("argv") or [""])[0]) in names else None
    for cand in (fg, t):
        argv = cand.get("argv") or []
        idx = next((i for i, a in enumerate(argv) if os.path.basename(a) in names and any(x for x in argv[i + 1:]) or os.path.basename(a) == "kimi"), None)
        if idx is not None and (owner or cand.get("pid")):
            hc_term = (owner or cand.get("pid"), [x for x in argv[idx + 1:] if x])
            break
    if not hc_term or not hc_term[0]:
        return
    pid, args = hc_term
    flags = o.filter_flags(args, KEEP, DROP, never=NEVER, stop_subcommands=STOP)
    if flags is None:
        return
    # through osc7577-relaunch, so the resumed Kimi is reported again at once
    o.send(pid, [os.path.join(os.path.dirname(os.path.realpath(__file__)), "osc7577-relaunch"), "kimi", "--session", sid] + flags, cwd)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
