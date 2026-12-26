# AP automation: competitor exception handling and customer problems

Research date: 25 December 2026. Scope: how AP tools surface and resolve invoice/PO/goods-receipt exceptions, what users complain about, what causes exceptions, and what control requirements apply. The goal is to inform the exception-investigation screen of InvoiceAgent.

## How to read this document

Each finding has a label:

| Label | Meaning |
|---|---|
| **[VCP]** Verified customer problem | A named public review, practitioner guide or case study reports it. The source is cited. |
| **[CC]** Competitor capability | A vendor's documentation or marketing says the product does it. That is not proof it works well. |
| **[PH]** Product hypothesis | Our inference from the evidence. It needs testing. |
| **[UA]** Unvalidated assumption | Plausible, but no source here supports it. |

Evidence strength also varies:
- **Fetched** means I read the page directly.
- **Snippet** means I only saw a search-engine summary. G2, Capterra, TrustRadius and Software Advice returned HTTP 403 to direct fetches, and Reddit is blocked for this tooling. So all review-site evidence below is snippet-level. Read the original review before quoting it in an interview.
- **Vendor** means vendor marketing or a vendor-sponsored survey.

All text is paraphrased. No quotes from interviews were collected, and none are implied.

---

## 1. Competitor review: how exceptions are surfaced and resolved

### Ramp (Bill Pay / Procurement)
- **[CC] Line-level and header-level PO checks with a warn tier and a block tier** (Fetched, help centre). Overbilling protection compares the bill total with the matched PO total, and blocks the bill when the difference exceeds a threshold. The threshold can be a percentage, a dollar amount or both; whichever is hit first applies. Line checks cover unit rate and quantity. Inside tolerance the user sees a warning such as "rate exceeds PO but within threshold". Beyond tolerance it is a blocking error. The only resolutions documented for an amount block are to reduce the bill or to update the PO. The feature is off by default and needs the Plus plan. Amounts billed outside Ramp don't count toward the check. https://support.ramp.com/hc/en-us/articles/33229342734611-Overbilling-Protection
- **[CC] Bill lines must be split per PO line.** When one bill line spans several PO lines, Ramp asks the user to split it first, because the other PO lines don't count toward the check (same source).
- **[CC] Closed or fully billed POs are not imported** (Snippet, help centre). https://support.ramp.com/hc/en-us/articles/14090470187795
- **[VCP] Matching errors in reviews concern receipts and card transactions more than POs.** Reviewers report receipts matched to the wrong transaction, and stale items still showing as open (Snippet). https://www.g2.com/products/ramp-financial-ramp/reviews?qs=pros-and-cons , https://www.capterra.com/p/207081/Ramp/reviews/

### Tipalti
- **[CC] An exception console shows PO lines and bill lines side by side.** It also offers drag-and-drop line assignment, according to a 2018 launch release (Vendor). https://www.businesswire.com/news/home/20180131005428/en/Tipalti-Introduces-PO-Matching-to-Help-Modern-Finance-Organizations-Eliminate-Over-Spending
- **[CC] Tolerances are set by amount or percentage, at bill or line level.** Tolerance types are quantity, price, value and shipping. Exceptions are colour-coded and highlighted "where they occur". A buyer can approve or contest an exception from an email without logging in. Above the threshold, AP disputes the bill or the PO is updated in the ERP (Fetched, Vendor). https://tipalti.com/product/po-matching/
- **[VCP] OCR misreads PO numbers, so PO linking is manual.** One example given is a "PO " prefix being captured as part of the number (Snippet, TrustRadius review page). https://www.trustradius.com/products/tipalti/reviews
- **[VCP] Re-matching wipes work.** Values typed during PO matching reset when a PO is linked or unlinked. A non-PO line inside a PO invoice can't get its own department code (Snippet, same source).
- **[VCP] PO matching is all-or-nothing company-wide.** Teams that want POs for direct spend but not indirect spend build workarounds (Snippet, same source).
- **[VCP] Editing a PO after a match can stop the record posting to NetSuite** (Snippet, G2). https://www.g2.com/products/tipalti/reviews?page=6

### BILL (incl. Cashflow360 / Vendor Pay help centres)
- **[CC] Bills with discrepancies are held until fixed.** Three-way matching adds the goods receipt to the PO and invoice comparison (Snippet, Vendor blog). https://bill.com/blog/announcing-automated-three-way-matching-with-bill
- **[CC] Mismatches are resolved in the ERP, not in BILL.** When bill line amounts don't match PO line amounts, the documented fix is to edit the PO or bill in NetSuite and re-sync. Matching is 2-way by default and can be switched to 3-way for NetSuite or QuickBooks Enterprise (Snippet, help centre). https://cashflow360.bill.com/hc/en-us/articles/46321062110349-Oracle-NetSuite-Purchase-Order-sync , https://cashflow360.bill.com/hc/en-us/articles/46321933205901-Purchase-order-sync-Link-or-unlink-a-bill-to-a-PO
- **[CC] Editing a PO-originated bill in BILL unlinks it from the PO in NetSuite** (Snippet, help centre). https://vendorpayhelp.bill.com/hc/en-us/articles/360007382711-Working-with-purchase-orders
- **[VCP] Duplicates still happen.**
  - When two people enter bills, duplicates are likely.
  - It is hard to tell which document holds the duplicate.
  - The OCR sometimes picks the wrong vendor entirely.
  - The sync sometimes creates duplicate vendors.
  (Snippet, G2/Capterra.) https://www.g2.com/products/bill-ap-ar/reviews?qs=pros-and-cons , https://www.capterra.com/p/166559/BILL/reviews/
- **[VCP] Reviewers say they still double-check AI-extracted fields and vendor matches** (Snippet, G2 editorial summarising reviews). https://learn.g2.com/best-accounts-payable-automation-software

### Stampli
- **[CC] Matching works at line level.** It supports partial receipts and several POs per invoice. Out-of-tolerance mismatches go to a queue with the PO, receipt and invoice attached, and an immutable audit trail is kept (Snippet, Vendor). https://www.stampli.com/po-matching/
- **[CC] Stampli's tolerance guidance** (Fetched, Vendor reference article):
  - Use a percentage and a dollar floor together, whichever is tighter.
  - Keep quantity tolerance tighter than price tolerance for goods.
  - Route price and quantity disputes to the buyer or requester, and documentation and coding issues to AP.
  - Overriding a failed match needs a defined approver and an audit entry.
  - Review auto-passed invoices periodically.

  https://www.stampli.com/resources/match-tolerances-exception-handling/
- **[CC] Stampli's exception categories and resolutions** (Fetched, Vendor). Categories:
  - price variance (a commercial question for procurement and the vendor)
  - quantity variance (settled by receiving records)
  - unit-of-measure mismatch (fix master data)
  - non-PO charges such as freight (give them their own tolerance)
  - invoice before receipt (park in a visible "awaiting receipt" state)
  - partial shipments (match against the open balance)
  - closed or fully billed PO (a hard exception; don't auto-reopen)

  The article says AP should never silently edit an invoice to clear a price mismatch. It estimates one variance investigation at roughly $25–50 of staff time; that is Stampli's own figure. https://www.stampli.com/resources/invoice-match-exceptions-price-quantity/
- **[CC] Approver suggestions.** "Billy" suggests approvers from factors such as requester, amount, vendor and department. Users can override the suggestion. Stampli doesn't explain how a given suggestion was reasoned (Snippet, help centre and Vendor). https://help.stampli.com/en/articles/11062102-feature-overview-dynamic-approval-workflows-in-procurement , https://www.stampli.com/billy/
- **[VCP] PO and approval complaints in reviews** (Snippet). https://www.capterra.com/p/147301/Stampli/reviews/ , https://www.g2.com/products/stampli/reviews?qs=pros-and-cons
  - PO handling is weak.
  - Receipt-to-invoice matching is manual, and one reviewer wanted it automatic with a confidence rating.
  - Approvers can't adjust coding. After approval, the only way to change something is to have the invoice rejected.
  - Approval chains are long.
  - An invoice was coded to the wrong vendor because of its layout.

### Rossum (document capture)
- **[CC] Confidence thresholds per field gate automation** (Snippet, documentation).
  - With "Confident" automation on, each field's default threshold is 0.975. Rossum's docs equate that with a 97.5% accuracy target.
  - A field is automated only when its score meets the threshold *and* a data-integrity check passes.
  - Thresholds can be tuned per field.
  - Customers who want high automation may need a dedicated model and threshold analysis from Rossum.

  https://knowledge-base.rossum.ai/docs/using-ai-confidence-thresholds-for-automation-in-rossum . As of this date that URL redirects to docs.coupa.com.
- **[PH] Rossum gates on score plus an integrity check, not on score alone.** That is a useful pattern for us: a model's confidence shouldn't be the only gate.

### Vic.ai
- **[CC] Per-customer confidence thresholds decide which invoices go straight through.** Confidence is shown at header and line-item level. Autonomous approval ("Autopilot") is switched on by the customer once the AI reaches target accuracy. Guardrails include routing rules for PO mismatch, amount, vendor and GL account, plus role-based approval limits (Fetched/Snippet, Vendor). The pages don't explain how to reverse an Autopilot decision or pause it for one vendor. https://vic.ai/products/autonomous-approval-flows , https://vic.ai/products/autonomous-invoice-processing
- **[VCP] Reviews mention false duplicates and wrong data** (Fetched, review aggregation on AWS Marketplace, mostly syndicated G2 reviews, dated 2023–2026):
  - invoices wrongly flagged as duplicates (2023)
  - capture or categorisation errors that need manual correction (2026)
  - approvers missing notifications and wanting reminders (2023)

  https://aws.amazon.com/marketplace/reviews/reviews-list/prodview-ybov55vta6eiy

### Dext (Prepare)
- **[CC] Duplicate detection has three modes** (Fetched, help centre):
  - *Automatic* deletes a suspected duplicate, which can be restored from history.
  - *Review* keeps it in the inbox as "To review" and lets the user compare both items side by side and decide.
  - *Off* runs no check.

  A supplier-level rule overrides the account default. Stated limits: it compares only against fully processed Cost items, skips items already in approval, and is not a payment control. https://help.dext.com/en/articles/216124-how-does-dext-handle-duplicate-documents
- **[VCP] Reviews say duplicates and supplier errors are the main drawbacks** (Snippet, Capterra/G2). https://www.capterra.com/p/160189/Dext/reviews/ , https://www.g2.com/products/dext-prepare/reviews
  - Duplicates slip through.
  - It is unclear who submitted which copy.
  - The supplier is set to "unknown" even when it is printed on the document.
  - Amounts or tax codes are misread on unusual layouts.

### Airbase (now Paylocity)
- **[CC] Matching and routing** (Snippet, Vendor). Paylocity says it supports 2-way and 3-way matching. Approvals can be sequential or concurrent, routed by department, vendor, amount or GL. Approval paths update when managers change. https://www.paylocity.com/products/finance/ap-automation/
- **[UA] Three-way matching may depend on NetSuite.** A competitor comparison says Airbase's 3-way match is NetSuite-only. That comes from a competitor (Tipalti) and hasn't been confirmed. https://tipalti.com/resources/learn/airbase-alternatives-competitors/
- No help-centre documentation of the exception UI was found.

### Emerging / AI-native
- **AppZen AP Inbox Service Center** (launched April 2026; Fetched, press coverage of vendor claims).
  - **[CC]** Eight agents handle vendor email: payment status, bank changes, duplicates, statement reconciliation, invoice-hold explanations and more.
  - **[CC]** Guardrails: a *draft-for-review* mode, handing the case to a person when the agent isn't confident, and escalating every bank-change request with a risk rating. Each decision logs what the agent checked, what it found and why it acted.

  https://siliconangle.com/2026/04/21/appzen-targets-accounts-payable-bottleneck-new-ai-agent-service-center/
- **Glean.ai** (Snippet).
  - **[CC]** Line-item analysis compares spend month on month and flags changed line items.
  - **[CC]** It benchmarks prices against other customers.
  - **[CC]** It surfaces when a new unagreed charge first appeared.

  https://www.pymnts.com/spend-management/2022/bridging-the-spend-management-visibility-data-gap/ , https://glean.ai/post/overcharges-and-duplicate-invoices
- **Ottimate** (Snippet, Vendor).
  - **[CC]** It says its agents route invoices, handle exceptions and secure approvals "within defined guardrails".
  - It doesn't say whether the agent can approve an exception itself.

  https://ottimate.com/blog/agentic-ai-vs-generic-ai-why-purpose-built-intelligence-matters-in-accounts-payable/
- **Medius** (Snippet, Vendor).
  - **[CC]** Copilot and Supplier Conversations agents.
  - **[CC]** Anomaly detection on vendor behaviour, such as unusually high invoices or changed payment details.
  - Its fraud-reduction figures are vendor claims.

  https://www.medius.com/blog/ai-ap-automation-invoice-exception-handling/
- **Warner Bros. Discovery on AWS** (Fetched; a customer case study, not a product, and a credible reference design).
  - **[VCP]** About 88,000 invoices a year. About 20% (17,600) fell into a manual exception queue, and about a quarter of those (about 4,400) came from vendor master data.
  - **[VCP]** Exception types: tax mismatches, vendor data conflicts, suspected duplicates, missing bank details and payment blocks.
  - **[CC]** Seven sub-agents (observe, triage, diagnose, plan, execute, verify, evolve).
  - **[CC]** No change is written to a source system without a human sign-off. One AP analyst approves each fix, and the agent never sets master-data values itself.
  - **[CC]** Early result: 563 invoices processed and 95% of recommendations approved.
  - **[CC]** Resolution rules are written as plain-language SOPs.

  https://sapinsider.org/case-studies/100-days-to-value-how-warner-bros-discovery-put-ai-agents-to-work-on/ , https://aws.amazon.com/blogs/awsforsap/100-days-to-value-how-warner-bros-discovery-put-ai-agents-to-work-on-procurement-and-finance-errors-on-aws/

### Other review evidence (smaller vendors, Snippet, G2)
- **[VCP] Moving from the exceptions list into a branch's matching flow is slow** (PairSoft review). https://g2.com/products/pairsoft/reviews/pairsoft-review-8607054
- **[VCP] About 75–80% of goods-for-resale invoices auto-matched**, leaving the rest manual (SoftCo review; a self-reported figure). https://g2.com/products/softco-ap-automation/reviews/softco-ap-automation-review-7740744
- **[VCP] Dislike of how POs connect to NetSuite** (Kefron review). https://www.g2.com/products/kefron-ap-software/reviews

---

## 2. Action vocabulary across tools

| Action | Where seen | Notes |
|---|---|---|
| Approve within tolerance (warn) | Ramp, Tipalti, Stampli | The usual pattern is to warn below the limit and block above it. |
| Block / hold until resolved | Ramp, BILL, Tipalti | BILL holds the bill unpaid. Stampli adds "awaiting receipt" parking. |
| Update PO (change order) | Ramp, Tipalti, BILL, Workday guide | Usually done in the ERP by the buyer. https://www.vumc.org/myworkday/sites/default/files/public_files/Training/SCM/Match_Exception_Reasons_and_Solutions.pdf |
| Create or adjust goods receipt | Workday guide (VUMC) | The receiver records only goods actually delivered, and does not receipt the full blanket PO. |
| Dispute / contest | Tipalti, Coupa | A Coupa dispute blocks payment until resolved, and the supplier answers with a credit note or a corrected invoice (Snippet). https://docs.coupa.com/en/supplier-documentation/coupa-for-suppliers/the-coupa-supplier-portal-or-csp/features-and-processes-in-the-coupa-supplier-portal/invoices/faq-about-invoicing-for-suppliers |
| Request credit note / corrected invoice | Stampli guidance, Coupa | Stampli's guidance gives this as the route for vendor errors. |
| Short-pay | Rarely a first-class action | Some organisations prefer asking the supplier to amend and resubmit, because it keeps reconciliation cleaner (Snippet, Vendor blog). https://www.eftsure.com/blog/processes/short-paying-invoices/ The VUMC Workday guide says invoices can't be partially paid there. |
| Approve/contest from email | Tipalti | Lets the buyer respond without logging in. |
| Draft supplier message for review | AppZen | A human sends it. |
| Mark not-duplicate / compare | Dext | Side-by-side comparison. |

---

## 3. Common causes of invoice exceptions

- **[VCP] How common exceptions are:**
  - Ardent Partners' *State of ePayables 2025* gives an average exception rate of **18.4%**. Best-in-class teams are 47% lower. Exceptions are called the biggest single reason costs and cycle times are not lower. Average cost per invoice is $9.84 and average cycle time is 8.2 days (Fetched). https://payablesplace.ardentpartners.com/2026/01/state-of-epayables-part-nine-ap-benchmarks-and-best-in-class-performance/
  - Another summary of Ardent's 2025 metrics gives a 14% exception rate (a 2024 figure), $9.40 average and $2.78 best-in-class cost, and 32.6% average vs 49.2% best-in-class straight-through processing. It also says 53% of AP professionals name exceptions as their top challenge (Fetched, Vendor blog summarising Ardent). https://www.apexanalytix.com/resources/blog/ardent-partners-key-ap-metrics-2025/
  - These figures come from different cohorts and can't be compared directly.
- **[VCP] Deloitte cites IOFM:** about one in four invoices is flagged (IOFM *AP Department Benchmarks & Analysis*, October 2026). It also cites Ardent: a dispute costs 4.6 times as much as a clean invoice. The methodology isn't shown (Fetched). https://www.deloitte.com/us/en/services/consulting/articles/hidden-cost-of-exception-management.html
- **[VCP] APQC tracks first-time line match rates,** but the benchmark values are behind a login, so I can't report them. https://www.apqc.org/resources/benchmarking/open-standards-benchmarking/measures/percentage-invoice-line-items-are
- **[VCP] The Workday match-exception reason codes used at a US health system** are a practitioner standard. Each is listed with its owner (Fetched). URL as above (VUMC PDF).

  | Reason code | Owner and action |
  |---|---|
  | No receipt found | The receiver creates the receipt. |
  | Receipt quantity less than invoice quantity | The receiver creates a new receipt or adjusts the existing one. |
  | Invoice quantity exceeds PO quantity | Buyer change order |
  | Unit cost exceeds PO | Buyer change order |
  | Extended amount exceeds PO | Buyer change order |
  | UOM differs from PO | Buyer change order |
  | Other charges on the invoice | Buyer change order |
  | Extra lines not on the PO | Buyer change order |
  | Total exceeds contract | Buyer change order |

- **[VCP] Older Ardent work lists PO–invoice discrepancy, supplier error and missing PO among seven causes** (Snippet, 2019, secondary). The primary source wasn't retrieved.
- **[VCP] Master data is a large share.** At WBD, about a quarter of exceptions were vendor master data (see above).
- **[VCP] Deloitte's illustrative root cause:** a surcharge agreed verbally but never added to the PO breaches the price tolerance (an illustration, not data). Same Deloitte URL.

## 4. Trust, control and approval requirements

- **[VCP] Segregation of duties.** Vendor setup, invoice entry and payment authorisation should be done by different people. The New York State internal control standards treat separation of duties as a basic control activity. https://osc.ny.gov/state-agencies/gfo/chapter-xia/xi-a1a-separation-duties
- **[VCP] University audit checklist.** The University of Toledo's internal audit checklist asks whether vendor maintenance, invoice processing and disbursement approval are segregated. https://www.utoledo.edu/offices/internalaudit/10.6_Accounts_Payable.html
- **[VCP] Vendor-master changes plus payment release is the highest-risk pairing.** Practitioner and vendor guidance names this combination. Auditors test system permissions, not the org chart (Snippet, Vendor). https://www.corpay.com/resources/blog/segregation-of-duties-accounts-payable
- **[VCP] Mid-market teams still rely on manual checks** (Ottimate survey of 225 mid-market leaders, September 2025; Fetched, Vendor survey). https://cfo.com/news/for-mid-market-firms-full-ap-automation-is-a-long-way-off/813745/
  - 52% review invoices manually before payment.
  - 50% require two or more approvers to release a payment.
  - Only 4% are fully automated.
  - About 40% had invoice fraud or overpayment in the past year.
- **[VCP] Accuracy and trust are top barriers to more AI.** In Tipalti's 2026 Global Finance Outlook (2,116 respondents), the top barriers are data security (36%), accuracy (33%) and control or trust in AI (30%) (Snippet, Vendor survey). https://tipalti.com/blog/global-finance-outlook-index-2026
- **[VCP] A human approval gate on every write-back is how a large enterprise deployed agents** (WBD, above).

## 5. Practical limits of AI automation reported by practitioners

- **[VCP] OCR and extraction errors remain the most common complaint across tools:** wrong vendor, misread PO number, misread amounts. Reviewers say they check every document (BILL, Tipalti, Dext, Vic.ai; sources above).
- **[VCP] Duplicate detection fails in both directions.** Some reviewers report false duplicates (Vic.ai), others duplicates that slip through (Dext, BILL). Dext's own documentation says its check is not a payment control.
- **[VCP] ERP sync is the brittle layer.** Edits made in the AP tool unlink POs or fail to post (BILL help centre, Tipalti and Kefron reviews).
- **[VCP] Partial automation leaves the hard cases manual.** About 75–80% of invoices auto-match in one reviewer's account. Only 4% of surveyed firms say they are fully automated.
- **[UA] Vendor claims of 70–80% autonomous exception resolution (Peakflo blog) or 97–99% accuracy (Vic.ai) are unverified.** Don't use them as benchmarks.

---

## 6. Product decisions for the exception-investigation screen

Each decision is a **[PH]** grounded in the sources listed.

1. **Show a line-by-line three-way comparison as the main view.**
   - Put the PO line, the goods-receipt line and the invoice line side by side, and highlight only the cells that differ.
   - Show each difference in money and in percent.
   - *Sources:* Tipalti's side-by-side console; Workday's per-line "Line Match Exception" column; Ramp's line-level flags.

2. **Name the rule that fired, with its numbers.** For example: "Unit price £4.20 vs PO £4.00 (+5.0%, +£12.00). Tolerance 2% or £10, whichever is tighter. Breached."
   - Apply a percentage limit and an absolute floor together.
   - Separate *within tolerance (warn)* from *beyond tolerance (block)*.
   - *Sources:* Ramp's warn vs block tiers; Stampli's guidance on percentage plus dollar floor; Tipalti's tolerance types.

3. **Use a fixed reason-code taxonomy with a default owner for each code:**

   | Reason code | Default owner |
   |---|---|
   | No receipt | Receiver |
   | Receipt quantity below invoice | Receiver |
   | Price above PO | Buyer |
   | Quantity above PO | Buyer |
   | UOM mismatch | Master data |
   | Non-PO charge (freight) | Buyer, or a freight tolerance |
   | Closed or fully billed PO | Hard stop |
   | Suspected duplicate | AP |
   | Vendor master or bank change | Vendor management |
   | Tax mismatch | AP or tax |

   - *Sources:* Workday/VUMC guide; Stampli's categories; WBD's exception types.

4. **Offer a small set of actions that fit the reason code. Don't offer short-pay by default.**
   - Actions:
     - *Approve* (within tolerance, or with a written justification above it)
     - *Hold – awaiting receipt* (a visible parked state)
     - *Route to owner* (buyer or receiver)
     - *Request credit note or corrected invoice*
     - *Reject/dispute*
   - Short-pay leaves reconciliation messy, and some organisations don't allow it.
   - *Sources:* Stampli, Coupa, Eftsure, VUMC.

5. **The agent proposes and a human approves. Nothing is written back silently.** The agent never edits invoice data or master data. Every change is a recorded proposal approved by a named person.
   - *Sources:* WBD's design; Stampli's "never silently edit"; BILL's warning that edits break PO links.

6. **Present confidence as evidence plus a band, not a bare decimal.**
   - Show which checks passed and which failed: amount, vendor, PO match, receipt, duplicate.
   - Show a High / Medium / Low band.
   - Only allow straight-through processing when the score threshold *and* a deterministic integrity check both pass.
   - Default new customers to review mode.
   - *Sources:* Rossum's score plus integrity gate and 0.975 default; Vic.ai's header- and line-level confidence and opt-in Autopilot; a Stampli reviewer asking for a confidence rating on receipt matches.

7. **Duplicate suspicion: default to review, compare side by side, and keep "Not a duplicate" in the audit log.**
   - Show which fields matched, such as vendor, amount and date, and an invoice number that differs by an OCR-like character.
   - Show who submitted each copy.
   - Never delete automatically.
   - *Sources:* Dext's modes and comparison view; Vic.ai's false-duplicate reviews; BILL and Dext reviews saying it is unclear which copy is which.

8. **Enforce segregation of duties in the UI.**
   - The person who changed a vendor's bank details can't release payment to that vendor.
   - Bank or vendor-master changes always escalate with a risk note.
   - Approval limits apply by role.
   - The agent's recommendation never counts as an approval.
   - *Sources:* NY OSC; University of Toledo; Corpay; AppZen's bank-change escalation.

9. **Draft supplier messages for review; never send them automatically.**
   - Pre-fill the credit-note request with line, delta and PO reference.
   - The user edits and sends it.
   - *Sources:* AppZen's draft-for-review mode; WBD's human sign-off.

10. **Track recommendation acceptance as the main trust metric, and audit a sample of auto-passed invoices.**
    - Show the share of agent recommendations accepted, by reason code.
    - Flag a periodic sample of auto-passed invoices for spot checks.
    - *Sources:* WBD's 95% acceptance across 563 invoices, an early result; Stampli's advice to review auto-passed invoices.

11. **Keep the user's work when they re-match, and make the move from queue to investigation one click.**
    - Linking or unlinking a PO must not reset entered values.
    - Opening the next exception keeps the user's filters.
    - *Sources:* Tipalti's re-match reset complaint; PairSoft's slow navigation complaint.

12. **Let an approver suggest a change without rejecting, and approve from the notification.**
    - An approver can comment or propose a coding change while the item stays in flow.
    - Approve or contest is available from the alert.
    - *Sources:* Stampli reviews (rejection is the only way to change); Tipalti's email approval; Vic.ai reviews about missed notifications.

### Assumptions this research does not validate
- **[UA]** That AP clerks prefer an evidence checklist to a numeric score. This needs usability testing.
- **[UA]** That an 18–22% exception rate holds for small and mid-sized hospitality or short-term-rental operators. The Ardent and IOFM samples are mostly mid-market and enterprise.
- **[UA]** That LLM-written explanations reduce resolution time. No independent evidence was found.
- **[UA]** Reddit and accounting-forum sentiment wasn't reachable with this tooling. Practitioner forum evidence is a gap.
