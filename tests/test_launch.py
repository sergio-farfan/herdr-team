#!/usr/bin/env python3
# ==============================================================================
#  Title        : herdr-launch tests
#  File         : tests/test_launch.py
#  Description  : Unit tests for herdr-team/herdr-launch against tests/fake-hc-launch (hc and herdr-app stub)
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.4.0
#  Created      : 2026-12-16
#  Updated      : 2026-12-28
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# Run: python3 -m unittest discover -s tests   (from the repository root)
import json, os, subprocess, tempfile, time, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = os.path.join(ROOT, "herdr-team", "herdr-launch")
FAKE = os.path.join(ROOT, "tests", "fake-hc-launch")

CMD = ('claude --model sonnet --effort medium --settings "/x/helper-settings.json" '
       '--disallowedTools "Edit(/**)" --append-system-prompt "You are a helper. Report with hc send."')


def tpl(name):
    return {"name": name, "command": CMD}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name = os.path.realpath(self.tmp.name)
        self.home = os.path.join(t, "home")
        self.tdir = os.path.join(t, "templates")
        self.runs = os.path.join(t, "runs")
        self.work = os.path.join(t, "work")
        for d in (self.home, self.tdir, self.work):
            os.makedirs(d)
        self.log = os.path.join(t, "calls.jsonl")
        self.data = os.path.join(t, "data.json")
        self.profile = os.path.join(t, "profile.md")
        self.rules = os.path.join(t, "herdr-team.rules")
        self.ocagent = os.path.join(t, "herdr-team-helper.md")
        for p in (self.rules, self.ocagent):
            open(p, "w").close()
        for name in ("reviewer", "team-reviewer", "explorer"):
            with open(os.path.join(self.tdir, name + ".md"), "w") as f:
                f.write("---\nname: %s\ncommand: %s\n---\nBODY OF %s\n" % (name, CMD, name))
        self.write_profile("Results folder: %s\n" % self.runs)
        self.set_data(templates=[tpl("reviewer"), tpl("team-reviewer"), tpl("explorer")],
                      spaces=[{"id": "sp1", "tabs": [{"id": "tbmain", "name": "main", "terminals": [{"terminal": "t1"}]}]}])
        self.env = dict(os.environ, HOME=self.home, TMPDIR=t, HC_TERMINAL_ID="t1", HERDR_HC=FAKE,
                        HERDR_APP=FAKE + " --app", HERDR_TEMPLATES=self.tdir, HERDR_TEAM_PROFILE=self.profile,
                        HERDR_MSG="/x/herdr-msg", HERDR_CODEX_RULES=self.rules, HERDR_OPENCODE_AGENT=self.ocagent,
                        HERDR_LAUNCH_POLL="0", FAKE_HC_LOG=self.log, FAKE_HC_DATA=self.data,
                        CLAUDE_CODE_SESSION_ID="sess-1")
        self.env.pop("HERDR_AGENTS_PER_TAB", None)
        self.env.pop("CLAUDE_PROJECT_DIR", None)
        self.env.pop("HERDR_RUNS", None)  # the operator's own value must not steer the tests

    def tearDown(self):
        self.tmp.cleanup()

    def write_profile(self, text):
        with open(self.profile, "w") as f:
            f.write(text)

    def set_data(self, **kw):
        d = {}
        if os.path.exists(self.data):
            with open(self.data) as f:
                d = json.load(f)
        d.update(kw)
        with open(self.data, "w") as f:
            json.dump(d, f)

    def launch(self, *argv, env=None, cwd=None):
        e = dict(self.env, **(env or {}))
        return subprocess.run([LAUNCH] + list(argv), capture_output=True, text=True, env=e, cwd=cwd or self.work)

    def line(self, short):
        return ("Report with hc send t1 when done or stuck, in the report shape your instructions give, and write "
                "the same fields as JSON to %s/%s/report.json." % (self.runs, short))

    def calls(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [json.loads(l) for l in f]

    def run_call(self):
        runs = [c for c in self.calls() if c[:1] == ["run"]]
        self.assertEqual(len(runs), 1, runs)
        return runs[0]


class DryRun(Base):
    def test_template_prints_command_without_herdr(self):
        r = self.launch("--dry-run", "explorer", "scan", "find x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("hc run --bg --json --keep --name t1-scan", r.stdout)
        self.assertIn("-- explorer 'find x Report with hc send t1 when done or stuck", r.stdout)
        self.assertIn("/scan/report.json.'", r.stdout)
        self.assertFalse([c for c in self.calls() if c[0] == "run"])
        self.assertFalse([c for c in self.calls() if c[0] == "app"])

    def test_dry_run_without_terminal_id_uses_placeholder(self):
        env = dict(self.env)
        del env["HC_TERMINAL_ID"]
        r = subprocess.run([LAUNCH, "--dry-run", "explorer", "a", "t"], capture_output=True, text=True, env=env, cwd=self.work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--name tdry-a", r.stdout)

    def test_no_terminal_id_is_exit_1_for_a_real_launch(self):
        env = dict(self.env)
        del env["HC_TERMINAL_ID"]
        r = subprocess.run([LAUNCH, "explorer", "a", "t"], capture_output=True, text=True, env=env, cwd=self.work)
        self.assertEqual(r.returncode, 1)

    def test_no_keep_and_oneshot_drop_keep(self):
        r = self.launch("--dry-run", "--no-keep", "explorer", "a", "t")
        self.assertNotIn("--keep", r.stdout)
        r = self.launch("--dry-run", "--oneshot", "codex", "a", "t")
        self.assertNotIn("--keep", r.stdout)

    def test_name_gets_prefix_once(self):
        self.assertIn("--name t1-a ", self.launch("--dry-run", "explorer", "a", "t").stdout)
        self.assertIn("--name t1-a ", self.launch("--dry-run", "explorer", "t1-a", "t").stdout)

    def test_bad_names(self):
        self.assertEqual(self.launch("--dry-run", "explorer", "Bad_Name", "t").returncode, 2)
        self.assertEqual(self.launch("--dry-run", "explorer", "x" * 40, "t").returncode, 2)

    def test_unknown_template(self):
        r = self.launch("--dry-run", "nope", "a", "t")
        self.assertEqual(r.returncode, 2)
        self.assertIn("no template named nope", r.stderr)

    def test_peers_added_and_self_dropped(self):
        self.launch("--peers", "a,b c", "explorer", "a", "t")
        task = self.run_call()[-1]
        self.assertIn("peers, other helpers of the same parent, are: t1-b, t1-c.", task)

    def test_fork_and_agent_type(self):
        r = self.launch("--dry-run", "fork", "f", "do it")
        self.assertIn("--resume sess-1 --fork-session --effort medium --append-system-prompt", r.stdout)
        self.assertIn("You are a FORK of the session in terminal t1", r.stdout)
        r = self.launch("--dry-run", "--model", "haiku", "--effort", "low", "agent:Explore", "e", "look")
        self.assertIn("claude --agent Explore --model haiku --effort low --append-system-prompt", r.stdout)

    def test_fork_and_agent_type_take_the_implementers_deny_rules(self):
        self.write_profile("Prefix: team-\nResults folder: %s\n" % self.runs)
        for name, rules in (("implementer", '"Bash(plain *)"'), ("team-implementer", '"Bash(git push *)" "mcp__x__*" "Agent"')):
            with open(os.path.join(self.tdir, name + ".md"), "w") as f:
                f.write("---\nname: %s\ncommand: claude --disallowedTools %s --append-system-prompt \"x\"\n---\nBODY\n" % (name, rules))
        for name, kind in (("f", ["fork"]), ("e", ["--model", "haiku", "agent:Explore"])):
            with self.subTest(kind[-1]):
                r = self.launch(*kind, name, "do it")
                self.assertEqual(r.returncode, 0, r.stderr)
                argv = [c for c in self.calls() if c[0] == "run"][-1]
                i = argv.index("--disallowedTools")
                self.assertEqual(argv[i:i + 5], ["--disallowedTools", "Bash(git push *)", "mcp__x__*", "Agent", "--append-system-prompt"])
                self.assertIn("do it", argv[-1])
                self.assertNotIn("deny rules", r.stderr)
        # a reviewer's own list: its /security-review needs the Agent tool
        self.launch("--model", "haiku", "agent:Code-Reviewer", "r", "do it")
        argv = [c for c in self.calls() if c[0] == "run"][-1]
        i = argv.index("--disallowedTools")
        self.assertEqual(argv[i:i + 3], ["--disallowedTools", "Edit(/**)", "--append-system-prompt"])
        for name, text in (("without", "---\nname: x\ncommand: claude\n---\nBODY\n"), ("unreadable", "---\ncommand: claude 'open\n---\n")):
            with self.subTest(name):
                for f in ("implementer", "team-implementer"):
                    with open(os.path.join(self.tdir, f + ".md"), "w") as fh:
                        fh.write(text)
                r = self.launch("--dry-run", "fork", "g", "do it")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("starts without deny rules", r.stderr)

    def test_fork_needs_session_id(self):
        env = dict(self.env)
        del env["CLAUDE_CODE_SESSION_ID"]
        r = subprocess.run([LAUNCH, "--dry-run", "fork", "f", "t"], capture_output=True, text=True, env=env, cwd=self.work)
        self.assertEqual(r.returncode, 1)


class Prefix(Base):
    def test_role_name_resolves_to_prefixed_template(self):
        self.write_profile("Prefix: team-\nResults folder: %s\n" % self.runs)
        r = self.launch("--dry-run", "reviewer", "r", "review")
        self.assertIn("-- team-reviewer ", r.stdout)

    def test_plain_name_when_prefixed_template_missing(self):
        self.write_profile("Prefix: team-\nResults folder: %s\n" % self.runs)
        r = self.launch("--dry-run", "explorer", "r", "look")
        self.assertIn("-- explorer ", r.stdout)

    def test_prefixed_name_given_stays(self):
        self.write_profile("Prefix: team-\n")
        self.assertIn("-- team-reviewer ", self.launch("--dry-run", "team-reviewer", "r", "x").stdout)

    def test_no_profile_gives_plain_names(self):
        os.remove(self.profile)
        self.assertIn("-- reviewer ", self.launch("--dry-run", "reviewer", "r", "x").stdout)

    def test_empty_prefix(self):
        self.write_profile("Prefix:\nResults folder: %s\n" % self.runs)
        self.assertIn("-- reviewer ", self.launch("--dry-run", "reviewer", "r", "x").stdout)


class Tabs(Base):
    def spaces(self, *tabs):
        self.set_data(spaces=[{"id": "sp1", "tabs": [{"id": "tbmain", "name": "main", "terminals": [{"terminal": "t1"}]}] + list(tabs)}])

    def labels(self):
        c = self.run_call()
        return [c[i + 1] for i, w in enumerate(c) if w == "--label"]

    def test_first_launch_makes_and_names_the_first_tab(self):
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.labels(), ["herdr.space=sp1"])
        self.assertIn(["app", "do", "tab.rename", "--id", "tbnew1", "--name", "t1 agents"], self.calls())

    def test_cap_two_default_picks_tab_with_room(self):
        self.spaces({"id": "tbA", "name": "t1 agents", "terminals": [{"terminal": "t2"}, {"terminal": "t3"}]},
                    {"id": "tbB", "name": "t1 agents 2", "terminals": [{"terminal": "t4"}]})
        self.launch("explorer", "a", "t")
        self.assertEqual(self.labels(), ["herdr.space=sp1", "herdr.tab=tbB"])
        self.assertFalse([c for c in self.calls() if c[:3] == ["app", "do", "tab.rename"]])

    def test_all_full_opens_next_tab_and_names_it(self):
        self.spaces({"id": "tbA", "name": "t1 agents", "terminals": [{"terminal": "t2"}, {"terminal": "t3"}]})
        self.launch("explorer", "a", "t")
        self.assertEqual(self.labels(), ["herdr.space=sp1"])
        self.assertIn(["app", "do", "tab.rename", "--id", "tbnew1", "--name", "t1 agents 2"], self.calls())

    def test_gap_in_numbering_is_filled(self):
        self.spaces({"id": "tbA", "name": "t1 agents", "terminals": [{"terminal": "t2"}, {"terminal": "t3"}]},
                    {"id": "tbC", "name": "t1 agents 3", "terminals": [{"terminal": "t4"}, {"terminal": "t5"}]})
        self.launch("explorer", "a", "t")
        self.assertIn(["app", "do", "tab.rename", "--id", "tbnew1", "--name", "t1 agents 2"], self.calls())

    def test_profile_cap(self):
        self.write_profile("Panes per tab: 1\nResults folder: %s\n" % self.runs)
        self.spaces({"id": "tbA", "name": "t1 agents", "terminals": [{"terminal": "t2"}]})
        self.launch("explorer", "a", "t")
        self.assertIn("t1 agents 2", json.dumps(self.calls()))

    def test_env_cap_overrides_profile(self):
        self.write_profile("Panes per tab: 1\n")
        self.spaces({"id": "tbA", "name": "t1 agents", "terminals": [{"terminal": "t2"}]})
        self.launch("explorer", "a", "t", env={"HERDR_AGENTS_PER_TAB": "3"})
        self.assertEqual(self.labels(), ["herdr.space=sp1", "herdr.tab=tbA"])

    def test_other_sessions_tabs_are_not_counted(self):
        self.spaces({"id": "tbA", "name": "t9 agents", "terminals": [{"terminal": "t2"}, {"terminal": "t3"}]})
        self.launch("explorer", "a", "t")
        self.assertIn("t1 agents", json.dumps(self.calls()))

    def test_bad_env_cap(self):
        r = self.launch("explorer", "a", "t", env={"HERDR_AGENTS_PER_TAB": "0"})
        self.assertEqual(r.returncode, 2)

    def test_run_passes_name_cwd_keep(self):
        self.launch("--cwd", self.work, "explorer", "a", "t")
        c = self.run_call()
        self.assertEqual(c[:4], ["run", "--bg", "--json", "--keep"])
        self.assertEqual(c[c.index("--name") + 1], "t1-a")
        self.assertEqual(c[c.index("--cwd") + 1], self.work)

    def test_not_in_a_space(self):
        self.set_data(spaces=[])
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 1)
        self.assertFalse([c for c in self.calls() if c[:1] == ["run"]])

    def test_without_herdr_app_the_space_comes_from_hc(self):
        self.set_data(get={"address": "t1", "labels": {"herdr.space": "sp9", "herdr.tab": "tbmain"}})
        r = self.launch("explorer", "a", "t", env={"HERDR_APP": os.path.join(self.tmp.name, "no-herdr-app")})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.labels(), ["herdr.space=sp9"])
        self.assertIn("not found: the helper opens in its own tab", r.stderr)
        self.assertFalse([c for c in self.calls() if c[:1] == ["app"]])

    def test_with_no_window_open_the_space_comes_from_hc(self):
        # the two messages herdr-app 0.1.21 gives: never opened, and a socket left by a closed window
        for i, reason in enumerate(("No such file or directory (os error 2)", "Connection refused (os error 61)")):
            with self.subTest(reason):
                if os.path.exists(self.log):
                    os.remove(self.log)
                self.set_data(app_ls_no_window=reason, get={"address": "t1", "labels": {"herdr.space": "sp9", "herdr.tab": "tbmain"}})
                r = self.launch("explorer", "a%d" % i, "t")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.labels(), ["herdr.space=sp9"])
                self.assertIn("no Herdr window is open: the helper opens in its own tab", r.stderr)
                self.assertNotIn("warning", r.stderr)
                self.assertEqual([c for c in self.calls() if c[0] == "app"], [["app", "ls"]])

    def test_with_no_window_and_no_space_label_nothing_starts(self):
        self.set_data(app_ls_no_window="No such file or directory (os error 2)", get={"labels": {}})
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not in any Herdr space", r.stderr)
        self.assertFalse([c for c in self.calls() if c[0] == "run"])

    def test_without_herdr_app_and_space_label_nothing_starts(self):
        for got in ({}, {"labels": {}}, {"labels": None}):
            self.set_data(get=got)
            r = self.launch("explorer", "a", "t", env={"HERDR_APP": os.path.join(self.tmp.name, "no-herdr-app")})
            self.assertEqual(r.returncode, 1)
            self.assertIn("not in any Herdr space", r.stderr)
        self.assertFalse([c for c in self.calls() if c[:1] == ["run"]])

    def test_a_failing_herdr_app_is_still_exit_1(self):
        self.set_data(app_ls_fail_after=0, get={"labels": {"herdr.space": "sp9"}})
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 1)
        self.assertFalse([c for c in self.calls() if c[:1] == ["run"]])

    def test_a_window_this_process_may_not_reach_is_still_exit_1(self):
        # herdr-app 0.1.21 starts this message like the one for a closed window
        self.set_data(app_ls_no_window="Permission denied (os error 13)", get={"labels": {"herdr.space": "sp9"}})
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Permission denied", r.stderr)
        self.assertFalse([c for c in self.calls() if c[:1] == ["run"]])

    def test_hc_run_failure_is_exit_1(self):
        self.set_data(run_exit=1)
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 1)

    def test_first_message_not_sent_is_exit_1(self):
        self.set_data(first_message={"sent": False, "reason": "not ready"})
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 1)
        self.assertIn("first message NOT sent: not ready", r.stderr)

    def test_first_message_sent_is_exit_0(self):
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 0)

    def test_lock_is_released(self):
        self.launch("explorer", "a", "t")
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "herdr-launch")), [])


class ReportLine(Base):
    def test_every_kind_gets_the_line_and_a_results_folder(self):
        for kind, extra, short in (("explorer", [], "a"), ("fork", [], "b"), ("agent:Explore", ["--model", "m"], "c")):
            open(self.log, "w").close()
            r = self.launch(*extra, kind, short, "do it")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.isdir(os.path.join(self.runs, short)), kind)
            self.assertIn(self.line(short), self.run_call()[-1], kind)

    def test_old_report_moved_aside_for_a_template_launch(self):
        d = os.path.join(self.runs, "a")
        os.makedirs(d)
        with open(os.path.join(d, "report.json"), "w") as f:
            f.write("{}")
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 0)
        names = os.listdir(d)
        self.assertNotIn("report.json", names)
        self.assertEqual(len([n for n in names if n.startswith("report.2")]), 1)

    def test_a_live_helper_of_the_same_name_keeps_its_report_for_every_kind(self):
        # text F8: the live-name check runs for every kind, before the results folder is touched
        self.set_data(ls={"terminals": [{"name": "t1-a", "state": "live", "address": "t5"}]})
        d = os.path.join(self.runs, "a")
        os.makedirs(d)
        with open(os.path.join(d, "report.json"), "w") as f:
            f.write('{"status": "done"}')
        for argv in (["explorer"], ["fork"], ["--model", "m", "agent:Explore"], ["--model", "p/m", "--oneshot", "opencode"]):
            r = self.launch(*(argv + ["a", "t"]))
            self.assertEqual(r.returncode, 1, (argv, r.stderr))
            self.assertIn("already named t1-a", r.stderr)
            self.assertEqual(os.listdir(d), ["report.json"], argv)
        self.assertFalse([c for c in self.calls() if c[:1] == ["run"]])

    def test_a_finished_terminal_of_the_same_name_does_not_block(self):
        self.set_data(ls={"terminals": [{"name": "t1-a", "state": "ended", "address": "t5"}]})
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 0)

    def test_stale_id_reports_are_moved_aside_too(self):
        # code F3: waits and follow-ups count every *.report.json, so a launch moves them all aside
        d = os.path.join(self.runs, "a")
        os.makedirs(d)
        for n in ("report.json", "t9.report.json"):
            with open(os.path.join(d, n), "w") as f:
                f.write('{"status": "done"}')
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 0)
        names = sorted(os.listdir(d))
        self.assertEqual(len(names), 2, names)
        self.assertTrue(names[0].startswith("report.2") and names[0].endswith(".json"), names)
        self.assertTrue(names[1].startswith("t9.report.2") and names[1].endswith(".json"), names)
        self.assertFalse([n for n in names if n == "report.json" or n.endswith(".report.json")])

    def test_dry_run_creates_nothing(self):
        self.launch("--dry-run", "explorer", "a", "t")
        self.assertFalse(os.path.exists(self.runs))

    def test_prefix_is_not_in_the_short_name(self):
        self.launch("explorer", "t1-a", "t")
        self.assertTrue(os.path.isdir(os.path.join(self.runs, "a")))


class ResultsFolder(Base):
    """F4: the same rule as herdr-wait-all and herdr-followup (their tests pin the shared function)."""

    def runs_of(self, **env):
        r = self.launch("--dry-run", "codex", "c", "t", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = [w for w in r.stdout.split() if w.endswith("/c")]
        return d[0].rsplit("/c", 1)[0]

    def test_default_variable_profile_in_that_order(self):
        self.write_profile("Prefix:\n")
        self.assertEqual(self.runs_of(), os.path.join(self.tmp.name, "herdr-team-runs"))
        self.write_profile("  Results folder: `%s`\n" % self.runs)
        self.assertEqual(self.runs_of(), self.runs)
        other = os.path.join(self.tmp.name, "other")
        self.assertEqual(self.runs_of(HERDR_RUNS=other), other)

    def test_tmpdir_unset_falls_back_to_tmp(self):
        self.write_profile("Prefix:\n")
        env = {k: v for k, v in self.env.items() if k != "TMPDIR"}
        r = subprocess.run([LAUNCH, "--dry-run", "codex", "c", "t"], capture_output=True, text=True, env=env, cwd=self.work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("-C /tmp/herdr-team-runs/c ", r.stdout)


class Override(Base):
    def test_model_override_keeps_template_flags(self):
        r = self.launch("--dry-run", "--model", "opus", "explorer", "a", "do it")
        self.assertEqual(r.returncode, 0, r.stderr)
        for want in ("claude --model opus --effort medium", "--settings /x/helper-settings.json",
                     "--disallowedTools 'Edit(/**)'", "--append-system-prompt", " -- "):
            self.assertIn(want, r.stdout)

    def test_override_runs_command_with_body_before_task(self):
        self.launch("--model", "opus", "--effort", "high", "explorer", "a", "do it")
        c = self.run_call()
        argv = c[c.index("--") + 1:]
        self.assertEqual(argv[:5], ["claude", "--model", "opus", "--effort", "high"])
        self.assertEqual(argv[argv.index("--settings") + 1], "/x/helper-settings.json")
        self.assertEqual(argv[argv.index("--disallowedTools") + 1], "Edit(/**)")
        self.assertIn("--append-system-prompt", argv)
        self.assertEqual(argv[-2], "--")
        self.assertTrue(argv[-1].startswith("BODY OF explorer\n"))
        self.assertTrue(argv[-1].endswith("do it " + self.line("a")))

    def test_effort_only_and_model_added_when_absent(self):
        self.set_data(templates=[{"name": "explorer", "command": "claude --settings /s.json"}])
        self.launch("--model", "m", "explorer", "a", "t")
        c = self.run_call()
        self.assertEqual(c[c.index("--") + 1:][:3], ["claude", "--model", "m"])

    def test_model_equals_form_replaced(self):
        self.set_data(templates=[{"name": "explorer", "command": "claude --model=haiku --settings /s.json"}])
        self.launch("--model", "m", "explorer", "a", "t")
        c = self.run_call()
        self.assertEqual(c[c.index("--") + 1:][:3], ["claude", "--model", "m"])

    def test_override_drops_a_leading_exec(self):
        # exec is a shell word: hc runs the override without a shell
        self.set_data(templates=[{"name": "explorer", "command": "exec " + CMD}])
        self.launch("--model", "opus", "explorer", "a", "t")
        c = self.run_call()
        self.assertEqual(c[c.index("--") + 1:][:3], ["claude", "--model", "opus"])

    def test_no_override_passes_template_name(self):
        self.launch("explorer", "a", "t")
        c = self.run_call()
        self.assertEqual(c[c.index("--") + 1:], ["explorer", "t " + self.line("a")])

    def test_override_needs_the_template_file(self):
        os.remove(os.path.join(self.tdir, "explorer.md"))
        self.assertEqual(self.launch("--dry-run", "--model", "m", "explorer", "a", "t").returncode, 2)


class Talking(Base):
    def test_codex_talking_command_shape(self):
        r = self.launch("--dry-run", "--model", "gpt-x", "codex", "c", "review it")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = os.path.join(self.runs, "c")
        for want in ("codex --no-daemon -s workspace-write -a never -C " + d, "model_reasoning_effort=high",
                     "sandbox_workspace_write.exclude_tmpdir_env_var=true", "sandbox_workspace_write.exclude_slash_tmp=true",
                     "'sandbox_workspace_write.writable_roots=[]'", "-m gpt-x", "--keep"):
            self.assertIn(want, r.stdout)
        self.assertFalse(os.path.exists(self.runs))   # a dry run writes nothing

    def test_the_messaging_path_is_quoted_in_the_helper_instructions(self):
        # N4: a folder with a space must not break the command the helper runs
        self.launch("--peers", "p", "codex", "c", "t", env={"HERDR_MSG": "/x y/herdr-msg"})
        with open(os.path.join(self.runs, "c", "BRIEF.md")) as f:
            brief = f.read()
        self.assertIn("run '/x y/herdr-msg' <to> '<text>'", brief)
        self.assertIn("Message them directly with '/x y/herdr-msg' <name>", brief)

    def test_codex_is_told_to_keep_single_quotes_out_of_messages(self):
        self.launch("codex", "c", "review it")
        with open(os.path.join(self.runs, "c", "BRIEF.md")) as f:
            self.assertIn("no single quote inside it", f.read())

    def test_codex_effort_by_role(self):
        self.assertIn("model_reasoning_effort=medium", self.launch("--dry-run", "--role", "explorer", "codex", "c", "t").stdout)
        self.assertIn("model_reasoning_effort=xhigh", self.launch("--dry-run", "--effort", "xhigh", "codex", "c", "t").stdout)

    def test_codex_launch_writes_brief_and_moves_old_report(self):
        d = os.path.join(self.runs, "c")
        os.makedirs(d)
        with open(os.path.join(d, "report.json"), "w") as f:
            f.write('{"status": "done"}')
        r = self.launch("--peers", "p", "codex", "c", "review `it` $HOME")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, "report.json")))
        moved = [n for n in os.listdir(d) if n.startswith("report.") and n.endswith(".json")]
        self.assertEqual(len(moved), 1)
        with open(os.path.join(d, "BRIEF.md")) as f:
            brief = f.read()
        self.assertTrue(brief.startswith("BODY OF reviewer\n"))
        self.assertIn("review `it` $HOME", brief)
        self.assertIn("/x/herdr-msg <to> '<text>'", brief)
        self.assertIn("exactly %s/report.json" % d, brief)
        self.assertIn(self.line("c"), brief)
        self.assertIn("Your peers, other helpers of the same parent, are: t1-p.", brief)
        c = self.run_call()
        self.assertEqual(c[c.index("--") + 1], "codex")
        self.assertEqual(c[-1], brief)   # the brief reaches the program unchanged
        self.assertEqual(c[c.index("--name") + 1], "t1-c")
        self.assertEqual(c[c.index("--cwd") + 1], self.work)

    def test_role_uses_prefixed_template(self):
        self.write_profile("Prefix: team-\nResults folder: %s\n" % self.runs)
        self.launch("codex", "c", "t")
        with open(os.path.join(self.runs, "c", "BRIEF.md")) as f:
            self.assertTrue(f.read().startswith("BODY OF team-reviewer\n"))

    def test_opencode_talking_command_shape(self):
        r = self.launch("--dry-run", "--model", "prov/mod", "--role", "explorer", "opencode", "o", "look")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("opencode mini --standalone -m prov/mod --agent herdr-team-helper --prompt ", r.stdout)

    def test_opencode_needs_model(self):
        r = self.launch("--dry-run", "opencode", "o", "look")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--model", r.stderr)

    def test_opencode_launch_writes_brief_in_results_folder(self):
        self.launch("--model", "prov/mod", "opencode", "o", "look")
        self.assertTrue(os.path.isfile(os.path.join(self.runs, "o", "BRIEF.md")))
        c = self.run_call()
        self.assertEqual(c[c.index("--") + 1:][:6], ["opencode", "mini", "--standalone", "-m", "prov/mod", "--agent"])

    def test_missing_setup_files_refuse(self):
        os.remove(self.rules)
        r = self.launch("codex", "c", "t")
        self.assertEqual(r.returncode, 2)
        self.assertIn("talking-helpers.md", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.runs, "c")))
        os.remove(self.ocagent)
        self.assertEqual(self.launch("--model", "p/m", "opencode", "o", "t").returncode, 2)

    def test_live_name_is_refused_and_folder_untouched(self):
        self.set_data(ls={"terminals": [{"name": "t1-c", "state": "live", "address": "t5"}]})
        r = self.launch("codex", "c", "t")
        self.assertEqual(r.returncode, 1)
        self.assertFalse(os.path.exists(os.path.join(self.runs, "c")))

    def test_out_must_sit_in_helper_folder(self):
        r = self.launch("--dry-run", "--out", os.path.join(self.work, "x.md"), "codex", "c", "t")
        self.assertEqual(r.returncode, 2)
        self.assertIn("writes only in", r.stderr)
        ok = self.launch("--dry-run", "--out", "mine.md", "codex", "c", "t")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.launch("codex", "c", "t", "--out", "mine.md")
        with open(os.path.join(self.runs, "c", "BRIEF.md")) as f:
            self.assertIn("your result file is " + os.path.join(self.runs, "c", "mine.md"), f.read())

    def test_implementer_role_refused(self):
        self.assertEqual(self.launch("--dry-run", "--role", "implementer", "codex", "c", "t").returncode, 2)

    def test_oneshot_codex(self):
        out = os.path.join(self.tmp.name, "answer.md")
        r = self.launch("--dry-run", "--oneshot", "--out", out, "codex", "c", "think")
        self.assertIn("codex --no-daemon exec -s read-only --skip-git-repo-check -C " + self.work, r.stdout)
        self.assertIn("-o " + out, r.stdout)
        self.assertIn("Read-only: do not modify any file.", r.stdout)

    def test_oneshot_opencode_and_launch_makes_out_folder(self):
        out = os.path.join(self.tmp.name, "deep", "answer.md")
        r = self.launch("--oneshot", "--model", "p/m", "--out", out, "opencode", "o", "think")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isdir(os.path.dirname(out)))
        c = self.run_call()
        argv = c[c.index("--") + 1:]
        self.assertEqual(argv[:4], ["bash", "-o", "pipefail", "-c"])
        self.assertEqual(argv[5:7], ["opencode-run", out])
        self.assertIn("--agent plan --archived --title t1-o", " ".join(argv))
        self.assertNotIn("--keep", c)


class LockAndPolling(Base):
    def lockdir(self):
        return os.path.join(self.tmp.name, "herdr-launch")

    def test_a_stale_lock_is_broken_by_renaming_and_cleaned_up(self):
        os.makedirs(self.lockdir())
        lock = os.path.join(self.lockdir(), ".t1.lock")
        os.mkdir(lock)
        old = time.time() - 4000
        os.utime(lock, (old, old))
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len([c for c in self.calls() if c[:1] == ["run"]]), 1)
        self.assertEqual(os.listdir(self.lockdir()), [])   # no lock and no renamed leftover

    def test_a_fresh_lock_is_not_broken(self):
        os.makedirs(self.lockdir())
        lock = os.path.join(self.lockdir(), ".t1.lock")
        os.mkdir(lock)
        p = subprocess.Popen([LAUNCH, "explorer", "a", "t"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, env=self.env, cwd=self.work)
        time.sleep(2)
        self.assertIsNone(p.poll())          # still waiting for the lock
        self.assertFalse([c for c in self.calls() if c[:1] == ["run"]])
        os.rmdir(lock)
        p.communicate(timeout=30)
        self.assertEqual(p.returncode, 0)

    def test_two_parallel_launches_with_a_cap_of_one_land_in_distinct_tabs(self):
        self.write_profile("Panes per tab: 1\nResults folder: %s\n" % self.runs)
        procs = [subprocess.Popen([LAUNCH, "explorer", n, "t"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, env=self.env, cwd=self.work) for n in ("a", "b")]
        for p in procs:
            p.communicate(timeout=60)
            self.assertEqual(p.returncode, 0)
        self.assertEqual(len([c for c in self.calls() if c[:1] == ["run"]]), 2)
        renames = sorted(c[c.index("--name") + 1] for c in self.calls() if c[:3] == ["app", "do", "tab.rename"])
        self.assertEqual(renames, ["t1 agents", "t1 agents 2"])
        with open(self.data) as f:
            spaces = json.load(f)["spaces"]
        tabs = [t for s in spaces for t in s["tabs"] if t["id"] != "tbmain"]
        self.assertEqual(sorted(len(t["terminals"]) for t in tabs), [1, 1])
        self.assertEqual(os.listdir(self.lockdir()), [])

    def test_a_failing_window_poll_is_reported_once(self):
        # N4: one line, not one per poll (15)
        self.set_data(app_ls_fail_after=1)
        r = self.launch("explorer", "a", "t")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.count("herdr-app ls failed"), 1, r.stderr)


class Refusals(Base):
    def rex(self, *parts):
        p = os.path.join(self.home, *parts)
        os.makedirs(p, exist_ok=True)
        return p

    def test_cwd_in_rex_files(self):
        for parts in ((".local", "state", "rex-team"), ("bin", "rex"), (".config", "rex-team", "sub")):
            r = self.launch("--dry-run", "--cwd", self.rex(*parts), "explorer", "a", "t")
            self.assertEqual(r.returncode, 2, parts)
            self.assertIn("rex-team", r.stderr)

    def test_cwd_in_rex_files_via_link_and_case(self):
        target = self.rex(".config", "rex-team")
        link = os.path.join(self.tmp.name, "lnk")
        os.symlink(target, link)
        self.assertEqual(self.launch("--dry-run", "--cwd", link, "explorer", "a", "t").returncode, 2)
        self.assertEqual(self.launch("--dry-run", "--cwd", target.replace("rex-team", "Rex-Team"), "explorer", "a", "t").returncode, 2)

    def test_out_in_rex_files(self):
        out = os.path.join(self.rex(".local", "state", "rex-team"), "r.md")
        r = self.launch("--dry-run", "--oneshot", "--out", out, "codex", "c", "t")
        self.assertEqual(r.returncode, 2)

    def test_results_folder_in_rex_files(self):
        self.write_profile("Results folder: %s\n" % self.rex("bin", "rex", "runs"))
        self.assertEqual(self.launch("--dry-run", "codex", "c", "t").returncode, 2)

    def test_agent_type_needs_model(self):
        r = self.launch("--dry-run", "agent:Explore", "e", "t")
        self.assertEqual(r.returncode, 2)
        self.assertIn("needs --model", r.stderr)

    def test_fork_cwd_must_be_the_session_folder(self):
        other = os.path.join(self.tmp.name, "other")
        os.makedirs(other)
        r = self.launch("--dry-run", "--cwd", other, "fork", "f", "t")
        self.assertEqual(r.returncode, 2)
        self.assertIn("primary working directory", r.stderr)
        self.assertEqual(self.launch("--dry-run", "--cwd", self.work, "fork", "f", "t").returncode, 0)
        self.assertEqual(self.launch("--dry-run", "--cwd", other, "fork", "f", "t", env={"CLAUDE_PROJECT_DIR": other}).returncode, 0)

    def test_missing_cwd_and_usage(self):
        self.assertEqual(self.launch("--dry-run", "--cwd", "/nonexistent-x", "explorer", "a", "t").returncode, 2)
        self.assertEqual(self.launch("--dry-run", "explorer", "a").returncode, 2)



class Board(Base):
    def setUp(self):
        super().setUp()
        self.wall_log = os.path.join(self.tmp.name, "wall.log")
        self.env.update(HERDR_BOARD=os.path.join(ROOT, "tests", "fake-agent-wall"), FAKE_WALL_LOG=self.wall_log)
        self.env.pop("FAKE_WALL_FAIL", None)
        self.write_profile("Results folder: %s\nBoard: on\n" % self.runs)

    def wall_calls(self):
        if not os.path.exists(self.wall_log):
            return []
        with open(self.wall_log) as f:
            return f.read().splitlines()

    def test_every_claude_kind_gets_the_board_before_its_report_line(self):
        for kind, extra in (("explorer", []), ("explorer", ["--effort", "high"]), ("fork", []), ("agent:Explore", ["--model", "haiku"])):
            with self.subTest(kind=kind, extra=extra):
                r = self.launch(*extra, kind, "a", "find x")
                self.assertEqual(r.returncode, 0, r.stderr)
                started = [c for c in self.calls() if c[0] == "run"][-1]
                self.assertTrue(started[-1].endswith("find x BOARD SENTENCES. " + self.line("a")), started)
                self.assertIn("agent-wall: note for the lead", r.stderr)
        self.assertEqual(self.wall_calls(), ["invite"] * 4)

    def test_no_board_unless_the_profile_says_on(self):
        for text, options in (("", []), ("Board: off\n", []), ("Board: on\n", ["--no-board"])):
            with self.subTest(text=text, options=options):
                self.write_profile("Results folder: %s\n%s" % (self.runs, text))
                r = self.launch(*options, "explorer", "a", "find x")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual([c for c in self.calls() if c[0] == "run"][-1][-1], "find x " + self.line("a"))
        self.assertEqual(self.wall_calls(), [])

    def test_codex_and_opencode_are_left_out(self):
        for argv in (["codex", "a", "t"], ["--model", "p/m", "opencode", "b", "t"], ["--oneshot", "codex", "c", "t"]):
            r = self.launch("--dry-run", *argv)
            self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.wall_calls(), [])

    def test_reviewers_are_left_out_unless_asked_for(self):
        for kind, options, joins in (("reviewer", [], False), ("agent:Code-Reviewer", ["--model", "haiku"], False),
                                     ("reviewer", ["--board"], True), ("explorer", [], True)):
            with self.subTest(kind=kind, options=options):
                r = self.launch(*options, kind, "a", "find x")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual("BOARD SENTENCES." in [c for c in self.calls() if c[0] == "run"][-1][-1], joins)
        self.write_profile("Results folder: %s\nBoard: off\n" % self.runs)
        self.launch("--board", "explorer", "a", "find x")
        self.assertEqual(self.wall_calls(), ["invite"] * 3)
        self.assertEqual(self.launch("--board", "--no-board", "explorer", "a", "t").returncode, 2)

    def test_a_task_that_quotes_this_program_is_left_as_it_is(self):
        self.launch("--no-board", "explorer", "a", "what is <<BOARD>> or <<BOARD %d>> for?")
        self.assertEqual(self.run_call()[-1], "what is <<BOARD>> or <<BOARD %d>> for? " + self.line("a"))
        self.assertEqual(self.wall_calls(), [])

    def test_a_refused_launch_opens_no_board(self):
        self.set_data(ls={"terminals": [{"name": "t1-a", "state": "live", "address": "t5"}]})
        self.assertEqual(self.launch("explorer", "a", "t").returncode, 1)
        self.assertEqual(self.launch("nosuchtemplate", "b", "t").returncode, 2)
        self.assertEqual(self.wall_calls(), [])

    def test_a_dry_run_opens_no_board(self):
        r = self.launch("--dry-run", "explorer", "a", "find x")
        self.assertIn("find x BOARD SENTENCES. Report with", r.stdout)
        self.assertEqual(self.wall_calls(), ["invite --dry-run"])

    def test_a_helper_starts_even_when_there_is_no_board_to_be_had(self):
        for env, reason in (({"FAKE_WALL_FAIL": "1"}, "agent-wall: no board today"), ({"HERDR_BOARD": "/nowhere/agent-wall"}, "/nowhere/agent-wall")):
            with self.subTest(reason):
                r = self.launch("explorer", "a", "find x", env=env)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual([c for c in self.calls() if c[0] == "run"][-1][-1], "find x " + self.line("a"))
                self.assertIn(reason, r.stderr)
                self.assertIn("note: this helper starts without the board", r.stderr)

if __name__ == "__main__":
    unittest.main()
