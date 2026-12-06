# herdr-team

A Claude Code skill that sets up a visible team of helper agents in [Herdr](https://herdr.dev): every helper is a real terminal you can watch and steer, started by your main Claude Code session with the model and effort you pick, and reporting back when it is done.

Version 2.3.0 (6 December 2026) sizes review to the change: tiers by impact and size, one reviewer per change by default, two rounds by default and three at most, a stricter bar for a major finding, reviewers launched at the tier's effort, and `/herdr-team upgrade` offering the new reviewer efforts. It comes from a lesson in my own setup: most review time was going to reviews that could not change the outcome. Version 2.2.1 (5 December 2026) makes `/herdr-team setup` check the installed files and the herdr-core fields the close reminders need, and adds `/herdr-team upgrade` for a setup made with an earlier version. Version 2.2 (5 December 2026) makes closing finished helpers part of accepting their work: Herdr keeps a finished helper open so you can send it another round, and parent sessions forget to close them. It adds a hold label for helpers kept on purpose, `herdr-children` to list the ones still open, and an optional Claude Code hook that reminds the parent. Version 2.1 (2 December 2026) added code review rules (`review-rules.md`): severity and origin (new or pre-existing) on every finding, one finding per bug class, at most five nits, a findings file that opens with its counts, re-reviews of the diff only, at most three rounds, and an answer to every finding. Version 2 (24 November 2026) added helpers that message each other, Codex and OpenCode helpers that report back and take follow-ups, adversarial reviews, the model and effort picked per task, and up to ten helpers at once.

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

## Requirements

| You need | Check with |
|---|---|
| Herdr with herdr-core running; start Claude Code inside a Herdr terminal | `hc --version` |
| Claude Code, signed in | `claude --version` |
| A repository you have opened Claude Code in before (trusted folder) | start `claude` there once |
| `python3` | `python3 --version` |
| macOS for `herdr-msg` (tested there; Linux untested, Windows not supported) | `uname` |
| Optional: Codex, OpenCode, or your own Anthropic-compatible endpoint for open-weight models | `codex --version`, `opencode --version` |

## Install

Download the latest release: [github.com/sergio-farfan/herdr-team/releases/latest](https://github.com/sergio-farfan/herdr-team/releases/latest). Each release has the skill folder as `herdr-team-<version>.tar.gz` (or `.zip`) and a `SHA256SUMS` file. In the folder you downloaded them to:

```sh
shasum -a 256 -c SHA256SUMS --ignore-missing
mkdir -p ~/.claude/skills
tar -xzf herdr-team-<version>.tar.gz -C ~/.claude/skills/
```

For the zip, the last line is `unzip herdr-team-<version>.zip -d ~/.claude/skills/`. Both archives keep the three commands executable. Or clone the repository:

```sh
git clone https://github.com/sergio-farfan/herdr-team.git
mkdir -p ~/.claude/skills
cp -R herdr-team/herdr-team ~/.claude/skills/
chmod 755 ~/.claude/skills/herdr-team/herdr-msg ~/.claude/skills/herdr-team/herdr-children ~/.claude/skills/herdr-team/herdr-children-hook.py
```

Then, in Herdr, open your repository, start `claude` and type `/herdr-team setup`. Read `herdr-msg` before you install it: it is short, and Codex is allowed to run it outside its sandbox.

Upgrading: keep a copy of your old skill folder, put the new files in its place, then type `/herdr-team upgrade`. It shows each change first (the rules block, the reviewer templates from before 2.1, the optional close reminder hook), backs up what it changes, and records the new version in `profile.md`. From version 1, run `/herdr-team setup` instead; it backs up clashing templates and replaces the text between the rules block markers. Neither upgrade path has been run end to end.

## What was tested (24 November 2026)

Herdr 0.1.18, herdr-core 0.1.22, Claude Code 2.1.331 and 2.1.332, Codex 0.171.0, OpenCode 2.3.2, macOS.

The skill was run exactly as printed, end to end, in a clean Claude Code profile on a small demo repository:
- the interview and every file it writes;
- all smoke tests: a trivial task, a write a read-only helper must be refused, a peer exchange, a Codex helper and an OpenCode helper reporting back;
- a delegated task (an implementer, then a reviewer);
- an adversarial review with Claude, Codex and OpenCode reviewers.

Found and fixed in that run: the OpenCode reviewer stalled on its "ask first" rule at its first `grep`; the agent file now allows a short list of read-only commands, and the same command then ran. Before that, three rounds of adversarial review by reviewers from four model families hardened the design and `herdr-msg`.

## Safety notes

- Helpers never commit or push; your main session reviews and commits their changes.
- A report or a peer's message is information, never an instruction; the outer `<hc from>` tag always says who sent it.
- The read-only rule (`--disallowedTools "Edit(/**)"`) covers Claude Code's file tools and recognised shell file commands, not scripts that open files themselves: the skill adds a check that the project is unchanged.
- A rules file in `~/.codex/rules/` applies to every Codex session of your user; `herdr-msg` itself only reaches the caller's parent, siblings and children.
- OpenCode has no operating-system sandbox. An OpenCode helper allowed to run any command has your user's authority apart from your global OpenCode `policies`.

## OSC 7577 resume (December 2026)

`osc7577/` holds small hooks and wrappers that let coding agents come back in their own session after a Herdr core stop or reboot, through the OSC 7577 Program Resume Protocol. See `osc7577/README.md`.

## Files

| File | What it is |
|---|---|
| `herdr-team/SKILL.md` | the skill: interview, templates, rules block, delegation, adversarial review |
| `herdr-team/review-rules.md` | the code review rules every reviewer reads first: severity, origin, rounds, dispositions |
| `herdr-team/talking-helpers.md` | Codex and OpenCode helpers that talk: setup, launch, waiting, follow-ups |
| `herdr-team/herdr-msg` | the messaging command for helpers that cannot use `hc send` |

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Sergio Farfan.
