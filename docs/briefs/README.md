# Briefs

A brief is what a change starts from, whether a person or an AI agent builds it. It has to work for
both: an engineer should be able to estimate it, and an agent should be able to build it without
guessing at scope.

| Brief | Status |
|---|---|
| [001 — Retry transient model errors](001-retry-transient-model-errors.md) | Shipped in `b465779` (written up afterwards as a worked example) |
| [002 — Shadow mode](002-shadow-mode.md) | Built, in review |
| [003 — Review workflow](003-review-workflow.md) | Built on `portfolio/upgrade` |
| [004: Research-driven controls](004-research-driven-controls.md) | Built on `portfolio/upgrade` |
| [005: Billback auditor](005-billback-auditor.md) | Built on `portfolio/upgrade` (demonstration) |

## Template

```markdown
# NNN — Title

Status: draft | ready | in progress | shipped (commit) · Owner: · Date:

## Problem
Who is affected, what happens today, and the evidence. One paragraph. No solution yet.

## Hypothesis
We believe [change] will [outcome] for [user]. We will know when [measurable signal], checked
[when]. If not, we [iterate / stop].

## Scope
What changes, as a short list. The smallest version worth shipping.

## Out of scope — leave alone
What the builder must not touch, even if it looks related. Name files where it helps.

## Acceptance criteria
Numbered, each testable on its own. These become scenarios in docs/acceptance/.

## Edge cases
The awkward inputs, and what should happen for each.

## Rollout and reversal
Flag or setting, its default, and how to turn it off.

## Done means
Tests, gates, docs and decision-log entries that must exist before this is signed off.
```

## Writing one for an agent

- Put the evidence in the problem. An agent that knows why a change matters makes better calls on
  the edge cases nobody listed.
- "Out of scope" is the section agents need most. Without it, a capable agent fixes the adjacent
  thing too, and the change stops being reviewable.
- Acceptance criteria are written before the code and are not changed to fit it. If one turns out to
  be wrong, change the brief and say so.
- Point at [CLAUDE.md](../../CLAUDE.md) for invariants rather than restating them.
