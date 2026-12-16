#!/usr/bin/env python3
# ==============================================================================
#  Title        : herdr-children reminder hook
#  File         : herdr-team/herdr-children-hook.py
#  Description  : Claude Code UserPromptSubmit and Stop hook that reminds a Herdr parent to close finished helpers
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.2.1
#  Created      : 2026-12-05
#  Updated      : 2026-12-16
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# Claude Code hook for UserPromptSubmit and Stop: reminds a Herdr parent to close
# helpers that are done and not held, and names helpers that need it (stopped on an API error,
# or came back as a shell after a restart). Reads only; never kills.
# UserPromptSubmit: the list is added as context with the prompt (no extra turn; a
#   helper's report arriving while the parent is idle is a prompt too).
# Stop: hookSpecificOutput.additionalContext lets the conversation continue for one more
#   turn, so it is given at most once per helper and state (address@status_ms, for every helper
#   herdr-children names under "attention"), never when
#   stop_hook_active. Docs: https://code.claude.com/docs/en/hooks (checked 5 December 2026).
# Any failure exits 0 silently. Does nothing outside Herdr or with no helper to close.
# With REX_BLOCK set as well, it acts only when agent-mux confirms Herdr (an HC_TERMINAL_ID
# inherited into a Rex pane must not make a Rex session act as a Herdr parent).
import json, os, re, subprocess, sys, tempfile, time


def herdr_confirmed():
    """True unless REX_BLOCK is also set and agent-mux does not say herdr."""
    if not os.environ.get("REX_BLOCK"):
        return True
    # the shared install, else herdr-team's own copy (A5 step 7 is optional). The same
    # lookup is in herdr-children-hook.py, osc7577/osc7577.py and osc7577/claude-session-start.py
    # (each runs standalone): change all three together.
    for mux in (os.environ.get("AGENT_MUX_CMD"), os.path.expanduser("~/.local/share/agent-mux/agent-mux"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent-mux")):
        if mux and os.path.isfile(mux) and os.access(mux, os.X_OK):
            break
    else:
        return False
    try:
        r = subprocess.run([mux, "--quiet"], capture_output=True, text=True, timeout=12,
                           stdin=subprocess.DEVNULL)
        return r.stdout.strip() == "herdr"
    except (OSError, subprocess.SubprocessError):
        return False


def main():
    if not os.environ.get("HC_TERMINAL_ID") or not herdr_confirmed():
        return
    ev = json.load(sys.stdin)
    name = ev.get("hook_event_name")
    if name == "Stop" and ev.get("stop_hook_active"):
        return
    r = subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), "herdr-children"), "--json"],
                       capture_output=True, text=True, timeout=25)
    data = json.loads(r.stdout)
    text = data.get("reminder") or ""
    if not text:
        return
    if name == "UserPromptSubmit":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}))
        return
    if name != "Stop":
        return
    kids = {k["address"]: k for k in data.get("children", [])}
    keys = {"%s@%s" % (a, kids.get(a, {}).get("status_ms"))
            for a in data.get("attention", data.get("closable", []))}
    state_dir = os.path.expanduser("~/.local/state/herdr-team")
    os.makedirs(state_dir, exist_ok=True)
    for old in os.listdir(state_dir):  # prune this hook's own records after 7 days
        if not old.startswith("stop-reminded-"):
            continue
        p = os.path.join(state_dir, old)
        try:  # another session's hook may prune the same file first
            if time.time() - os.path.getmtime(p) > 7 * 86400:
                os.remove(p)
        except OSError:
            pass
    sid = ev.get("session_id") or ("terminal-" + os.environ["HC_TERMINAL_ID"])
    f = os.path.join(state_dir, "stop-reminded-%s.json" % re.sub(r"[^A-Za-z0-9_-]", "_", sid))
    try:
        seen = set(json.load(open(f)))
    except (OSError, ValueError):
        seen = set()
    if keys <= seen:
        return
    fd, tmp = tempfile.mkstemp(dir=state_dir)
    with os.fdopen(fd, "w") as out:
        json.dump(sorted(seen | keys), out)
    os.replace(tmp, f)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": text}}))


try:
    main()
except Exception:
    pass
sys.exit(0)
