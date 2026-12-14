#!/usr/bin/env python3
# ==============================================================================
#  Title        : snapshot tests
#  File         : tests/test_snapshot.py
#  Description  : Unit tests for herdr-team/herdr-snapshot against scratch git repositories
#  Author       : Sergio Farfan <sergio.farfan@gmail.com>
#  Version      : 1.0.0
#  Created      : 2026-12-14
#  Updated      : 2026-12-14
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


if __name__ == "__main__":
    unittest.main()
