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
