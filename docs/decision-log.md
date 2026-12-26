# Decision log

Product-level trade-offs and their rationale. D-01 to D-06 are from the original PRD; D-07 onwards
were made while building, and each one names the evidence that forced it, or says there is none yet.

## D-01: Autonomy boundary set at a conservative threshold

**Decision.** The agent auto-resolves only E01 (amount within tolerance) and E04 (clear duplicates)
in the MVP. All other exception types are escalated with a recommendation.

**Alternatives.** (a) Auto-resolve anything above 90% confidence. (b) Never auto-resolve; always
escalate with a recommendation.

**Rationale.** Option (a) exposes the business to financial risk before the agent has earned trust
through observed accuracy. Option (b) reduces the product to a classification tool rather than an
agent. The middle path auto-resolves only the lowest-risk exceptions, letting analysts verify the
agent's judgement on harder cases before autonomy widens. The boundary should widen over time based
on measured override rates per exception type.

**Addendum (v1.1).** Two consequences surfaced in the build.

1. *The 40–60% auto-resolution target cannot be reached under this rule.* E01 and E04 are 65 of the
   200 exceptions in the PRD's own distribution, so the ceiling is **32.5%** even for a perfect
   agent. Three ways forward: accept a lower MVP target; allow the "conditional" cases below; or
   treat widening autonomy, as this decision already plans, as how the target is eventually met.
   **Closed by [D-18](#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions):**
   the target is reached by building the actions E03 and E07 need, not by allowing the agent to
   approve them as billed.
2. *E03 and E07 are always escalated.* The exception table in the data spec calls them
   "conditionally" auto-resolvable (E03 when the goods receipt confirms a partial delivery, E07 when
   recalculation resolves it), which contradicts this decision. The build follows D-01. Allowing
   both would raise the ceiling to 57.5% (55% measured), but only by approving bills that are wrong:
   see D-18.

## D-02: Tolerance thresholds are configurable, not hardcoded

**Decision.** Amount tolerance defaults to 1% or £50, whichever is smaller, configurable per
supplier or cost centre.

**Rationale.** Different suppliers and spend categories have different acceptable variance. £50 on a
£500,000 infrastructure invoice is negligible; the same £50 on a £200 stationery order is 25% and
should be flagged. Percentage-only or absolute-only thresholds fail in one direction or the other.
"Whichever is smaller" defaults to caution.

**As built.** `Settings.tolerance_for(supplier_id, cost_centre)`: a supplier override beats a cost
centre override beats the default.

## D-03: LLM used selectively, not end-to-end

**Decision.** Model calls are restricted to extraction, ambiguous classification, goods-receipt
notes interpretation, and escalation brief generation. All matching, validation and single-exception
classification use deterministic logic.

**Alternatives.** (a) End-to-end model pipeline processing the whole invoice in one prompt.
(b) Fully deterministic system with template-based extraction.

**Rationale.** Option (a) is expensive, non-deterministic for auditable steps, and harder to debug.
Option (b) fails on extraction because invoice layouts vary too much for templates. The hybrid uses
the model where it adds value and deterministic logic where reliability and auditability matter more.

**As built.** Every model-backed step has a rule-based fallback, so the agent still works when the
API is unavailable, a response is refused, or no cached response exists. An `offline` mode makes
this the default for tests and for a deterministic baseline.

## D-04: Confidence scores are calibrated, not raw model probabilities

**Decision.** The confidence shown to the analyst is a calibrated probability, not a raw model
output. Calibration is measured and reported in the evaluation framework.

**Rationale.** LLMs are poorly calibrated; a raw 90% may correspond to 70% actual accuracy. Showing
uncalibrated confidence erodes trust, because analysts notice when "90% confident" calls are wrong
30% of the time.

**As built.** Each classification records a raw score and a calibrated score. The calibration table
is fitted from evaluation results by isotonic regression and is currently the identity, because
fitting it on rules-generated data where the agent makes no mistakes would push every score to
about 99.7% and erase the uncertainty signal on genuinely ambiguous cases. It should be fitted on
the live run. See [evaluation framework](evaluation-framework.md#calibration).

## D-05: Override reasons are structured, not free text

**Decision.** When an analyst overrides the agent, they choose from a predefined list of reason
codes, with an optional free-text note.

**Rationale.** Free text is hard to aggregate and learn from. Structured codes enable automated
analysis of where the agent fails most often, which feeds the feedback loop.

**As built.** Eight reason codes. A reason is required only when the analyst actually overrides
(see D-12), and the note is required for "Other". Reviews are appended to `var/reviews.jsonl` and
summarised on the dashboard.

## D-06: Asymmetric error costs reflected in the escalation threshold

**Decision.** The auto-approve confidence threshold (95%) is higher than the auto-reject threshold
for duplicates (85%). Ambiguous cases default to escalation.

**Rationale.** A false approval costs money. A false rejection of a duplicate costs an analyst five
minutes to verify. A false escalation costs two minutes to confirm. The thresholds reflect that
asymmetry: very sure before approving, moderately sure before rejecting a duplicate, escalate
anything uncertain.

---

## D-07: Test data follows the rules, not the data spec, where they conflict

**Decision.** Where the synthetic data specification contradicts the decision rules, the generator
follows the rules and the deviation is documented.

- E01 invoices carry a variance strictly inside the D-02 tolerance, not the spec's 0.1–2%.
- PO and goods-receipt counts follow from the invoice mix (501 and 476, not 200 each).

**Rationale.** Ground-truth labels have to agree with the rules the agent is scored against,
otherwise the evaluation punishes correct behaviour. A 1.5% variance labelled E01 is E02 by D-02,
and the agent would be marked wrong for applying the tolerance it was given. On counts: E01 and E02
are defined as invoice total versus PO total, so each invoice bills one whole PO, and 500 invoices
need roughly 470 POs. 36 further POs carry no invoice, as realistic noise for fuzzy matching.

**Full detail.** [data/generator/README.md](../data/generator/README.md).

## D-08: Where a supplier name difference becomes E08

**Decision.** Legal-suffix and formatting differences ("Ltd" vs "Limited", case, punctuation, "&"
vs "and") are clean. Initialisms, subsidiaries, parent entities, trading names and typos of two or
more characters are E08. One-character typos are not generated.

**Rationale.** The data model calls typos a "minor variation" while the data spec lists them under
E08, and the two cannot both hold. The line is drawn at whether the difference could indicate a
*different legal entity*, which is what makes E08 a payment risk. One-character typos sit exactly on
the line, so the test set does not assert an answer for them.

## D-09: Invoices awaiting manual entry stay in the duplicate-check history

**Decision.** An invoice flagged for manual data entry is recorded as *unverified* rather than
dropped. A later invoice from a similar supplier that matches it on invoice number, PO reference, or
amount and date is escalated as a possible duplicate — never auto-approved, and never auto-rejected.

**Evidence.** The extraction-error simulation found three invoices being paid twice: the original
was misread and set aside for manual entry, so a clean resubmission found nothing to match against
and was auto-approved. Regression test:
`tests/test_pipeline.py::test_resubmission_of_invoice_awaiting_manual_entry_is_not_approved`.

**Rationale.** An invoice that has been received exists, whether or not the system could read it.
Its fields are unreliable, so any single strong link is enough to hold the later invoice for a
human, and unreliable data must never be enough to reject one automatically.

## D-10: The same PO billed twice for the same amount is a duplicate signal on any date

**Decision.** A second invoice for the same amount against the same PO is flagged regardless of
date, and escalated rather than auto-rejected.

**Evidence.** In the simulation, a misread invoice date moved a duplicate outside the ±1-day window,
and a renumbered duplicate was then approved.

**Rationale.** A PO billed in full once should not be billed in full again, and that fact does not
depend on a date the system may have misread. It is escalated, not rejected, because two equal
instalments against one PO can be legitimate — the same asymmetry as D-06.

## D-11: Extraction confidence is multiplied into classification confidence

**Decision (provisional).** The agent's confidence in a classification is multiplied by its
confidence in the extraction that produced it.

**Consequence.** With a model reporting 95% extraction confidence, no E01 reaches the 95%
auto-approve bar, so document input auto-resolves 12.5% of exceptions where structured input
resolves 32.5%.

**Open question.** The simulation shows the arithmetic consistency checks catch misreads on their
own, which suggests the multiplication double-counts extraction risk. Two ways forward: fit the
calibration table on the live run (D-04's intended mechanism), or stop multiplying once the
consistency checks pass. **Deferred until there is live extraction data to fit against.**

## D-12: Confirming an escalation is a review, not an override

**Decision.** An analyst decision is recorded as an override only when it changes the agent's
classification or reverses a decision the agent made autonomously. Approving an escalated invoice
after checking it is a review. A reason code is required only for overrides.

**Rationale.** The override rate is a measure of agent accuracy (PRD target: under 15%). Counting
routine confirmations as overrides would inflate it and make the metric useless. It would also put a
mandatory dropdown in front of the most common action an analyst takes, which conflicts with
"overriding should take fewer clicks than investigating from scratch" (trust design §7.1).

## D-13: Claude Opus 5, with server-side refusal fallbacks

**Decision.** The default model is `claude-opus-5` with `fallbacks: "default"`, so a refused request
is retried server-side on another model rather than failing.

**Rationale.** Anthropic's current guidance is to default to the most capable model and not to
downgrade for cost without measuring. The projected cost is $7–$33 for a 500-invoice document run
(£0.011–£0.052 per invoice against a £0.15 target), so cost does not force a cheaper model. The
model and effort level are single settings, and the evaluation reports cost per invoice, so this can
be revisited with measurements.

## D-14: Batches are in-memory; only reviews persist

*Superseded by [D-23](#d-23-batches-and-every-decision-are-saved-to-disk).*

**Decision.** Batch results live in the API process. Analyst reviews are appended to a JSONL log.

**Rationale.** MVP scope: the demo dataset reprocesses in about a second, so losing batches on
restart costs nothing. Override data is the one thing that cannot be regenerated, because it comes
from people, so it is the one thing written to disk. A real deployment needs a database for both.

## D-15: A second provider, for evaluation only

**Decision.** Gemini is supported behind the same interface as Claude, selected with
`--provider google`. Claude remains the default and the model the product is designed around.

**Rationale.** Anthropic API credit was not available, and an unexercised extraction step was the
biggest hole in the evaluation. A free provider made it possible to run real documents through the
whole pipeline and see the model-written briefs, which is worth more than another synthetic run.
The provider seam is small — one class implementing `json(task, system, content, schema)` plus a
schema translation — so this costs little and keeps the default honest.

**Constraint on the results.** Any figure produced this way describes that model. Every document
reporting pilot numbers names the model beside them, and the shipping-model run remains outstanding.
The free tier allows 20 requests per model per day, which is why the pilot is 27 invoices, built
over four sittings; each reuses the earlier sittings' recorded responses so quota goes only on
invoices not yet measured.

## D-16: Autonomy is recommended by evidence, never widened by the agent itself

**Decision.** The agent measures its own override rate per exception category and recommends where
the autonomy boundary should move. A person applies the change. Three guards:

1. **A minimum of 40 reviews per category.** Below that the sample cannot support a recommendation.
2. **The test uses the upper bound of the override rate, not the rate itself** (Wilson, 95%), so a
   short lucky run cannot look like evidence. Widening requires 95% confidence that the category's
   true override rate is already under the PRD's own 15% target.
3. **Some categories are never eligible, whatever the evidence.** E02, E05, E06 and E08 stay with a
   human permanently. (D-18 adds a fourth guard: E03 and E07 are eligible only once the product has
   an action that settles them at the right amount.)

**Rationale.** D-01 always intended the boundary to widen on measured override rates, but nothing
measured them. The first two guards are about statistics; the third is the product judgement.

The simulated review history made the point concretely: analysts almost never override E02 (amount
over tolerance), so a naive rule recommended automating it. But a low override rate means the agent
*categorises* E02 correctly — it says nothing about whether a machine should authorise paying more
than the purchase order allows. Override rate measures accuracy; autonomy is a question of
authority. The eligible set is therefore drawn from the exception taxonomy's own "always escalate"
column rather than from any metric.

**Why the agent never applies its own recommendation.** An agent that expands its authority on the
strength of its own metrics is exactly the failure this product exists to avoid, and the audit story
to a controller would be indefensible. The recommendation names the change; the policy sandbox
quantifies it; a manager makes it.

## D-17: Shadow mode measures agreement, not overrides

**Decision.** In shadow mode the agent records what it would have done and decides nothing; every
invoice goes to an analyst. The analyst's decision is compared with the proposal:

1. **Agreement** means the analyst kept the agent's classification and carried out its proposal —
   approved a proposed approval, rejected a proposed rejection. A proposed escalation asked for a
   person, so any decision carries it out.
2. **Disagreeing with a proposal is not an override.** Only a changed classification is, and only
   that needs a reason code.
3. **A hold on a would-be approval counts against the agent** until it is resolved.
4. **The proposal is shown, but no decision is pre-selected.**
5. **Shadow mode is set once, when a batch is created.**

**Rationale.**

- *Not an override.* The override rate (D-12) measures whether the agent classified an invoice
  correctly, and an override reverses something the agent did. In shadow mode it did nothing, so
  there is nothing to reverse. Folding disagreement into the override rate would mix two measures,
  and would put a mandatory reason code in front of the most common thing a shadow analyst does.
  Agreement is reported on its own, by proposal and by exception type.
- *Holds.* A held invoice is one a person was not ready to pay. Counting it as agreement would
  flatter the agent on exactly the cases that matter.
- *Anchoring.* Showing the proposal invites analysts to agree with it, which inflates agreement. The
  alternative — hide the proposal until the analyst has decided — measures independent judgement
  better, but it also hides the evidence the agent assembled, and the screen stops being a useful
  place to work. The build shows the proposal and pre-selects nothing. **If agreement in a pilot
  looks implausibly high, anchoring is the first suspect, and a blind variant is the test.**
- *Per batch.* A batch that mixed executed and proposed decisions could not be compared with
  anything. Reading the setting once makes every batch one or the other.

**What it is for.** The first step of the deployment plan in the model card: show a customer the
agent agreeing with their own team, on their own invoices, before any autonomy is switched on. The
dashboard lists every invoice the agent would have paid that an analyst stopped, with the value, and
separately every proposed rejection an analyst approved. The policy sandbox works on a shadowed batch
by comparing proposals, so a manager can also see what each autonomy setting would have done.

**Evidence.** None from users yet: this is design reasoning, and a pilot is the test of it.
[Brief 002](briefs/002-shadow-mode.md) states the hypothesis and what would falsify it.

## D-18: The auto-resolution target is reached by building actions, not by widening permissions

**Decision.** This closes the open question in D-01.

1. **The MVP target is restated** as roughly a third of exceptions settled without an analyst (32.5%
   measured), alongside 73% of all invoices decided without a human.
2. **The route to 40–60% is two new actions,** not wider permissions for the action that exists:
   - *E07 (tax errors):* return the invoice to the supplier for corrected VAT — a rejection with a
     reason, which the product can almost do already;
   - *E03 (short deliveries):* settle at the quantity actually delivered — a part-payment, which
     needs the payment side to support it.
3. **Until each action exists, its category is not recommended for autonomy,** however accurate the
   agent is ([DEF-16](acceptance/defect-log.md#def-16)). The policy sandbox still models it, but says
   plainly that the invoices would be paid exactly as billed and that the bill is wrong.

**Evidence.** The policy sandbox over all 500 invoices, under today's thresholds:

| Option | Exceptions settled without an analyst | Newly paid without an analyst | What that payment would be |
|---|---|---|---|
| Today (E01, E04) | 32.5% | — | — |
| Also E03 | 45.0% | 25 invoices, £148,747.90 | Full PO quantity, for short-delivered goods |
| Also E07 | 42.5% | 20 invoices, £141,536.48 | VAT the agent calculated as wrong |
| Both | 55.0% | 45 invoices, £290,284.38 | Both of the above |
| Approval bar lowered to 90% | 32.5% | none | Nothing changes: no invoice sits between 90% and 95% |

The numbers made the original route look attractive: 55% sits inside the target. Reading what the
generator puts in those invoices showed what "resolving" them would mean. Every E03 invoice bills
the full PO quantity while the goods receipt records fewer units. Every E07 invoice carries the wrong
VAT. The only autonomous action the agent has for them is to approve as billed, so the target would
have been met by paying the wrong amounts — and the feedback loop was already recommending it for
E03.

**Rationale.** D-16 separated accuracy from authority. This adds a third question: *is there an
action that resolves the exception correctly?* The original exception table called E03 and E07
"conditionally" auto-resolvable, which implied the answer was yes. It is only yes once the product
can do something other than approve the bill. The data spec's "conditionally" assumed an action
nobody had specified.

**Order.** The E07 action comes first: returning an invoice for correction is a rejection with a
reason, which needs supplier communication but no change to how anything is paid, and a wrong
rejection costs a supplier a resubmission rather than costing money (D-06). E03 needs part-payment
against the goods receipt, which depends on the ERP. See the [roadmap](roadmap.md).

**What would change this.** A customer whose policy is to pay short deliveries in full and claim a
credit note afterwards. That is a real practice, and per-customer configuration could express it —
but the decision would then belong to that customer, on the record, not to a default.

## D-19: A PO remembers what has been billed, and anything past its total escalates

**Decision.** Every invoice matched to a PO counts towards it. If the bills so far plus this one exceed
the PO total plus tolerance, the invoice goes to a person as E02, naming the earlier invoices. When the
same invoice also looks like a duplicate, only the duplicate is reported.

**Evidence.** An audit in December billed a £1,000 PO at £1,000, £1,005 and £995, and all three were
approved ([DEF-17](acceptance/defect-log.md#def-17)). D-10 only catches a repeat of the *same* amount.
The evaluation could not show this, because D-07 gives every PO exactly one invoice.

**Rationale.**

- *Escalated bills count too.* The agent doesn't know what an analyst later decided. Counting a bill that
  was turned down costs a review. Missing one that was paid costs money (D-06).
- *The duplicate finding wins.* Two findings for one fact would lower the confidence of a clear duplicate
  from 98% to 83%, below the 85% needed to reject it automatically.
- *E02, not a new code.* The PO would be overspent, which is what E02 means, and E02 is never settled
  automatically (D-16). Currency differences and lines that don't add up use E02 for the same reason, each
  with its own advice.

**What this is not.** Part-billing support. A first part-bill still escalates because it doesn't match the
whole PO. Handling that properly means matching against what is left on the PO, line by line. The running
total also covers one batch only, because nothing is stored between batches (D-14).

## D-20: The model can raise a delivery warning, but not clear one

**Decision.** Delivery notes are read by both the keyword rule and the model. If either sees a shortfall,
the invoice goes to a person. When they disagree, the brief says so.

**Evidence.** With the note "12 units rejected" and a model that answered "no shortfall", the invoice was
approved at 100% ([DEF-25](acceptance/defect-log.md#def-25)). The model never touched the autonomy rules.
It removed the finding before they ran, which had the same effect.

**Rationale.** D-03 gives the model language, not authority. Deciding that a warning can be ignored is
authority.

**Cost.** Until now the model's best use here was clearing false alarms such as "nothing missing". Those
notes now go to a person, with or without a model. That is the trade D-06 already makes: a review costs
minutes, and paying for rejected goods costs money. None of the 284 notes in the synthetic data is
affected, so the size of that cost on real notes is unknown.

## D-21: Paying more than the PO needs an approver, and a person cannot check their own work

**Decision.** People now have five decisions instead of three:
- approve;
- reject;
- hold;
- send to approver;
- request credit note.

Some decisions are restricted:
- **Approving above the PO needs the approver role.** This covers an invoice above its PO on amount, billed-to-date, PO value, an unordered line, currency or offsetting line prices.
- **So does any invoice over £10,000** (`analyst_approval_limit`).
- **The person who sent an invoice to the approver cannot approve it.**
- **Reject, hold and request credit note each need a note.**
- **A repeat submission within ten seconds is recorded once.**

**Evidence.**
- The upgrade audit's AP review: approve/reject/hold does not match how exceptions are actually resolved. The usual outcomes are a credit note, waiting for a receipt, or the budget holder's sign-off (`docs/upgrade/audit/reviewer-b-ap-and-finance-ops.md`).
- The competitor research: approval routing and segregation of duties are standard in AP tools (`docs/upgrade/research/`).
- The previous screen let anyone approve an invoice £2,000 above its PO with a typed name.

**Rationale.** D-06 says a wrong approval costs money and a wrong escalation costs minutes. An analyst approving spend the PO never authorised is a wrong approval, made by a person instead of the agent. The rule sits on the server, so the UI cannot be bypassed.

**Cost and limits.**
- Identity is a name and a role picked in the browser. That is a demo stand-in for sign-in: the server enforces the rules for whatever role is claimed. A real deployment needs authentication.
- The £10,000 limit is a placeholder, not a researched figure.

## D-22: Certainty is shown as a band, and correct reduced-rate VAT still goes to a person

**Decision.**
- **No percentages.** The classification score is no longer shown as a percentage anywhere a person decides: not in the queue, the investigation screen or the brief text. The UI shows high, medium or low, labelled as a rule score, not a probability.
- **Reduced-rate VAT escalates.** Invoices whose VAT is not 20% on every line still escalate, even when 0% or 5% is correct for the goods. The advice and the suggested next step now say to confirm the rate, not to demand a corrected invoice.

**Evidence.**
- *Certainty.* D-04 already found the score uncalibrated. The live pilot measured 10.2% calibration error. The baseline screens showed "97% High" on invoices that needed a person, which reads as "97% likely fine".
- *VAT.* The v2 suite labels correct zero-rated and reduced-rate invoices as safe to approve: dev tax-03, held-out tax-04 and tax-05. The old advice told analysts to request a corrected invoice, which is wrong for zero-rated books or food.

**Rationale.**
- *Certainty.* A number that looks like a probability but isn't one misleads the person making the decision.
- *VAT.* Approving reduced-rate lines needs to know what the goods are. Rules can't know that, and letting the agent approve them would widen its autonomy, which needs evidence (D-16). The cost is three deliberate misses on v2 and a higher review rate.

**Not done.** A model-assisted VAT check that may only add an escalation, following the D-20 pattern. It would catch zero-rated goods charged 20%, the one wrong approval still open on the v2 held-out set.

## D-23: Batches and every decision are saved to disk

**Decision.**
- Each batch is written atomically to `var/batches/<id>.json` when it finishes and after every decision, and is restored on start.
- The restore rebuilds the duplicate history, so a resubmitted invoice is still caught after a restart.
- Every decision is kept in order. The latest one sets the invoice's status.

**Evidence.**
- The upgrade audit: a restart lost every batch and its decisions.
- An audit trail that keeps only the last decision cannot show that an invoice was held, then sent for approval, then approved.

**Rationale.**
- *History.* D-14 kept only reviews on disk because batches could be regenerated. With holds and approvals spread over days, a batch's state is the work itself.
- *Files.* A JSON file per batch is enough for one process and avoids adding a database (a project rule: no unnecessary infrastructure).

**Limit.** One process, no locking. Concurrent writers would need a database.

## D-24: Quality is measured on an independently written held-out set; the 500-invoice benchmark is a regression gate

**Decision.**
- Product quality is reported on `eval/v2`, cases written by an agent that saw only the data schema and the policy, split into dev and held-out.
- The 500-invoice generated benchmark stays as a CI gate, but is no longer quoted as accuracy.
- A held-out figure is quoted as unbiased only for the commit that was scored before anyone looked at the held-out cases.

**Evidence.**
- Every version scores 100% on the generated benchmark, including versions later shown to approve wrongly.
- On v2, development work took dev to zero wrong approvals while held-out still found 4 (`eval/v2/REPORT.md`).

**Rationale.** The generator shares the agent's assumptions, so it cannot find what both get wrong. A held-out set only stays honest if fixes made after reading it are labelled as post-hoc.

## D-25: A check that did not run blocks auto-approval at any threshold

**Decision.** Every validation result lists the checks that could not run, each with its reason: "no purchase order matched" or "no goods receipt found". If any check required for approval is on that list, `apply_autonomy_rules` refuses auto-approval, whatever the confidence or threshold. Reviewers see these checks as their own "Not checked" group, never as passes, and the audit export lists them.

**Evidence.**
- Before this, a missing goods receipt blocked approval only because a confidence factor (0.85) lowered the score below the 95% threshold.
- With the threshold set to 85%, one of the policy sandbox's options, a clean invoice with no goods receipt was approved automatically. Found on 25 December while verifying the independent research's claim B01.
- Design guidance lists "silent pass on missing data" as an anti-pattern (UI-25, UI-02).

**Rationale.** A threshold expresses how sure the rules must be about what they checked. It cannot speak for a check that never ran. Tying the two together made a policy change into a payment-safety change, unseen.

**Cost.** None under default settings: all 500 invoices keep their outcome, and both gates pass. Sandbox scenarios with low thresholds now show fewer approvals, which is the correct answer.

## D-26: Duplicates are checked across uploaded batches; recurring bills are named, and can be recognised behind a setting

**Decision.**
- *Shared history.* Uploaded batches share one invoice history, rebuilt in order from saved batches on restart, and duplicate checks run against it. Demo replays do not share it, because they re-run the same fixed sample.
- *Recurring bills.* A bill on the same PO for the same amount with a new invoice number, at least 25 days after the earlier one, is described as a probable recurring bill instead of a bare duplicate. With `recognise_recurring_bills` on, it raises no duplicate finding at all. The setting defaults off.
- *Dashboard.* It counts duplicate flags, and how many people confirmed or dismissed them.

**Evidence.**
- *Cost of duplicates.* Duplicate payments are the costliest AP error in the public record (AP-051, AP-052).
- *Noisy warnings.* Users say most duplicate warnings are recurring bills, which trains them to ignore warnings (AP-003 to AP-005).
- *Scope gap.* The README listed within-batch checks as a limitation.

**Rationale.**
- *Why the setting defaults off.* Dropping a warning can let an invoice be paid that is escalated today, so CLAUDE.md rule 3 puts it behind a setting that keeps today's behaviour.
- *Why little would change today.* In this engine a recurring bill on a blanket PO still escalates as a part-bill (D-19).
- *The flag counts.* They make the warning's precision visible, which is the complaint incumbents face.

**Limits.**
- History covers invoices processed by this tool only.
- One process, no locking (D-23).

## D-27: The property scenario is a separate billback auditor, not purchase-order matching

**Decision.**
- *Removed.* The earlier property example mapped rate card to purchase order and task log to goods receipt. Its data is re-homed as a facilities-services AP sample.
- *Added.* Short-term rental work is now a separate module, `scenarios/str_billback`, with its own data model shaped like Guesty's public API, seven deterministic checks, owner-charge explanations and its own decision log.
- *Tolerance.* An expense may exceed its rate card or agreed quote by 5% (`billback_rate_tolerance`). Owner markups must match the management agreement exactly.

**Evidence.**
- *No POs.* The independent research found no purchase order object in Guesty's Open API or help centre, and lists PO matching for vacation rentals under features to avoid.
- *The real gap.* It found expense-on-task without a documented rate check or approval step, and one first-hand complaint about billing back completed tasks (GU-001).
- *What is already served.* The bigger pains, payout, statements and trust accounting, are served by existing tools.

**Rationale.** Reusing the AP engine with renamed fields looked efficient but described a workflow the domain does not have. A separate module shows the same principles in a model that fits:
- facts from deterministic checks;
- not-checked states;
- a person's decision before money moves;
- explanations whose figures trace to records.

It also keeps the speculative work removable.

**Cost and limits.**
- *Placeholder figures.* The 5% tolerance and the 25-day recurring interval (D-26) are placeholders, not researched figures.
- *Untested need.* Evidence for the need is moderate at best, and untested with any manager (AS04, AS13, AS14).
- *Partner territory.* Topkey already sells billback into Guesty, so a platform may see this as partner territory.

## D-28: Approval authority follows what authorised the spend, and the agent's limit is stated

**Decision.**
- *Approver role.* Approving an invoice now also needs the approver role when no PO authorises the spend (E05), when the PO is closed (E06), or when the invoice bills for goods or work not yet received (E03).
- *Notes.* Approving any invoice with an exception needs a note.
- *Resubmissions.* An invoice resembling one a person rejected is escalated, not auto-rejected, because it may be the corrected resubmission.
- *Agent limit.* A new setting, `agent_approval_limit`, caps the size of invoice the agent may approve alone. It defaults to none, today's behaviour, and the controller summary says so in words.

**Evidence.** The final finance-operations review of 25 December found:
- an analyst could approve an invoice with no PO and ten checks not run, without a note;
- a rejected invoice resent with a PO reference scored 0.90 as a duplicate and would be auto-rejected;
- the agent auto-approves invoices of any size, while a person needs the approver role above £10,000. On the synthetic set that is 103 of 340 automatic approvals.

**Rationale.** Spend that no open PO and receipt cover is the budget holder's call. The agent limit is not switched on here: removing about 30% of automatic approvals is a trade-off for the owner. Hiding the inconsistency would be worse than either choice, so it is reported.

**Cost.** More invoices need an approver: no-PO, closed-PO and short-delivery approvals. That is the control a finance team would expect, at the price of slower approvals for those categories.
