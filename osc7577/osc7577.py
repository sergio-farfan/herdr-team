# ==============================================================================
#  Title        : OSC 7577 shared reporter
#  File         : osc7577/osc7577.py
#  Description  : Shared signing and reporting for the OSC 7577 agent hooks in herdr-core terminals
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.1.0
#  Created      : 2026-12-03
#  Updated      : 2026-12-16
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
"""Shared OSC 7577 reporter for agent hooks in herdr-core terminals (Sergio Farfan, 3 December 2026).
Interim until each agent's own Herdr integration reports OSC 7577 (see herdr-core issue #510)."""
import base64, hashlib, json, os, shutil, subprocess, time

def ps(field, pid):
    return subprocess.run(["ps", "-o", field + "=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()

def active():
    if not (os.environ.get("HC_TERMINAL_ID") and os.environ.get("OSC7577_TOKEN")):
        return False
    if not os.environ.get("REX_BLOCK"):
        return True
    # Both multiplexers' variables: report only when agent-mux confirms Herdr, so a
    # Rex pane that inherited Herdr's variables writes no resume record into Herdr.
    # the shared install, else herdr-team's own copy (A5 step 7 is optional). The same
    # lookup is in herdr-children-hook.py, osc7577/osc7577.py and osc7577/claude-session-start.py
    # (each runs standalone): change all three together.
    for mux in (os.environ.get("AGENT_MUX_CMD"), os.path.expanduser("~/.local/share/agent-mux/agent-mux"),
                os.path.expanduser("~/.claude/skills/herdr-team/agent-mux")):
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

def find_owner(names, start=None):
    """Walk up from this process to the long-lived agent process whose name is in names."""
    pid = start or os.getppid()
    for _ in range(12):
        if os.path.basename(ps("comm", pid)) in names:
            return pid
        pid = int(ps("ppid", pid) or 1)
        if pid <= 1:
            return None
    return None

def exact_argv(pid):
    """The owner's exact command line, from herdr-core (ps would lose quoting)."""
    hc = shutil.which("hc") or os.path.expanduser("~/.local/bin/hc")
    out = subprocess.run([hc, "get", os.environ["HC_TERMINAL_ID"], "--json"], capture_output=True, text=True).stdout
    t = json.loads(out or "{}")
    for cand in (t.get("foreground") or {}, t):
        if cand.get("pid") == pid:
            return cand.get("argv")
    return None

def send(pid, cmd, cwd):
    """Sign and write the report on the owner's own tty (hooks have no controlling terminal)."""
    if os.environ.get("OSC7577_DRYRUN"):
        print(json.dumps({"pid": pid, "cmd": cmd, "cwd": cwd})); return True
    tty = ps("tty", pid)
    if not tty or tty in ("?", "??"):
        return False
    b = lambda s: base64.b64encode(s.encode()).decode()
    body = "pid=%d:time=%d:argv=%s:cwd=%s" % (pid, int(time.time()), ",".join(b(x) for x in cmd), b(cwd))
    mac = hashlib.sha256((body + ":" + os.environ["OSC7577_TOKEN"]).encode()).hexdigest()
    with open("/dev/" + tty, "w") as f:
        f.write("\x1b]7577;%s:mac=%s\x1b\\" % (body, mac))
    return True

def filter_flags(args, keep, drop, never=(), stop_subcommands=()):
    """Keep session-shaping flags; drop session pickers and prompts. None means: do not resume."""
    out, i = [], 0
    while i < len(args):
        a = args[i]
        name, inline = (a.split("=", 1) + [None])[:2] if a.startswith("--") and "=" in a else (a, None)
        if name in never:
            return None
        if name in keep or name in drop:
            n = keep.get(name, drop.get(name))
            take = [a]
            if inline is None:
                if n == 1 and i + 1 < len(args):
                    take.append(args[i + 1]); i += 1
                elif n == "many":
                    while i + 1 < len(args) and not args[i + 1].startswith("-"):
                        take.append(args[i + 1]); i += 1
                elif n == "optional" and i + 1 < len(args) and not args[i + 1].startswith("-"):
                    take.append(args[i + 1]); i += 1
            if name in keep:
                out += take
        elif a == "--":
            break
        elif a.startswith("-"):
            return None
        elif not out and a in stop_subcommands:
            return None
        i += 1
    return out
