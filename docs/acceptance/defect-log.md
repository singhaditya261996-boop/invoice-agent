# Defect log

Every defect found in InvoiceAgent so far, written so someone else could reproduce it, with how it
was fixed and how the fix was retested. Most were found by the evaluation or a live run rather than
by unit tests, which is the point of having both.

The first eight commits were made together on 30 September, after the initial build, so defects
found during that build are listed against the commit that contains the fix.

| ID | Severity | Summary | Found by | Fixed in | Retest |
|---|---|---|---|---|---|
| [DEF-01](#def-01) | Critical | Duplicate of an invoice awaiting manual entry was auto-approved | Extraction-error simulation | `d0af66b` | Pass |
| [DEF-02](#def-02) | Critical | Renumbered duplicate approved after a misread date | Extraction-error simulation | `d0af66b` | Pass |
| [DEF-03](#def-03) | High | Crash writing a brief for a partly-readable invoice | Evaluation run | `d0af66b` | Pass |
| [DEF-04](#def-04) | High | `503` from an overloaded model was not retried | Live pilot | `b465779` | Pass |
| [DEF-05](#def-05) | Medium | Latency distorted by replayed and retried calls | Live pilot review | `b465779` | Pass (test added 10 Dec) |
| [DEF-06](#def-06) | High | Feedback loop recommended automating payments above the PO | Simulated review history | `8f2a65e` | Pass |
| [DEF-07](#def-07) | Low | Feedback loop called a 40%-overridden category reliable | Simulated review history | `8f2a65e` | Pass |
| [DEF-08](#def-08) | Medium | Minimum sample made widening impossible | Working the statistics by hand | `8f2a65e` | Pass |
| [DEF-09](#def-09) | Medium | API sample took the first N invoices, not a representative mix | Comparing UI hint to API | `8e263b3` | Pass |
| [DEF-10](#def-10) | Low | Test data: VAT errors not in whole pence; rate printed "17.500%" | Reading generated invoices | `7a8e586` | Partly covered |
| [DEF-11](#def-11) | Low | Test data: rendered invoices upper-cased supplier names, cut descriptions | Reading generated invoices | `7a8e586` | No regression test |
| [DEF-12](#def-12) | Low | Test data: E01 could not be generated within tolerance on large POs | Generator invariant test | `7a8e586` | Pass |
| [DEF-13](#def-13) | Medium | API accepted "Other" as an override reason with no note | Acceptance pass, 10 Dec | This release | Pass |
| [DEF-14](#def-14) | Low | Dashboard claimed accuracy on too little evidence; hosted demo showed stale wording | Acceptance pass, 10 Dec | This release | Pass |
| [DEF-15](#def-15) | Low | Hosted dashboard reported 0 ms processing time | Acceptance pass, 10 Dec | This release | Pass |
| [DEF-16](#def-16) | High | Feedback loop recommended letting the agent pay short deliveries in full | Working through the auto-resolution decision, 10 Dec | This release | Pass |
| [DEF-17](#def-17) | Critical | One PO could be approved several times | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-18](#def-18) | Critical | Goods missing from the receipt were treated as delivered | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-19](#def-19) | Critical | Invoice in another currency approved against the PO | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-20](#def-20) | High | Structured invoice approved although its lines did not add up | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-21](#def-21) | Critical | A reformatted invoice number hid a duplicate | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-22](#def-22) | High | A request could switch off the server's shadow mode | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-23](#def-23) | Medium | A brief could quote a figure the model invented | Audit by a separate AI agent, 18 Dec | PR #4 | Pass |
| [DEF-24](#def-24) | High | An invoice that crashed disappeared from the queue and the audit | Audit by a separate AI agent, 18 Dec | PR #5 | Pass |
| [DEF-25](#def-25) | High | The model could clear a genuine delivery warning | Audit by a separate AI agent, 18 Dec | PR #5 | Pass |

Severity: **Critical** — money paid wrongly · **High** — wrong outcome or crash, or advice that would
lead to one · **Medium** — misleading data or lost work · **Low** — cosmetic or test-data only.

---

### DEF-01

**Duplicate of an invoice awaiting manual entry was auto-approved.** Critical.

- **Steps.** Process an invoice whose amount is misread, so it goes to manual entry. Then process a
  correctly read resubmission of the same invoice.
- **Expected.** The resubmission is escalated as a possible duplicate.
- **Actual.** It was auto-approved. Invoices awaiting manual entry were left out of the
  duplicate-check history, so it matched nothing. Three invoices in the simulation would have been
  paid twice.
- **Fix.** Invoices awaiting manual entry are kept as *unverified*; any strong link to one escalates
  ([D-09](../decision-log.md#d-09-invoices-awaiting-manual-entry-stay-in-the-duplicate-check-history)).
- **Retest.** `test_resubmission_of_invoice_awaiting_manual_entry_is_not_approved`; Gate 2.

### DEF-02

**Renumbered duplicate approved after a misread date.** Critical.

- **Steps.** Simulate misreads; a duplicate with a new invoice number has its date misread outside
  the ±1-day window.
- **Expected.** Escalated as a possible duplicate.
- **Actual.** Auto-approved: neither the number nor the date linked it to the original.
- **Fix.** The same PO billed again for the same amount is flagged on any date, and escalated rather
  than rejected ([D-10](../decision-log.md#d-10-the-same-po-billed-twice-for-the-same-amount-is-a-duplicate-signal-on-any-date)).
- **Retest.** `test_simulated_misreads_never_lead_to_unsafe_approval`; Gate 2.

### DEF-03

**Crash writing a brief for a partly-readable invoice.** High.

- **Steps.** An invoice is extracted, but with confidence below the threshold.
- **Expected.** A manual-entry brief.
- **Actual.** `KeyError: None` in the reporter, which assumed either a classification or no invoice.
- **Fix.** Manual-entry briefs are built from the extraction result, naming the invoice and the
  arithmetic that failed.
- **Retest.** `test_low_confidence_extraction_escalates_without_classifying`.

### DEF-04

**`503` from an overloaded model was not retried.** High.

- **Steps.** Live pilot, third sitting, while the provider returned `503 UNAVAILABLE`.
- **Expected.** Wait and retry, as for throttling.
- **Actual.** Five calls fell straight through to rules; three invoices the model could have read
  went to manual entry.
- **Fix.** Transient server errors are retryable alongside throttling
  ([brief 001](../briefs/001-retry-transient-model-errors.md)). Re-running the sitting recovered all
  but one.
- **Retest.** `test_gemini_retries_transient_errors_then_succeeds`, `test_gemini_failure_falls_back_to_rules`.

### DEF-05

**Latency distorted by replayed and retried calls.** Medium.

- **Steps.** Score a run that mixes replayed, retried and fresh model calls.
- **Expected.** Median latency of fresh, first-attempt calls.
- **Actual.** Replays (milliseconds) flattered the median; retries (mostly backoff) inflated it.
- **Fix.** Each call records its attempts; latency is measured only on invoices with neither, and the
  report says how many that was.
- **Retest.** No regression test existed until the 10 December acceptance pass added
  `test_latency_ignores_replayed_and_retried_calls`.

### DEF-06

**Feedback loop recommended automating payments above the PO.** High.

- **Steps.** Run the autonomy recommendations over the simulated review history.
- **Expected.** E02 (amount over tolerance) is never recommended for autonomy.
- **Actual.** Analysts rarely override E02, so it was recommended for widening. A low override rate
  shows the agent categorises E02 correctly; it does not make paying above the PO a machine's call.
- **Fix.** A fixed set of categories is eligible for autonomy, whatever the evidence
  ([D-16](../decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself)).
- **Retest.** `test_some_categories_are_never_promoted_however_good_the_evidence`.

### DEF-07

**Feedback loop called a 40%-overridden category reliable.** Low.

- **Steps.** An ineligible category with a 40% override rate.
- **Expected.** No claim that the agent reads it reliably.
- **Actual.** "The agent reads this category reliably…"
- **Fix.** The claim depends on the override rate.
- **Retest.** `test_an_ineligible_category_is_not_flattered_when_it_is_also_unreliable`. The fix was
  incomplete; see DEF-14.

### DEF-08

**Minimum sample made widening impossible.** Medium.

- **Steps.** A category with zero overrides across the 20-review minimum.
- **Expected.** Can be recommended for widening.
- **Actual.** It never could be: 0 of 20 still has a 16% upper bound, above the 10% bar then set.
- **Fix.** Minimum raised to 40 reviews; bar tied to the PRD's own 15% override target.
- **Retest.** `test_a_clean_record_over_enough_reviews_recommends_widening`,
  `test_the_same_rate_on_a_thinner_sample_does_not`, `test_wilson_bound_shrinks_with_evidence`.

### DEF-09

**API sample took the first N invoices, not a representative mix.** Medium.

- **Steps.** Create a batch with a limit, as the UI suggests for a quick look.
- **Expected.** Every exception type represented, as the UI hint says.
- **Actual.** The first N invoices in file order.
- **Fix.** The API and the evaluation share one stratified sampler.
- **Retest.** `test_stratified_sample_covers_every_variant_and_keeps_duplicate_originals`.

### DEF-10

**Test data: VAT errors not in whole pence; rate printed "17.500%".** Low.

- **Actual.** Transposed-digit VAT errors produced sub-penny amounts, and rates printed with trailing
  zeros.
- **Fix.** Rounded to pence; rates normalised.
- **Retest.** Partly: `test_tax` checks every E07 error is material and every other invoice's VAT is
  exact. Pence rounding of the error itself is not asserted.

### DEF-11

**Test data: rendered invoices upper-cased supplier names and cut long descriptions.** Low.

- **Actual.** Rendered documents did not look like the structured invoice they came from, so
  extraction would have been tested against the wrong text.
- **Fix.** Column widths fit the content; names keep their case.
- **Retest.** No regression test. The 27-invoice live pilot read every field correctly, which it
  could not have done with truncated text.

### DEF-12

**Test data: E01 could not be generated within tolerance on large POs.** Low.

- **Actual.** On large POs the £50 cap is under 0.1% of the total, so no in-tolerance variance was
  possible at the generator's minimum.
- **Fix.** E01 invoices are drawn from POs up to £40,000.
- **Retest.** `test_amount_vs_po`.

### DEF-13

**API accepted "Other" as an override reason with no note.** Medium. Found 10 December.

- **Steps.** `POST /batches/{id}/results/{doc}/review` with `{"decision": "reject", "reason": "other"}`
  and no note, on an auto-approved invoice.
- **Expected.** `422`: D-05 says a note is required for "Other".
- **Actual.** `201`, recorded as an override with no explanation. The UI enforced the rule; the API
  did not, so anything calling the API directly could add unexplained overrides to the feedback loop.
- **Fix.** The API refuses "other" with a missing or blank note.
- **Retest.** `test_other_as_a_reason_requires_a_note`. The UI behaviour was re-checked by hand.

### DEF-14

**Dashboard claimed accuracy on too little evidence; hosted demo showed stale wording.** Low.
Found 10 December.

- **Steps.** Open the hosted demo's dashboard and read the autonomy recommendations.
- **Expected.** No category described as read "reliably" unless the evidence supports it.
- **Actual.** Two problems.
  1. E05, overridden 20% of the time (above the 15% target), was described as read reliably. The
     code had been fixed under DEF-07, but the hosted demo's frozen data was generated before the
     fix and never regenerated.
  2. E06, on 30 reviews (below the 40 needed for any recommendation), was also called reliable. The
     DEF-07 fix compared the rate to the target but ignored sample size.
- **Fix.** "Reliable" now needs the same evidence as widening: at least 40 reviews and a 95% upper
  bound under 15%. The hosted demo's data was regenerated.
- **Retest.** `test_ineligible_categories_are_called_reliable_only_on_enough_evidence`; re-checked on
  a local build of the hosted demo.
- **Follow-up.** Frozen demo data can lag the code. Regenerate it with any change to `app/` that
  alters API output.

### DEF-15

**Hosted dashboard reported 0 ms processing time.** Low. Found 10 December.

- **Steps.** Open the hosted demo's dashboard.
- **Expected.** No latency figure for a batch whose model responses were all replayed.
- **Actual.** "Median processing time 0 ms per invoice." The same mistake as DEF-05, in the
  dashboard instead of the evaluation.
- **Fix.** The dashboard measures only invoices with fresh, first-attempt calls, and says why no
  figure is shown when there are none.
- **Retest.** `test_dashboard_latency_is_not_reported_for_replayed_batches`; re-checked on a local
  build of the hosted demo.

### DEF-16

**Feedback loop recommended letting the agent pay short deliveries in full.** High. Found 10 December.

- **Steps.** Open the hosted demo's dashboard. With a clean simulated record on E03 (4% overridden
  over 150 reviews), the first recommendation read "Let the agent resolve E03 on its own". In the
  policy sandbox, allow "+ quantity" or "+ tax".
- **Expected.** No recommendation to let the agent settle an exception it can only settle wrongly,
  and a sandbox that says what "settled" would mean.
- **Actual.** The only autonomous action for E03 and E07 is to approve the invoice as billed. Every
  E03 invoice bills the full PO quantity for a short delivery, and every E07 carries the wrong VAT.
  Following the recommendation would have paid for goods never received. The sandbox reported these
  as ordinary approvals; across all 500 invoices, allowing both would approve £290,284.38 of wrong
  bills.
- **How it was found.** Not by a test: the tests asserted that the recommendation fired. It came out
  of working through the open auto-resolution decision (D-01) with the sandbox's numbers, and then
  reading what the generator puts in the invoices those numbers counted. It is the same mistake as
  DEF-06 one level down: DEF-06 separated accuracy from authority; this separates accuracy from
  having an action that is correct.
- **Fix.** E03 and E07 are recommended for autonomy only once the action that settles them correctly
  exists; until then the loop recommends building it. The sandbox says that those invoices would be
  paid exactly as billed and that the bill is wrong
  ([D-18](../decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions)).
- **Retest.** `test_accuracy_does_not_unlock_categories_whose_bill_is_wrong`,
  `test_sandbox_says_when_resolving_means_paying_the_wrong_amount`. The widening mechanism is still
  tested, as it would behave once the actions exist. Hosted demo regenerated and re-checked.

### DEF-17

**One PO could be approved several times.** Critical. Found 18 December, like DEF-18 to DEF-23, in an
audit run by a separate AI agent, using cases the synthetic data cannot contain.

- **Steps.** A £1,000 PO is billed at £1,000, then £1,005 ten days later, then £995.
- **Expected.** The second and third go to a person.
- **Actual.** All three were auto-approved. Each was compared with the whole PO on its own, and the
  duplicate check needs an exact amount or invoice number.
- **Fix.** Earlier bills on the PO count towards it
  ([D-19](../decision-log.md#d-19-a-po-remembers-what-has-been-billed-and-anything-past-its-total-escalates)).
- **Retest.** `test_a_po_is_not_approved_again_once_it_has_been_billed`,
  `test_one_penny_does_not_hide_a_second_full_bill`,
  `test_the_model_cannot_explain_away_an_overbilled_po`. Clear duplicates are still rejected:
  `test_an_exact_resubmission_is_still_rejected_as_a_duplicate`.

### DEF-18

**Goods missing from the receipt were treated as delivered.** Critical.

- **Steps.** A goods receipt that is empty, or leaves out a line the invoice bills for.
- **Expected.** E03, escalated.
- **Actual.** Auto-approved at 100%: the quantity check skipped lines it could not find.
- **Fix.** Not listed means not received. The invoice screen shows "not listed" and marks the mismatch.
- **Retest.** `test_goods_missing_from_the_receipt_count_as_not_received`.

### DEF-19

**Invoice in another currency approved against the PO.** Critical.

- **Steps.** A EUR invoice with the same numbers as a GBP PO.
- **Expected.** Escalated.
- **Actual.** Auto-approved at 100%. Currency was stored and never compared.
- **Fix.** A different currency escalates, with its own advice. Nothing is converted.
- **Retest.** `test_a_different_currency_is_never_approved`, `test_currency_formatting_is_not_a_difference`.

### DEF-20

**Structured invoice approved although its lines did not add up.** High.

- **Steps.** Submit JSON whose lines do not match the subtotal, or where quantity × price is not the
  line total.
- **Expected.** Escalated. The acceptance scenarios said this was tested.
- **Actual.** Auto-approved at 100%. The arithmetic check ran only on documents read by the model, and
  the cited test only checked for missing fields.
- **Fix.** The same check runs on every invoice. The scenario now cites a test that covers it.
- **Retest.** `test_structured_invoices_whose_lines_do_not_add_up_are_not_approved`.

### DEF-21

**A reformatted invoice number hid a duplicate.** Critical.

- **Steps.** `INV-001`, then `INV001` for a slightly different amount.
- **Expected.** Escalated as a possible duplicate.
- **Actual.** Auto-approved at 97%.
- **Fix.** Spaces, punctuation and case are ignored when comparing numbers. A match found only that way
  escalates and never causes an automatic rejection.
- **Retest.** `test_invoice_number_formatting_does_not_hide_a_duplicate`,
  `test_a_reformatted_number_alone_never_causes_an_automatic_rejection`.

### DEF-22

**A request could switch off the server's shadow mode.** High.

- **Steps.** Run the server with shadow mode on. Create a batch with `"shadow_mode": false`.
- **Expected.** The batch is still shadowed.
- **Actual.** It ran with automatic decisions on.
- **Fix.** A request can turn shadow mode on, never off.
- **Retest.** `test_a_request_can_turn_shadow_mode_on_but_not_off`.

### DEF-23

**A brief could quote a figure the model invented.** Medium. Several documents said this was impossible.

- **Steps.** A model reply to the brief prompt that contains an amount not in the facts.
- **Expected.** The invented figure never reaches the analyst.
- **Actual.** It was shown unchanged. No recorded brief contained one, but nothing prevented it.
- **Fix.** A narrative quoting any number that is not in the facts is discarded for the template.
- **Retest.** `test_a_brief_quoting_a_number_that_is_not_in_the_facts_is_discarded`,
  `test_a_brief_that_only_quotes_the_facts_is_kept`. All 23 recorded briefs are still accepted.

### DEF-24

**An invoice that crashed disappeared from the queue and the audit.** High.

- **Steps.** Send an invoice against a PO with a total of £0.00, such as a blanket order.
- **Expected.** It goes to a person.
- **Actual.** The checks stopped on a division by zero. The batch said "complete, 1 failed", but the
  invoice was in neither the review queue nor the audit export. A later copy could not be matched to it.
- **Fix.** A PO with no value escalates with its own advice. Any other unexpected error also escalates,
  appears in the queue and the audit, and is kept for duplicate checks. Evaluation runs still stop on an
  error, so bugs are not hidden there.
- **Retest.** `test_a_po_with_no_value_escalates_instead_of_crashing`,
  `test_a_zero_value_invoice_without_a_po_does_not_crash`,
  `test_an_invoice_that_cannot_be_processed_is_escalated_not_lost`.

### DEF-25

**The model could clear a genuine delivery warning.** High.

- **Steps.** A receipt showing full quantities, with the note "12 units rejected". The model replies that
  there is no shortfall.
- **Expected.** Escalated, because the note and the quantities disagree.
- **Actual.** Auto-approved at 100%. The model's answer replaced the keyword rule.
- **Fix.** The model can add a warning but not clear one
  ([D-20](../decision-log.md#d-20-the-model-can-raise-a-delivery-warning-but-not-clear-one)).
- **Retest.** `test_the_model_cannot_clear_a_warning_in_a_delivery_note`,
  `test_the_model_can_still_add_a_warning_the_keywords_miss`,
  `test_gr_notes_model_cannot_clear_a_keyword_warning`.

### DEF-26

**The review form kept the previous invoice's choices.** High.

- **Steps.** Pick a decision and exception type on one invoice, then open the next from the queue.
- **Expected.** A blank form for the new invoice.
- **Actual.** The previous selections stayed, because the page was not re-created per invoice. Visible in baseline screenshots 05–09, which show "E02" preselected on unrelated invoices. Found by two upgrade reviewers.
- **Fix.** The investigation is keyed by invoice. Unsaved drafts are stored per invoice, not per page.
- **Retest.** e2e "after deciding, the next invoice opens"; "unsaved note restored after navigating away".

### DEF-27

**Line prices that offset each other were approved.** High. Found by v2 held-out `price-10`.

- **Steps.** Both lines are off the PO price in opposite directions, and the total equals the PO.
- **Expected.** Escalated: the invoice does not match what was ordered.
- **Actual.** Auto-approved. Only the total was compared.
- **Fix.** New `offsetting_prices` check (E02).
- **Retest.** `test_line_prices_that_offset_each_other_are_not_approved`.

### DEF-28

**Goods received before they were ordered were approved.** Medium. Found by v2 held-out `conflicting_evidence-05`.

- **Fix.** New `receipt_date` check.
- **Retest.** `test_goods_received_before_they_were_ordered_are_not_approved`.

### DEF-29

**A delivery note saying "Quarantined… do not pay" was approved.** High. Found by v2 held-out `conflicting_evidence-03`.

- **Fix.** The keyword rule now covers quarantine, hold, awaiting, disputed, "do not pay" and "pending inspection/sign-off".
- **Retest.** `test_delivery_notes_that_say_not_to_pay_are_not_approved`.

### DEF-30

**An analyst could approve an invoice with no PO, a closed PO or undelivered goods, with no note.** High. Found by the final finance-operations review.

- **Fix.** These need the approver role. Approving any exception needs a note ([D-28](../decision-log.md#d-28-approval-authority-follows-what-authorised-the-spend-and-the-agents-limit-is-stated)).
- **Retest.** `test_unauthorised_or_unreceived_spend_needs_an_approver`, `test_approving_an_exception_needs_a_note`.

### DEF-31

**A corrected resubmission of a rejected invoice could be auto-rejected as a duplicate.** Medium. Found by the same review.

- **Fix.** If a person rejected the earlier copy, the new one is escalated as a possible resubmission.
- **Retest.** `test_a_resubmission_after_a_person_rejected_it_is_never_auto_rejected`.

### DEF-32

**A looser threshold auto-approved an invoice with no goods receipt.** High. Found while verifying the independent research's claim B01.

- **Fix.** Checks that did not run block auto-approval at any threshold ([D-25](../decision-log.md#d-25-a-check-that-did-not-run-blocks-auto-approval-at-any-threshold)).
- **Retest.** `test_no_auto_approval_when_a_required_check_did_not_run_even_with_loose_thresholds`.
