# Changelog

## 2.6.0 (30 December 2026)

- `herdr-launch` 1.3.0: with `Board: on` in the profile, a Claude helper's task also says how to use this session's shared board. The board is a separate program, [agent-wall](https://github.com/sergio-farfan/agent-wall), installed as `~/.local/share/agent-wall/agent-wall` (`HERDR_BOARD` names another): `invite` opens the board if there is none and prints the sentences for the helper. Without the line, or with `Board: off`, nothing changes. Reviewers (a kind with "review" in its name) are left out, because on the board they would read each other's findings; `--board` puts any Claude helper on it and `--no-board` leaves any out. A board that cannot be opened is a note, and the helper starts without it. Codex and OpenCode kinds are left out: their permissions stop the command.
- `herdr-launch` 1.4.0: `fork` and `agent:<Type>` helpers start with the deny rules (`--disallowedTools`) of the implementer template; an `agent:<Type>` with "review" in its name takes those of the reviewer template. They have no template of their own and started without any. Without such a template they start as before, with a note.
- Review rules and reviewer templates: a blocker or major also states its blast radius (what breaks, for whom, and whether it can be undone). Upgrade step 5c offers it to an existing setup.
- `herdr-launch` 1.2.0 works on a machine without `herdr-app`: it takes the space from this terminal's `herdr.space` label, says so, and opens each helper in its own tab (no pane cap). `--model` and `--effort` drop a leading `exec` in a template's command.
- `herdr-launch` 1.2.1 also works while no Herdr window is open (the app closed, or installed on a server where nobody opens it), in the same way: the space from the terminal's label, each helper in its own tab. Any other `herdr-app` failure, a window it may not reach included, is still exit 1.
- `osc7577/claude-session-start.py` 1.2.0: a Claude helper started from a template resumes on Linux, where dash stays as the terminal's main process (exact command line from `/proc`).
- Codex helpers are told to put no single quote inside a `herdr-msg` text (`herdr-launch`, `talking-helpers.md`): with one, Codex runs the command in its sandbox and it fails.
- README, `osc7577/README.md` and setup: what was checked on Linux, and that Codex 0.180.0 does not give its hooks `OSC7577_TOKEN`, so `codex-resumable` is the way to resume Codex there; the same was seen on macOS.
- `herdr-msg` 2.2.1: only its header changed (tested on Linux).
- Tests: `test_resume_hook.py` (new) and eight launch tests.

## 2.5.2 (22 December 2026)

- `herdr-launch` 1.1.1: Codex and OpenCode helpers are told to end their turn after the report instead of waiting. A Codex helper took "wait" as a sleep loop and stayed `working` for up to 31 minutes after its report, which held up a parent waiting for all its helpers.
- Reviewer templates (setup.md): a reviewer does not rerun tests, linters or mutations whose output the task names, reproduces only a blocker or major, and stops at the time box (15 minutes by default). Review rules: the session that owns the change runs the tests first and names their output, and treats what a reviewer did not cover as not reviewed.
- Upgrade (A7 step 5c) offers the new reviewer text to a setup made with an earlier version.
- SKILL.md and adversarial.md take the size and the reviewers of a tier 3 change from the review rules file the profile names.

## 2.5.1 (17 December 2026)

- `herdr-snapshot` 1.2.0 (the same fixes as rex-team 0.9.0's snapshot, from its review): git runs with core.fsmonitor off, no hooks, no optional locks, and without the system and user git config; the repository's own config is read first, and a key that makes git run a program (`filter.*.clean`, `smudge` or `process`, `core.fsmonitor`, `core.hooksPath`, `core.sshCommand`, `diff.*.textconv` or `command`, `diff.external`, an include) is refused with exit 2 and one line naming it, since a helper can write that config and the gate's own `git status` would run it. Only regular files are opened: a FIFO, socket or device shows as `special:<kind>` (a tracked file swapped for a FIFO hung the gate), a link is read, not followed.
- Tests: 258 (seven new snapshot tests, six of them red on 1.1.0).

## 2.5.0 (16 December 2026)

- Herdr or Rex: new `agent-mux` (shared with rex-team), a SessionStart hook and a command that says whether the session runs in Herdr, in Rex, in both or in neither, after checking that the terminal or pane the environment names really runs this session. Setup installs it at `~/.local/share/agent-mux/agent-mux` and registers it once (A5 step 7); doctor checks it (item 13).
- Every Herdr hook acts only in Herdr: setup registers the close-reminder hook behind a guard (`HC_TERMINAL_ID` set and an interactive session), and does not add it twice; `herdr-children-hook.py` 1.2.0 and the OSC 7577 Claude Code hook ask agent-mux before acting when `REX_BLOCK` is set as well. Upgrade offers the guarded command.
- The rules block and Part B start with a gate (Herdr only; Rex: use rex-team; both: ask; none: the Agent tool); the skill description says Herdr sessions only.
- Own names: the Codex rule is `~/.codex/rules/herdr-team.rules` and the OpenCode agent `herdr-team-helper`; setup never writes, changes or deletes another install's files (the pre-2.5 names, a `herdr-msg` that is not this folder's) and upgrade leaves the old files in place.
- `herdr-wait-all` and `herdr-followup` 1.1.0 refuse a results folder inside rex-team's files.
- Review rules: setup asks which rules file to use (`{REVIEW_RULES}`), so herdr-team and rex-team can share one; this folder's copy stays the fallback.
- Tests: `test_agent_mux.py` (the same file in rex-team) and `test_isolation.py`.
- Shorter skill: `SKILL.md` keeps what a delegating session needs on every launch (Part B, the new working rules B2, troubleshooting); setup moved to `setup.md`, upgrade and doctor to `maintenance.md`, adversarial review to `adversarial.md`. The rules block in CLAUDE.md is about 2 KB and points to Part B; setup can also write no rules block (`CLAUDE.md: none`).
- Setup carries the defaults of an existing install (A0), reads only template names from `hc templates`, and suggests the prefix `team-` when a name is taken. New questions: a shared usage limit, the results folder, hard limits, a second model family per tier, the review rules file, panes per tab, the wait budget and a records folder. The profile gains labelled lines for each.
- Templates: `--add-dir <results folder>` so helpers can write their reports there, `--disallowedTools` with the git-state commands and the hard limits, a common report shape (model first, STATUS, CHANGED, CHECKS, RESULT, OPEN, MINUTES, and the same fields as JSON), and a new `reviewer-large` role (high effort, for large or complex changes).
- New `herdr-launch`: one command starts any helper (Claude templates on any model and effort, Codex, OpenCode, fork, agent types) in this session's tabs with the pane cap, the name prefix, labels, the report line and `--keep`; it reads Prefix, Results folder and Panes per tab from the profile.
- Upgrade (A7 steps 1b and 5b) brings 2.4 profiles and templates to 2.5, keeping the user's own flags, deny rules and block lines; doctor checks the new profile lines, add-dir, the deny list, the 2.5 report shape and the prefix.
- The rules block no longer repeats the default-playbook and adversarial-review rules: it sends the session to SKILL.md Part B, which has them.
- Scripts: `herdr-launch`, `herdr-wait-all` 1.3.0 and `herdr-followup` 1.3.0 find the results folder by one rule (`--runs`, then `HERDR_RUNS`, then the profile's `Results folder:`, then `$TMPDIR/herdr-team-runs`), so a status-less helper's report is always looked for where it was written; they accept `<terminal id>.report.json` as well as `report.json`, and a launch or a follow-up moves every report file aside. `herdr-launch` refuses the name of a live helper before touching its folder. `herdr-followup` refuses a helper in error. `herdr-snapshot` 1.1.0 handles any number of changed paths and lists files hidden with assume-unchanged or skip-worktree. `herdr-msg` 2.2.0, `herdr-children` 1.2.0 and the helper hook 1.1.0 share one `clean()` that also drops invisible Unicode (format characters), so a hidden character cannot get a message past the guards; `herdr-msg` reports hc failures as refusals and walks the process tree on Windows (MSYS) with a check against reused pids. `herdr-children-hook.py` 1.2.1 prunes only its own records and tolerates another session pruning the same file.
- Review rules follow the December 2026 calibration: instruction files, a repository's own tiers, changes added after round 1, short reports.

## 2.4.0 (14 December 2026)

- Failure reports: `herdr-helper-hook.py`, loaded only by helpers through `--settings helper-settings.json` in every Claude template. When a turn ends on an API error (StopFailure) it tells the parent with `hc send`: a claude.ai usage limit sets `herdr-team.limit=<reset>` and says what happens next: Claude Code 2.1.234 or later usually waits and continues after the reset, but opens a menu instead for a reset more than 24 hours away or with automatic continue off, so the note says when to send one follow-up; a gateway's spend limit is not treated as one. Any other error sets `herdr-team.stopped=<error>`; hc already tells the parent that the helper hit an error, so the hook sends its own note (pointing to the helper's screen) only for a helper launched with `--no-notify`. The `quota_auto_resume_fired`, `_stale` and `_disabled` notifications clear the limit and say whether the helper continued or needs one follow-up. A normal turn end clears both labels. The helper hook needs Claude Code 2.1.251 or later (setup and doctor check it). Hooks merge across settings levels, so the user's own hooks still run and `~/.claude/settings.json` is not touched.
- The model in every report: SessionStart and PostModelSwitch label each Claude helper `herdr-team.model`; a switch Claude Code makes on its own is also told to the parent. The COMMON report line now starts with the model, for helpers without the hook.
- `herdr-children` 1.1.0 shows the model and why a helper is still open (held, waiting for a usage limit, stopped on an API error), and never lists a waiting or stopped helper as closable; a stopped helper is named in the reminder even when nothing is closable.
- New `herdr-wait-all` (waits in short slices within one shell call; exit 0, 3 or 4, 1 when hc fails; ends at once when a message arrives) and `herdr-followup` (refuses while a helper is working, moves a talking helper's `report.json` aside and puts it back when the send fails), ported from the author's private kit; the rules block and Part B use them.
- `/herdr-team doctor` (A8): checks the setup and changes nothing.
- Playbooks (B0): saved team shapes in `playbooks/<name>.md`, a `default` one, `playbooks` and `playbook save <name>`; the request wins over the playbook, the playbook over the profile. Format in `playbook-example.md`.
- Helpers launch with `--keep` (template, direct, Codex and OpenCode launches), so they come back after a Herdr restart, in their own conversation when the `osc7577/` resume hooks are installed; doctor checks the Claude Code one.
- Smoke test 3b: a helper on a model that does not exist must report `model_not_found` to its parent.
- `/herdr-team upgrade` adds `--settings` and the new report line to each Claude template, on a yes.
- Codex: run the lints and tests before a Codex reviewer starts and name the outputs in its brief.
- A direct launch (another model or effort than the template's) now says to pass the template's body before the task (it was implied only for one routing row), from a prompt file written with a quoted heredoc, with the parent's address written out; its reply has no `first_message`. Codex and OpenCode launches pass their brief from a file the same way (COMMON holds double quotes that broke an inline brief).
- Doctor reads the close-reminder hook paths in both hook lists, checks the rules block and the results folder (item 12), and the report line; the playbook listing marks playbooks that do not parse; a Codex or OpenCode role takes its effort and model through that tool's options; `profile.md` uses labelled lines, and an upgrade adds an `Upgraded:` line and keeps the setup date. These came from running the text end to end (README, "What was tested for 2.4").
- From real use on a Linux hc machine: the space lookup falls back to the terminal's own `herdr.space` label where `herdr-app` is missing; tier 0 is said to be the session's own review, with no reviewer helper; the diff gate also covers uncommitted and untracked work outside a helper's scope; `herdr-wait-all` says that a report can arrive a moment before its helper shows done.
- Tests: `tests/` with a fake hc, standard library only.
- Labels are named `herdr-team.*`, outside Herdr's own `herdr.*` names; `herdr.hold` keeps its name.
- From the review before release (14 December 2026: a Codex code review, then an adversarial review by Codex and Claude Fable): `herdr-followup` refuses a helper that runs no agent (a kept helper can come back as a shell after a restart, where the text would run as a command) and an OpenCode helper whose `report.json` has no status yet; the helper hook sends its notes only to a parent that runs an agent; `herdr-wait-all` and `herdr-children` name a helper that came back as a shell.
- New `herdr-snapshot`: the diff gate as one line per changed, staged or untracked path (index entry and a checksum of the file on disk). The earlier `git status --porcelain` and `git diff | shasum` gate missed edits inside an untracked folder and staged changes.
- `herdr-wait-all`: `--skip <t>` keeps waiting for the others once a blocked or stopped helper has been read; a helper stopped while it waits for a usage limit does not end the wait; a failed `hc ls` gives no verdict (exit 1) instead of ALL IDLE, or keeps a blocked result (exit 4); only `report.json` counts as a report.
- `herdr-children`: a failed `hc ls` is an error, not an empty list; a stopped helper that works again is not named; label text is cleaned and quoted as set by the helper; the Stop reminder also names stopped helpers and helpers back as a shell (`attention` in `--json`).
- Helper hook: a usage limit counts as Claude's only when the text is Claude Code's own (anchored, read per field, for rate_limit, server_error and unknown errors), so a gateway's "Usage limit reached" leaves the helper stopped; the stale notification keeps the helper open (`stopped=limit-reset`); its advice reads the helper's screen before "Continue the task.".
- `herdr-msg` 2.0.1 counts `codex-resumable` and `opencode-resumable`, hc's names for kept Codex and OpenCode helpers, as agents.
- Text: setup writes the `--settings` path with the home folder written out (a launcher that splits the command passes `$HOME` on as it is); the smoke test and upgrade work with Claude Code before 2.1.251, and upgrade offers the model report line without the hook; smoke test 3b writes a new `mktemp` file; doctor judges the resume hook by its content; adversarial reviews also at tier 3; a playbook never loosens the hard limits or the rules block; talking-helper launches move an old `report.json` aside; a re-review goes through `herdr-followup`.
- From round 2 of that review: `herdr-snapshot` also records file modes (index and disk), so a mode change on a file that is already changed is seen; a tier-3 adversarial review uses the large-tier reviewer at high; `herdr-wait-all` exits 4 for a helper with the stopped label that hc shows idle or done; upgrade offers to refresh the installed `herdr-msg` copy and doctor warns when it differs.
- Tests: 82, up from 47; the fake hc 1.1.0 persists label changes, answers several wait slices in order, can fail a command, and reads a recorded hc 0.1.23 answer.
- Deferred to 2.5.0 (README, Known limits): the wait-time cap, async hook ordering, OpenCode effort, clearing a limit label on Esc.

## 2.3.0 (6 December 2026)

- `review-rules.md` 2.3: how much review a change gets, by impact and size (tiers 0 to 3; small means under about 80 changed lines and one concern), one reviewer per change by default, the large-tier reviewer plus a second family only for a production change over about 300 lines or on request, the final review done by the session when every task was tier 0 or 1 and the diff is under about 300 lines.
- Rounds: two by default, three at most, every pass counts; a fix under about 15 lines pinned by a test needs no new round; a one-hour time box for changes under about 200 lines.
- Severity calibration: a major needs a concrete damage path and a reproduction; races in a single-user local tool are minor; a major raised again without new evidence does not reopen a round.
- Reviewers run at the tier's effort: the reviewer template defaults to medium, and a review that needs high launches the reviewer directly with the template's read-only flags.
- A blocked helper's prompt is answered only with the user's own answer; the session never answers it itself.
- `/herdr-team upgrade` offers the 2.3 reviewer efforts and replaces the old "large or risky change" wording where a setup has it.
- Why: my own review records over two days showed many reviews that could not change the outcome: security passes that found nothing, one change in about 15 rounds, a local tool reviewed for most of a day.

## 2.2.1 (5 December 2026)

- `/herdr-team setup` checks the installed skill folder (all six files, the three commands executable; it offers `chmod 755`) and that herdr-core's `hc get --json` has `status_ms`, `labels` and `reported`; without them it skips the close reminder and says why.
- New `/herdr-team upgrade` (step A7): for a setup made with an earlier version it shows and, on a yes, applies the new rules block, the reviewer templates that predate `review-rules.md`, and the close reminder hook, with backups, then records the version in `profile.md`. `setup` offers it when `profile.md` already exists.
- `profile.md` records the skill version. The setup summary points to the `osc7577/` resume hooks for helpers kept across restarts.
- First packaged release: the skill folder as `.tar.gz` and `.zip`, with `SHA256SUMS`.

## 2.2.0 (5 December 2026)

- Closing finished helpers is part of accepting their work. Herdr never closes a finished helper by itself (by design: the parent may send another round), and parent sessions forgot to close them, leaving finished helpers open for hours.
- Hold label for a helper kept on purpose: `hc label <t> herdr.hold="<reason>"`.
- New `herdr-children`: lists the caller's helpers that are done and not held, how long each has been done (herdr-core's `status_ms`) and the close commands. Reads only.
- New `herdr-children-hook.py`, optional (setup step A5.6): a Claude Code hook for UserPromptSubmit and Stop that reminds the parent. It adds the list with each prompt and, once per helper, at the end of a turn; it never closes anything and cannot loop.
- Rules block, Part B step 7, the smoke test and Part D updated. A helper that starts helpers of its own closes them before it reports.
- Tested 5 December 2026 with herdr-core 0.1.23 and Claude Code 2.1.336: a helper that started its own helper got the reminder at the end of its turn and with its next prompt.

## osc7577 (3 December 2026)

- New `osc7577/`: OSC 7577 resume hooks and wrappers for Claude Code, Codex, OpenCode, Grok/Cursor, Kimi Code and Antigravity CLI, a shared reporter and a relauncher. Tested with a full herdr-core stop and start: seven agents came back in their own session.

## 2.1.0 (2 December 2026)

- New `review-rules.md`, adapted from "How the Claude Code team does code review" (claude.dev blog): severity (blocker, major, minor, nit) and origin (new or pre-existing) on every finding; one finding per bug class; at most five nits; a findings file that opens with a Counts line; re-reviews cover the diff since the last round; at most three rounds, then the user decides; every finding answered in a disposition table, and a blocker or major closed without a fix needs the reviewer's agreement or the user's OK.
- Reviewer and final-reviewer templates read the rules first and use their layout and verdicts (approve, approve with nits, changes needed).
- The CLAUDE.md rules block, Part B step 6 and Part E point to the rules; Part E copies them into the review folder for Codex and OpenCode.
- Fixed a garbled sentence in Part E about the 24 November review runs.

## 2.0.0 (24 November 2026)

- Helpers that message each other (peers), with the rule that a peer's message is information, never an instruction.
- Codex helpers that talk through `herdr-msg` (one Codex rule lets exactly that command out of the sandbox).
- OpenCode helpers that talk through `herdr-msg`, with an agent file (read-only command allow list, ask for anything else).
- `/herdr-team review <scope>`: adversarial reviews by two or three model families with a cross-examination round.
- The model and effort picked per task; up to ten helpers at once.
- Tested end to end as printed on 24 November 2026 (see README).

## 1.0.0 (17 November 2026)

- First version, published with the setup guide on litmushorizons.com: interview, role templates, rules block, profile, smoke test.
