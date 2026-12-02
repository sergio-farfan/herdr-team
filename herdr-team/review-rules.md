# Code review rules (herdr-team, version 2.1, 2 December 2026)

Read by every reviewer helper before it reviews, and by the session that owns the change. Adapted from "How the Claude Code team does code review" (claude.dev blog): a review converges in a few rounds, old bugs are told apart from new ones, every finding gets an answer, and every miss improves a layer. A repository's `REVIEW.md` (at `git rev-parse --show-toplevel`) adds rules for that repository.

## Reviewer

1. **Severity.** Blocker: cannot be applied or run safely as written. Major: applied or run, it does real damage (the repository's `REVIEW.md` says what that is there); breaking a hard rule of the project is at least major. Minor: wrong but contained. Nit: style or wording.
2. **Origin.** *New*: on a line the diff adds or changes, or behaviour the change newly triggers. *Pre-existing*: outside the diff (`git blame` confirms where available). The diff is the change against its base, in every round. A bug class with any instance on the diff is new; list its other instances under it as "also at". Pre-existing findings go in their own section; the verdict rests on the new ones.
3. **Bug class.** On finding a bug, search the scope for the same pattern and report every instance in one finding. When the pattern comes from a shared template or library, name it, so the fix lands at the source.
4. **Evidence.** Each finding cites file:line and its evidence: the code, a command with its output, or an official-doc quote. A behaviour claim cites the line that does it.
5. **Nits.** At most five per review, the ones that matter most.
6. **Findings file.** First line: `Counts: blocker N, major N, minor N, nit N; new N, pre-existing N`, or `Nothing needs fixing.` Then one entry per finding: ID, severity, origin, file:line, what is wrong, evidence, fix. Last, the verdict: changes needed while a new blocker or major is open; approve with nits when only minor or nit remain; approve otherwise.
7. **Re-review (round 2 and later).** Cover the diff since the previous round and the lines the fixes touch, and check the author's claims table. A blocker or major the author closed without a code change stays open until you agree: agree when the stated reason holds against the code, otherwise quote the line that contradicts it; a reason that cites a decision outside the code (the user, a ticket) closes it only when that source is named. Any other closed finding stays closed; a wrong fix is a new finding on the fix.

## The session that owns the change

1. **Brief.** Name these rules and the repository's `REVIEW.md` in every review task, as a path the reviewer can read. Codex and OpenCode reviewers may not read your skills folder: copy this file into the folder they can read (the review's `adv-<topic>` folder) and give that path.
2. **Disposition.** Answer every finding in a table: ID, severity, origin, round, disposition: `fixed in this change (<path or version>)`, `wrong: <reason>`, `intentional: <reason>`, `doesn't matter: <reason>`, or, for a minor or nit only, `deferred: <where it is tracked or who decides>`. Commit only when every finding has one and each blocker or major closed without a fix has the reviewer's agreement or the user's OK.
3. **Rounds.** A re-review is due whenever a blocker or major was fixed or closed (minor and nit fixes need none). It goes to the same reviewer as a follow-up (`hc send`) naming the round, the diff range since the last round, a new findings file (`<name>-r2.md`) and the table, labelled *claims to check*. IDs continue across rounds. The count belongs to the change: a replacement reviewer continues it. Three rounds at most: a blocker or major still open after round 3 goes to the user, together with the approach itself.
4. **Final review.** The whole-branch review before merge has the whole branch as its range, so it is a new reviewer and its own count from round 1.
5. **Report.** Tell the user every blocker or major closed without a code change, and keep the findings with the table where the repository's `REVIEW.md` says records go (the results folder otherwise).

## Misses

When a later review, a revert or an incident shows that a problem got through, name the **layer** that should have caught it: the author's own checks (tests, dry run, plan), the reviewer, the repository's `REVIEW.md`, a hook or linter, or the user's own gate. Write it into the lesson and, in the same task, change that layer: a `REVIEW.md` line, a test, a hook rule, a `CLAUDE.md` line or a skill step.
