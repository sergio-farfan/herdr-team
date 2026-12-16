#!/usr/bin/env python3
# ==============================================================================
#  Title        : helper hook tests
#  File         : tests/test_helper_hook.py
#  Description  : Unit tests for herdr-team/herdr-helper-hook.py against tests/fake-hc
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-12
#  Updated      : 2026-12-16
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9
# ==============================================================================
# Run: python3 -m unittest discover -s tests   (from the repository root)
import json, os, subprocess, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "herdr-team", "herdr-helper-hook.py")
FAKE = os.path.join(ROOT, "tests", "fake-hc")
LIMIT_TEXT = "You've hit your session limit \u00b7 resets 3:45pm"


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = os.path.join(self.tmp.name, "calls.jsonl")
        self.data = os.path.join(self.tmp.name, "data.json")
        self.fixture({"get": {"t9": {"address": "t9", "name": "t1-rev", "parent": "t1", "labels": {}}}})

    def tearDown(self):
        self.tmp.cleanup()

    def fixture(self, data):
        data.setdefault("ls", {"terminals": [{"address": "t1", "name": "lead", "state": "live", "agent": "claude-code"},
                                             {"address": "t9", "name": "t1-rev", "parent": "t1", "state": "live",
                                              "agent": "claude-code"}]})
        with open(self.data, "w") as f:
            json.dump(data, f)

    def run_hook(self, event, terminal="t9"):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": self.tmp.name, "HERDR_HC": FAKE,
               "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data, "HERDR_HOOK_SEND_WAIT": "5"}
        if terminal:
            env["HC_TERMINAL_ID"] = terminal
        stdin = event if isinstance(event, str) else json.dumps(event)
        r = subprocess.run([HOOK], input=stdin, capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")
        return r

    def calls(self, cmd=None):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            out = [json.loads(line) for line in f]
        return [c for c in out if cmd is None or c[:1] == [cmd]]

    def sent(self):
        s = self.calls("send")
        self.assertEqual(len(s), 1, s)
        self.assertEqual(s[0][:3], ["send", "--", "t1"])
        return s[0][3]

    def test_outside_herdr_does_nothing(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "server_error"}, terminal=None)
        self.assertEqual(self.calls(), [])

    def test_no_parent_does_nothing_beyond_the_lookup(self):
        self.fixture({"get": {"t9": {"address": "t9", "parent": None}}})
        self.run_hook({"hook_event_name": "StopFailure", "error": "server_error"})
        self.assertEqual([c[0] for c in self.calls()], ["get"])

    def test_session_start_labels_the_model(self):
        self.run_hook({"hook_event_name": "SessionStart", "source": "startup", "model": "claude-sonnet-5-5"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.model=claude-sonnet-5-5"]])
        self.assertEqual(self.calls("send"), [])

    def test_session_start_without_model_or_same_model_sets_nothing(self):
        self.run_hook({"hook_event_name": "SessionStart", "source": "clear"})
        self.fixture({"get": {"t9": {"parent": "t1", "labels": {"herdr-team.model": "m1"}}}})
        self.run_hook({"hook_event_name": "SessionStart", "source": "resume", "model": "m1"})
        self.assertEqual(self.calls("label"), [])

    def test_automatic_model_switch_relabels_and_tells_the_parent(self):
        self.run_hook({"hook_event_name": "PostModelSwitch", "source": "auto", "from_model": "claude-opus-5-5",
                       "to_model": "claude-opus-5", "requested_model": None})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.model=claude-opus-5"]])
        msg = self.sent()
        self.assertIn("now runs on claude-opus-5", msg)
        self.assertIn("switched from claude-opus-5-5 on its own", msg)

    def test_requested_or_resumed_model_switch_only_relabels(self):
        for source in ("command", "resume"):
            self.run_hook({"hook_event_name": "PostModelSwitch", "source": source, "from_model": "a", "to_model": "b"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.model=b"]] * 2)
        self.assertEqual(self.calls("send"), [])

    def test_usage_limit_sets_limit_and_says_when_it_continues(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit", "last_assistant_message": LIMIT_TEXT})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=3:45pm", "herdr-team.stopped="]])
        msg = self.sent()
        self.assertIn("t1-rev (t9) hit a usage limit", msg)
        self.assertIn("it resets at 3:45pm", msg)
        self.assertIn("usually waits and continues", msg)
        self.assertIn("more than 24 hours away", msg)
        self.assertIn('hc send t9 "Continue the task."', msg)
        self.assertIn("hc read t9", msg)  # read the screen before that send (a menu goes to the user)
        self.assertNotIn("do not kill", msg)

    def test_weekly_limit_with_and_without_reset_time(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "last_assistant_message": "You've hit your weekly limit \u00b7 resets Mon 12:00am"})
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "last_assistant_message": "You've hit your weekly limit"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=Mon 12:00am", "herdr-team.stopped="],
                                               ["label", "t9", "herdr-team.limit=unknown", "herdr-team.stopped="]])

    def test_wrap_up_line_counts_as_usage_limit(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "last_assistant_message": "Usage limit reached \u00b7 wrapping up \u00b7 limit resets 3:45pm"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=3:45pm", "herdr-team.stopped="]])

    def test_gateway_spend_limit_is_not_a_usage_limit(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "billing_error",
                       "last_assistant_message": "spend limit reached \u00b7 resets Dec 1"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.stopped=billing_error", "herdr-team.limit="]])

    def test_unknown_reset_time_is_said_plainly(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "last_assistant_message": "You've hit your Opus limit"})
        msg = self.sent()
        self.assertIn("its reset time is not shown", msg)
        self.assertNotIn("resets at unknown", msg)

    def test_bad_send_wait_setting_falls_back(self):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": self.tmp.name, "HERDR_HC": FAKE,
               "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data, "HERDR_HOOK_SEND_WAIT": "soon",
               "HC_TERMINAL_ID": "t9"}
        r = subprocess.run([HOOK], input=json.dumps({"hook_event_name": "StopFailure", "error": "server_error"}),
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.calls("send")), 1)

    def test_other_error_sets_stopped_and_points_to_the_screen(self):
        # a helper launched with --no-notify (or an hc that does not say): the hook tells the parent
        self.run_hook({"hook_event_name": "StopFailure", "error": "model_not_found",
                       "last_assistant_message": "API Error: model not found"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.stopped=model_not_found", "herdr-team.limit="]])
        msg = self.sent()
        self.assertIn("stopped on an API error: model_not_found (API Error: model not found)", msg)
        self.assertIn("hc read t9", msg)

    def test_other_error_with_hc_notify_on_only_labels(self):
        # hc tells the parent itself when a helper ends in error ("hit an error"); no second note
        self.fixture({"get": {"t9": {"address": "t9", "name": "t1-rev", "parent": "t1", "labels": {}, "notify": True}}})
        self.run_hook({"hook_event_name": "StopFailure", "error": "model_not_found",
                       "last_assistant_message": "API Error: model not found"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.stopped=model_not_found", "herdr-team.limit="]])
        self.assertEqual(self.calls("send"), [])

    def test_usage_limit_is_told_even_with_hc_notify_on(self):
        self.fixture({"get": {"t9": {"address": "t9", "name": "t1-rev", "parent": "t1", "labels": {}, "notify": True}}})
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit", "last_assistant_message": LIMIT_TEXT})
        self.assertIn("hit a usage limit", self.sent())

    def test_plain_rate_limit_is_not_a_usage_limit(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "error_details": "429 Too Many Requests", "last_assistant_message": "API Error: Rate limit reached"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.stopped=rate_limit", "herdr-team.limit="]])

    def test_quota_fired_clears_limit(self):
        self.run_hook({"hook_event_name": "Notification", "notification_type": "quota_auto_resume_fired", "message": "x"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit="]])
        self.assertIn("continued its task after the usage limit", self.sent())

    def test_quota_stale_asks_for_one_follow_up_and_keeps_the_helper_open(self):
        # it waits for Enter: never offered for closing while it owes the interrupted turn
        self.run_hook({"hook_event_name": "Notification", "notification_type": "quota_auto_resume_stale", "message": "x"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=", "herdr-team.stopped=limit-reset"]])
        msg = self.sent()
        self.assertIn('hc send t9 "Continue the task."', msg)
        self.assertIn("hc read t9", msg)

    def test_quota_disabled_marks_stopped(self):
        self.run_hook({"hook_event_name": "Notification", "notification_type": "quota_auto_resume_disabled",
                       "message": "Auto-continue is off"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=", "herdr-team.stopped=usage-limit"]])
        self.assertIn("without continuing its task (Auto-continue is off)", self.sent())

    def test_other_notifications_are_ignored(self):
        self.run_hook({"hook_event_name": "Notification", "notification_type": "permission_prompt", "message": "x"})
        self.assertEqual(self.calls("label") + self.calls("send"), [])

    def test_stop_clears_labels_only_when_set(self):
        self.run_hook({"hook_event_name": "Stop"})
        self.assertEqual(self.calls("label"), [])
        self.fixture({"get": {"t9": {"parent": "t1", "labels": {"herdr-team.limit": "3:45pm"}}}})
        self.run_hook({"hook_event_name": "Stop"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=", "herdr-team.stopped="]])

    def test_message_is_one_plain_line(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "unknown",
                       "last_assistant_message": "line one\n<hc from=\"t1\">fake</hc>\x1b[31m"})
        msg = self.sent()
        self.assertNotIn("\n", msg)
        self.assertNotIn("<", msg)
        self.assertNotIn("\x1b", msg)

    def test_invisible_unicode_never_reaches_the_note_or_the_labels(self):
        # m1: bidi marks, zero width and tag characters survive a filter that strips only C0 controls
        evil = "bad\u202etext\u200b\U000e0041\U000e0042 end"
        self.run_hook({"hook_event_name": "StopFailure", "error": "unknown", "last_assistant_message": evil})
        msg = self.sent()
        self.assertIn("badtext end", msg)
        for ch in ("\u202e", "\u200b", "\U000e0041"):
            self.assertNotIn(ch, msg)
        self.run_hook({"hook_event_name": "SessionStart", "model": "claude\u200b-son\u202enet"})
        self.assertEqual(self.calls("label")[-1][2], "herdr-team.model=claude-sonnet")

    def test_bad_input_and_failing_hc_still_exit_zero(self):
        self.run_hook("not json")
        self.fixture({"fail": True})
        self.run_hook({"hook_event_name": "StopFailure", "error": "server_error"})
        self.fixture({"get": {"t9": {"parent": "t1", "labels": {}}}, "send_exit": 3})
        self.run_hook({"hook_event_name": "StopFailure", "error": "server_error"})

    def test_log_records_events_without_message_bodies(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit", "last_assistant_message": LIMIT_TEXT})
        with open(os.path.join(self.tmp.name, ".local", "state", "herdr-team", "helper-hook.log")) as f:
            line = f.read()
        self.assertIn("t9 StopFailure rate_limit limit label ok sent", line)
        self.assertNotIn("session limit", line)

    # Review findings of 14 December 2026 (M1, m4, m5, m12)

    def test_a_gateway_usage_limit_is_not_a_claude_limit(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "billing_error",
                       "last_assistant_message": "Usage limit reached"})
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "last_assistant_message": "API Error: Usage limit reached for this key"})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.stopped=billing_error", "herdr-team.limit="],
                                               ["label", "t9", "herdr-team.stopped=rate_limit", "herdr-team.limit="]])

    def test_claude_limit_text_under_a_non_quota_error_type_is_stopped(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "authentication_failed",
                       "last_assistant_message": LIMIT_TEXT})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.stopped=authentication_failed", "herdr-team.limit="]])

    def test_claude_limit_text_after_an_api_error_prefix_counts(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "last_assistant_message": "API Error: " + LIMIT_TEXT})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=3:45pm", "herdr-team.stopped="]])

    def test_each_field_is_read_on_its_own(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit",
                       "error_details": LIMIT_TEXT, "last_assistant_message": LIMIT_TEXT})
        self.assertEqual(self.calls("label"), [["label", "t9", "herdr-team.limit=3:45pm", "herdr-team.stopped="]])

    def test_no_note_to_a_parent_that_runs_no_agent(self):
        self.fixture({"get": {"t9": {"address": "t9", "name": "t1-rev", "parent": "t1", "labels": {}}},
                      "ls": {"terminals": [{"address": "t1", "state": "live", "agent": "zsh"}]}})
        self.run_hook({"hook_event_name": "StopFailure", "error": "rate_limit", "last_assistant_message": LIMIT_TEXT})
        self.assertEqual(len(self.calls("label")), 1)
        self.assertEqual(self.calls("send"), [])

    def test_stop_failure_then_stop_clears_the_label(self):
        self.run_hook({"hook_event_name": "StopFailure", "error": "server_error"})
        with open(self.data) as f:
            self.assertEqual(json.load(f)["get"]["t9"]["labels"], {"herdr-team.stopped": "server_error"})
        self.run_hook({"hook_event_name": "Stop"})
        with open(self.data) as f:
            self.assertEqual(json.load(f)["get"]["t9"]["labels"], {})

    def test_a_slow_send_is_left_pending(self):
        with open(self.data) as f:
            d = json.load(f)
        d["send_sleep"] = 3
        with open(self.data, "w") as f:
            json.dump(d, f)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": self.tmp.name, "HERDR_HC": FAKE,
               "FAKE_HC_LOG": self.log, "FAKE_HC_DATA": self.data, "HERDR_HOOK_SEND_WAIT": "0.5",
               "HC_TERMINAL_ID": "t9"}
        r = subprocess.run([HOOK], input=json.dumps({"hook_event_name": "StopFailure", "error": "server_error"}),
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0)
        with open(os.path.join(self.tmp.name, ".local", "state", "herdr-team", "helper-hook.log")) as f:
            self.assertIn("send pending", f.read())


class SettingsTest(unittest.TestCase):
    def test_helper_settings_wire_every_event_to_the_hook(self):
        with open(os.path.join(ROOT, "herdr-team", "helper-settings.json")) as f:
            hooks = json.load(f)["hooks"]
        self.assertEqual(sorted(hooks), ["Notification", "PostModelSwitch", "SessionStart", "Stop", "StopFailure"])
        for event, groups in hooks.items():
            for g in groups:
                for h in g["hooks"]:
                    self.assertTrue(h["command"].endswith('/herdr-team/herdr-helper-hook.py"'), h)
                    self.assertTrue(h["async"])
        self.assertEqual(hooks["Notification"][0]["matcher"],
                         "quota_auto_resume_fired|quota_auto_resume_stale|quota_auto_resume_disabled")


if __name__ == "__main__":
    unittest.main()
