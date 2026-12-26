# Reviewer B: AP practitioner and finance operations review (baseline)

Independent review of the baseline InvoiceAgent, written from the point of view of the people who would use it
and answer for it, not the people who built it. Two perspectives, labelled separately:

1. **AP analyst**: an experienced UK accounts payable professional who works an exception queue every day
   (ERP plus spreadsheets, supplier queries, month-end).
2. **Finance operations manager**: owns the AP team's SLA, controls and audit outcomes.

**What this is based on.** The read-only code snapshot (`baseline-snapshot/`), the baseline screenshots in
`docs/upgrade/baseline/`, and the recorded demo data in `app/frontend/public/demo/`. I did not run a live
batch. Where a point comes from general UK AP practice rather than from this repository, it is marked
**[practice]**. These are simulated expert opinions, not real customer validation.

---

## Verdicts

### 1. AP analyst

*"It's a well-built triage screen. Then it stops at the point where my actual work starts."*

The invoice screen is better than most ERP exception screens I've used. It shows the invoice, PO and goods
receipt lines side by side with the mismatches marked, names the PO approver and the person who booked the
goods in, and writes a short brief that says what it checked and what it couldn't settle
(`04-invoice-escalated-e02.png`, `07-invoice-e03-quantity.png`). That really does save the half hour of
detective work.

But all I can do with an exception is **Approve, Reject or Hold**. That doesn't match how exceptions get
resolved. Fixing a price variance means emailing the budget holder or asking the supplier for a credit note.
A short delivery means paying for what was received and holding the rest. A missing PO goes back to the
requester. The agent *recommends* exactly these steps in its brief, then gives me no way to take them or
to track that I'm waiting on someone. I also can't see due dates, so I can't work the queue against the
payment run. And the matching treats every part-invoice as an exception, so on a real ledger most of my
queue would be noise. As it stands I would use it next to the ERP as a "reading aid", not as my worklist.

### 2. Finance operations manager

*"The autonomy design is careful. The control environment around it isn't there yet."*

I like that the agent may do very little on its own, that the thresholds are asymmetric, and that shadow
mode and the policy sandbox let me see what would be paid wrongly before I switch anything on
(`12-policy-sandbox.png`, `15-shadow-dashboard.png`). That is the right instinct, and it would get a
hearing with my controller.

What would stop me signing it off:

- **Anyone can be anyone.** The "analyst" is a free-text name kept in the browser.
- **No approval authority.** An analyst can approve a £2,228.69 overrun on a £17k PO with no budget-holder
  sign-off recorded. The note field is optional.
- **No value cap on auto-approval.** A clean £23,221.76 invoice was paid with no human involved
  (`03-queue-all.png`, INV-SRL-07184).
- **Thin audit export.** It keeps only the latest decision and leaves out the analyst's note, the time of
  the review and the policy version in force.
- **Agent metrics, not operations metrics.** The dashboard reports on the agent's behaviour. My SLA, ageing,
  value on hold and late-payment exposure aren't there.

**Not ready for a controls walkthrough. Credible as a pilot design.**

---

## The 10 most important weaknesses

Severity scale: **Critical** = would block adoption or create a control failure; **High** = daily friction or
material risk; **Medium** = clear gap, workable around.

### W1. Approve / Reject / Hold is not how AP exceptions are resolved

- **Evidence:** `app/models.py` `Decision` enum (approve, reject, hold only). `InvoicePage.tsx` `ReviewPanel`
  renders three buttons. In `07-invoice-e03-quantity.png` the agent recommends *"pay only for the 23 items
  delivered. Hold the remaining balance"*, and no control on the screen can do that. In
  `04-invoice-escalated-e02.png` it recommends *"verify … with the PO approver, L. Nowak, or request a credit
  note"*, and neither is an action.
- **User impact:** The analyst has to leave the tool to do the real work (email, ERP hold codes, a credit
  note tracker), then come back and press "Approve" or "Hold". It's also unclear what "Approve" means. For
  the short delivery, approving records no amount, so it reads as approval of the full £1,197.36.
- **Severity:** Critical.
- **Recommendation:** Replace the three buttons with **resolution actions specific to each exception type**:
  - *Short-pay / approve received quantity*, with the approved amount calculated and shown.
  - *Route to budget holder / PO approver* for a price or overrun.
  - *Query supplier*, with a drafted message citing the figures.
  - *Request credit note*.
  - *Request receipt* (ask the requester to book in the goods).
  - *Accept suggested PO / re-match*.
  - *Reject and return to supplier*, with a reason.
  - *Hold*, with a reason code.

  Each sets a **waiting state** (awaiting supplier / budget holder / receipt) with an owner and a follow-up
  date.
- **Expected benefit:** The tool becomes the analyst's worklist rather than a reading aid. It also directly
  unlocks D-18: the decision log already concludes that E03 and E07 need these actions.
- **Effort:** L (M for a first slice: short-pay, route to budget holder, query supplier with a draft, hold
  reason).
- **Acceptance criteria:**
  1. On E03, the analyst can approve the received quantity, and the record shows the approved amount
     (e.g. 23 × £33.26 = £764.98 net) and the held amount separately.
  2. On E02, "Route to budget holder" records the approver and leaves the invoice "awaiting approval" until
     a response is recorded.
  3. Every non-approve action requires a reason code.
  4. The queue can filter by waiting state.

### W2. No authorisation model and no segregation of duties

- **Evidence:**
  - `InvoicePage.tsx`: `useStoredState("invoice-agent.analyst", "")`. The identity is a free-text field
    held in localStorage.
  - `model-card.md` §"What would have to be true": *"Persistence, authentication and access control — none
    of which exist here."*
  - An E02 over-tolerance invoice can be approved by the analyst. `main.py` `review_result` treats this as
    a non-override review that needs no reason, and the note is optional.
  - `config.py` has no value limit on `auto_approve`, and INV-SRL-07184 (£23,221.76) was auto-approved
    (`03-queue-all.png`).
  - The same upload carries the POs and goods receipts that the match is checked against
    (`01-batches.png`, "Upload your own batch").
- **User impact:** An auditor would see that the person who clears an exception is not authenticated, has
  no stated authority limit, and can approve spend above the PO without evidence of budget-holder
  approval **[practice: typical delegated-authority / P2P control]**. The "no false approvals" story is
  weakened if a human can bypass the price-variance control with one click.
- **Severity:** Critical (for a finance buyer). Medium for a portfolio demo, provided it is stated plainly.
- **Recommendation:**
  - Introduce roles (AP analyst, AP approver/lead, budget holder) and an **approval matrix**: who may clear
    which exception type up to what value.
  - Over-tolerance price/amount exceptions need a recorded budget-holder approval, or a PO amendment, before
    they can be approved.
  - Add a configurable **auto-approval value ceiling**.
  - Show "You cannot approve this: route to <approver>" instead of an enabled Approve button.
  - Even in the demo, model this with a role switcher; real authentication is out of scope.
- **Expected benefit:** Answers the first question a controller or auditor asks, and makes the human-in-the-
  loop claim defensible.
- **Effort:** M (role switcher + approval matrix + value cap in config).
- **Acceptance criteria:**
  1. With the analyst role, Approve is disabled on E02/E05/E06/E08 above the analyst's limit, with the
     reason shown.
  2. The auto-approval cap lives in `app/config.py` with a decision reference, and an invoice above it
     escalates with "above auto-approval limit".
  3. The audit record holds the approving user's role.
  4. A test asserts that an analyst cannot approve an over-tolerance invoice without an approval record.

### W3. The audit trail would not survive an audit

- **Evidence:**
  - `app/api/state.py` `record_review`: `batch.reviews[review.doc_id] = review` overwrites. The JSONL log
    appends, but the export reads the overwritten map.
  - `app/api/schemas.py` `AuditRecord` has no review note, no review timestamp, no history of earlier
    decisions, no approved amount, no configuration/threshold version, no model/prompt version per
    decision, and no source-document hash.
  - Reject and Hold need no reason unless they reverse the agent (`main.py` `review_result`).
  - The sample `public/demo/audit.csv` header confirms the columns.
  - "Change decision" (`InvoicePage.tsx`) lets anyone re-decide at any time.
- **User impact:** If an auditor samples a paid exception, the export can't show *who decided what, when,
  on what evidence, under which rules, and whether it was changed*. A rejection of a £23k invoice can carry
  no stated reason, which matters when the supplier chases payment.
- **Severity:** High.
- **Recommendation:**
  - Make the review log append-only and export **every** decision event: actor, role, timestamp, action,
    amount, reason, note, previous state.
  - Stamp each agent decision with the policy version (tolerance, thresholds, autonomy set) and model
    identifier.
  - Require a reason code on Reject and Hold.
  - Show the event history on the invoice page.
- **Expected benefit:** Audit sampling becomes possible from the export alone, and the "every decision is
  auditable" claim becomes true.
- **Effort:** M.
- **Acceptance criteria:**
  1. Changing a decision produces two rows in the export, both preserved.
  2. The export includes `review_note`, `reviewed_at`, `policy_version`, `approved_amount`.
  3. Reject or Hold without a reason returns 422.
  4. The invoice page shows a dated timeline of agent and human events.

### W4. The matching logic doesn't reflect how a real three-way match works

- **Evidence:**
  - `app/agent/validator.py` `_check_amount` compares the **invoice subtotal with the full PO total**.
  - `_check_quantities` flags any line where the invoiced quantity ≠ the **PO ordered** quantity, even if it
    equals the received quantity.
  - There is **no line-level unit-price check** anywhere in `app/agent/` (grep for `unit_price` finds only
    the arithmetic check). Two lines whose price changes cancel out leave the subtotal equal to the PO total,
    which is classed "clean" and can be auto-approved.
  - `tools.py` `lookup_goods_receipt` returns **one GR per PO** (a dict keyed by PO number).
  - `model-card.md` limitation 6: part-bills, instalments, credit notes and multiple receipts "escalate,
    often with the wrong reason". Duplicates are checked **within one batch only**.
- **User impact:** On a real ledger, staged deliveries, monthly billing against blanket POs and partial
  invoices are routine **[practice]**. Each would arrive in the queue as an E02/E03 it shouldn't be, which
  buries the real exceptions. Meanwhile, line price drift that nets to zero passes silently. Batch-only
  duplicate checking misses the duplicates that matter most: the same invoice resubmitted weeks later, or
  a PDF plus a posted copy **[practice]**.
- **Severity:** High. The duplicate scope and the missing unit-price check together are Critical for a
  production claim.
- **Recommendation:**
  - Match each invoice line against **received quantity × PO unit price**, with the PO's remaining open
    value as the ceiling (PO total − billed to date).
  - Add a line-level price-variance check with its own tolerance.
  - Support several GRs per PO.
  - Check duplicates against a persistent history of paid and posted invoices, not just the batch.
  - Show "PO value remaining" on the comparison panel.
- **Expected benefit:** Fewer false exceptions on partial billing, price drift caught, and credible
  duplicate prevention: the AP control that saves the most money.
- **Effort:** M for line-level price and partial billing against received quantity. M–L for multi-GR and
  persistent duplicate history.
- **Acceptance criteria:**
  1. An invoice for 23 units, where 30 were ordered and 23 received, at the PO price matches cleanly and
     shows "PO remaining £…".
  2. Two lines with +£100 and −£100 price variances against the PO escalate as a price variance.
  3. Duplicate detection catches a resubmission in a later batch.
  4. A hand-written case for each goes in `tests/test_payment_safety.py`.

### W5. The exception categories are too coarse and sometimes misleading

- **Evidence:**
  - `validator.py` codes all of the following as **E02 "Amount over tolerance"**: currency mismatch, invoice
    line not on PO, broken line arithmetic, zero-value PO, and over-billing against a PO (D-19).
  - **E05 "Missing PO reference"** covers both "no PO at all" (`08-invoice-e05-no-po.png`; DOC-0082
    *"Your order reference: Verbal order"*) and "PO quoted with a typo, correct PO found" (`02-queue.png`:
    007119 quotes PO-2026-57472, matched to PO-2026-574172 at 93%).
  - There is no category for **"awaiting goods receipt"**. In practice this is one of the most common
    three-way-match holds **[practice]**. Here it only lowers confidence on a "clean" invoice
    (`classifier.py`, `missing_gr_confidence_factor`).
  - There are no categories for bank-detail change, missing or invalid VAT number, or invoice addressed to
    the wrong legal entity.
- **User impact:** The code drives the analyst's next step. A mistyped PO is a ten-second fix (accept the
  suggested PO). A verbal order is a policy breach ("no PO, no pay") that goes back to the requester for a
  retrospective PO. Putting both under one label, at the same "High" confidence, sends the analyst to the
  wrong playbook. The same goes for the managers' "exceptions by type" chart (`11-dashboard.png`), which
  can't tell price problems from currency or arithmetic problems.
- **Severity:** High.
- **Recommendation:** Use a taxonomy shaped around resolution paths:
  - price variance, quantity variance, and receipt not yet booked;
  - PO reference wrong (suggested match) vs no PO (non-compliant spend), and PO closed or exhausted;
  - duplicate (exact) vs possible duplicate;
  - VAT rate/calculation vs VAT invoice validity;
  - supplier identity/bank mismatch;
  - bill-to entity mismatch.

  Keep E-codes as stable identifiers, but split the sub-reasons.
- **Expected benefit:** Every category maps to one playbook and one owner. The dashboard then shows where
  the process is breaking (receiving discipline, PO compliance, supplier quality).
- **Effort:** M (taxonomy and UI). Each new check is S–M.
- **Acceptance criteria:**
  1. 007119 and 000493 show "PO reference corrected: confirm suggested PO" with a one-click accept.
  2. 001802 shows "No PO (verbal order)", routed to the requester.
  3. An invoice with no GR on file shows "Awaiting goods receipt", not "OK".
  4. The dashboard separates these categories.

### W6. The queue isn't ordered or labelled for getting the work done

- **Evidence:**
  - `02-queue.png`: the only sort is "Least confident first" (`BatchPage.tsx`, `sort: "confidence"`).
  - The columns have no due date, invoice age, payment-run cut-off, owner or status, although `due_date` is
    in every invoice (`data/synthetic/invoices.json`).
  - The invoice header shows supplier, total and invoice date, but not the due date (`InvoicePage.tsx`
    header; `04-invoice-escalated-e02.png`).
  - 18 of the 20 escalations show a green "High" badge (91–98%), and the badge means confidence in the
    *category*, not in whether the invoice is safe to pay.
  - There is no "next invoice" control: the analyst returns to the queue after every decision.
- **User impact:** **[practice]** An analyst works to the next payment run: invoices due soon, early-payment
  discounts, critical suppliers, high values. "Least confident first" is the order the agent would like,
  not the order the business needs. A green "95% High" on an escalated invoice reads as "safe" to most AP
  staff. Losing the queue position after each decision costs time at 80–150 invoices a day.
- **Severity:** High.
- **Recommendation:**
  - Add due date, days to due/overdue, age in queue, waiting state and owner columns.
  - Default the sort to due date, then value.
  - Rename the confidence column to "Category certainty", or show it only in the detail view. Put a
    risk/priority signal in the queue instead.
  - Add "Save and next" plus keyboard shortcuts.
- **Expected benefit:** The queue can be worked against payment-run deadlines, with fewer late payments and
  fewer misread signals.
- **Effort:** S–M.
- **Acceptance criteria:**
  1. The queue shows due date and overdue flags and sorts by due date by default.
  2. The invoice header shows due date and payment terms.
  3. "Save and next" opens the next unreviewed invoice in the current sort.
  4. No green badge on an escalated invoice suggests it is safe to pay.

### W7. The decision form can carry over another invoice's state (data-integrity defect)

- **Evidence:**
  - In `05-invoice-auto-approved.png` (agent: E01), `06-invoice-duplicate-rejected.png` (E04),
    `07-invoice-e03-quantity.png` (E03), `08-invoice-e05-no-po.png` (E05) and `09-invoice-e08-supplier.png`
    (E08), the "Exception type" dropdown shows **"E02 · Amount over tolerance"**, the code of the invoice
    opened first (`04`). Each screen also shows "Why are you overriding the agent?".
  - In `05` and `06` the agent's own decision is not pre-selected, although `ReviewPanel` intends it to be.
  - Cause in code: `ReviewPanel` initialises `useState(c.code)` once. `useAsync` (`hooks.ts`) keeps the
    previous invoice's data while the next one loads, and `InvoicePage` is not keyed by `docId`, so the
    panel isn't remounted when the route moves directly from one invoice to another.
  - Going back to the queue and clicking an invoice remounts the panel. The defect appears with direct URL
    or hash navigation, which is how the screenshots were captured. I haven't confirmed every click path.
- **User impact:** An analyst moving between invoices could record a false reclassification ("E03 → E02")
  and an "override". That corrupts the override statistics the product relies on to recommend autonomy
  (D-16). It would undermine trust at first sight in a demo.
- **Severity:** High (data integrity). Effort is tiny.
- **Recommendation:** Key `InvoicePage`/`ReviewPanel` by `docId`, and clear `useAsync` data when its deps
  change. Add a UI test that opens invoice A then invoice B and checks B's defaults.
- **Expected benefit:** Override data can be trusted, and demos don't show a wrong category.
- **Effort:** S.
- **Acceptance criteria:**
  1. Opening any invoice by URL after another shows that invoice's own agent code and pre-selected
     decision.
  2. A regression test covers it and names the defect.

### W8. VAT handling would give a UK supplier wrong advice

- **Evidence:**
  - `app/config.py` `vat_rate = 0.20`, a single rate. `tools.py` `recalculate_tax` applies it to every line.
  - The demo invoice PFF26-3854 (`sources/DOC-0040.txt`, Pennine Fresh Foods) bills bottled water and milk.
    The agent recommends *"requesting a corrected invoice … with the VAT amount adjusted to the standard
    rate"* (`results/DOC-0040.json`), i.e. £343.16 across both lines.
  - **[practice]** In the UK, milk is generally zero-rated and bottled water is standard-rated. The correct
    VAT here would be £216.58 (the water line only), not the standard rate on everything.
  - The model card admits zero-rated, reduced-rate and exempt invoices escalate "with wrong advice"
    (`model-card.md` limitation 6).
  - There is no supplier VAT registration number in the `Invoice` model, and no check for a valid VAT
    invoice, reverse charge (e.g. construction CIS) or a de minimis VAT tolerance.
- **User impact:** If the analyst followed the brief, the company would ask a supplier to overcharge VAT. A
  UK AP professional would notice at once and stop trusting the brief. The input-VAT recovery risk (no VAT
  number captured) is a finance-team concern **[practice]**.
- **Severity:** Medium–High. The recommendation is wrong, not just incomplete.
- **Recommendation:**
  - Recalculate VAT per line from the rate stated on the line, and check that the rate is valid
    (20 / 5 / 0 / exempt).
  - Flag "rate looks wrong for this item" as a question, not an instruction.
  - Capture and check the supplier VAT number.
  - Until then, the brief must not tell the analyst to apply the standard rate. It should say "VAT on the
    invoice doesn't reconcile; confirm the rate per line with the supplier".
- **Expected benefit:** Removes a visible credibility failure, and moves the E07 action (D-18) onto correct
  ground.
- **Effort:** S (fix the advice), M (per-line rates + VAT number).
- **Acceptance criteria:**
  1. PFF26-3854 escalates with "header VAT £126.58 does not equal the sum of line VAT £343.16" and no
     "standard rate" instruction.
  2. A zero-rated-line test case does not recommend 20%.
  3. A missing VAT number on a VAT-charging invoice is flagged.

### W9. Supplier identity and payment-fraud controls rest on string similarity

- **Evidence:**
  - `validator.py` `_check_supplier` uses fuzzy name similarity only (0.83 in `09-invoice-e08-supplier.png`).
  - The `Invoice` model has no supplier ID, company number, VAT number, remittance or bank details.
  - The bill-to entity ("Aldermoor Group plc" on every source document) is never checked.
  - The E08 brief tells the analyst to *"confirm the supplier's legal entity and bank details"*, but nothing
    on screen shows the bank details on the invoice against the supplier master record.
- **User impact:** **[practice]** The costly AP frauds are changed bank details (mandate fraud) and
  look-alike suppliers. A fuzzy name check catches "(Yorkshire) Ltd" but would pass a perfectly named
  invoice carrying a new bank account. Invoices addressed to the wrong group entity create intercompany
  and VAT problems.
- **Severity:** High for a finance buyer. Out of scope for the current synthetic data, but must be stated.
- **Recommendation:**
  - Extract supplier identifiers and bank details from the document, and compare them with a supplier
    master record.
  - Treat **any bank-detail difference as a hard stop**, with a call-back to a known contact. It must never
    be resolved inside the tool.
  - Check that the bill-to entity matches the PO's buying entity.
- **Expected benefit:** Addresses the risk finance leaders fear most, and turns E08 from a spelling check
  into an identity check.
- **Effort:** M.
- **Acceptance criteria:**
  1. An invoice whose bank details differ from the supplier master is blocked from approval by any role
     until a verified call-back is recorded.
  2. An invoice addressed to a different legal entity is flagged.
  3. The brief for a name variant shows the matched supplier master ID.

### W10. The dashboard measures the agent, not the AP operation

- **Evidence:**
  - `11-dashboard.png`: invoices processed, % decided without a human, auto-resolution %, waiting for
    review, override %, AI cost per invoice, exceptions by type, suppliers with the most exceptions,
    confidence distribution.
  - No queue ageing, invoices overdue or due this week, value on hold, value by waiting state, time to
    resolve, first-time match rate, duplicate value prevented, or late-payment exposure.
  - "Exceptions auto-resolved 17%: target 40–60%" is shown in red. That frames caution as failure, against
    the product's own D-18 conclusion.
- **User impact:** **[practice]** An AP manager runs the team on ageing and SLA (e.g. "no exception older
  than 5 days", "nothing paid late"), month-end cut-off (the value of unprocessed invoices that needs an
  accrual) and supplier statement reconciliations. UK large companies also publish payment-practice data
  (average days to pay) **[practice; check current reporting rules]**. None of this can be read from the
  dashboard, so the manager would still run a spreadsheet beside it.
- **Severity:** Medium–High.
- **Recommendation:**
  - Add an operations row: ageing buckets (0–2, 3–5, 6–10, >10 days), value on hold by reason and owner,
    due/overdue within the next payment run, median time to resolution by category, first-pass match rate,
    duplicates prevented (£), and unprocessed value at period end.
  - Keep the agent-quality panel, but make it secondary.
  - Reframe the auto-resolution target to account for D-18.
- **Expected benefit:** The manager can run the team from it, and the business case (late payments,
  discounts, analyst time) becomes measurable.
- **Effort:** M (most of the data exists once W1's waiting states and W6's due dates are in).
- **Acceptance criteria:**
  1. The dashboard shows ageing buckets and value on hold by reason.
  2. Overdue/due-this-run counts link to a filtered queue.
  3. A period-end "unprocessed value" figure is exportable.
  4. Targets shown in red are ones the team controls.

### Also noted (below the top ten)

- Brief wording leaks system language: "1 finding(s)" (`05`), "subtotal of 1595.14" with no £ sign (`09`).
  AP staff will judge the whole thing on small things like this.
- The source document drawer shows extracted plain text (`10-evidence-source.png`). Real reviewers need the
  original PDF image with the extracted fields highlighted. Acceptable for synthetic data, but it should be
  said.
- "Auto-rejected" duplicates: **[practice]** the usual action is to mark the invoice as a duplicate in the
  ERP and, if needed, tell the supplier. "Rejected" suggests a supplier-facing rejection that the tool
  doesn't send.
- E06 "PO already closed" at 98%. In practice the PO may have been closed too early, so the useful next
  step is "ask the buyer to reopen or raise a new PO, or check whether this was already paid".

---

## From "flagged" to "resolved": how an AP analyst would want each case to flow

Based on general UK AP practice **[practice]**, compared with what the baseline offers.

### Price discrepancy (E02; e.g. MFL26-7941, legal services £2,228.69 over PO)

1. **Triage (seconds):** Confirm the variance is in **unit price**, not quantity. The baseline does this
   well: the PO price column is highlighted and the receipt shows full delivery.
2. **Check the contract/rate card:** Was a rate increase agreed? (Legal and professional services often bill
   hours over the estimate.) This needs a link to the contract or supplier price list, which the baseline
   doesn't have.
3. **Route for authority:** Send to the **budget holder / PO approver** (L. Nowak) with the figures
   pre-filled: "approve the overrun and amend the PO, or dispute it". The invoice moves to **"Awaiting budget
   holder"**, with a follow-up date and the payment due date visible.
4. **Outcome A (accepted):** The budget holder approves, the PO is amended (or the variance is approved
   against the existing PO), and the analyst releases the invoice in full. The audit holds the approver's
   decision.
5. **Outcome B (disputed):** Query the supplier and **request a credit note** for £2,228.69 (or a
   corrected invoice). The status becomes **"Awaiting credit note"**. Either the invoice is held entirely,
   or, if the policy allows, the PO-value portion is paid and the difference is held. When the credit note
   arrives, match it to the invoice and close.
6. **Close:** Resolution code (e.g. "price increase approved by budget holder" / "credited by supplier"),
   approved amount, and time to resolve.

**Baseline gap:** Steps 1 and 3's *recommendation* exist. Routing, waiting states, the credit-note link and
approval evidence don't.

### Short delivery (E03; e.g. 000884, 30 invoiced, 23 received)

1. **Triage:** The receipt shows 23 and the receiving note says 7 are on backorder. The baseline shows this
   clearly.
2. **Confirm with the receiver if needed** (E. Lindqvist): "Is 23 still correct? Have the 7 arrived?" Often
   the goods have arrived and simply haven't been booked in, so the action is **"request receipt"**, not a
   dispute.
3. **Decide the settlement** (depends on company policy):
   - **Short-pay**: approve £764.98 net (+VAT) for the 23 received, and hold £232.82 net for the 7
     outstanding until they are received; or
   - **Hold the full invoice** and ask the supplier for a corrected invoice for 23 plus a later invoice for
     7; or
   - **Pay in full and request a credit note** if the goods won't come (some companies do this,
     D-18/roadmap).
4. **Track the remainder:** The held balance sits in "Awaiting goods" and is released automatically when a
   new receipt is booked for the 7.
5. **Close:** Resolution code and the approved and held amounts.

**Baseline gap:** The analyst can only Approve (implicitly the full £1,197.36), Reject or Hold. There is no
approved amount, no receipt request and no automatic release.

### Suspected duplicate (E04; e.g. 001682 / DOC-0062 against DOC-0037)

1. **Side-by-side comparison:** Show both invoices together (number, date, amount, PO, lines, and the PDF
   images), and **whether the prior one is already paid or scheduled**. The baseline shows the prior
   invoice only as a non-clickable chip (`06-invoice-duplicate-rejected.png`).
2. **Classify:** exact duplicate (same number/amount/PO), resubmission ("-R", "copy", reminder), or
   legitimate repeat (monthly service at the same price, equal instalment).
3. **If a duplicate:** mark it as a duplicate (not "rejected" to the supplier), link it to the original, and
   do **not** pay. Tell the supplier only if they are chasing. If the original was paid, record the
   duplicate as "prevented £x".
4. **If legitimate:** release with the reason "not a duplicate: recurring charge", which feeds the duplicate
   rules.
5. **Look across time and channels:** Check paid history beyond the batch, and statements.

**Baseline gap:** The detection reasoning is good and the auto-reject is conservative. But there is no
comparison with the prior invoice, no paid-status context, and the check stays within one batch.

### Missing PO (E05; e.g. 001802 "Verbal order", or 000493 with no reference)

1. **Split the case first:**
   - *PO exists but wasn't quoted / was mistyped* (000493: supplier, amount and lines match
     PO-2026-867985 at 1.00) → **accept the suggested PO** after a quick check, optionally reminding the
     supplier to quote POs. Ideally one click.
   - *No PO at all* (001802 verbal order) → apply the **"no PO, no pay"** policy: identify the requester or
     budget holder, ask them to raise a **retrospective PO** (or approve as a non-PO invoice if it's an
     allowed category such as utilities), and record it as **non-compliant spend**. Some companies return
     the invoice to the supplier asking for a valid PO.
2. **Wait state:** "Awaiting PO / requester", with a reminder.
3. **Release:** Once a PO exists, re-match automatically and continue the normal three-way match.
4. **Report:** Non-PO spend by supplier and requester goes on the manager's dashboard. This is a procurement
   compliance metric, not an AP error.

**Baseline gap:** Both cases share the same label and the same recommended action ("confirm with
M. Clarke"). There's no accept-suggested-PO action, no requester routing and no compliance reporting.

---

## The three strongest aspects

1. **The evidence view is excellent for triage.** A line-level invoice / PO / receipt grid with mismatches
   marked (≠, highlighted cells), PO status, approver, cost centre, the receiver's name and their notes,
   and a brief split into *what I found / what I checked / what I couldn't resolve / recommended action*
   (`04`, `07`). The recommendations name the right person (PO approver, receiver). This is the part an AP
   analyst would recognise as saving real time.
2. **The autonomy is conservative and governed, as a controller would want.** The agent can only approve
   within tolerance at ≥95% and reject clear duplicates. Everything else escalates. The model can't widen
   its own authority. **Shadow mode** records proposals against human decisions, including "what the agent
   would have paid that a person stopped" (`15`). The **policy sandbox** shows exactly which invoices a
   looser rule would pay, and why that would be wrong (`12`; README's £14,199 tax-error example). This is
   the right way to bring AI into a payment process.
3. **It is honest about its limits, and overrides are structured.** The model card and README list the gaps
   a practitioner would find (VAT rates, part-bills, batch-scoped duplicates, no auth). Overrides need a
   structured reason code (D-05) that feeds an override-rate analysis with sample-size bounds before any
   autonomy change is recommended. A finance audience trusts candour like this more than polish.
