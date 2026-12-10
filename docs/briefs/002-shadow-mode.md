# 002 — Shadow mode

Status: built, in review · Date: December 2026

## Problem

The model card's deployment plan says a customer's first step should be shadow mode: the agent
proposes, people decide, and the two are compared before any autonomy is switched on. The product
cannot do that today. An invoice the agent is confident about is approved or rejected without an
analyst seeing it, so the only way to get evidence on a customer's own invoices is to trust the
agent first.

That is the wrong order for an AP team, and it is the objection a finance controller will raise
before signing off a pilot: "show me it agrees with my team on my invoices before it pays anything."

## Hypothesis

We believe that showing a customer how often the agent agrees with their analysts on their own
invoices will make them willing to switch on the lowest-risk autonomy (duplicate rejection, E04)
after a shadow period. We will know when a pilot customer switches it on after shadowing, and we
expect it to need at least 200 shadowed invoices with no would-have-been false approvals. If
agreement is high but they still decline, the blocker is not evidence, and the next step is a
conversation, not more features.

## Scope

- A setting, `shadow_mode`, default off. When on, every invoice goes to the review queue; nothing is
  auto-approved or auto-rejected.
- The agent still computes its decision. The invoice screen shows it as a proposal: "The agent would
  have approved this (97%)".
- When an analyst decides a shadowed invoice, record whether they agreed with the proposal.
- Dashboard: agreement rate per exception category and per proposed action, and a count of
  **would-have-been false approvals** — invoices the agent would have paid that an analyst rejected
  or held — listed by invoice.

## Out of scope — leave alone

- Autonomy rules, thresholds and prompts (`app/agent/classifier.py`, `app/config.py` values).
- The feedback loop's recommendation logic (`app/feedback.py`). Shadow reviews are recorded in the
  same log, so it can use them later; changing how it weighs them is a separate brief.
- Per-customer configuration. Shadow mode is one global setting in this slice.
- Persistence (D-14).

## Acceptance criteria

1. With `shadow_mode` off, behaviour is unchanged: both CI gates and every existing test pass.
2. With it on, no invoice in a processed batch has an executed action of auto-approve or
   auto-reject; every invoice appears in the review queue.
3. Each shadowed invoice keeps the agent's proposed action and confidence in its audit record,
   labelled as a proposal.
4. An analyst decision that matches the proposal is recorded as agreement; one that differs is
   recorded as disagreement. Neither asks for a reason code unless the analyst also changes the
   classification (consistent with D-12).
5. The dashboard shows agreement by category and by proposed action, and lists every
   would-have-been false approval.
6. The policy sandbox still works on a shadowed batch and reports what would have happened.
7. The hosted demo is unchanged (shadow mode is off in the frozen batch).

## Edge cases

- **Proposed escalations.** The agent proposing "escalate" and the analyst approving is agreement
  with the escalation, not a disagreement about approval. Count agreement only on the proposed
  action.
- **Hold.** An analyst hold on an invoice the agent would have approved counts as a would-have-been
  false approval until the hold is resolved. It is the cautious reading.
- **Manual entry.** Invoices the agent could not read have no proposal; exclude them from agreement
  rates and show the count separately.
- **Duplicates.** A proposed auto-reject that the analyst approves is the most expensive kind of
  disagreement for the supplier relationship; list these separately from false approvals.
- **Mixed batches.** Turning shadow mode on or off mid-batch is not supported; it is read once when
  a batch is created and recorded on the batch.

## Rollout and reversal

The setting defaults to off. Turning it off restores current behaviour for new batches. Existing
shadowed batches keep their flag.

## Done means

- One test per acceptance criterion; both CI gates pass with the setting on and off.
  *Changed while building:* the gates score executed actions, so with every invoice escalated they
  would measure nothing. Instead a test runs all 500 invoices in shadow mode and checks that nothing
  is decided automatically and that every proposal and classification matches the ground truth. The
  gates still run with the setting off, which is the default.
- Scenarios added to `docs/acceptance/test-scenarios.md` and signed off.
- D-17 in the decision log, recording why disagreement on an escalation is not counted as an override.
- The model card's deployment section points to the feature rather than describing it as missing.
