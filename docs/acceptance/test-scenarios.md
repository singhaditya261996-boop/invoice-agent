# Acceptance: test scenarios and sign-off

Each user story in the [PRD](../prd.md#5-user-stories) is turned into acceptance criteria, and each
criterion into scenarios that are checked automatically, by hand, or both. A test named here is
checked by `tests/test_docs.py` to exist, so this page cannot quietly drift from the suite.

**Verified by:** a test name runs in `pytest` · **Gate 1** is the rules-only evaluation of all 500
invoices · **Gate 2** is the same with half the invoices deliberately misread · **Manual** was done
by hand in the UI.

## US-01 — Submit a batch and see which invoices need attention

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| 1.1 | Every invoice submitted gets an outcome; none is dropped | 500 invoices with POs and receipts in, 500 outcomes and 200 exceptions out | `test_demo_batch_processes_everything`, `test_dashboard_metrics` | Pass |
| | | A batch submitted as JSON is processed | `test_create_batch_from_json` | Pass |
| | | An invoice that stops the checks still reaches the queue and the audit; a PO with no value escalates | `test_an_invoice_that_cannot_be_processed_is_escalated_not_lost`, `test_a_po_with_no_value_escalates_instead_of_crashing` | **Failed, then passed** — [DEF-24](defect-log.md#def-24) |
| 1.2 | Malformed input is refused with a reason, not processed | Invoice given both or neither of structured data and a document | `test_invoice_input_needs_exactly_one_form` | Pass |
| | | Structured invoice with missing fields | `test_invalid_structured_invoice_is_not_processed` | Pass |
| | | Structured invoice whose lines do not add up is escalated | `test_structured_invoices_whose_lines_do_not_add_up_are_not_approved` | **Failed, then passed** — [DEF-20](defect-log.md#def-20). This row used to cite the test above, which never checked it |
| | | Adding to a batch that is still processing | `test_cannot_add_to_a_batch_still_processing` | Pass |
| 1.3 | Clean invoices and exceptions are told apart correctly | All 500 against ground truth | `test_offline_pipeline_matches_ground_truth`, Gate 1 | Pass (100%) |
| 1.4 | The queue opens on what needs review, least confident first | API order and filters | `test_results_filtering_and_triage_order` | Pass |
| | | Hosted demo opens on "Needs review": 20 escalations, 82% up to 98% | Manual | Pass |
| 1.5 | A sampled batch represents every exception type and variant | Sample of 40 | `test_stratified_sample_covers_every_variant_and_keeps_duplicate_originals` | Pass |

## US-02 — Each exception explains itself, with evidence

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| 2.1 | Every escalation has a brief: found, checked, unresolved, recommended action, evidence | Result detail via the API | `test_result_detail_and_evidence_links` | Pass |
| | | E02 invoice DOC-0144 in the hosted demo shows all five sections and names the PO approver | Manual | Pass |
| 2.2 | No figure in a brief comes from the model | Model writes the narrative; facts stay template-filled | `test_brief_narrative_from_llm_keeps_template_facts` | Pass |
| | | A narrative quoting a number that is not in the facts is discarded | `test_a_brief_quoting_a_number_that_is_not_in_the_facts_is_discarded`, `test_a_brief_that_only_quotes_the_facts_is_kept` | **Failed, then passed** — [DEF-23](defect-log.md#def-23) |
| 2.3 | Evidence links reach the source invoice, matched PO, goods receipt and competing POs | Links on a result resolve | `test_result_detail_and_evidence_links` | Pass |
| 2.4 | An invoice that cannot be read reliably gets a manual-entry brief, not a guess | Misread amount | `test_misread_amount_triggers_manual_entry` | Pass |
| | | Extracted but below the confidence bar | `test_low_confidence_extraction_escalates_without_classifying` | Pass |
| | | Document uploaded with no model available | `test_uploaded_document_without_llm_goes_to_manual_entry` | Pass |

## US-03 — Override the agent with a reason

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| 3.1 | Confirming an escalation is one click and is not an override (D-12) | Approve an E02 without reclassifying | `test_confirming_an_escalation_is_not_an_override` | Pass |
| | | In the UI: no reason field appears and Save is enabled | Manual | Pass |
| 3.2 | Changing the category, or reversing an autonomous decision, requires a reason code | API refuses an override with no reason | `test_override_requires_reason_code` | Pass |
| | | In the UI: reclassifying shows the reason list, disables Save until one is chosen, and says it will be recorded as an override | Manual | Pass |
| 3.3 | "Other" requires a note (D-05) | UI: the note becomes required and Save stays disabled | Manual | Pass |
| | | API: "other" with no note, or a blank one | `test_other_as_a_reason_requires_a_note` | **Failed, then passed** — [DEF-13](defect-log.md#def-13) |
| 3.4 | Reversed autonomous decisions are counted separately | Reject an invoice the agent approved | `test_reversing_an_auto_approval_counts_on_dashboard` | Pass |
| 3.5 | A review is kept | API appends it to the review log | `test_confirming_an_escalation_is_not_an_override` | Pass |
| | | Hosted demo: the override survives a reload and is labelled as an override | Manual | Pass |

## US-04 — The manager's dashboard

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| 4.1 | Volumes by type, actions, confidence, suppliers and override reasons, with targets shown by icon and text | Dashboard figures | `test_dashboard_metrics` | Pass |
| | | All panels present; each target carries ✓ or ! with text | Manual | Pass |
| 4.2 | Autonomy recommendations need 40 reviews and a confidence bound, never apply themselves, and never promote ineligible categories (D-16) | Evidence rules | `test_small_samples_cannot_move_the_boundary`, `test_a_clean_record_over_enough_reviews_recommends_widening`, `test_the_same_rate_on_a_thinner_sample_does_not`, `test_reversed_autonomous_decisions_recommend_narrowing`, `test_some_categories_are_never_promoted_however_good_the_evidence`, `test_recommendations_never_apply_themselves` | Pass |
| | | A category the agent could only settle by paying the wrong amount is never recommended for autonomy; the missing action is recommended instead (D-18) | `test_accuracy_does_not_unlock_categories_whose_bill_is_wrong` | **Failed, then passed** — [DEF-16](defect-log.md#def-16) |
| | | The wording never claims accuracy the evidence does not support | `test_an_ineligible_category_is_not_flattered_when_it_is_also_unreliable`, `test_ineligible_categories_are_called_reliable_only_on_enough_evidence` | **Failed, then passed** — [DEF-14](defect-log.md#def-14) |
| 4.3 | No figure on the dashboard misleads | Processing time is hidden when responses were replayed | `test_dashboard_latency_is_not_reported_for_replayed_batches` | **Failed, then passed** — [DEF-15](defect-log.md#def-15) |
| 4.4 | The policy sandbox names exactly what a rule change would move | Unchanged policy changes nothing | `test_unchanged_policy_changes_nothing` | Pass |
| | | Widening autonomy, loosening tolerance, raising the approval bar | `test_widening_the_autonomy_boundary_shows_what_it_would_settle`, `test_loosening_tolerance_moves_invoices_from_e02_to_e01`, `test_raising_the_approval_bar_sends_work_back_to_analysts` | Pass |
| | | Allowing E03: 17% → 21%, one invoice (£1,197.36) named as paid without a human | Manual | Pass |
| | | Allowing E03 or E07 says the invoices would be paid exactly as billed, and that the bill is wrong | `test_sandbox_says_when_resolving_means_paying_the_wrong_amount` | **Failed, then passed** — [DEF-16](defect-log.md#def-16) |

## US-05 — A complete audit trail

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| 5.1 | Every decision has a complete audit record | All 500 records | `test_audit_record_is_complete` | Pass |
| 5.2 | The trail exports as JSON and CSV, including auto-approvals on their own | Both formats | `test_audit_export_json_and_csv` | Pass |
| 5.3 | Model calls are recorded: model, tokens, replayed or not, attempts, errors | Both providers | `test_claude_llm_request_shape_and_recording`, `test_gemini_request_shape_and_token_accounting` | Pass |

## US-06 — Flag uncertainty instead of guessing

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| 6.1 | No invoice with a problem is approved automatically | All 500, rules only | `test_never_auto_approves_a_problem_invoice`, Gate 1 | Pass (0 false approvals) |
| | | Every invoice misread | `test_simulated_misreads_never_lead_to_unsafe_approval` | Pass |
| | | Half the invoices misread | Gate 2 | Pass (186 of 186 caught) |
| | | Cases the synthetic data cannot contain: repeat billing, goods missing from the receipt, another currency, a reformatted invoice number | `test_a_po_is_not_approved_again_once_it_has_been_billed`, `test_one_penny_does_not_hide_a_second_full_bill`, `test_goods_missing_from_the_receipt_count_as_not_received`, `test_a_different_currency_is_never_approved`, `test_invoice_number_formatting_does_not_hide_a_duplicate` | **Failed, then passed** — [DEF-17](defect-log.md#def-17) to [DEF-21](defect-log.md#def-21) |
| | | A delivery note that mentions rejected goods, read by the model as fine | `test_the_model_cannot_clear_a_warning_in_a_delivery_note` | **Failed, then passed** — [DEF-25](defect-log.md#def-25) |
| 6.2 | The model cannot widen its own authority | Model picks the root cause; rules pick the action | `test_overlapping_discrepancies_use_llm_but_rules_decide_action` | Pass |
| | | Model names a cause the checks did not find | `test_llm_root_cause_outside_findings_is_ignored` | Pass |
| 6.3 | Model failures fall back to rules; transient errors are retried first | Refusal, failure, retry, no model | `test_claude_llm_refusal_falls_back`, `test_gemini_failure_falls_back_to_rules`, `test_gemini_retries_transient_errors_then_succeeds`, `test_document_without_llm_escalates_for_manual_entry` | Pass |
| 6.4 | Thresholds behave as decided | Tolerance, supplier override, bands, boundary | `test_tolerance_is_smaller_of_pct_and_absolute`, `test_supplier_tolerance_override_changes_outcome`, `test_confidence_bands`, `test_autonomy_boundary` | Pass |
| 6.5 | Duplicate protection survives misreads (D-09, D-10) | Resubmitted invoice whose original awaits manual entry | `test_resubmission_of_invoice_awaiting_manual_entry_is_not_approved` | Pass |
| 6.6 | Confidence never relies on colour alone | Each band shows a percentage and a word | Manual | Pass |

## Shadow mode — [brief 002](../briefs/002-shadow-mode.md)

Not a PRD user story: it is the first step of the model card's deployment plan. The agent proposes,
analysts decide, and the two are compared before any autonomy is switched on.

| # | Acceptance criterion | Scenario | Verified by | Result |
|---|---|---|---|---|
| S.1 | With shadow mode off, nothing changes | Default is off; every existing test and both gates still pass | `test_shadow_mode_is_off_by_default`, Gate 1, Gate 2 | Pass |
| S.2 | With it on, nothing is approved or rejected automatically, and every invoice reaches the queue | 24-invoice batch in shadow mode | `test_shadow_batch_decides_nothing_automatically` | Pass |
| | | All 500 invoices in shadow mode | `test_shadow_mode_over_the_full_dataset_proposes_the_expected_actions` | Pass |
| S.3 | The agent's proposal and confidence are kept and labelled as a proposal, including in the audit trail | Proposals match what the same batch decides with shadow mode off | `test_shadow_proposals_match_what_the_agent_would_have_done` | Pass |
| | | Invoice screen shows "The agent would have approved this" with its confidence | Manual | Pass |
| | | A request can turn shadow mode on, but not off when the server has it on | `test_a_request_can_turn_shadow_mode_on_but_not_off` | **Failed, then passed** — [DEF-22](defect-log.md#def-22) |
| 3a | Invoices that could not be read have no proposal | Documents with no model, in shadow mode | `test_unreadable_invoices_have_no_proposal_and_are_counted_separately` | Pass |
| S.4 | An analyst decision is recorded as agreement or disagreement, and needs a reason code only if the classification changes (D-12, D-17) | Approve a proposed approval; reject one; reclassify one | `test_shadow_reviews_record_agreement_without_becoming_overrides` | Pass |
| | | In the UI: no decision is pre-selected, and the saved review says whether it agreed | Manual | Pass |
| S.5 | The dashboard shows agreement by category and by proposed action, and lists every would-have-been false approval | Rejected and held proposals listed; wrongful rejections listed separately | `test_shadow_report_counts_agreement_and_lists_what_would_have_gone_wrong` | Pass |
| | | Shadow panel on the dashboard after a mix of decisions | Manual | Pass |
| S.6 | The policy sandbox still works on a shadowed batch | Same answers as on the same batch without shadow mode | `test_policy_sandbox_reports_proposals_on_a_shadowed_batch` | Pass |
| S.7 | The hosted demo is unchanged | The frozen batch is not in shadow mode | `test_hosted_demo_batch_is_not_shadowed` | Pass |

---

## Billback auditor: [brief 005](../briefs/005-billback-auditor.md)

| # | Acceptance criterion | Verified by | Result |
|---|---|---|---|
| B.1 | Every seeded case of each of the seven types is flagged; no clean record is flagged | `test_every_seeded_problem_is_flagged_and_no_clean_record_is` | Pass |
| B.2 | The headline case is stated in money (£1,200 against a £950 quote) | `test_the_headline_case_is_stated_in_money`; e2e "billback states the quote overrun in money" | Pass |
| B.3 | A check that cannot run is listed with its reason and never passes | `test_a_check_that_could_not_run_is_said_so_never_passed` | Pass |
| B.4 | No figure in an owner explanation comes from a model; rewording that adds a number is discarded | `test_no_figure_in_an_owner_explanation_is_invented` | Pass |
| B.5 | Unverifiable items are stated to the owner; a mismatched invoice is never described as agreeing | `test_unverified_items_are_stated_in_the_owner_explanation`, `test_a_mismatched_invoice_is_not_described_as_agreeing` | Pass |
| B.6 | A manager approves or edits before anything would go on a statement; approval is blocked while the record is flagged | `test_an_owner_explanation_cannot_be_approved_until_its_flag_is_resolved`; e2e checks 10 to 12 | Pass |
| B.7 | Separate from the AP pipeline and switchable | `test_the_scenario_is_separate_and_can_be_switched_off` | Pass |

## Research-driven controls: [brief 004](../briefs/004-research-driven-controls.md)

Written before the code.

| # | Acceptance criterion | Verified by | Result |
|---|---|---|---|
| R.1 | An invoice with no matched PO lists every PO-dependent check as not checked, reason "no purchase order matched" | `test_no_po_lists_po_checks_as_not_checked` | Pass |
| R.2 | A matched PO with no goods receipt lists the receipt checks as not checked, reason "no goods receipt found" | `test_no_goods_receipt_lists_receipt_checks_as_not_checked` | Pass |
| R.3 | No auto-approval when a required check did not run, at any threshold | `test_no_auto_approval_when_a_required_check_did_not_run_even_with_loose_thresholds` | Pass |
| R.4 | Every audit row carries the not-checked list (empty when all ran) | `test_audit_rows_carry_not_checked_actor_and_versions` | Pass |
| R.5 | The review screen shows Passed, Found a problem and Not checked as separate groups | Screenshot review | Pass (manual) |
| R.6 | Same settings give the same `settings_version`; different tolerance gives a different one | `test_settings_version_is_stable_and_changes_with_settings` | Pass |
| R.7 | A human row records the agent's proposal and the person's decision, with both actors | `test_audit_rows_carry_not_checked_actor_and_versions` | Pass |
| R.8 | Controller summary totals match the dashboard | `test_controller_summary_matches_the_dashboard` | Pass |
| R.9 | A resent invoice in a later batch is caught and never auto-approved | `test_a_resent_invoice_in_a_later_batch_is_caught` | Pass |
| R.10 | A monthly bill with a new invoice number each month is not flagged | `test_recurring_monthly_bills_are_not_duplicates` | Pass |
| R.11 | Reliance experiment builds offline, logs seeded wrong recommendations, randomises condition per tester | `test_reliance_experiment_is_offline_seeded_and_randomised` | Pass |
| R.12 | The scoring script works on a committed sample run | `test_reliance_report_scores_the_sample_run` | Pass |

## Review workflow — [brief 003](../briefs/003-review-workflow.md)

| # | Acceptance criterion | Verified by | Result |
|---|---|---|---|
| W.1 | Discrepancy stated in money first | `test_sample_shows_the_headline_discrepancy`; e2e "verdict states the discrepancy in money" | Pass |
| W.2 | Every figure and sentence labelled with its source | Screenshot review (`docs/upgrade/screens/`) | Pass (manual) |
| W.3 | No percentage confidence where a person decides | Screenshot review; `_unresolved` no longer appends a score | Pass, except AI-written text recorded before the change may still quote one |
| W.4 | Notes required where payment stops | `test_decisions_that_stop_payment_need_a_note`; e2e "confirm is disabled until a note is written" | Pass |
| W.5 | Approver rule and segregation of duties | `test_an_analyst_cannot_approve_above_the_po_but_an_approver_can`, `test_the_person_who_sent_it_cannot_approve_it`, `test_large_invoices_need_an_approver_even_when_clean`; e2e checks 7–9 | Pass |
| W.6 | History kept, exported, survives restart | `test_every_decision_is_kept_and_exported`, `test_batches_and_decisions_survive_a_restart`; e2e "history shows after a reload" | Pass |
| W.7 | Nothing carries over between invoices; drafts survive | Investigation is keyed per invoice; e2e "unsaved note restored after navigating away" | **Failed, then passed**: [DEF-26](defect-log.md#def-26) |
| W.8 | Double submission recorded once | `test_a_double_click_records_one_decision`; e2e "a double confirm records one decision" | Pass |
| W.9 | Phone: no horizontal scrolling | e2e "no horizontal scrolling on a phone" | Pass |
| W.10 | No new false approvals | Gate 1, Gate 2, `tests/test_payment_safety.py` | Pass. v2 held-out found 3 more gaps, fixed: [DEF-27–29](defect-log.md#def-27) |

---

## Sign-off — portfolio upgrade, 25 December 2026

Checks run with Claude Code, for review by the repo owner.

| Check | Result |
|---|---|
| `pytest` | 166 passed |
| Gate 1 and Gate 2 | Pass: 0 false approvals, 186 of 186 misreads caught |
| v2 held-out, `4e4f7be` (unbiased) | 4 false approvals, 0 false rejections |
| v2 held-out, `3b5e06f` (post-hoc) | 1 false approval (zero-rated books charged VAT; D-22) |
| E2E journeys (`app/frontend/e2e/journeys.mjs`) | 15 of 15 |
| Frontend type-check and both builds | Pass |
| Hosted demo | Rebuilt. 5 VAT briefs fall back to template text: the advice they were recorded against was corrected |

## Sign-off — 10 December 2026

Checks run with Claude Code and reviewed by the repo owner. The release under test is this commit:
the changes listed below on top of `8f2a65e`.

**Automated**

| Check | Result |
|---|---|
| `pytest` | 89 passed |
| Gate 1 — all 500 invoices, rules only | All 7 thresholds pass; 0 false approvals |
| Gate 2 — half of invoices misread | 186 of 186 payment-affecting misreads caught; 0 unsafe approvals |
| Frontend type-check and production build | Pass |
| Hosted-demo build (`VITE_DEMO_DATA=1`) | Pass |

**Manual.** Nine scenarios. Those under US-01 to US-03, 4.1 and 6.6 ran on the live hosted demo.
The sandbox scenario (4.4), and a re-check of the dashboard after the fixes, ran on a local build of
the hosted demo.

**Found in this pass**

- [DEF-13](defect-log.md#def-13): the API accepted "Other" as an override reason with no note.
- [DEF-14](defect-log.md#def-14): the dashboard said the agent reads a category "reliably" on too
  little evidence, and the hosted demo still showed wording fixed in October.
- [DEF-15](defect-log.md#def-15): the hosted dashboard reported a median processing time of 0 ms.
- A missing test, not a defect: [DEF-05](defect-log.md#def-05) was fixed in October without a
  regression test. One now exists.

All three were fixed and retested, and the hosted demo's frozen data was regenerated.

**Accepted at sign-off, not fixed**

- Not validated on real invoices; all figures come from synthetic data (model card, limitation 1).
- Calibration error 14.5% against a target under 5%. Reported, deliberately not gated (D-04).
- Auto-resolution 17% on the demo batch and a 32.5% ceiling against a 40–60% target (D-01, open).
- Adversarial invoices are out of scope (failure taxonomy).

**Decision.** Accepted for the hosted demo and the repository. Not for production use; the model
card lists what would have to be true first.

## Sign-off — shadow mode, 10 December 2026

Checks run with Claude Code and reviewed by the repo owner, against the pull request that adds
shadow mode ([brief 002](../briefs/002-shadow-mode.md), [D-17](../decision-log.md#d-17-shadow-mode-measures-agreement-not-overrides)).

| Check | Result |
|---|---|
| `pytest` | 99 passed, including one test per acceptance criterion S.1–S.7 |
| Gate 1 and Gate 2, shadow mode off (the default) | Unchanged: all thresholds pass; 0 false approvals; 186 of 186 misreads caught |
| All 500 invoices, shadow mode on | Nothing decided automatically; every proposal and classification matches the ground truth |
| Frontend type-check, production build and hosted-demo build | Pass |

**Manual.** In a local shadow batch replaying the recorded pilot (27 invoices): the batch header
shows the mode, and every invoice is waiting for review with its proposal under "Escalated". An E01
invoice reads "I would have approved this invoice for payment" at 97%, with nothing pre-selected.
Rejecting it needed no reason code and was saved as differing from the proposal. After five
decisions the dashboard showed 40% agreement, two would-have-been false approvals worth £4,052.32
(one rejected, one held), and one wrongful rejection listed separately. The policy sandbox gave the
same answer as on the unshadowed batch (17% → 21% with E03 allowed). The hosted-demo build is
unchanged and logs no errors.

**Found and fixed while testing.** On the shadow dashboard, the auto-resolution tile still showed its
40–60% target, which means nothing when the agent decides nothing; it now says so instead. The
category table's first column was headed "Proposal"; it now reads "Exception type".

**Decision.** Accepted for merge. The hypothesis in brief 002 is untested until a pilot with real
analysts.

## Sign-off — D-18 and product documents, 10 December 2026

Checks run with Claude Code and reviewed by the repo owner.

| Check | Result |
|---|---|
| `pytest` | 101 passed, including the two DEF-16 regression tests |
| Gate 1 and Gate 2 | Unchanged: all thresholds pass; 0 false approvals; 186 of 186 misreads caught |
| Frontend type-check, production build and hosted-demo build | Pass |
| Links and anchors across every document | None broken |

**Manual.** On a local build of the hosted demo, the feedback panel now leads with "Build the action
that would let the agent resolve E03" and badges E03 "Accurate, but needs a new action". In the policy
sandbox, allowing tax errors names the five invoices (£14,199.04) and says that each would be paid
exactly as billed, with the bill being what is wrong. Both README screenshots were retaken.

**Decision.** Accepted for merge.

## Sign-off — payment safety, 19 December 2026

Checks run with Claude Code, for review by the repo owner in the pull request.

| Check | Result |
|---|---|
| `pytest` | 133 passed, 32 of them in the new `tests/test_payment_safety.py` |
| Wrong approvals reproduced in the audit | All now escalate |
| Deliberate code changes | The 8 that no test caught in the audit, and 5 that remove the new checks: all 13 caught |
| Gate 1 and Gate 2 | Unchanged: all thresholds pass; 0 false approvals; 186 of 186 misreads caught |
| Every invoice misread | Unchanged: 369 of 369 caught |
| Hosted demo | All 27 recorded results and 48 policy scenarios identical to before |
| Frontend type-check and both builds | Pass |

**Correction to earlier sign-offs.** They reported "0 false approvals" without saying that the test data
could not contain several obvious cases. Row 1.2 also cited a test that did not check what it claimed.

**Not fixed here.** Duplicates across batches, a PO with a zero total, and ordinary invoices that
escalate with the wrong reason. See the [failure taxonomy](../failure-taxonomy.md#known-weaknesses-not-yet-mitigated).

## Sign-off — crashes and delivery notes, 19 December 2026

Checks run with Claude Code, for review by the repo owner in the pull request.

| Check | Result |
|---|---|
| `pytest` | 139 passed |
| Gate 1, Gate 2 and every invoice misread | Unchanged: 0 false approvals; 186 of 186 and 369 of 369 caught |
| Hosted demo | All 27 recorded results and 48 policy scenarios identical to before |
| Frontend type-check and both builds | Pass |

**Found while fixing.** Once failed invoices appeared in the results, the policy sandbox re-ran them and
failed for the whole batch. It now handles them the same way as the batch does.
