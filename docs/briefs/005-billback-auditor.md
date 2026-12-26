# 005: Billback auditor for short-term rental managers

Status: built on `portfolio/upgrade` as a demonstration · Owner: repo owner (approved 25 December 2026) · Date: 25 December 2026

## Problem
In short-term rental management, vendor costs for cleaning and maintenance reach the property management system by hand. The owner is then charged for them, with a markup.

Guesty's public documentation:
- links an expense to a task, and posts it when the task completes;
- describes no check of the amount against a rate, quote or vendor invoice, and no approval step;
- stores vendor invoices as attachments only;
- has no purchase order object.

One Capterra reviewer wrote that they cannot bill back a maintenance task when it is completed (GU-001). The marketplace partner Topkey sells task-linked billback, which suggests the problem is real enough to pay for.

Evidence strength: **moderate**. No review found names vendor overbilling, and the largest finance pains for these managers lie elsewhere: payout, statements, trust accounting. Full sources: `docs/research/evidence-review.md`.

## Hypothesis
We believe checking every completed task against its expense, the vendor's invoice, the agreed rate and the management agreement will catch missed and wrong owner charges before statements go out. We will know when 8 to 10 short-term rental managers say vendor bill handling is a top-three monthly time cost, and that they would act on these flags. **Not yet tested.** Until then this is a demonstration of translating the engine to a domain without purchase orders.

## Scope
- A separate module, `scenarios/str_billback/`, that does not use the AP pipeline. Its data is shaped like Guesty's public Open API objects, with field names such as vendorId, listingId, ownerId, taskId and attachments. It is synthetic, and is not an integration.
- Seven deterministic checks:
  - missed billback;
  - above the rate card or agreed quote (5% tolerance, D-27);
  - vendor invoice differs from the expense;
  - wrong listing;
  - duplicate expense for one task;
  - markup differs from the management agreement;
  - expense for a task that is not completed.
- Checks that cannot run are listed with the reason (D-25).
- Owner-charge explanations (task 6):
  - every figure is traced to a record and unverifiable items are stated;
  - model rewording is accepted only if it introduces no number;
  - a manager approves or edits, and approval is blocked while the record is flagged;
  - nothing is sent.
- One page listing flagged, not-checked and clean records with evidence, approve or correct actions, and an owner-charges view. Decisions are logged with actor and settings version.

## Out of scope, leave alone
- The AP pipeline, autonomy rules, fixtures and evaluation.
- Payout, statement and trust reconciliation.
- Any real platform connection.
- Sending anything to owners.

## What a platform like this already does, and what this adds
Guesty already documents:
- expense-to-task linking;
- owner statements with approve and flag steps;
- AI agents for bank reconciliation, cleaning-fee auditing and cancellation reconciliation.

This scenario adds:
- a check of each task-linked expense against the vendor's invoice, the agreed rate and the owner's agreement, with evidence;
- a person's decision before the owner charge stands.

It does not claim the platform lacks this internally, only that its public documentation does not describe it.

## Acceptance criteria
See `docs/acceptance/test-scenarios.md`, section "Billback auditor" (B.1 to B.7).

## Rollout and reversal
`billback_demo_enabled` (env `INVOICE_AGENT_BILLBACK_DEMO=0`) removes the router and the home-page entry. Deleting `scenarios/str_billback/` and the router mount removes it entirely.
