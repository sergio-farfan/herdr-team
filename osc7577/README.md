# OSC 7577 resume for coding agents in Herdr

Small files that let coding agents come back in their own session after a Herdr core stop, a crash or a reboot. Herdr (herdr-core 0.1.23 and later) resumes a kept terminal by running the command its program reported over OSC 7577, the open [Program Resume Protocol](https://www.superlogical.com/rex/docs/build/program-resume). These files report that command for agents that do not do it themselves yet.

Write-up and test results: [Herdr and OSC 7577, tested](https://litmushorizons.com/2026/12/03/herdr-and-osc-7577-tested-seven-coding-agents-came-back-after-a-restart-and-here-is-how/) (litmushorizons.com).

| Agent | File | How it is hooked up |
|---|---|---|
| Claude Code | `claude-session-start.py` | SessionStart hook in `~/.claude/settings.json` |
| Codex | `codex-session-start.py` (and `codex-resumable`) | SessionStart hook in `~/.codex/hooks.json`, approved once with `/hooks`. Where hooks are off, or with Codex 0.180.0 (see below), start Codex as `codex-resumable --no-daemon` instead |
| OpenCode | `opencode-resumable` | start OpenCode through it (for example an alias) |
| Grok and the Cursor agent CLI | `grok-session-start.py` | SessionStart hook in its own file in `~/.grok/hooks/` |
| Kimi Code | `kimi-session-start.py` | `[[hooks]]` SessionStart block in `~/.kimi-code/config.toml` |
| Antigravity CLI | `agy-hook.py` | PreInvocation hook in a named block of `~/.gemini/config/hooks.json` |
| Hermes Agent 0.23.6+, Pi 1.7.0+ | none | they report by themselves |

Shared parts: `osc7577.py` (signing, finding the agent process, filtering flags) and `osc7577-relaunch` (re-reports a resumed session at once, so a second restart also works).

Install: copy this folder somewhere (for example `~/.local/share/osc7577/`), `chmod 755` the files, and point each agent's hook at the absolute path. Needs `python3` and `hc` on PATH (`codex-resumable` also `lsof`); tested on macOS, and on Linux for Claude Code and Codex. Only kept terminals (`hc run --keep`, `hc keep`) come back, and only terminals opened on herdr-core 0.1.23 or later have the token. The hooks do nothing outside a Herdr terminal that has one. Remove each agent's hook once it reports OSC 7577 itself.

Tested 3 December 2026: Claude Code 2.1.335, Codex 0.173.0, OpenCode 2.4.3, Hermes 0.23.6, Pi 1.7.0, Grok 2.0.9, Kimi Code 2.8.1, Antigravity CLI 1.5.23, herdr-core 0.1.23.

Tested 26 December 2026 on Ubuntu 26.04, herdr-core 0.1.23: Claude Code 2.1.358 with its hook, started directly and from an hc template, and Codex 0.180.0 through `codex-resumable`. The Codex hook does nothing with Codex 0.180.0 there: Codex does not pass `OSC7577_TOKEN` on to it, and without the token it cannot sign a report. If a kept Codex comes back as a shell, use the wrapper.
