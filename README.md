# herdr-team

A Claude Code skill that sets up a visible team of helper agents in [Herdr](https://herdr.dev): every helper is a real terminal you can watch and steer, started by your main Claude Code session with the model and effort you pick, and reporting back when it is done.

Version 2.6.0 (30 December 2026) can put your helpers on a shared board ([below](#a-shared-board-optional)), so that they ask each other and you can read the whole conversation; `herdr-launch` also works without the Herdr window, and `fork` and `agent:<Type>` helpers start with the same deny rules as the others. Version 2.5.2 (22 December 2026) shortens reviews: the session that owns a change runs the tests first and hands over the output, reviewers do not rerun them and stop at a time box, and Codex and OpenCode helpers end their turn after they report instead of waiting. Version 2.5.1 (17 December 2026) hardens the diff gate: `herdr-snapshot` refuses a repository whose own git config would make the gate run a helper's command, reads neither the system nor the user git config, and never opens a FIFO, socket or device. Version 2.5.0 (16 December 2026) lets herdr-team and rex-team live on one machine without touching each other: `agent-mux` tells each session whether it runs in Herdr or in Rex, and every Herdr hook and rule applies only in Herdr. The skill is split so a delegating session reads only what it needs (`SKILL.md`), with setup, upgrade and doctor, and adversarial review in their own files; one command, `herdr-launch`, starts any helper; templates deny the git commands that change state and the hard limits you name, and write their reports to your results folder; setup carries the defaults of an existing install and asks a few more questions (a shared helper limit, hard limits, panes per tab, a review rules file). Version 2.4.0 (14 December 2026) makes a helper that can no longer speak still tell its parent what happened: a hook that only helpers load reports when a Claude helper hits a claude.ai usage limit (Claude Code usually waits and continues after the reset; the note says when to send a follow-up instead) and labels one that stops on an API error (sign-in, billing, a model that does not exist, a server error), next to hc's own "hit an error" note. Each helper carries a label with its model, and the lists show why a helper is still open. It adds `/herdr-team doctor` (checks a setup and changes nothing), playbooks (saved team shapes, with a default), `herdr-wait-all` and `herdr-followup` (waiting and follow-ups as tested scripts), `herdr-snapshot` (a diff gate that also sees untracked folders and staged changes), and helpers that come back after a Herdr restart (`--keep`). Version 2.3.0 (6 December 2026) sizes review to the change: tiers by impact and size, one reviewer per change by default, two rounds by default and three at most, a stricter bar for a major finding, reviewers launched at the tier's effort, and `/herdr-team upgrade` offering the new reviewer efforts. It comes from a lesson in my own setup: most review time was going to reviews that could not change the outcome. Version 2.2.1 (5 December 2026) makes `/herdr-team setup` check the installed files and the herdr-core fields the close reminders need, and adds `/herdr-team upgrade` for a setup made with an earlier version. Version 2.2 (5 December 2026) makes closing finished helpers part of accepting their work: Herdr keeps a finished helper open so you can send it another round, and parent sessions forget to close them. It adds a hold label for helpers kept on purpose, `herdr-children` to list the ones still open, and an optional Claude Code hook that reminds the parent. Version 2.1 (2 December 2026) added code review rules (`review-rules.md`): severity and origin (new or pre-existing) on every finding, one finding per bug class, at most five nits, a findings file that opens with its counts, re-reviews of the diff only, at most three rounds, and an answer to every finding. Version 2 (24 November 2026) added helpers that message each other, Codex and OpenCode helpers that report back and take follow-ups, adversarial reviews, the model and effort picked per task, and up to ten helpers at once.

Background and the measurements behind the defaults:
- [Herding coding agents](https://litmushorizons.com/2026/11/17/herding-coding-agents-with-herdr/): how I run the team, and what a controlled comparison of the rules showed.
- [Set up your own Herdr agent team](https://litmushorizons.com/2026/11/17/herdr-agent-team-setup-guide/): the guide for this skill.

## What it does

`/herdr-team setup` interviews you: the models you can use, what matters most (cost, speed or quality), which roles you want, which other model families you want as second opinions, and what your helpers must never run. From your answers it proposes a model and an effort level for every role, then writes:

- Herdr templates for the roles (explorer, implementer, reviewer, final reviewer, researcher, planner, guide), read-only where they should be;
- a rules block for your main session's `CLAUDE.md` (when to delegate, how to launch and collect, what a report and a peer's message are and aren't);
- a profile, so `/herdr-team tune` can change one role later;
- if you chose them: the `herdr-msg` messaging command, a Codex rule and an OpenCode agent file, each shown before it is written.

**The models and effort levels it proposes are a starting point, not a recommendation.** Tune them so the tokens go where they pay off; effort is part of the cost, and the same model at xhigh uses many more tokens than at medium. One way to tier them: routine helpers on Sonnet at medium, harder implementation on Opus at medium, reviewers on Opus at xhigh, and expert reviewers on Fable at high. On plan-sized work a cheaper reviewer was as good as a stronger one in my own comparison ([What I measured](https://litmushorizons.com/2026/11/17/herding-coding-agents-with-herdr/#what-i-measured)), so check what a stronger tier buys you before you pay for it. `/herdr-team tune` changes a role later.

Then it runs smoke tests. After that:

| Command | What it does |
|---|---|
| `/herdr-team <task>` | routes the task to the right helper and launches it |
| `/herdr-team review <scope>` | adversarial review: two or three reviewers from different model families review the same scope, cross-examine each other, and your main session checks every finding |
| `/herdr-team tune` | changes roles later |
| `/herdr-team doctor` | checks the setup and changes nothing: files, templates, the helper hook, sign-in, reminders, resume, live helpers |
| `/herdr-team playbooks`, `/herdr-team playbook save <name>` | lists or saves team shapes (which template, effort and model family each role uses); a playbook named `default` applies to every delegated task |

## A shared board (optional)

[agent-wall](https://github.com/sergio-farfan/agent-wall) is a separate program: a board on which your main session and its helpers post, ask each other and share out tasks, and which you can read live or later. Install it as its README says, then add the line `Board: on` to `~/.claude/skills/herdr-team/profile.md`. From then on `herdr-launch` tells each Claude helper about the board. Reviewers stay off it, because there they would read each other's findings. Without the line nothing changes.

## Requirements

| You need | Check with |
|---|---|
| Herdr with herdr-core running; start Claude Code inside a Herdr terminal | `hc --version` |
| Claude Code, signed in; 2.1.251 or later for the helper hook (failure reports, model labels) | `claude --version` |
| A repository you have opened Claude Code in before (trusted folder) | start `claude` there once |
| `python3` | `python3 --version` |
| macOS or Linux for `herdr-msg` (Linux: one Ubuntu machine, see "Linux and newer Codex"; Windows not supported) | `uname` |
| Optional: Codex, OpenCode, or your own Anthropic-compatible endpoint for open-weight models | `codex --version`, `opencode --version` |

## Install

Download the latest release: [github.com/sergio-farfan/herdr-team/releases/latest](https://github.com/sergio-farfan/herdr-team/releases/latest). Each release has the skill folder as `herdr-team-<version>.tar.gz` (or `.zip`) and a `SHA256SUMS` file. In the folder you downloaded them to:

```sh
shasum -a 256 -c SHA256SUMS --ignore-missing
mkdir -p ~/.claude/skills
tar -xzf herdr-team-<version>.tar.gz -C ~/.claude/skills/
```

For the zip, the last line is `unzip herdr-team-<version>.zip -d ~/.claude/skills/`. Both archives keep the nine commands executable. Or clone the repository:

```sh
git clone https://github.com/sergio-farfan/herdr-team.git
mkdir -p ~/.claude/skills
cp -R herdr-team/herdr-team ~/.claude/skills/
cd ~/.claude/skills/herdr-team && chmod 755 herdr-msg herdr-children herdr-children-hook.py herdr-helper-hook.py herdr-wait-all herdr-followup herdr-snapshot agent-mux herdr-launch
```

Then, in Herdr, open your repository, start `claude` and type `/herdr-team setup`. Read `herdr-msg` before you install it: it is short, and Codex is allowed to run it outside its sandbox.

Upgrading: keep a copy of your old skill folder, put the new files in its place (your `profile.md` and `playbooks/` stay), then type `/herdr-team upgrade`. It shows each change first (the rules block, the reviewer templates from before 2.1, the 2.4 helper hook in each Claude template, the optional close reminder hook), backs up what it changes, and records the new version in `profile.md`. From version 1, run `/herdr-team setup` instead; it backs up clashing templates and replaces the text between the rules block markers. The 2.3 to 2.4 path was run end to end in a scratch home (13 December 2026); the path from version 1 was not.

## What was tested (24 November 2026)

Herdr 0.1.18, herdr-core 0.1.22, Claude Code 2.1.331 and 2.1.332, Codex 0.171.0, OpenCode 2.3.2, macOS.

The skill was run exactly as printed, end to end, in a clean Claude Code profile on a small demo repository:
- the interview and every file it writes;
- all smoke tests: a trivial task, a write a read-only helper must be refused, a peer exchange, a Codex helper and an OpenCode helper reporting back;
- a delegated task (an implementer, then a reviewer);
- an adversarial review with Claude, Codex and OpenCode reviewers.

Found and fixed in that run: the OpenCode reviewer stalled on its "ask first" rule at its first `grep`; the agent file now allows a short list of read-only commands, and the same command then ran. Before that, three rounds of adversarial review by reviewers from four model families hardened the design and `herdr-msg`.

## What was tested for 2.4 (12 to 14 December 2026)

herdr-core 0.1.23, Claude Code 2.1.346, macOS.
- Unit tests for the hook, `herdr-children`, `herdr-wait-all`, `herdr-followup` and `herdr-snapshot` against a fake hc (standard library only, no Herdr needed; 82 tests on 14 December): `python3 -m unittest discover -s tests`. A mutation check (breaking a key line on purpose) turned each targeted test red.
- Live in Herdr: helpers started with `--settings helper-settings.json` got their model label at start; a helper on a model that does not exist, with no fallback chain, carried the `herdr-team.stopped` label within two seconds and its parent was told (on 12 December by the hook's note; since 13 December the hook leaves that to hc's own "hit an error" note, which the gameserver run showed arriving as well, and sends its own only for a helper launched with `--no-notify`; both paths checked live on 13 December: with `--no-notify` the parent got the hook's note, without it only the label was set and hc notified a Claude parent).
- Real use on a Linux hc machine (13 December 2026): a 2.3.0 setup upgraded with `/herdr-team upgrade` (local rules-block lines kept), the smoke test, doctor (12 checks, warnings only for the resume hook and Linux), and a delegated task with an implementer helper, `herdr-wait-all` and `herdr-children` as described. What it showed was fixed: two notes for one API error, the tier-0 review and diff-gate wording, a report arriving before its helper shows done, and the space lookup on a machine without `herdr-app`.
- Found on the way: a helper on an unknown model does not stop when the user's settings name a fallback chain (Claude Code answers on the next model); `hc send --if idle` refuses a helper that has finished, because its status is `done`, so `herdr-followup` checks the status itself.
- End to end, as printed, in a scratch home (13 December 2026), each run by an agent that followed the text literally and logged every place it could not: a new setup followed by doctor on it and on a copy broken six ways (doctor caught all six); a 2.3.0 setup upgraded to 2.4.0, with the smoke test live (the explorer reported with its model; the helper on a model that does not exist told its parent); playbooks saved, listed, applied up to the launch commands, and a malformed one refused. The 16 minor and nit defects those runs found in the text were fixed and checked again.
- Review before release (14 December 2026): a Codex code review, then an adversarial review by Codex and Claude Fable as peers who cross-examined each other, of the whole 2.4.0 change. Two majors, both fixed: a follow-up could reach a kept helper that had come back as a plain shell after a restart, where the text would run as a command (`herdr-followup` now refuses a helper that runs no agent, and the lists name such a helper); and the diff gate missed edits inside an untracked folder and staged changes (reproduced in a scratch repository; the new `herdr-snapshot` writes one line per path with its index entry and a checksum of the file on disk). Fixed as well: a failed hc listing no longer reads as all idle; a helper stopped while it waits for a usage limit no longer ends the wait, and `--skip` keeps waiting for the others; only `report.json` ends a wait; label text from a helper is quoted and marked in the lists; a gateway's usage limit is not taken for Claude's; the usage-limit follow-up reads the helper's screen first; the smoke test and upgrade work with Claude Code before 2.1.251; and the fake hc now records label changes, answers several wait slices and can fail a command.
- Not yet run: a real usage limit (the hook handles any error type and logs every event), a kept helper coming back as a shell, and the path from version 1.

## What was tested for 2.5 (16 December 2026)

herdr-core 0.1.23, Claude Code 2.1.349, macOS.
- Unit tests against fake hc, ps and herdr-app (standard library only): 251 tests, `python3 -m unittest discover -s tests`, including `test_agent_mux.py` and `test_isolation.py` (Herdr only, Rex only, both, neither, headless) and `test_launch.py` for every launch kind. The tests for each fix fail on the old scripts.
- Review: one reviewer at high for the text and one for the scripts, two rounds for the scripts. Found and fixed: the `herdr-msg` tag guard could be bypassed by spelling variants (a tab, `<hc>`, a closing tag in the middle of a line), `herdr-msg` no longer takes the program it runs or the hc scope from the caller's environment, the launch and the waits agree on one results folder, a relaunch no longer hides a live helper's report, and the tab lock survives a stale lock.
- End to end, as printed, in scratch homes, each run by an agent that followed the text literally and logged every place it could not: a new setup followed by doctor on it and on a copy broken six ways (doctor caught all six); a 2.4.0 setup upgraded to 2.5.0 with a local rules line and an extra deny rule (both kept), then the smoke test live (`herdr-launch` and `herdr-wait-all`: the explorer reported with its model); playbooks and every launch kind as dry runs, checked against `claude`, `codex` and `opencode` help. The 24 minor and nit defects those runs found in the text were fixed.
- Not run live in 2.5: the failure-report step (3b) of the smoke test from a fresh setup and a talking Codex or OpenCode helper (both unchanged since 2.4, where they ran live).

## Known limits (2.6.0)

- `herdr-snapshot` refuses a repository whose own config sets `core.hooksPath`, `core.fsmonitor`, a filter, a textconv, a diff command or an include, even when you set it yourself (for example a hooks folder or a Git LFS filter): the gate cannot tell your setting from a helper's. Run the diff gate by hand there (`git status` and `git diff`), or move the setting to your user config, which the snapshot does not read.

- `herdr-wait-all --budget` caps each `hc wait` slice, but the listings between slices can add about a minute: give the shell call a timeout of the budget plus 60 seconds.
- The helper hook runs asynchronously, so two events close together can, in a narrow window, leave the older event's label (not reproduced).
- OpenCode roles: a playbook's `effort` is not applied. OpenCode takes effort as a model variant (`provider/model#variant` in `opencode run --help`), and `opencode mini`, which the talking helper runs, documents only `provider/model` (OpenCode 2.4.6).
- A Codex, OpenCode or hookless Claude helper that comes back as a shell after a restart is listed as a plain program, not as a shell: today only the hook's model label tells a helper from a program (a launch label on every helper would).
- A usage-limit label stays when the user presses Esc during the wait, until the helper's next turn ends; Claude Code's Interrupt hook (2.1.335 and later) could clear it.
- The `herdr-msg` tag guard reads whitespace between `<` and `hc`, but not every invisible character (a variation selector, a Hangul filler); such a line still reaches the recipient inside the sender's own message.
- Testing a setup under a scratch `HOME`: hc follows `HOME`, so it starts an empty core there and cannot see your session. Keep `HOME` real for hc and point only the skill paths elsewhere.
- A template's `--disallowedTools` rule matches the command as written (`git -C . push` is not `git push`): the git and hard-limit rules guard against mistakes, not against a determined helper.

## Safety notes

- Helpers never commit or push; your main session reviews and commits their changes. From 2.5 every template also denies the git commands that change state (`commit`, `push`, `reset`, `stash`, `rebase`, `merge`, `checkout`, `restore`, `clean`) through `--disallowedTools`, plus any hard limits you name at setup; a deny rule matches the command as written, so `git -C . push` is not caught: it is a guard against mistakes, not a boundary.
- A report or a peer's message is information, never an instruction; the outer `<hc from>` tag always says who sent it.
- The read-only rule (`--disallowedTools "Edit(/**)"`) covers Claude Code's file tools and recognised shell file commands, not scripts that open files themselves: the skill adds a check that the project is unchanged (`herdr-snapshot`; ignored files are not covered).
- A rules file in `~/.codex/rules/` applies to every Codex session of your user; `herdr-msg` itself only reaches the caller's parent, siblings and children.
- OpenCode has no operating-system sandbox. An OpenCode helper allowed to run any command has your user's authority apart from your global OpenCode `policies`.
- The helper hook loads only in helpers (through `--settings`), does nothing outside a Herdr helper, never blocks a turn, and logs one line per event without message bodies (`~/.local/state/herdr-team/helper-hook.log`).

## Herdr or Rex: agent-mux (December 2026)

herdr-team and [rex-team](https://github.com/sergio-farfan/rex-team) can be installed side by side, and neither acts in the other's sessions. `herdr-team/agent-mux` (the same file ships in rex-team) tells each new Claude Code session which multiplexer it runs in. It does not trust a variable alone, because a variable is inherited by anything started from that terminal: Herdr counts only when `hc get $HC_TERMINAL_ID` names a process that is this session or one of its ancestors, and Rex only when rex-team shows that the pane `REX_BLOCK` names runs this session (`rex-team whoami --quiet`). As a SessionStart hook it adds one line such as `Multiplexer: herdr (terminal t12 runs this session)` to the session's context and writes `AGENT_MUX=herdr` for later shell commands; `both` tells the session to ask you, `none` to use the Agent tool. Setup installs it at `~/.local/share/agent-mux/agent-mux` and registers it once (A5 step 7); both kits register the identical command, and Claude Code runs an identical hook command once. The close-reminder hook is registered behind a guard (Herdr variable set, interactive session), and every Herdr hook that sees Rex's variable as well asks agent-mux before acting.

## OSC 7577 resume (December 2026)

`osc7577/` holds small hooks and wrappers that let coding agents come back in their own session after a Herdr core stop or reboot, through the OSC 7577 Program Resume Protocol. See `osc7577/README.md`.

## Linux and newer Codex (26 December 2026)

Checked live on Ubuntu 26.04 with herdr-core 0.1.23, Claude Code 2.1.358 and Codex 0.180.0, on a machine that runs only `hc`:
- **Codex resume: use the wrapper.** With Codex 0.180.0 the SessionStart hook (`codex-session-start.py`) runs but reports nothing: the Codex process has `OSC7577_TOKEN`, the hook does not get it. Start Codex as `osc7577/codex-resumable --no-daemon` instead; it needs no hook. A Codex killed that way came back in its own session. The hook worked with Codex 0.173.0 on macOS; with 0.180.0 on macOS (checked the same day) a session with the hook left no resume command either, and one started through the wrapper did. `herdr-launch` does not use the wrapper yet, so a Codex helper comes back as a shell there.
- **Claude helpers now resume on Linux.** hc runs a template through `sh -c`; where `sh` is dash it stays the terminal's main process, and the resume hook did not recognise the Claude Code below it, so a helper came back as a shell. `claude-session-start.py` 1.2.0 fixes it: a killed helper came back in its own conversation.
- **`herdr-launch` works without `herdr-app`, or while its window is closed.** Each helper then opens in its own unnamed tab, and `Panes per tab:` does not apply. (The closed window was checked live on macOS, with herdr-app 0.1.21.)
- **No single quote inside a `herdr-msg` text from Codex.** With one, the command no longer matches the Codex rule, runs in the sandbox and fails with "cannot open core start lock". The helper instructions now say so. Plain and multi-line messages work.
- Not tested on Linux: a full Herdr core stop or a reboot, and OpenCode helpers.

## Files

| File | What it is |
|---|---|
| `herdr-team/SKILL.md` | the skill: the gate, launching and collecting helpers, reviews, the working rules, troubleshooting |
| `herdr-team/setup.md` | first-time setup: the interview, templates, rules block, profile, install and smoke test |
| `herdr-team/maintenance.md` | upgrade and doctor |
| `herdr-team/adversarial.md` | adversarial review across model families |
| `herdr-team/herdr-launch` | starts a helper: tab and pane cap, name prefix, labels, report line, Codex, OpenCode, fork and agent types |
| `herdr-team/review-rules.md` | the code review rules every reviewer reads first: severity, origin, rounds, dispositions |
| `herdr-team/talking-helpers.md` | Codex and OpenCode helpers that talk: setup, launch, waiting, follow-ups |
| `herdr-team/herdr-msg` | the messaging command for helpers that cannot use `hc send` |
| `herdr-team/herdr-children`, `herdr-children-hook.py` | lists your helpers (model, status, why one is still open) and the optional close reminder hook |
| `herdr-team/herdr-helper-hook.py`, `helper-settings.json` | the helper hook (API errors, usage limits, model label) and the settings file the Claude templates load it from |
| `herdr-team/herdr-wait-all`, `herdr-followup` | waiting on helpers in short slices, and follow-ups that refuse while a helper is still working or runs no agent |
| `herdr-team/herdr-snapshot` | the diff gate: one line per changed, staged or untracked path, compared before and after a helper |
| `herdr-team/playbook-example.md` | the playbook format |
| `herdr-team/agent-mux` | tells a session whether it runs in Herdr, in Rex or in neither (shared with rex-team) |
| `tests/` | unit tests and the fake hc they run against; `test_agent_mux.py` and `test_isolation.py` cover Herdr only, Rex only, both, neither and headless |

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Sergio Farfan.
