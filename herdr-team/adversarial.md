# herdr-team: adversarial review (version 2.5.2)

Read by the herdr-team skill for `/herdr-team review <scope>`. The gate in SKILL.md Part B applies: Herdr sessions only. `<RUNS>` is the profile's `Results folder:`; launches use `~/.claude/skills/herdr-team/herdr-launch` (SKILL.md, B1 step 4).

## Part E: adversarial review (`review <scope>`)

When the operator asks, or at tier 3 (the review rules set
its size). Two or three reviewers from different model
families review the same scope, challenge each other, and this session
settles what is true.

1. Write `<RUNS>/adv-<topic>/BRIEF.md`: the exact scope (files, a diff range,
   a plan), a numbered checklist, what is out of scope, a time box (10-15
   minutes; open-weight models get the narrowest checklist), the findings
   format from the review rules (the profile's `Review rules:` path, this
   folder's `review-rules.md` when none; copy the file into this folder, since Codex
   and OpenCode may not read your skills folder, and name the copy), and a Talking
   section: after a first pass, send each peer your top findings and your
   findings file path, confirm or refute each of theirs once with evidence,
   answer challenges once, record agreed and disputed points. Never put your
   own conclusion in the brief.
2. Launch in one go, as peers: the Claude reviewer, plus one or two of: an
   `-open` reviewer (C1 in SKILL.md), a Codex reviewer (C2), an OpenCode
   reviewer (C3; both in `talking-helpers.md`).
   Each writes to its own findings file, named in the brief: a Claude
   reviewer `<RUNS>/adv-<topic>/findings-<name>.md`, a Codex or OpenCode
   reviewer `<RUNS>/<name>/result.md` (it may write only in its own folder). At tier 3, whether the tier or the
   operator asked for it, the reviewers are the ones the review rules name
   (the profile's `Review rules:` path). When they name the large-tier reviewer
   (this folder's `review-rules.md` does) or none, the Claude reviewer is
   `reviewer-large` at high when the profile has it, else
   `herdr-launch --model <the large tier's model> --effort high reviewer ...`
   (SKILL.md, B1 step 4; the large tier from the profile's table). Outside tier 3, when the operator asked: the
   reviewer template unless the operator names another. When a reviewer
   the rules name, or a second family, is not available, the tier-3 review is incomplete:
   say so, name what is missing, and let the operator decide.
3. Collect (SKILL.md, B1 step 5; `talking-helpers.md` C3 for OpenCode). A reviewer past its time box
   with no progress gets stopped, not waited on.
4. Read every findings file. Verify each finding against the code yourself:
   a measurement beats an argument. Fix what holds; for a disputed severity
   with the same fix, apply the fix and say so.
5. Tell the operator what you accepted and rejected and why, as the
   disposition table from `review-rules.md`, then clean up the helpers.

In the runs behind this skill (24 November 2026), two reviewers from two
families each found the same two real defects within
about a quarter of an hour, a third found one of them, and a fourth found
neither: never rely on a single second family.
