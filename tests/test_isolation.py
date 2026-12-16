#!/usr/bin/env python3
# ==============================================================================
#  Title        : Herdr/Rex isolation tests
#  File         : tests/test_isolation.py
#  Description  : The Herdr hooks with REX_BLOCK only, HC_TERMINAL_ID only, both, neither and headless
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-16
#  Updated      : 2026-12-16
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# A Rex pane can inherit Herdr's variables (and the other way round). These tests pin
# that the Herdr side acts only in Herdr: the settings guard of the close-reminder
# hook, the hook itself when REX_BLOCK is also set (it asks agent-mux, stubbed here
# through AGENT_MUX_CMD), the shared agent-mux hook command, and the OSC 7577 resume
# hook's gate. Standard library only.
import importlib.util, json, os, subprocess, sys, tempfile, time, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(ROOT, "tests", "fake-hc")
HOOKFILE = os.path.join(ROOT, "herdr-team", "herdr-children-hook.py")
BLOCK = "block:0123abcd-4567-89ef-0123-456789abcdef"
# The exact commands setup.md (A5 steps 6 and 7) tells setup to register.
CHCMD = ("/bin/sh -c '[ -n \"$HC_TERMINAL_ID\" ] && [ \"$CLAUDE_CODE_ENTRYPOINT\" = cli ] || exit 0; "
         "exec \"$HOME/.claude/skills/herdr-team/herdr-children-hook.py\"'")
MUXCMD = ("/bin/sh -c 'f=\"$HOME/.local/share/agent-mux/agent-mux\"; [ -x \"$f\" ] || exit 0; "
          "exec \"$f\" hook'")
NOW = int(time.time() * 1000)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.log = os.path.join(self.dir, "calls.jsonl")
        self.data = os.path.join(self.dir, "data.json")
        kid = {"address": "t2", "name": "t1-impl", "parent": "t1", "reported": True, "labels": {},
               "status": {"app": "claude-code", "state": "done"}, "status_ms": NOW - 300000}
        with open(self.data, "w") as f:
            json.dump({"ls": {"terminals": [{"address": "t2", "name": "t1-impl", "parent": "t1",
                                             "state": "live", "agent": "claude-code"}]},
                       "get": {"t2": kid}}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def stub(self, name, body):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)
        return path

    def hc_calls(self):
        try:
            with open(self.log) as f:
                return f.read().splitlines()
        except OSError:
            return []


class ChildrenHookIsolation(Base):
    def run_hook(self, env):
        e = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HERDR_HC": FAKE, "HOME": self.dir,
             "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data}
        e.update(env)
        return subprocess.run([HOOKFILE], input=json.dumps({"hook_event_name": "UserPromptSubmit"}),
                              capture_output=True, text=True, env=e, timeout=30)

    def test_herdr_only_reminds(self):
        r = self.run_hook({"HC_TERMINAL_ID": "t1"})
        self.assertIn("t1-impl", r.stdout)

    def test_rex_only_is_silent(self):
        r = self.run_hook({"REX_BLOCK": BLOCK})
        self.assertEqual(r.stdout, "")
        self.assertEqual(self.hc_calls(), [])

    def test_both_set_and_agent_mux_says_rex_is_silent(self):
        mux = self.stub("mux-rex", "echo rex")
        r = self.run_hook({"HC_TERMINAL_ID": "t1", "REX_BLOCK": BLOCK, "AGENT_MUX_CMD": mux})
        self.assertEqual(r.stdout, "")
        self.assertEqual(self.hc_calls(), [])

    def test_both_set_and_agent_mux_says_both_is_silent(self):
        mux = self.stub("mux-both", "echo both")
        r = self.run_hook({"HC_TERMINAL_ID": "t1", "REX_BLOCK": BLOCK, "AGENT_MUX_CMD": mux})
        self.assertEqual(r.stdout, "")

    def test_both_set_and_agent_mux_says_herdr_reminds(self):
        mux = self.stub("mux-herdr", "echo herdr")
        r = self.run_hook({"HC_TERMINAL_ID": "t1", "REX_BLOCK": BLOCK, "AGENT_MUX_CMD": mux})
        self.assertIn("t1-impl", r.stdout)

    def real_mux_env(self, rex_code):
        hc = self.stub("mux-hc", "echo '%s'" % json.dumps({"pid": os.getpid()}))
        rex = self.stub("mux-rex-team", "exit %d" % rex_code)
        return {"HC_TERMINAL_ID": "t1", "REX_BLOCK": BLOCK, "AGENT_MUX_HC": hc, "AGENT_MUX_REX_TEAM": rex}

    def test_real_agent_mux_kit_copy_herdr_reminds(self):
        # no AGENT_MUX_CMD and nothing installed under HOME: the hook uses the agent-mux
        # next to it (the kit copy), whose --quiet answer it parses
        r = self.run_hook(self.real_mux_env(1))
        self.assertIn("t1-impl", r.stdout)

    def test_real_agent_mux_kit_copy_both_is_silent(self):
        r = self.run_hook(self.real_mux_env(0))
        self.assertEqual(r.stdout, "")

    def test_both_set_without_agent_mux_is_silent(self):
        r = self.run_hook({"HC_TERMINAL_ID": "t1", "REX_BLOCK": BLOCK,
                           "AGENT_MUX_CMD": os.path.join(self.dir, "missing")})
        self.assertEqual(r.stdout, "")


class SettingsGuards(Base):
    def sh(self, cmd, env):
        e = {"PATH": "/usr/bin:/bin", "HOME": self.dir}
        e.update(env)
        return subprocess.run(["/bin/sh", "-c", cmd], input="{}", capture_output=True, text=True, env=e, timeout=30)

    def test_children_hook_guard(self):
        self.stub(".claude/skills/herdr-team/herdr-children-hook.py", "echo ran")
        cases = [({"HC_TERMINAL_ID": "t1", "CLAUDE_CODE_ENTRYPOINT": "cli"}, "ran\n"),
                 ({"HC_TERMINAL_ID": "t1", "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}, ""),
                 ({"HC_TERMINAL_ID": "t1"}, ""),
                 ({"REX_BLOCK": BLOCK, "CLAUDE_CODE_ENTRYPOINT": "cli"}, ""),
                 ({"CLAUDE_CODE_ENTRYPOINT": "cli"}, "")]
        for env, want in cases:
            r = self.sh(CHCMD, env)
            self.assertEqual((r.returncode, r.stdout), (0, want), env)

    def test_agent_mux_hook_command(self):
        r = self.sh(MUXCMD, {"CLAUDE_CODE_ENTRYPOINT": "cli"})
        self.assertEqual((r.returncode, r.stdout), (0, ""))  # not installed: silent
        self.stub(".local/share/agent-mux/agent-mux", 'echo "mux $*"')
        r = self.sh(MUXCMD, {"CLAUDE_CODE_ENTRYPOINT": "cli"})
        self.assertEqual(r.stdout, "mux hook\n")

    def test_commands_match_skill_text(self):
        with open(os.path.join(ROOT, "herdr-team", "setup.md")) as f:
            text = f.read()
        self.assertIn("`" + CHCMD + "`", text)
        self.assertIn("`" + MUXCMD + "`", text)


class RunsFolderGuard(Base):
    def test_rex_team_folders_are_refused(self):
        env = {"PATH": "/usr/bin:/bin", "HOME": self.dir, "HC_TERMINAL_ID": "t1", "HERDR_HC": FAKE,
               "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data}
        for prog in ("herdr-wait-all", "herdr-followup"):
            for runs in (os.path.join(self.dir, ".local", "state", "rex-team", "x"),
                         os.path.join(self.dir, "BIN", "Rex")):
                args = [os.path.join(ROOT, "herdr-team", prog), "--runs", runs] + (["t2", "hi"] if prog == "herdr-followup" else [])
                r = subprocess.run(args, capture_output=True, text=True, env=env, timeout=30)
                self.assertEqual(r.returncode, 2, (prog, runs, r.stderr))
                self.assertIn("rex-team files", r.stderr)
        self.assertEqual(self.hc_calls(), [])

    def test_missing_leaf_and_link_are_refused_and_others_pass(self):
        rex = os.path.join(self.dir, ".local", "state", "rex-team")
        os.makedirs(rex)
        os.symlink(rex, os.path.join(self.dir, "link"))
        env = {"PATH": "/usr/bin:/bin", "HOME": self.dir, "HC_TERMINAL_ID": "t1", "HERDR_HC": FAKE,
               "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data}
        prog = os.path.join(ROOT, "herdr-team", "herdr-followup")
        for runs, refused in ((os.path.join(self.dir, "link", "zz", "new"), True),
                              (os.path.join(rex, "nonexist", "..", "y"), True),
                              (os.path.join(self.dir, "bin", "rexfoo"), False),
                              (os.path.join(self.dir, "runs"), False)):
            r = subprocess.run([prog, "--runs", runs, "t2", "hi"], capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual("rex-team files" in r.stderr, refused, (runs, r.stderr))


class ResumeHookGate(Base):
    def gates(self):
        sys.path.insert(0, os.path.join(ROOT, "osc7577"))
        try:
            osc = load(os.path.join(ROOT, "osc7577", "osc7577.py"), "osc7577_t")
            css = load(os.path.join(ROOT, "osc7577", "claude-session-start.py"), "css_t")
        finally:
            sys.path.pop(0)
        return lambda: (osc.active(), css.herdr_confirmed())

    def test_gate(self):
        g = self.gates()
        rex, herdr = self.stub("mux-rex", "echo rex"), self.stub("mux-herdr", "echo herdr")
        base = {"HC_TERMINAL_ID": "t1", "OSC7577_TOKEN": "x"}
        cases = [({}, (False, True)),
                 (base, (True, True)),
                 (dict(base, REX_BLOCK=BLOCK, AGENT_MUX_CMD=rex), (False, False)),
                 (dict(base, REX_BLOCK=BLOCK, AGENT_MUX_CMD=herdr), (True, True)),
                 (dict(base, REX_BLOCK=BLOCK, AGENT_MUX_CMD=os.path.join(self.dir, "missing")), (False, False))]
        for env, want in cases:
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(g(), want, env)


if __name__ == "__main__":
    unittest.main()
