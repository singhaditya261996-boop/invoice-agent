# Final review: senior product designer and senior AI engineer

ORIGINAL `5c7c659` against IMPROVED `HEAD` (`467c0df`), from the screenshots, the code and runs on throwaway state directories. `pytest`: 191 passed. Offline `--check`: all 7 thresholds pass at 100%, as expected from a circular benchmark.

**Uncommitted D-28 changes appeared in the working tree during the review.** They require a note to approve an exception, an approver for E03/E05/E06, and versions on `Review`. Findings refer to HEAD; where the working tree partly addresses one, I say so.

## Scores (ORIGINAL → IMPROVED)

| Criterion | Orig | Impr | Reason |
|---|---|---|---|
| Decision clarity | 5 | 8 | The original opened with a generic "I need you to review" over three equal buttons. The improved screen opens with the money ("£2,228.69 above the PO"), makes the suggested step the primary button, and states "Releases £1,440 to … for payment" at confirmation. |
| Evidence presentation | 6 | 8 | Three-way strip, source document alongside, and highlights honestly labelled as text matches. On a 900px-high screen the checks are still cut off by the sticky bar (after-01). |
| State honesty | 3 | 7 | The original showed all green ticks and "97% High" as if it were a probability. The improved screen shows passed / failed / not checked with a source on every line. Analytics still shows "✓ Target under 15%" with zero reviews, and "£0.00 ✓" beside 68 replayed calls (after-05). |
| Safeguards | 3 | 6 | Gains: approver role, separation of duties, a confirm step, and no auto-approval when a required check did not run. Gaps: an analyst can approve no-PO or VAT-error invoices with no note, and identity is typed into the browser. |
| Efficiency | 3 | 8 | The queue stays beside the invoice, J/K moves through it, one key stages a decision and ⌘↵ confirms. The original sent you back to the list after every decision. |
| Mobile | 4 | 7 | Now a real single-invoice screen with the action pinned. The translucent bar lets body text show through (after-07), and the reason approval is blocked is hidden on phones. |
| Accessibility | 5 | 7 | AA colour tokens, `:focus-visible`, ARIA tabs and a live region. The tabs have no arrow-key handling and no `tabpanel`. A disabled Approve explains itself only in a `title` tooltip. |
| Visual quality | 5 | 8 | The Ledger system is credible and not template-like. Analytics and the policy sandbox are still a grid of rounded cards, which contradicts "ruled sections instead of cards" in decision.md. |
| Model-use discipline | 6 | 8 | Rules decide. AI-written text is labelled, and figures come from the checks. |
| Evaluation credibility | 3 | 7 | The independent v2 dev/held-out suite is real, and the post-hoc row is clearly labelled. HEAD has not been run on v2 since `3b5e06f`, and the reliance harness has validity flaws (item 6). |
| Test coverage of critical paths | 6 | 7 | Good hand-written payment-safety cases. Three bugs below got past the tests. The e2e journeys are not in CI, and `test_reliance` tests a function the runner does not use. |
| Code quality | 6 | 7 | The new modules are small and well documented. Cross-batch history is a snapshot taken when a batch is created. The whole batch is re-serialised (base64 PDFs included) on every decision. `localise()` is now an identity function. |
| Security and data handling | 5 | 6 | Formula-injection escaping, atomic writes, and live mode cannot be switched on by a request. Still no authentication, no `nosniff` header, and doc-id allocation in `add` has no lock. |

## Eight highest-value defects

**1. Duplicate auto-approved twice across batches (reproduced; breaks invariant 4).** `app/api/state.py:167` seeds a batch's history only when the batch is created, and only from *earlier* batches. An invoice later added to an older batch is never checked against newer ones. The same gap applies to two batches processing at once.
Steps: upload batch A (any invoice). Upload batch B with INV-900, which is auto-approved. Then `POST /batches/A/invoices` with the same INV-900. Result: `clean / auto_approve` again. Script: `/private/tmp/claude-501/-Users-aditya-PM-Repo/0496ac4f-2182-4d99-8bc1-bf9b58aca63f/scratchpad/rev/xbatch.py`.
Fix: keep one shared history at registry level and query it in `_process`. Add this case to `test_payment_safety.py`.

**2. Analyst can approve an invoice whose checks did not run, with no note (reproduced on HEAD).** In `main.py:286-296` and `NEEDS_NOTE` (`main.py:396`, `InvoicePage.tsx:16`), approval needs no note. HPM-4422 (no PO, 10 checks not run) returned 201 for an analyst with `note=null`. So did an E07 VAT error. after-09 shows Approve enabled for exactly this case.
The working-tree D-28 change appears to close this; verify it and commit it with a test.

**3. Owner explanation ignores the correction (reproduced).** `scenarios/str_billback/api.py:82` rebuilds the explanation from the static data. After correcting E-019 from £1,200 to £950, C-019 still reads "Total charged to you: £1,320.00". Its block clears, and it can be approved for the statement.
Fix: pass the latest `correct` event into `explain_charge` and recompute the base and markup, or keep the charge blocked until someone edits it.

**4. "Edit, then approve" throws away the edit (reproduced).** `api.py:90` shows `last.text`, but an approve event carries no text. After an edit followed by an approve, the generated text comes back and `edited_by` becomes null. The approved wording is not what the person approved.
Fix: on approve, store the text currently shown, and look up the most recent edit event separately.

**5. Recurring-bill setting hides a real duplicate (reproduced with the setting on).** `validator.py:411` inspects only `hits[0]`. Processing Jan CLN-1, Feb CLN-2, then CLN-2 again: the exact resend has no duplicate finding, because Jan's "po" hit returns early at line 426. It still escalates on the amount check, so nothing is paid wrongly here, but the duplicate label is lost.
Fix: check every hit and take the strongest basis. Exact number or amount-in-window must win over the recurring "po" match.

**6. The reliance experiment cannot measure what it claims.**
- `eval/reliance/runner.html:52-55` assigns conditions with its own RNG. `build_session.assign()` (line 89) is tested but never used, so the doc's claim that the split is "reproducible from the tester code" does not hold in Python.
- Seeded case DOC-0368 is an E04 duplicate shown as a single invoice, and DOC-0044 (E08) never shows the supplier on the PO. Testers cannot find the right answer from the evidence on screen, which inflates `approved_wrong_approval_rate` by design.
- Seeded explanations are one-line templates (a visible tell), and `session.json` ships the answers to the browser.

Fix: draw seeded cases only from errors visible on screen, strip the answers from the client file, and port the assignment to one implementation.

**7. Audit export stamps today's policy version on old decisions (reproduced).** `main.py:477` reads the version from current settings at export time. I restarted with `auto_approve_confidence=0.85`, and a decision made under `7bc3ccaad41c` was exported as `c7168c11657d`. The working tree adds versions to `Review`, but `_audit_record` still uses the batch settings.
Fix: export `review.policy_version`, and stamp `processed_policy_version` on `InvoiceResult`.

**8. Analytics shows "passed" targets with no data, and cost in replay mode** (`BatchPage.tsx:288-292`, after-05). "0.0% ✓ Target under 15%" appears with 0 reviews. "£0.00 ✓ Target under £0.15" appears beside "68 model calls" that were replayed recordings.
Fix: show "no reviews yet" when `reviewed == 0`, and "replayed, not measured" for cost when `mode == demo`. Ticks should appear only when there is data behind them.

## Also seen (lower priority)

- `state.py:204` dumps the batch without `batch.lock`; saving a decision mid-processing can raise "dict changed size during iteration". `add` allocates `doc_id` with no lock.
- A persisted draft (`InvoicePage.tsx:604`) can reopen with Approve staged, one ⌘↵ from paying.
- Billback explanation events always record `role="analyst"`.

## Claims in the docs that the code does not support

- The research log (row 36) says audit rows carry policy versions. At HEAD, those are the versions at export time, not at decision time.
- The reliance doc says the condition split is "reproducible from the tester code" and that "each case appears in both conditions". Neither holds: the assignment is random rather than counterbalanced, and the Python and JS implementations differ.
- `eval/v2/REPORT.md` reports results up to `3b5e06f`. HEAD changes duplicate logic and classification but has no v2 run, so the README's safety framing rests on an older commit.

The README's competitive framing and the post-hoc labels are honest; I found no fabricated validation.
