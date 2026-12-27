#!/usr/bin/env python3
# ==============================================================================
#  Title        : Claude Code resume hook tests
#  File         : tests/test_resume_hook.py
#  Description  : Unit tests for how osc7577/claude-session-start.py finds Claude Code's exact command line
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-26
#  Updated      : 2026-12-26
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# Run: python3 -m unittest discover -s tests   (from the repository root)
import importlib.util, os, subprocess, sys, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("css_r", os.path.join(ROOT, "osc7577", "claude-session-start.py"))
css = importlib.util.module_from_spec(spec)
spec.loader.exec_module(css)

CLAUDE = ["claude", "--model", "haiku", "--disallowedTools", "Edit(/**)", "Bash(git push *)"]
SH = ["sh", "-c", "claude --model haiku --disallowedTools \"Edit(/**)\" \"Bash(git push *)\""]


class ExactArgv(unittest.TestCase):
    def find(self, terminal, pid=20, ppid="10", proc=CLAUDE):
        with mock.patch.object(css, "ps", lambda field, p: ppid if (field, p) == ("ppid", pid) else ""), \
                mock.patch.object(css, "proc_argv", lambda p: proc if p == pid else None):
            return css.exact_argv(terminal, pid)

    def test_foreground_or_main_process(self):
        self.assertEqual(self.find({"pid": 5, "argv": ["bash"], "foreground": {"pid": 20, "argv": CLAUDE}}, proc=None), CLAUDE)
        self.assertEqual(self.find({"pid": 20, "argv": CLAUDE}, proc=None), CLAUDE)

    def test_child_of_the_template_shell(self):
        # hc runs a template's command through sh -c; dash stays and Claude Code is its child
        for fg in ({"pid": 10, "argv": SH}, None):
            self.assertEqual(self.find({"pid": 10, "argv": SH, "foreground": fg}), CLAUDE)

    def test_exec_from_the_template_shell(self):
        # the shell has become Claude Code (same pid), and hc still shows what it started
        self.assertEqual(self.find({"pid": 20, "argv": SH, "foreground": {"pid": 20, "argv": SH}}, ppid="1"), CLAUDE)

    def test_other_processes_are_not_reported(self):
        self.assertIsNone(self.find({"pid": 10, "argv": SH}, ppid="15"))              # not the shell's own child
        self.assertIsNone(self.find({"pid": 10, "argv": ["bash"]}))                   # an interactive shell
        self.assertIsNone(self.find({"pid": 10, "argv": ["python3", "-c", "x"]}))     # not a shell
        self.assertIsNone(self.find({"pid": 10, "argv": SH}, proc=["node", "x.js"]))  # not Claude Code
        self.assertIsNone(self.find({"pid": 10, "argv": SH}, proc=None))              # no /proc (macOS)
        self.assertIsNone(self.find({}))

    @unittest.skipUnless(os.path.isdir("/proc/self"), "needs /proc")
    def test_proc_argv_keeps_the_exact_words(self):
        words = [sys.executable, "-c", "input()", "Edit(/**)", "two words", "", "new\nline"]
        p = subprocess.Popen(words, stdin=subprocess.PIPE)
        try:
            self.assertEqual(css.proc_argv(p.pid), words)
        finally:
            p.communicate(b"\n")
        self.assertIsNone(css.proc_argv(p.pid))


if __name__ == "__main__":
    unittest.main()
