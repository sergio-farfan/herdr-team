---
description: Claude implements, Codex gives the second opinion on reviews
roles:
  implement: { template: implementer }
  review:    { template: reviewer, effort: high }
  second:    { template: reviewer, family: codex }
  final:     { template: reviewer-final }
---
- Implement the tasks one by one in this session; helpers only for parts that can run in parallel.
- One reviewer per change at the tier's effort; the Codex reviewer only for a production change over about 300 lines, or when asked.
- Run the lints and tests before a Codex reviewer starts, and name their output files in its brief.

<!--
herdr-team playbook format (version 2.5). Copy this file to
~/.claude/skills/herdr-team/playbooks/<name>.md and edit it, or ask for
"/herdr-team playbook save <name>". A playbook named default applies whenever
the skill delegates; a request can name another ("with playbook <name>").

roles: one line per role, in YAML flow style.
  template  the role's template (required): the profile's Prefix: is added, so
            reviewer means team-reviewer when Prefix: is team-
  effort    low, medium, high, xhigh or max (as claude --help lists them): launches the template directly at this effort
            (for a codex role: Codex's model_reasoning_effort; for an opencode
            role it is not applied yet, SKILL.md B0)
  model     a model alias or id: launches the template directly on this model
  family    codex or opencode: a talking helper from talking-helpers.md, following
            the template's role text; no family means a Claude helper
The file name is the playbook's name; no name key is needed.
The bullet lines are working rules for the task. The request wins over the
playbook, the playbook over profile.md. A playbook never loosens the hard
limits, the blocked-prompt rule or the rules block. A playbook that does not
parse is reported and not used.
-->
