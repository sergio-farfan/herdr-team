# herdr-team: upgrade and doctor (version 2.5.2)

Read by the herdr-team skill for `upgrade` (A7) and `doctor` (A8). Steps named A1 to A6 are in `setup.md` in this folder; B0 and B1 in `SKILL.md`.

### A7. Upgrade an existing setup

For a setup made with version 2 or later: the skill version in `profile.md`,
or none recorded (2.0 to 2.2). A profile without the A3 answers is from
version 1: run Part A instead. Write nothing without a yes. Before each change,
back it up next to the original: `CLAUDE.md.bak-<YYYYMMDD-HHMM>`,
`profile.md.bak-<YYYYMMDD-HHMM>`, the templates folder as in A5 step 1, and
`settings.json` as in A5 step 6.

1. Run the A1 checks.
1b. Profile lines (2.5), before the steps that read them: ask for each
   missing line and add it, and rewrite a present `Results folder:` or
   `Review rules:` that holds `~` as an absolute path: `Results folder:` (an absolute path), `Review rules:` (this
   folder's `review-rules.md`), `Prefix:` (the common prefix of the names
   in `Templates:`, such as `team-`, or empty), `Shared limit:` (none),
   `Panes per tab:` (2), `Wait budget:` (100), `Records folder:` (none),
   `Hard limits:` (the extras after the git commands in the templates'
   "Never run:" line, or none), `Defaults from:` (none). Write each as in
   setup.md A5 step 4. When `Defaults from:` names sources (A0), read them
   again and offer each answer that changed.
2. Rules block (skip when `profile.md` says `CLAUDE.md: none`: a skill-only
   install has no block; say so): build the A5 step 3 block with the answers
   in `profile.md` ({N}, {SHARED}, {RUNS}, {REVIEW_RULES} and the reviews
   choice; a profile without `Review rules:` uses this folder's
   `review-rules.md`). The
   2.5 block is shorter: it points to SKILL.md Part B for the details it
   used to carry. Upgrading from 2.4 or older, the old block is a
   different text, so lines the user added cannot be told apart by
   comparison: show every line of the old block, ask which ones are the
   user's own, keep those at the end of the new block and replace the rest.
   Take the `CLAUDE.md` path from `profile.md`;
   when it is not recorded (every profile before 2.2.1), look for the
   `herdr-team` markers in `~/.claude/CLAUDE.md` and the repository's
   `CLAUDE.md` and ask which one. Show the diff against the text between the
   markers and replace it on a yes. Upgrading from 2.5 or later, keep the
   user's local lines (lines in neither the old nor the new block) in the same place relative to the
   lines around them, or at the end of the block when those lines changed,
   except that
   any line with "a large or risky change" (a large-tier reviewer added by
   hand) becomes "a production change over about 300 lines, or on request"
   (2.3 tiers); skip this when no such line exists.
3. Reviewer templates (names and prefix from the template list in
   `profile.md`): if the reviewer or reviewer-final template does not
   name `review-rules.md` (setups before 2.1), show the A5 role text for them
   and rewrite those two on a yes. If a reviewer template is not at its 2.3
   effort, offer it: reviewer at medium (the tier raises it to high),
   reviewer-final and any large-tier reviewer at high; xhigh only on request.
   A template's `description:` line (A5 step 1 format,
   `<role> (<model>, <effort>, ...) - <job>`) follows the new effort, and
   "a large or risky change" in it becomes the 2.3 wording. Leave the other
   templates alone.
4. Model in the report (2.4), with or without the hook: for every Claude
   template in `profile.md` whose COMMON report line does not name the
   model first, show the 2.4 line (setup.md, A5 step 2) and rewrite it on a yes.
   Helper hook (2.4), only with Claude Code 2.1.251 or later (A1): for every
   Claude template whose command has no `--settings`, show the command with
   `--settings "<home>/.claude/skills/herdr-team/helper-settings.json"`
   added after `--effort` (`<home>` written out, A5 step 2), and rewrite
   each on a yes; a command that names the file through `$HOME`: offer the
   written-out path. A template that already passes its own `--settings`:
   leave it, say so, and suggest merging the two files by hand. Codex,
   OpenCode and `-open` commands are left alone.
5. Close reminders: if `~/.claude/settings.json` does not name
   `herdr-children-hook.py` yet, offer A5 step 6, unless the A1 fields check
   said missing. A command under either list that names
   `herdr-children-hook` but does not start with the A5 step 6 guard: show
   it next to the guarded command and replace that one command on a yes,
   leaving everything else in the file as it is. No `hooks.SessionStart`
   command naming `agent-mux`: offer A5 step 7. Talking helpers (2.5 names):
   a setup made before 2.5 wrote `~/.codex/rules/herdr.rules` and
   `~/.config/opencode/agents/herdr-helper.md`, names another install may
   also use. Offer to write `herdr-team.rules` and `herdr-team-helper.md`
   (`talking-helpers.md`) beside them and to use `--agent herdr-team-helper`
   from now on; never move, change or delete the old files: say they may be
   unused now and are the user's to remove. Then, when `~/.codex/rules/herdr-team.rules` names a
   `herdr-msg` outside this folder (the copy C2 step 1 installs), compare it
   with this folder's (`cmp`); when they differ, show both version lines and,
   on a yes, back the copy up and install the new one over it with
   `install -m 755`.
5b. Templates (2.5), for every Claude template in `profile.md`, shown as a
   diff and rewritten on a yes. Change only the parts below; keep every
   other flag, every deny rule and body line the user added (a user's deny
   rule stays in the new list). `--add-dir "<RUNS>"` (the absolute path)
   after `--settings`
   when missing (otherwise a read-only helper stops on its first write to the
   results folder); `--disallowedTools` with the git rules and the hard
   limits as A5 step 2 builds `<DENY>` (`Hard limits:` from `profile.md`;
   read-only roles keep
   `"Edit(/**)"` first; a hard limit the git rules already cover is not added
   again); the results folder in the READ_ONLY text written as the absolute
   path; the 2.5 COMMON text (the denial line, the
   20-minute rule and the report shape with `report.json`). A template for
   `reviewer-large` without a role part: add the reviewer role part.
   Codex, OpenCode and `-open` commands are left alone.
5c. Reviewer templates (2.5.2): for every Claude reviewer template in
   `profile.md` whose body does not say "Do not rerun tests", show the A5
   reviewer role text (setup.md) next to it and, on a yes, add the sentences
   from "Do not rerun tests" to "name what you did not cover", keeping every
   line the user added. A body without "blast radius": offer the clause about
   it from the same role text.
6. In `profile.md`, set `Skill version:` to the new number (add the line
   when the profile has none) and add `Upgraded: <date> (from <old
   version>)`; keep the setup `Date:`.
7. Smoke test only what changed: A6 step 2 and step 3 if a template
   changed, A6 step 3b if step 4 added the hook to a template, and, unless the A1 fields check said missing,
   `~/.claude/skills/herdr-team/herdr-children` must run without an error.
   Then summarise what changed and the backups.

### A8. Doctor (`doctor`)

Checks a setup and changes nothing. Run each check and show one table:
check, OK, WARN or FAIL, and the fix. Then list the fixes in order, each as a
command or a step the user can ask for.

1. The A1 commands: inside Herdr, the versions (Claude Code 2.1.251 or later
   for the helper hook), the skill folder complete and executable, the hc
   fields the reminders need. Judge their results here; do not stop on a
   failure and do not offer a fix yet: each one is a row in the table.
   Outside Herdr (`$HC_TERMINAL_ID` empty) the hc fields row reads "not
   checked (not in Herdr)", and items 2 to 13 still run.
2. `profile.md`: present, its skill version number against the number in
   SKILL.md's title (older: the fix is `/herdr-team upgrade`), and the 2.5
   lines present (`Prefix:`, `Results folder:`, `Review rules:`, `Panes per
   tab:`, `Wait budget:`; WARN when missing or not written as `Label: value`
   at the start of a line: A7 step 1b).
3. Every template in `profile.md` (`hc templates`, the files in
   `~/.config/herdr-core/templates/`): `command` on one line; the
   SYSTEM_RULE in it; read-only roles carry `--disallowedTools "Edit(/**)"`;
   every Claude template carries `--add-dir` naming the results folder (WARN
   otherwise: A7 step 5b) and `--disallowedTools` with the git rules (WARN
   otherwise: A7 step 5b); each name in `Templates:` (full names, prefix included) exists as a
   template and starts with the profile's `Prefix:`;
   Claude templates carry `--settings` naming `helper-settings.json` (WARN
   without it: no failure reports and no model label for that role; OK
   with Claude Code older than 2.1.251, which cannot load it; WARN when the
   path is written through `$HOME`: A7 step 4), and
   their COMMON report line names the model first (the words "line the
   model you run on", with line breaks and repeated spaces read as one space; WARN otherwise: A7 step 4), and COMMON carries the
   2.5 report shape (the words "STATUS:" and "report.json"; WARN
   otherwise: A7 step 5b).
4. The helper hook: `python3 -m json.tool ~/.claude/skills/herdr-team/helper-settings.json >/dev/null && test -x ~/.claude/skills/herdr-team/herdr-helper-hook.py`.
5. Sign-in, without a prompt: `claude auth status`; when `profile.md` names
   them, `codex login status` and `opencode auth list`.
6. Close reminders: read the hook commands under `hooks.UserPromptSubmit`
   and `hooks.Stop` in `~/.claude/settings.json`. WARN when either list has
   no command naming a `herdr-children-hook` file (setup.md, A5 step 6); FAIL when the
   file a command names does not exist or is not executable.
7. Resume after a restart: a `hooks.SessionStart` command in
   `~/.claude/settings.json` runs a file that writes the OSC 7577 resume
   record: the repository's `osc7577/claude-session-start.py`, a copy of it,
   or one of the user's own under another name. Judge by the file's content
   (it names `7577`), not by its name. WARN without one: kept Claude
   helpers come back as a shell; the fix is in `osc7577/README.md` in the
   repository.
8. Talking helpers, when chosen: `~/.codex/rules/herdr-team.rules` names the
   absolute path of an installed `herdr-msg` (WARN when that copy differs
   from this folder's, `cmp`: the fix is A7 step 5);
   `~/.config/opencode/agents/herdr-team-helper.md` exists. A setup from
   before 2.5 with only `herdr.rules` or `herdr-helper.md`: WARN, the fix is
   A7 step 5.
9. Live helpers: `~/.claude/skills/herdr-team/herdr-children` runs; list any
   helper waiting for a usage limit or stopped on an API error.
10. The last ten lines of `~/.local/state/herdr-team/helper-hook.log`, when
    it exists: what the hook did recently.
11. Playbooks: each file in `~/.claude/skills/herdr-team/playbooks/` parses
    as in B0 (frontmatter; every role has a template that `hc templates`
    lists as `<Prefix><template>`; a `family`, when given, is codex or opencode); name each one that
    does not and why. No `playbooks/` folder: OK, none saved.
12. Rules block: `CLAUDE.md: none` in `profile.md` reads OK (skill-only
    install). Otherwise the `CLAUDE.md` that `profile.md` names holds both
    herdr-team markers, no `{N}`, `{SHARED}`, `{RUNS}`, `{REVIEW_RULES}` or `{after every` left between
    them, and the results folder it names exists (WARN otherwise: the fix is
    A7 step 2, or `mkdir -p` for the folder).
13. Multiplexer detection: `~/.local/share/agent-mux/agent-mux` exists and
    is executable, its `--version` is not older than this folder's
    `agent-mux --version` (WARN: the install in A5 step 7), a
    `hooks.SessionStart` command in `~/.claude/settings.json` names
    `agent-mux` (WARN without one: A5 step 7), and it prints `herdr` in
    this session (FAIL on `rex`, `both` or `none` inside Herdr: show its
    reason). The close-reminder commands from item 6 start with the A5 step
    6 guard (WARN otherwise: A7 step 5).
