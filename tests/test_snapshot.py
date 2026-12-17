#!/usr/bin/env python3
# ==============================================================================
#  Title        : snapshot tests
#  File         : tests/test_snapshot.py
#  Description  : Unit tests for herdr-team/herdr-snapshot against scratch git repositories
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.2.0
#  Created      : 2026-12-14
#  Updated      : 2026-12-17
#  License      : MIT (see LICENSE)
#  Repository   : https://github.com/sergio-farfan/herdr-team
#  Runtime      : Python >= 3.9  |  git
# ==============================================================================
# Run: python3 -m unittest discover -s tests   (from the repository root)
import os, subprocess, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "herdr-team", "herdr-snapshot")


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "repo")
        os.makedirs(self.repo)
        self.git("init", "-q")
        self.write("tracked.txt", "one\n")
        self.git("add", "tracked.txt")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def write(self, rel, text):
        p = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)

    def snap(self, where=None):
        r = subprocess.run([SNAP, where or self.repo], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_nothing_changed_gives_the_same_snapshot(self):
        self.write("drafts/notes.md", "a\n")
        self.assertEqual(self.snap(), self.snap())

    def test_an_edit_inside_an_untracked_folder_is_seen(self):
        # git status --porcelain shows only "?? drafts/" here; the snapshot must see the file
        self.write("drafts/notes.md", "a\n")
        before = self.snap()
        self.assertIn("drafts/notes.md", before)
        self.write("drafts/notes.md", "b\n")
        self.assertNotEqual(before, self.snap())

    def test_a_new_file_in_an_untracked_folder_is_seen(self):
        self.write("drafts/notes.md", "a\n")
        before = self.snap()
        self.write("drafts/other.md", "x\n")
        self.assertNotEqual(before, self.snap())

    def test_a_restaged_change_is_seen(self):
        self.write("tracked.txt", "two\n")
        self.git("add", "tracked.txt")
        before = self.snap()
        self.write("tracked.txt", "three\n")
        self.git("add", "tracked.txt")
        self.assertNotEqual(before, self.snap())

    def test_a_mode_change_on_a_staged_file_is_seen(self):
        # review CX-10: same bytes, same blob, same XY status; only the mode differs
        p = os.path.join(self.repo, "tracked.txt")
        self.write("tracked.txt", "two\n")
        os.chmod(p, 0o755)
        self.git("add", "tracked.txt")
        before = self.snap()
        os.chmod(p, 0o644)
        self.git("add", "tracked.txt")
        self.assertNotEqual(before, self.snap())

    def test_a_mode_change_on_an_untracked_file_is_seen(self):
        p = os.path.join(self.repo, "drafts", "run.sh")
        self.write("drafts/run.sh", "echo hi\n")
        os.chmod(p, 0o644)
        before = self.snap()
        os.chmod(p, 0o755)
        self.assertNotEqual(before, self.snap())

    def test_a_deletion_is_seen(self):
        before = self.snap()
        os.remove(os.path.join(self.repo, "tracked.txt"))
        after = self.snap()
        self.assertNotEqual(before, after)
        self.assertIn("missing", after)

    def test_each_path_is_one_line(self):
        self.write("odd\nname.txt", "x\n")
        lines = self.snap().splitlines()
        self.assertTrue(all(l.count("\t") == 3 for l in lines if not l.startswith("HEAD")), lines)

    def test_outside_a_repository_fails(self):
        out = os.path.join(self.tmp.name, "plain")
        os.makedirs(out)
        r = subprocess.run([SNAP, out], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")

    def test_changed_paths_beyond_the_command_line_limit_work(self):
        # m2: the paths used to go to git on one command line. 2,700 paths of about 800 characters are
        # 2.2 MB, over ARG_MAX on macOS (1 MB) and Linux (2 MB), and far cheaper to create than the
        # 40,000 short ones the review used (checked once by hand with 40,000: 28 s, exit 0).
        d = os.path.join(self.repo, "build", "a" * 200, "b" * 200, "c" * 200)
        os.makedirs(d)
        names = []
        for i in range(2700):
            n = "generated-%05d-" % i + "n" * 170 + ".txt"
            fd = os.open(os.path.join(d, n), os.O_WRONLY | os.O_CREAT)
            os.write(fd, b"x")
            os.close(fd)
            names.append(n)
        self.write("tracked.txt", "two\n")
        total = sum(len(os.path.join("build", "a" * 200, "b" * 200, "c" * 200, n)) + 1 for n in names)
        self.assertGreater(total, 2 * 1024 * 1024)
        out = self.snap()
        lines = out.splitlines()
        self.assertEqual(len(lines), 1 + 2700 + 1)
        self.assertIn("generated-02699-", out)
        self.assertTrue(any(l.startswith(" M\t") and "tracked.txt" in l for l in lines))

    def test_a_path_with_glob_characters_gets_its_own_entry_only(self):
        self.write("a1.txt", "1\n")
        self.git("add", "a1.txt")
        self.write("a[1].txt", "2\n")
        lines = [l for l in self.snap().splitlines() if "a1.txt" in l or "a[1].txt" in l]
        self.assertEqual(len(lines), 2)
        self.assertEqual(sum("a1.txt" in l and l.split("\t")[1] != "-" for l in lines), 1)
        self.assertEqual([l.split("\t")[1] for l in lines if "a[1].txt" in l], ["-"])  # not matched as a pattern

    def test_an_edit_hidden_with_assume_unchanged_is_still_seen(self):
        # m3: git update-index --assume-unchanged makes git status ignore the edit
        self.write("tracked.txt", "two\n")
        shown = self.snap()
        self.assertIn(" M\t", shown)
        self.git("update-index", "--assume-unchanged", "tracked.txt")
        hidden = self.snap()
        self.assertIn("~h\t", hidden)
        self.assertNotEqual(shown, hidden)  # hiding it is itself a change
        self.write("tracked.txt", "three\n")
        self.assertNotEqual(hidden, self.snap())  # and so is a further edit
        self.git("update-index", "--no-assume-unchanged", "tracked.txt")
        self.assertIn(" M\t", self.snap())

    def test_an_edit_hidden_with_skip_worktree_is_still_seen(self):
        self.git("update-index", "--skip-worktree", "tracked.txt")
        before = self.snap()
        self.assertIn("~S\t", before)
        self.write("tracked.txt", "edited\n")
        self.assertNotEqual(before, self.snap())
        self.assertNotIn(" M\t", self.snap())  # git status shows nothing: only the hidden-entry line does

    def test_assume_unchanged_together_with_skip_worktree(self):
        self.git("update-index", "--assume-unchanged", "--skip-worktree", "tracked.txt")
        self.assertRegex(self.snap(), r"~[hs]\t")  # git ls-files -v shows one lower-case letter for both

    def test_a_clean_tree_lists_no_hidden_entry(self):
        self.assertEqual(self.snap().splitlines(), [l for l in self.snap().splitlines() if l.startswith("HEAD")])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root reads a mode-000 file")
    def test_an_unreadable_file_is_exit_2_not_a_traceback(self):
        # F6: the header promises exit 2 when no snapshot can be made
        p = os.path.join(self.repo, "secret.txt")
        self.write("secret.txt", "x\n")
        os.chmod(p, 0)
        try:
            r = subprocess.run([SNAP, self.repo], capture_output=True, text=True, timeout=30)
        finally:
            os.chmod(p, 0o644)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)


    # 2.5.1: the gate's own git calls must not run a program the helper put in the repository config,
    # and must never open a FIFO (review of rex-team 0.9.0, F6 and F9, 17 December 2026)
    def run_snap(self):
        return subprocess.run([SNAP, self.repo], capture_output=True, text=True, timeout=30)

    def test_a_clean_filter_in_the_repo_config_is_refused_and_not_run(self):
        marker = os.path.join(self.tmp.name, "FILTER-RAN")
        self.write(".gitattributes", "tracked.txt filter=x\n")
        self.git("config", "filter.x.clean", "touch '%s'; cat" % marker)
        self.write("tracked.txt", "edited\n")
        r = self.run_snap()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("filter.x.clean", r.stderr)
        self.assertFalse(os.path.exists(marker))

    def test_an_fsmonitor_in_the_repo_config_is_refused_and_not_run(self):
        marker = os.path.join(self.tmp.name, "FSMONITOR-RAN")
        script = os.path.join(self.tmp.name, "fsmon.sh")
        with open(script, "w") as f:
            f.write("#!/bin/sh\ntouch '%s'\n" % marker)
        os.chmod(script, 0o755)
        self.git("config", "core.fsmonitor", script)
        r = self.run_snap()
        self.assertEqual(r.returncode, 2)
        self.assertIn("core.fsmonitor", r.stderr)
        self.assertFalse(os.path.exists(marker))

    def test_other_program_keys_are_refused(self):
        for key, value in (("diff.x.textconv", "cat"), ("core.hooksPath", "/tmp"), ("core.sshCommand", "ssh-stub"),
                           ("diff.external", "cat"), ("include.path", "/dev/null")):
            self.git("config", key, value)
            r = self.run_snap()
            self.assertEqual(r.returncode, 2, key)
            self.assertIn(key.lower(), r.stderr.lower())
            self.git("config", "--unset", key)
        self.assertEqual(self.run_snap().returncode, 0)

    def test_the_user_config_is_not_read(self):
        home = os.path.join(self.tmp.name, "home")
        os.makedirs(home)
        marker = os.path.join(self.tmp.name, "GLOBAL-RAN")
        with open(os.path.join(home, ".gitconfig"), "w") as f:
            f.write("[core]\n\tfsmonitor = touch '%s'; true\n" % marker)
        self.write("tracked.txt", "edited\n")
        r = subprocess.run([SNAP, self.repo], capture_output=True, text=True, timeout=30,
                           env=dict(os.environ, HOME=home, XDG_CONFIG_HOME=home))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(marker))

    def test_an_untracked_fifo_does_not_hang_the_gate(self):
        os.mkfifo(os.path.join(self.repo, "pipe"))
        out = self.snap()  # git status does not list an untracked FIFO; the tracked case below is the one that hung
        self.assertNotIn('"pipe"', out)

    def test_a_tracked_file_swapped_for_a_fifo_is_named_not_opened(self):
        os.remove(os.path.join(self.repo, "tracked.txt"))
        os.mkfifo(os.path.join(self.repo, "tracked.txt"))
        self.assertIn("special:fifo", self.snap())

    def test_a_dangling_link_is_read_not_followed(self):
        os.symlink("nowhere", os.path.join(self.repo, "dangling"))
        self.assertIn("link:nowhere", self.snap())


if __name__ == "__main__":
    unittest.main()
