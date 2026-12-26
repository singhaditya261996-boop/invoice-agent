# 004: Controls from the independent research: not-checked states, audit actors, cross-batch duplicates, reliance test

Status: in progress on `portfolio/upgrade` · Owner: repo owner · Date: 25 December 2026

Source: the independent desk research of 25 December 2026, tasks 1 to 4 of its implementation brief (backlog items B01, B09, B04, B02). Every "current state" claim in it was checked against the code first. The record of what was accepted, rejected or deferred is in `docs/research/research-to-implementation-log.md`.

## Problem
1. **A skipped check is invisible, and only the score stops it from approving.**
   - When no goods receipt exists, the receipt check simply does not appear in the validation result.
   - Auto-approval is blocked only because a confidence factor lowers the score below 95%.
   - Verified on 25 December: with the threshold set to 85%, an option the policy sandbox offers, a clean invoice with no goods receipt is approved automatically.
2. **The audit record cannot show who acted or under which rules.** It has no actor type and no settings or policy version.
3. **Duplicates are checked within one batch only.** Naive cross-batch checks would flag recurring bills, which teaches staff to ignore the warning (research evidence AP-003 to AP-005).
4. **"The brief helps analysts" is untested.** Published studies found explanations raise acceptance of AI advice whether it is right or wrong.

## Hypothesis
Making unchecked items explicit and structurally blocking, recording actors and rule versions, and catching resent invoices across batches will remove three silent failure modes without adding manual work on correct invoices. We will know when:
- the payment-safety tests and both gates pass;
- no current invoice changes outcome under default settings;
- the reliance harness produces a scored report from a sample file.

## Scope
- `checks_not_performed` with a reason for each, on every validation result, in API responses, in the audit export and on screen.
- Auto-approval is refused whenever any check required for approval did not run, regardless of thresholds.
- Audit rows carry `actor_type`, `settings_version` and `policy_version`. A controller summary export is added.
- A persistent invoice history across batches, under `var/` (not committed). Duplicate checks run against it. Recurring bills are told apart from duplicates.
- An offline reliance-experiment harness, a scoring script, a protocol document and a sample run.

## Out of scope, leave alone
- Thresholds in `app/config.py`.
- The classifier's choice of category.
- Recorded fixtures.
- Live runs.

## Acceptance criteria
See `docs/acceptance/test-scenarios.md`, section "Research-driven controls" (R.1 to R.12).

## Rollout and reversal
- The not-checked rule only ever turns an approval into an escalation. Under default settings it changes no current outcome, verified by both gates.
- The cross-batch history can be switched off with `cross_batch_duplicates=False`.
