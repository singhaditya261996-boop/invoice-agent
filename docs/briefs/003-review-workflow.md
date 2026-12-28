# 003 — A review workflow that matches how AP exceptions are resolved

Status: built on `portfolio/upgrade`, not merged · Owner: repo owner · Date: 25 December 2026

*Written alongside the build during the portfolio upgrade, from the audit and research in `docs/upgrade/`. It was not agreed with a user beforehand.*

## Problem
Analysts got the agent's brief, but the screen around it did not support the job:
- **The money question was buried.** Invoice against PO against received, and the difference, sat in a table near the bottom.
- **Three decisions only.** Approve, reject and hold, when real exceptions end in a credit note, a wait for goods, or the budget holder's sign-off.
- **Anyone could approve anything** with a typed name, including spend the PO never authorised.
- **Decisions overwrote each other, and batches vanished on restart.**
- **Moving between invoices kept the previous invoice's selections** (DEF-26).
- **A 97% score sat on invoices that needed a person**, which reads as a probability.

Evidence: the baseline screenshots and three simulated audits run during the upgrade (AI perspectives, not user evidence).

## Hypothesis
We believe that:
- leading with the discrepancy in money;
- offering the decisions AP actually uses;
- enforcing who may approve what;

will let an analyst decide an exception faster and with fewer wrong approvals by people. We will know when, in a moderated test with three to five AP analysts, each can say what is wrong and what they would do within 30 seconds of opening an invoice. **Not yet tested with users.**

## Scope
- **Workbench:** the queue beside the invoice, status tabs, sorted by due date.
- **Investigation screen:**
  - a one-line verdict and the three-way match strip;
  - checks with real outcomes;
  - every figure and sentence labelled with its source;
  - the source document alongside.
- **Decisions:**
  - five decision types, with notes where payment stops;
  - the approver role and segregation of duties (D-21);
  - history and export;
  - a suggested next step from rules.
- **Keyboard and safety:** keyboard shortcuts, an approval confirmation stating the amount, drafts kept, repeat submissions recorded once.
- **Persistence** (D-23).
- **Property-management example data** using the same engine.

## Out of scope — leave alone
- Autonomy rules (`apply_autonomy_rules`, D-16).
- Recorded fixtures.
- Real authentication.
- Sending anything to suppliers: the drafted message is copied by hand.

## Acceptance criteria
1. The investigation screen states the discrepancy in money before anything else.
2. Every figure or sentence is labelled: read from the invoice, from a record, calculated, written from checks, AI-written, or human.
3. No percentage confidence is shown where a person decides.
4. Five decisions. Reject, hold and request credit note need a note.
5. Approving above the PO or over the limit needs an approver, and not the person who sent it.
6. Every decision is kept, exported, and survives a restart.
7. Nothing from one invoice carries over to the next. A half-written note survives leaving and coming back.
8. A double submission records one decision.
9. The whole journey works on a phone without horizontal scrolling.
10. No new false approvals: both gates and the payment-safety tests pass.

## Edge cases
- **Auto-decided invoices:** shown as decided, and reversing needs an override reason.
- **No goods receipt:** shown as not checked, never as passed.
- **Correct 0% or 5% VAT:** the suggestion is to hold and confirm, not to reject.

## Rollout and reversal
The new decision types are additive. Old review logs still load: the role defaults to analyst. Persistence writes to `var/` and can be removed by deleting the folder.
