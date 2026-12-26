# Final review: finance operations lead and sceptical customer

Independent review, 25 December 2026: ORIGINAL (`5c7c659`) against IMPROVED (HEAD, `portfolio/upgrade`). Method: I read the code and docs, and made read-only calls to the API on :8010. I recorded no decisions and ran nothing live. Code-path claims come from reading the code, not from running it.

## Scores

| Criterion | Orig | Impr | Reason |
|---|---|---|---|
| Realism of workflow | 4 | 7 | Approve/reject/hold became the five decisions UK AP teams actually use, with a due-date queue. Still no short-pay/approve-received-quantity and no retrospective-PO route. |
| Control and segregation of duties | 2 | 5 | The approver rule is now enforced on the server for over-PO or >£10k. But roles are self-asserted, an approver can approve without a second person, and analysts can approve no-PO, short-delivery and supplier-mismatch invoices alone. |
| Audit evidence | 4 | 6 | Full decision history is persisted with actor type, settings and policy hashes, a not-checked column and a "not covered" list. There are no £ values, no preparer or sign-off, and no tamper evidence. |
| Handling of missing data | 3 | 8 | D-25 makes a check that did not run a hard block at any threshold, and shows it as its own group and in the export. Before, a missing GR only lowered a score. |
| Duplicate protection | 4 | 6 | Duplicates are now checked across batches, recurring bills are named, and confirm/dismiss counts are kept. Limits: tool-only history, the outcome of the prior invoice is ignored, and there is no paid-ledger or bank-detail check. |
| Clarity of will / won't | 6 | 8 | Every controller export carries a `NOT_COVERED` list, and the limitations section is specific. |
| Honesty about evidence | 6 | 8 | Results now use a held-out set and label post-hoc fixes. A few internal inconsistencies remain (below). |
| Day-one usefulness | 2 | 3 | Still no ERP link, sign-in or real invoice, and data arrives by upload only. |
| Billback scenario realism | n/a | 5 | The chain it checks (task → expense → vendor invoice → owner charge) is plausible. The fee model is simplified and partly mislabelled. |

## Finance-ops view

**Decisions and rules.** The five decisions are realistic. The £10,000 analyst limit is honestly called a placeholder (D-21). Requiring notes on reject, hold and credit note is right. Approving without a note is wrong whenever checks did not run.

**What I would need before allowing any auto-approval:**
- real authentication, with approver roles from a directory;
- a value cap on agent approvals;
- 4–8 weeks of shadow mode on our invoices, with agreement measured per exception code and per supplier;
- the paid-invoice history from the ERP fed into duplicate checks;
- a signed, immutable decision log.

Shadow mode and the sandbox are the right tools for that conversation.

**Billback.** Charging task-linked vendor costs to owners with a markup, and the need to catch missed billbacks, match plausible practice. The model treats every charge as owner-paid. It does not model guest-paid cleaning fees, owner pre-approval limits for repairs, VAT on the markup, or damage recovered from guests or deposits. All are practices to verify with managers.

## Sceptical customer view

Reasons I would not trust it yet:
- an analyst can approve a supplier-name mismatch with no note;
- the agent can pay an invoice of any size;
- names are typed in a box.

Overclaim risk: "not found at any of 19 AP vendors" is a desk review of public material. Absence from public docs is not absence from the product. The honesty about synthetic data is good, but the "100%" rows in two tables will be quoted by a buyer who skims.

## Six most important gaps (each under an hour)

1. **Analysts can approve high-risk exceptions alone.** Evidence: `app/reasons.py:164-172`. `needs_approver` covers only over-PO E02 findings and >£10k, so E03 (paying for undelivered goods), E05 (no PO), E06 (closed PO) and E08 (supplier mismatch) are analyst-approvable with no note. `docs/images/not-checked.png` shows Approve on a no-PO invoice. *Fix:* return a reason for E03/E05/E06/E08. Require a note on any approve when `checks_not_performed` is non-empty. Add the tests to `tests/test_payment_safety.py`.

2. **Segregation of duties only applies after a send step.** Evidence: `app/api/main.py:286-293`. An approver-role user can approve directly, so one person both reviews and approves, and the role is chosen in the browser. *Fix:* for any invoice where `needs_approver` returns a reason, require a prior `send_to_approver` by a different name. Add a test.

3. **No value ceiling on agent auto-approval.** Evidence: `apply_autonomy_rules` (`app/agent/classifier.py:81-92`) has no amount check, yet a person needs the approver role above £10k. *Fix:* add `auto_approve_max_amount` to `app/config.py`, default `None` (today's behaviour, CLAUDE.md rule 3). Show it in the sandbox and the controller summary.

4. **The controller pack counts invoices but not money, and no one signs it.** Evidence: `/batches/B-c82a4c65/controller-summary` returns counts only. The decisions CSV has no settings or policy version per decision. Records are editable JSON (`var/batches/`). *Fix:* add £ totals for auto-approved, escalated, approved by people and still open. Stamp `settings_version` on each `Review`. Add a `prev_hash` chain over the history so edits can be detected.

5. **A legitimate resubmission can be auto-rejected.** Evidence: `ProcessedInvoice` (`app/agent/tools.py:25-30`) stores no outcome. Take an invoice that was rejected for a missing PO and resent with the same number and amount now quoting a PO. It scores 0.90 (same number, different PO; `validator.py:441`), which is at or above the 0.85 auto-reject bar. *Fix:* record the prior's latest decision. If the prior was rejected or credit-noted, add the finding "resubmission of a rejected invoice" and escalate.

6. **Billback copy and the docs contradict themselves.** Evidence: the owner explanation calls the markup a "Management fee at 10%" (`explain.py`, `after-11` screenshot). In short-term rentals a management fee usually means a share of booking revenue (to verify). The README still says the "green and amber bands understate how sure the agent should be" and quotes 14.5%, while D-22 removed percentages and cites 10.2%. README line 194 repeats a sentence fragment. *Fix:* rename it "markup on vendor cost, per your agreement". Reconcile the calibration paragraph with D-22 and the model card. Delete the stray line.

## Needs customer research, not more building

- Whether UK mid-market AP leads would allow any agent auto-approval, and what evidence would convince them (shadow agreement level, duration, per-code or per-supplier).
- The real analyst approval limit and the routing for non-PO spend. £10,000 and the 25-day recurring interval are placeholders.
- Whether duplicate-warning noise in their data really is mostly recurring bills (AP-003 to AP-005 are public reviews, not their ledgers).
- Whether the brief improves decisions or increases over-reliance. The reliance experiment is designed but not run, and must be reported whatever it shows.
- For short-term rental managers:
  - whether vendor overbilling or missed billbacks is a top-three monthly cost;
  - how UK management agreements structure markups, fees, VAT and owner pre-approval;
  - whether turnover cleans are guest-funded;
  - whether managers would use owner-charge explanations.
- Current platform and partner coverage. The brief's statements about Guesty and Topkey must be re-checked against their live documentation and a demo before any positioning claim. I did not verify them.
