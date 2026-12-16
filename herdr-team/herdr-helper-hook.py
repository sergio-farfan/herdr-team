#!/usr/bin/env python3
# ==============================================================================
#  Title        : herdr-team helper hook
#  File         : herdr-team/herdr-helper-hook.py
#  Description  : Claude Code hook for herdr-team helpers: reports API errors and usage-limit waits to the parent, labels the model
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.1.0
#  Created      : 2026-12-12
#  Updated      : 2026-12-16
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# Loaded only by helper sessions, through the --settings file helper-settings.json that the
# herdr-team templates pass. Does nothing unless $HC_TERMINAL_ID is set and hc names a
# parent for this terminal.
#   SessionStart  label herdr-team.model=<model>, when Claude Code's input names the model.
#   PostModelSwitch  relabel with the new model; a switch Claude Code made on its own (source
#                 "auto", such as a content-based fallback) is also told to the parent. A fallback
#                 model chain serves single turns without changing the session's model and fires
#                 no hook, so the label is the model the session is set to.
#   StopFailure   the turn ended on an API error. A claude.ai usage limit, as Claude Code renders
#                 it ("You've hit your session limit · resets 3:45pm", or the wrap-up line
#                 "Usage limit reached · wrapping up · limit resets 3:45pm"), read from each text
#                 field on its own and only under an error type that can be a quota (rate_limit,
#                 server_error, unknown), sets herdr-team.limit=<reset> and tells the parent with
#                 hc send: Claude Code usually waits and continues on its own, but not for every
#                 limit or session, so the note says when to follow up (after reading the screen).
#                 A gateway's own limit text ("API Error: Usage limit reached") is not one.
#                 Any other error sets herdr-team.stopped=<error>; hc already tells the parent
#                 that the helper hit an error (hc get shows notify: true), so the hook sends
#                 its own note only for a helper launched with --no-notify.
#   Notification  quota_auto_resume_fired, _stale or _disabled: clear herdr-team.limit and
#                 tell the parent whether the helper continued or needs a follow-up; _stale and
#                 _disabled set herdr-team.stopped (limit-reset, usage-limit), so a helper that
#                 still owes its turn is never offered for closing.
#   Stop          a normal turn end: clear herdr-team.limit and herdr-team.stopped.
# Needs Claude Code 2.1.251 or later (PostModelSwitch; the quota notifications need 2.1.234).
# Pressing Esc during a usage-limit wait fires no hook, so herdr-team.limit then stays until
# the helper's next turn ends (or hc label <t> herdr-team.limit= clears it by hand).
# Notes go only to a parent that runs an agent (hc send types the text and presses Enter).
# Never blocks: every failure is swallowed and the exit code is 0. One line per event goes
# to ~/.local/state/herdr-team/helper-hook.log (time, terminal, event, type, outcome).
# Docs: https://code.claude.com/docs/en/hooks (StopFailure, Notification, SessionStart;
# checked 12 December 2026). HERDR_HC names the hc command (tests use a stub);
# HERDR_HOOK_SEND_WAIT is how long to wait for hc send (default 8 s; a slower send is
# left running in the background, so a parent's unsent draft cannot lose the note).
import json, os, re, subprocess, sys, time, unicodedata

HC = os.environ.get("HERDR_HC", "hc")
LOG = os.path.expanduser("~/.local/state/herdr-team/helper-hook.log")
L_MODEL, L_LIMIT, L_STOPPED = "herdr-team.model", "herdr-team.limit", "herdr-team.stopped"
# claude.ai usage limits as Claude Code renders them (code.claude.com/docs/en/errors.md and
# interactive-mode.md, checked 14 December 2026), matched at the start of a field; a gateway's
# "spend limit reached" or "API Error: Usage limit reached" and an API rate limit are not usage limits.
LIMIT_RE = re.compile(r"^\s*(?:(?:API Error:\s*)?You(?:'|\u2019)ve hit your (?:session|weekly|opus|sonnet) limit\b"
                      r"|Usage limit reached \u00b7 wrapping up\b)", re.I)
# StopFailure error types (hooks.md) under which a usage limit can arrive; any other type is stopped
QUOTA_TYPES = {"rate_limit", "server_error", "unknown"}
AGENTS = {"claude-code", "claude", "codex", "opencode", "opencode-resumable", "codex-resumable", "pi"}


def send_wait():
    try:
        return float(os.environ.get("HERDR_HOOK_SEND_WAIT", "8"))
    except ValueError:
        return 8.0


def log(*parts):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        if os.path.exists(LOG) and os.path.getsize(LOG) > 256 * 1024:
            os.replace(LOG, LOG + ".1")
        with open(LOG, "a") as f:
            f.write(" ".join([time.strftime("%Y-%m-%dT%H:%M:%S")] + [one_line(p, 120) for p in parts]) + "\n")
    except OSError:
        pass


def clean(text, keep=""):
    """Drops the control (Cc) and invisible format (Cf) characters, except those named in keep."""
    return "".join(c for c in str(text or "") if c in keep or unicodedata.category(c) not in ("Cc", "Cf"))


def one_line(text, limit=300):
    """One line of plain text: no control or invisible format characters, no angle brackets (no tag look-alikes)."""
    text = clean(re.sub(r"[\x00-\x1f\x7f-\x9f]+", " ", str(text or ""))).replace("<", "(").replace(">", ")")
    return re.sub(r"\s+", " ", text).strip()[:limit]


def hc_get(me):
    try:
        r = subprocess.run([HC, "get", me, "--json"], capture_output=True, text=True, timeout=5)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def label(me, *pairs):
    try:
        r = subprocess.run([HC, "label", me, *pairs], capture_output=True, text=True, timeout=5)
        return "label ok" if r.returncode == 0 else "label failed"
    except (OSError, subprocess.SubprocessError):
        return "label failed"


def runs_agent(parent):
    """True when hc ls shows the parent running an agent program (never type a note into a shell)."""
    try:
        r = subprocess.run([HC, "ls", "--json"], capture_output=True, text=True, timeout=5)
        for t in json.loads(r.stdout).get("terminals", []) if r.returncode == 0 else []:
            if t.get("address") == parent:
                return t.get("agent") in AGENTS
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
        pass
    return False


def send(parent, text):
    if not runs_agent(parent):
        return "not sent: the parent runs no agent"
    try:
        p = subprocess.Popen([HC, "send", "--", parent, text], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return "send failed"
    try:
        return "sent" if p.wait(timeout=send_wait()) == 0 else "send failed"
    except subprocess.TimeoutExpired:
        return "send pending"  # left running: hc send waits while the parent has an unsent draft


def usage_limit(text):
    """The reset text of a claude.ai usage limit ("3:45pm") in one field, "" when it is not one."""
    text = str(text or "")
    if not LIMIT_RE.search(text):
        return ""
    m = re.search(r"\bresets?\s+(?:at\s+)?([^\u00b7|\n]{1,40})", text, re.I)
    return one_line(m.group(1), 40).rstrip(" .") if m else "unknown"


def main():
    me = os.environ.get("HC_TERMINAL_ID", "")
    if not me:
        return
    try:
        ev = json.load(sys.stdin)
    except ValueError:
        return
    event = ev.get("hook_event_name") or "-"
    t = hc_get(me)
    if not t or not t.get("parent"):
        log(me, event, "no parent: nothing done")
        return
    parent, labels = t["parent"], t.get("labels") or {}
    who = "%s (%s)" % (t.get("name") or me, me)

    if event == "SessionStart":
        model = one_line(ev.get("model"), 80)
        if model and labels.get(L_MODEL) != model:
            log(me, event, model, label(me, "%s=%s" % (L_MODEL, model)))
        return

    if event == "PostModelSwitch":
        model = one_line(ev.get("to_model"), 80)
        if not model:
            return
        out = label(me, "%s=%s" % (L_MODEL, model))
        if ev.get("source") == "auto":
            msg = ("%s now runs on %s: Claude Code switched from %s on its own (for example a content-based "
                   "fallback). Weigh its report with that in mind." % (who, model, one_line(ev.get("from_model"), 80) or "its model"))
            log(me, event, "auto", model, out, send(parent, msg))
        else:
            log(me, event, one_line(ev.get("source"), 20), model, out)
        return

    if event == "StopFailure":
        error = one_line(ev.get("error") or "unknown", 40)
        shown = one_line(ev.get("last_assistant_message") or ev.get("error_details") or "", 200)
        reset = ""
        if (ev.get("error") or "unknown") in QUOTA_TYPES:
            reset = usage_limit(ev.get("last_assistant_message")) or usage_limit(ev.get("error_details"))
        if reset:
            out = label(me, "%s=%s" % (L_LIMIT, reset), "%s=" % L_STOPPED)
            when = ("it resets at %s" % reset) if reset != "unknown" else "its reset time is not shown"
            msg = ("%s hit a usage limit (%s); %s. In an interactive claude.ai session Claude Code "
                   "2.1.234 or later usually waits and continues the task on its own, and a note follows when it "
                   "does. For a reset more than 24 hours away (most weekly limits), or with automatic continue "
                   "off, it opens a menu instead and the helper shows as blocked: that goes to the user. Do not "
                   "relaunch it before the reset: it would hit the same limit. If no note says it continued after the reset, "
                   "read its screen first (hc read %s --lines 0): when it waits for Enter, send one follow-up, "
                   "hc send %s \"Continue the task.\"; a menu goes to the user." % (who, shown or error, when, me, me))
        else:
            out = label(me, "%s=%s" % (L_STOPPED, error), "%s=" % L_LIMIT)
            if t.get("notify") is True:
                # hc already tells the parent when a helper ends in error ("hit an error"): label only
                log(me, event, error, "stopped", out, "hc notifies the parent")
                return
            msg = ("%s stopped on an API error: %s%s. It cannot report by itself. Read its screen (hc read %s), "
                   "then fix and relaunch it, or tell the user." % (who, error, (" (%s)" % shown) if shown else "", me))
        log(me, event, error, "limit" if reset else "stopped", out, send(parent, msg))
        return

    if event == "Notification":
        kind = ev.get("notification_type") or ""
        if not kind.startswith("quota_auto_resume_"):
            return
        text = one_line(ev.get("message"), 200)
        if kind == "quota_auto_resume_fired":
            out = label(me, "%s=" % L_LIMIT)
            msg = "%s continued its task after the usage limit." % who
        elif kind == "quota_auto_resume_stale":
            # it still owes the interrupted turn: keep it out of the close list until its next turn ends
            out = label(me, "%s=" % L_LIMIT, "%s=limit-reset" % L_STOPPED)
            msg = ("%s: the usage limit reset while this computer slept, so Claude Code waits for Enter instead of "
                   "continuing. Read its screen (hc read %s --lines 0); when it waits for Enter, one follow-up continues it: "
                   "hc send %s \"Continue the task.\"" % (who, me, me))
        else:
            out = label(me, "%s=" % L_LIMIT, "%s=usage-limit" % L_STOPPED)
            msg = ("%s stopped waiting for the usage limit without continuing its task%s. Read its screen (hc read %s); "
                   "send a follow-up after the reset, or tell the user." % (who, (" (%s)" % text) if text else "", me))
        log(me, event, kind, out, send(parent, msg))
        return

    if event == "Stop":
        if labels.get(L_LIMIT) or labels.get(L_STOPPED):
            log(me, event, "clear", label(me, "%s=" % L_LIMIT, "%s=" % L_STOPPED))


try:
    main()
except Exception as e:  # a hook must never fail the helper's turn
    log(os.environ.get("HC_TERMINAL_ID", "-"), "error", type(e).__name__)
sys.exit(0)
