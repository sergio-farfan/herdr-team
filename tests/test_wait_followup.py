#!/usr/bin/env python3
# ==============================================================================
#  Title        : herdr-wait-all and herdr-followup tests
#  File         : tests/test_wait_followup.py
#  Description  : Unit tests for herdr-team/herdr-wait-all and herdr-team/herdr-followup against tests/fake-hc
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-12
#  Updated      : 2026-12-14
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# Run: python3 -m unittest discover -s tests   (from the repository root)
import json, os, subprocess, tempfile, time, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WAIT = os.path.join(ROOT, "herdr-team", "herdr-wait-all")
FOLLOW = os.path.join(ROOT, "herdr-team", "herdr-followup")
FAKE = os.path.join(ROOT, "tests", "fake-hc")
NOW = int(time.time() * 1000)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = os.path.join(self.tmp.name, "runs")
        os.makedirs(self.runs)
        self.log = os.path.join(self.tmp.name, "calls.jsonl")
        self.data = os.path.join(self.tmp.name, "data.json")

    def tearDown(self):
        self.tmp.cleanup()

    def set_wait(self, wait):
        self.set_data(wait=wait)

    def set_data(self, **kw):
        with open(self.data) as f:
            d = json.load(f)
        d.update(kw)
        with open(self.data, "w") as f:
            json.dump(d, f)

    def team(self, *kids):
        """kids: (address, name, agent, status or None, labels)"""
        terms = [{"address": "t1", "name": "lead", "state": "live", "agent": "claude-code", "status": "working"}]
        gets = {}
        for addr, name, agent, status, labels in kids:
            t = {"address": addr, "name": name, "parent": "t1", "state": "live", "agent": agent}
            if status:
                t["status"] = status
            terms.append(t)
            gets[addr] = {"address": addr, "name": name, "parent": "t1", "reported": status is not None,
                          "labels": labels or {}, "status_ms": NOW - 60000,
                          "status": {"app": agent, "state": status} if status else None}
        wait = {"reason": "status", "children": [{"terminal": a, "status": s, "ended": False}
                                                 for a, _n, _g, s, _l in kids]}
        with open(self.data, "w") as f:
            json.dump({"ls": {"terminals": terms}, "get": gets, "wait": wait}, f)

    def run_script(self, script, *args):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HERDR_HC": FAKE, "HC_TERMINAL_ID": "t1",
               "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data}
        return subprocess.run([script, *args], capture_output=True, text=True, env=env, timeout=60)

    def calls(self, cmd):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [c for c in (json.loads(l) for l in f) if c[:1] == [cmd]]


class WaitAllTest(Base):
    def test_all_done_exits_0_with_model_and_close_lines(self):
        self.team(("t2", "t1-impl", "claude-code", "done", {"herdr-team.model": "claude-sonnet-5-5"}))
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ALL IDLE", r.stdout)
        self.assertRegex(r.stdout, r"t2 +t1-impl +done .*claude-sonnet-5-5")
        self.assertIn("hc kill t2; hc rm t2", r.stdout)

    def test_working_child_exits_3(self):
        self.team(("t2", "t1-impl", "claude-code", "working", {}))
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("STILL WORKING", r.stdout)

    def test_blocked_or_error_child_exits_4(self):
        self.team(("t2", "t1-impl", "claude-code", "working", {}),
                  ("t3", "t1-rev", "claude-code", "error", {"herdr-team.stopped": "model_not_found"}))
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("BLOCKED: t3", r.stdout)
        self.assertIn('stopped on an API error: "model_not_found" (label set by the helper)', r.stdout)

    def test_usage_limit_is_shown_and_not_closable(self):
        self.team(("t2", "t1-rev", "claude-code", "done", {"herdr-team.limit": "3:45pm"}))
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("waiting for the usage limit (resets 3:45pm)", r.stdout)
        self.assertNotIn("hc kill t2", r.stdout)

    def test_statusless_helper_counts_as_working_until_its_report(self):
        self.team(("t2", "t1-oc", "opencode", None, {}))
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1", "--runs", self.runs)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        os.makedirs(os.path.join(self.runs, "oc"))
        with open(os.path.join(self.runs, "oc", "report.json"), "w") as f:
            json.dump({"status": "done"}, f)
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1", "--runs", self.runs)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"t2 +t1-oc +reported")

    def test_an_hc_error_is_never_all_idle(self):
        # hc prints its error object on stderr and exits non-zero (hc --skill)
        self.team(("t2", "t1-impl", "claude-code", "done", {}))
        self.set_data(wait_error={"kind": "core_unavailable", "message": "x"})
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("ALL IDLE", r.stdout)
        self.assertIn("core_unavailable", r.stderr)

    def test_an_error_object_on_stdout_is_never_all_idle(self):
        self.team(("t2", "t1-impl", "claude-code", "done", {}))
        self.set_wait({"error": {"kind": "core_unavailable", "message": "x"}})
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("core_unavailable", r.stderr)

    def test_listing_that_shows_work_overrides_an_idle_wait(self):
        self.team(("t2", "t1-impl", "claude-code", "working", {}))
        self.set_wait({"reason": "status", "children": [{"terminal": "t2", "status": "idle", "ended": False}]})
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertNotIn("ALL IDLE", r.stdout)

    def test_a_message_ends_the_wait_at_once(self):
        self.team(("t2", "t1-impl", "claude-code", "working", {}), ("t3", "t1-rev", "claude-code", "done", {}))
        self.set_wait({"reason": "message", "from": "t3", "children": [
            {"terminal": "t2", "status": "working", "ended": False}, {"terminal": "t3", "status": "done", "ended": False}]})
        start = time.time()
        r = self.run_script(WAIT, "--budget", "30", "--slice", "10")
        self.assertLess(time.time() - start, 10)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("next input", r.stdout)
        self.assertIn("a moment before its helper shows done", r.stdout)

    def test_a_message_with_nothing_working_is_all_idle(self):
        self.team(("t3", "t1-rev", "claude-code", "done", {}))
        self.set_wait({"reason": "message", "from": "t3", "children": [{"terminal": "t3", "status": "done", "ended": False}]})
        r = self.run_script(WAIT, "--budget", "5", "--slice", "2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("next input", r.stdout)
        self.assertNotIn("a moment before", r.stdout)
        self.assertIn("ALL IDLE", r.stdout)

    def test_always_checks_at_least_once(self):
        # a budget used up before the first check must not report "still working" unchecked
        self.team(("t2", "t1-impl", "claude-code", "done", {}))
        r = self.run_script(WAIT, "--budget", "0", "--slice", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ALL IDLE", r.stdout)

    def test_usage_error_exits_2(self):
        self.team()
        self.assertEqual(self.run_script(WAIT, "--budget", "x").returncode, 2)


class FollowupTest(Base):
    def test_refuses_a_terminal_that_is_not_a_child(self):
        self.team(("t2", "t1-impl", "claude-code", "done", {}))
        r = self.run_script(FOLLOW, "t9", "next")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls("send"), [])

    def test_refuses_while_working(self):
        self.team(("t2", "t1-impl", "claude-code", "working", {}))
        r = self.run_script(FOLLOW, "impl", "next")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertIn("still working", r.stderr)
        self.assertEqual(self.calls("send"), [])

    def test_refuses_a_blocked_helper(self):
        self.team(("t2", "t1-impl", "claude-code", "blocked", {}))
        r = self.run_script(FOLLOW, "t2", "next")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ask the user", r.stderr)

    def test_moves_the_report_aside_then_sends(self):
        self.team(("t2", "t1-oc", "opencode", None, {}))
        d = os.path.join(self.runs, "oc")
        os.makedirs(d)
        with open(os.path.join(d, "report.json"), "w") as f:
            f.write('{"status": "done"}')
        r = self.run_script(FOLLOW, "--runs", self.runs, "oc", "Round 2: check the fix.")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, "report.json")))
        self.assertEqual(len([f for f in os.listdir(d) if f.startswith("report.")]), 1)
        self.assertEqual(self.calls("send"), [["send", "--", "t2", "Round 2: check the fix."]])

    def test_a_failed_send_puts_the_report_back(self):
        self.team(("t2", "t1-oc", "opencode", None, {}))
        with open(self.data) as f:
            d = json.load(f)
        d["send_exit"] = 3
        with open(self.data, "w") as f:
            json.dump(d, f)
        dd = os.path.join(self.runs, "oc")
        os.makedirs(dd)
        with open(os.path.join(dd, "report.json"), "w") as f:
            f.write('{"status": "done"}')
        r = self.run_script(FOLLOW, "--runs", self.runs, "oc", "Round 2.")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(os.listdir(dd), ["report.json"])


class WaitAllEdgeTest(Base):
    """Review findings of 14 December 2026 (M1, m1, m3, m8, m12)."""

    def test_a_failed_listing_keeps_the_blocked_result(self):
        self.team(("t2", "t1-impl", "claude-code", "blocked", {}))
        self.set_data(fail_cmds=["ls"])
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("BLOCKED: t2", r.stdout)
        self.assertNotIn("ALL IDLE", r.stdout)

    def test_a_failed_listing_gives_no_verdict(self):
        self.team(("t2", "t1-impl", "claude-code", "done", {}))
        self.set_data(fail_cmds=["ls"])
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("ALL IDLE", r.stdout)
        self.assertIn("hc ls failed", r.stderr)

    def test_only_report_json_counts_for_a_statusless_helper(self):
        self.team(("t2", "t1-oc", "opencode", None, {}))
        os.makedirs(os.path.join(self.runs, "oc"))
        with open(os.path.join(self.runs, "oc", "t2.report.json"), "w") as f:
            json.dump({"status": "done"}, f)
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1", "--runs", self.runs)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_an_error_while_waiting_for_a_usage_limit_is_not_blocked(self):
        self.team(("t2", "t1-rev", "claude-code", "error", {"herdr-team.limit": "3:45pm"}))
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("BLOCKED", r.stdout)
        self.assertIn("waiting for the usage limit", r.stdout)

    def test_skip_lets_the_wait_go_on_past_a_helper_already_read(self):
        self.team(("t2", "t1-rev", "claude-code", "error", {"herdr-team.stopped": "server_error"}),
                  ("t3", "t1-impl", "claude-code", "working", {}))
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1", "--skip", "rev")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("skipped", r.stdout)
        self.assertNotIn("BLOCKED", r.stdout)

    def test_an_idle_helper_with_the_stopped_label_needs_attention(self):
        # review CX-13: hc shows it idle, the hook's label says it stopped on an API error
        self.team(("t2", "t1-rev", "claude-code", "idle", {"herdr-team.stopped": "server_error"}))
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("BLOCKED: t2", r.stdout)

    def test_a_helper_that_came_back_as_a_shell_needs_attention(self):
        # a kept Claude helper recovered without its resume hook: a shell, no agent status
        self.team(("t2", "t1-rev", "zsh", None, {"herdr-team.model": "claude-sonnet-5-5"}))
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("came back as a shell", r.stdout)

    def test_a_plain_program_is_ignored_with_agents_only(self):
        self.team(("t2", "t1-build", "bash", None, {}))
        self.assertEqual(self.run_script(WAIT, "--budget", "1", "--slice", "1").returncode, 3)
        r = self.run_script(WAIT, "--budget", "1", "--slice", "1", "--agents-only")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_a_recorded_hc_answer_is_read(self):
        # the answer hc 0.1.23 gave for one done Codex helper (tests/fixtures)
        with open(os.path.join(ROOT, "tests", "fixtures", "hc-0.1.23-wait-children-all.json")) as f:
            real = json.load(f)
        self.team(("t2nv", "t2ns-rev", "codex", "done", {}))
        self.set_data(wait=real)
        r = self.run_script(WAIT, "--budget", "2", "--slice", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ALL IDLE", r.stdout)

    def test_several_slices_until_done(self):
        self.team(("t2", "t1-impl", "claude-code", "done", {}))
        busy = {"reason": "timeout", "children": [{"terminal": "t2", "status": "working", "ended": False}]}
        done = {"reason": "children", "children": [{"terminal": "t2", "status": "done", "ended": True}]}
        self.set_data(wait_seq=[busy, busy, done])
        r = self.run_script(WAIT, "--budget", "20", "--slice", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(self.calls("wait")), 3)


class FollowupEdgeTest(Base):
    """Review findings of 14 December 2026 (M1, m3, T4)."""

    def test_refuses_a_helper_that_runs_no_agent(self):
        self.team(("t2", "t1-rev", "zsh", None, {"herdr-team.model": "claude-sonnet-5-5"}))
        r = self.run_script(FOLLOW, "rev", "Round 2: check the fix.")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("runs no agent", r.stderr)
        self.assertEqual(self.calls("send"), [])

    def test_refuses_a_statusless_helper_without_its_report(self):
        self.team(("t2", "t1-oc", "opencode", None, {}))
        r = self.run_script(FOLLOW, "--runs", self.runs, "oc", "Round 2.")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertEqual(self.calls("send"), [])
        r = self.run_script(FOLLOW, "oc", "Round 2.")  # no results folder: cannot tell
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertEqual(self.calls("send"), [])

    def test_a_report_without_a_status_is_not_a_finished_turn(self):
        self.team(("t2", "t1-oc", "opencode", None, {}))
        os.makedirs(os.path.join(self.runs, "oc"))
        with open(os.path.join(self.runs, "oc", "report.json"), "w") as f:
            f.write("{}")
        r = self.run_script(FOLLOW, "--runs", self.runs, "oc", "Round 2.")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertEqual(self.calls("send"), [])

    def test_a_resumable_codex_helper_is_an_agent(self):
        self.team(("t2", "t1-cx", "codex-resumable", "done", {}))
        r = self.run_script(FOLLOW, "cx", "Round 2.")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls("send"), [["send", "--", "t2", "Round 2."]])


if __name__ == "__main__":
    unittest.main()
