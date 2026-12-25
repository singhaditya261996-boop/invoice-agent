# Property-management demo scenario: desk research

Researched 25 December 2026 using public web sources only: no sign-ups, no interviews, and no customer data. This is desk research. It does **not** validate a market opportunity. Where a page couldn't be fetched (help.guesty.com and several turno.com pages returned HTTP 403), the claim rests on the search-engine summary of that page and is marked *(snippet)*.

**Labels used**
- **[VERIFIED PROBLEM]**: a practitioner describes this pain in public, in a forum or a feature request. These are anecdotes, not measurements of frequency.
- **[COMPETITOR CAPABILITY]**: a product's documentation or marketing says it can do this. Marketing is flagged **(vendor marketing)**.
- **[HYPOTHESIS]**: my inference from the evidence.
- **[UNVALIDATED ASSUMPTION]**: something the demo would assume but that no source here confirms.

---

## 1. How cleaners and maintenance vendors are paid

- **[COMPETITOR CAPABILITY / practice]** Most cleans are priced as a flat rate per turnover. A Properly guide describes estimating the hours a clean should take, multiplying by a local hourly rate, and agreeing a flat fee. Hourly pricing suits properties where guest mess varies. (vendor marketing) https://getproperly.com/blog/vacation-rental-cleaning-hourly-flat-rate
- Price guides list flat turnover rates of roughly $75–$300, hourly rates of $25–$65, and linen/laundry as a separate add-on of about $15–$75. https://homeguide.com/costs/airbnb-cleaning-service-cost *(snippet; consumer price guide)*
- **Practitioner examples** (BiggerPockets, 2020): $200 per clean for a 5-bed home, with the overrun paid separately; $20/hour for cleaners; a flat fee per clean plus about $20 for extra stops. https://www.biggerpockets.com/forums/530/topics/857664-excessive-cleaning-fees
- **Billing cadence:** in one thread most hosts pay cleaners monthly, with some paying weekly or twice a month. One cleaner invoices monthly "for actual services completed" on 15-day terms. Another host pays on the total number of cleans on a monthly invoice, and a third tracks cleans in TurnoverBnB (now Turno). https://biggerpockets.com/forums/530/topics/633828-cleaning-payment-frequency
- **Turno:** the host and cleaner agree a price per project. With auto-payments, Turno places a hold on the host's funds up to a day before the clean and releases the money when the cleaner marks the project complete. For hourly projects, Turno recalculates the price from the time the cleaner logs. https://help.turno.com/en/articles/3255075-how-do-payment-authorizations-work *(snippet)*
- **Cancellation terms vary.** One cleaner asked for 50% of the fee for cancellations within 48 hours. Some hosts said nothing is owed without a written clause; others pay anyway. https://biggerpockets.com/forums/530/topics/1225284-housekeepers-want-50-without-cleaning (Jan 2025)
- **Purchase orders are not the norm in short-term rentals (STR).** No STR source used POs for cleaning. The evidence of work is the **task or work order**: Guesty Tasks, Breezeway tasks, Turno projects, Streamline/LiveRez work orders. POs appear in long-term property-management tools such as Rent Manager. https://www.getapp.com/hospitality-travel-software/vacation-rental/f/work-order-management/ *(snippet)*
- **Maintenance approval limits:** management agreements commonly set an owner-approval threshold for repairs, usually somewhere between $250 and $1,000, with an exception for emergencies. https://www.redawning.com/pm/post/vacation-rental-management-agreement-owner-contract-essentials *(snippet)*. One owner's manager uses a $250 limit and emails a quote and photos before work above it. https://www.biggerpockets.com/forums/52/topics/1060335-dealing-with-suspected-pm-issues-maintenance-bills

## 2. Where the evidence of work lives

### Guesty
- **Tasks API** (`PUT /tasks-open-api/{taskId}`). [COMPETITOR CAPABILITY] https://open-api-docs.guesty.com/reference/put_tasks-open-api-taskid
  - Status values: pending, confirmed, in progress, completed, canceled.
  - Task types include cleaning, maintenance, inspection, mid-stay.
  - Linked to `listingId`, `reservationId` and assignee.
  - Supports a checklist with per-item `finished/at/by`, attachments, `startedAt` and `endTime`.
  - Carries an `expenses[]` array of up to 20 items, each with name, category, `vendorId`, amount and `shareSplit` (the PMC/owner split). Expenses are `pendingExpenses` until they are posted.
  - The schema has **no price or rate-card field** and no markup field.
- **Expenses API** (accounting add-on). [COMPETITOR CAPABILITY] https://open-api-docs.guesty.com/reference/expensescontroller_getexpenses
  - Statuses: scheduled, submitted, insufficient_funds, paid, canceled.
  - Linked to vendorId, ownerId, listingId, reservationId and **taskId**.
  - Supports attachments and tax payee types (VENDOR, PMC, OWNER).
- **Vendors API:** `GET v1/vendors` returns company, contact, address, tax code and notes. There are **no rates, terms or invoices**. https://open-api-docs.guesty.com/docs/vendors
- **Other API sections:** owners, listing ownerships, owner statements, journal entries, disbursements and business models. https://open-api-docs.guesty.com/llms.txt
- **Task expenses in the product** are marked *Pilot*. They post to the posting journal when the task is completed, the task ID appears on owner statements, and an expense can't be edited once created. *(snippet)* https://help.guesty.com/hc/en-gb/articles/32944198861853-Pilot-Adding-expenses-to-tasks-New-feature
- **Markup** is the gap between what the owner is charged and what goes to the vendor and the PMC. Guesty's example is an $80 vendor cost billed to the owner as $100. *(snippet)* https://help.guesty.com/hc/en-gb/articles/10393240872989-Creating-a-markup-for-an-owner-charge
- **QuickBooks:** purchases sync one way from QuickBooks into Guesty. The vendor must match a Guesty vendor, and the QuickBooks class must match the listing nickname, or the sync skips the expense. *(snippet)* https://help.guesty.com/hc/en-gb/articles/36612116988957-Syncing-new-QuickBooks-purchases-to-Guesty
- **Xero:** I found no native Xero sync. Guesty's marketplace lists third-party apps that provide one, such as Ximplifi. https://www.guesty.com/marketplace-items/ximplifi-accounting/

### Other tools
- **Breezeway:** [COMPETITOR CAPABILITY] (vendor marketing)
  - Breezeway Payments ties vendor payments to completed tasks, and each property can have its own payment method. https://www.casestudies.com/company/breezeway/case-study/oikos-property-management-saves-thousands-while-automating-vendor-payments-with-breezeway
  - A third-party integration guide lists a field for "task rate paid", which suggests per-task rates exist in Breezeway data. https://support.getclearing.co/en/articles/11436363-integrate-your-clearing-account-with-breezeway
- **Hostaway:** tasks can create expenses automatically when completed, and expense rows on owner statements can carry attachments. https://support.hostaway.com/hc/en-us/articles/15519334093723-Financial-Reporting-Expenses-Extras *(snippet)*
- **Operto Teams:** payroll by job or by hour, plus billable items pushed to QuickBooks. *(snippet; vendor listings)* https://www.capterra.com/p/170587/OpertoTeams/
- **Streamline / LiveRez:**
  - Work orders can be generated automatically from bookings. *(snippet)* https://www.liverez.com/?p=61
  - Streamline's help centre notes that when an owner cancels a booking through its owner portal, the cleaning fee is not removed automatically. https://help.streamlinevrs.com/portal/en/kb/streamlinevrs/reservations/folio-item *(snippet)*
- **Hostfully:** advises keeping guest-paid cleaning fees separate from the cleaning costs paid out. https://www.hostfully.com/blog/short-term-rental-bookkeeping/ *(snippet)*
- **Track and Properly:** I found no first-party documentation on vendor invoicing for either. Not verified.

### How expenses reach owners
Typical owner-statement lines are rental revenue, cleaning fees collected, cleaning and maintenance expenses, OTA commission, the management fee and the owner payout. https://www.hostaway.com/blog/owner-ready-financial-statements/ (vendor marketing). Expenses are allocated to a listing and an owner. In Guesty, `shareSplit` decides who bears the cost, PMC or owner, and a markup can be added on top.

## 3. Public evidence of the pain

- **[VERIFIED PROBLEM]** An owner on BiggerPockets (2022) suspected a property manager of **billing the same painting twice**. Asked for receipts and photos, the manager gave excuses and delays. Respondents advised itemised vendor invoices, before/after photos and an approval cap in the management agreement. https://www.biggerpockets.com/forums/52/topics/1060335-dealing-with-suspected-pm-issues-maintenance-bills
- **[VERIFIED PROBLEM]** A Hospitable feature request asks for completed cleaner tasks to appear on owner statements automatically, with proof of payment and photos. Today staff download each Turno receipt and upload it to the owner statement. The requester calls this bookkeeping their most time-consuming task across 90+ properties. Only 4 votes or comments were shown. https://feedback.hospitable.com/p/cleaner-tasks-autopopulate-on-owners-statements-as-transactions
- **[VERIFIED PROBLEM]** Owners dispute maintenance charges and markups. A long-time owner names "stupid maintenance charges" as their biggest complaint. https://www.biggerpockets.com/forums/530/topics/1039168-pm-company-complaints *(snippet)*. A thread on maintenance markups shows the same pattern. https://www.biggerpockets.com/posts/7324853 *(snippet)*
- **[VERIFIED PROBLEM]** Who pays for a cleaner's cancelled clean is contested between hosts and cleaners (see §1, Jan 2025 thread).
- **[VERIFIED PROBLEM, vendor-reported]** Payment tracking is painful:
  - Before Breezeway Payments, Oikos spent 10–12 hours a week tracking cleaner payments over Venmo, Zelle and text messages (Breezeway case study).
  - A TIDY migration story says invoices "would disappear" in Breezeway. https://www.tidy.com/blog/how-coastal-maine-vacation-rentals-migrated-from-breezeway-to-tidy-for-smarter-property-operations (vendor marketing by a competitor)
- **[VERIFIED PROBLEM, review aggregate]** On Capterra, Guesty's accounting and payments features draw the most criticism, including the need for manual intervention. *(snippet; about 58 reviews)* https://www.capterra.com/p/159377/Guesty/reviews/
- **Not found:** I found no public first-hand account of a cleaner billing a clean for a cancelled stay, or of a cleaner invoicing the same clean twice. Reddit could not be searched (domain blocked to this tool). Treat these discrepancy types as **[HYPOTHESIS]**.

## 4. Does Guesty already do this?

- **[COMPETITOR CAPABILITY]** Guesty has the building blocks: tasks, task-linked expenses (pilot), vendors, owner charges with markup, trust accounting and an AI bank reconciler.
- **No native vendor-bill matching found.** The January 2026 Trust Accounting update lists vendor ACH payouts, approval of owner statements and bank reconciliation. It lists **no vendor-bill capture, no expense-approval workflow and no reconciliation of vendor invoices against tasks**. https://www.guesty.com/blog/whats-new-in-guesty-trust-accounting
- **Guesty's AI agents page** lists accounting agents such as a cancellation reconciler, a cleaning fee auditor and a realization-window auditor, plus operations agents such as a cleaning conflict detector. **None handles vendor invoices or cleaning costs.** (vendor marketing) https://www.guesty.com/features/ai-for-short-term-rentals/
- **Marketplace apps already fill part of the gap:** [COMPETITOR CAPABILITY] (vendor marketing)
  - **Topkey** reads invoices, codes them to a listing and GL account, routes bills through approvals, applies markup rules, and attaches bills to imported Guesty tasks. https://topkey.io/blog/topkey-guesty-integration-automate-your-short-term-rental-property-management-financial-operations
  - **Accountable** offers AI bill pay with custom approvals and receipt capture. https://www.guesty.com/marketplace-items/accountable
  - **Implication:** "invoice capture plus approvals" is not novel. The less-served piece appears to be the **rate-card × completed-task check**: whether the invoice amount is supported by agreed rates for tasks that were actually completed. That is a **[HYPOTHESIS]**, because I could not verify Topkey's matching logic in depth.

## 5. Verdict and recommended data model

**Verdict: plausible, with caveats.** The demo story is: a cleaning supplier invoices £1,200; agreed rates for completed, confirmed cleans support £950; the £250 difference is flagged for review. That fits how the work is recorded, as per-task flat rates, completed tasks linked to a listing and reservation, monthly vendor invoices and task-linked expenses that flow to owner statements. It is a **[HYPOTHESIS]** workflow, not a validated one.

Caveats to state in the demo:
1. Most small hosts pay through Turno or Breezeway and may never receive a separate invoice. The scenario fits **larger PMCs that use third-party cleaning companies sending monthly invoices** [UNVALIDATED ASSUMPTION].
2. A clean billed for a cancelled stay may be **legitimate** if the rate card has a late-cancellation clause. Model it as a rule, not an automatic error.
3. Use GBP only if the demo is UK-framed. All the sources here are US/USD.

**Data model: replace the three-way match (PO / goods receipt / invoice) with**
- `Vendor`: id, name, type (cleaning or maintenance), payment terms.
- `RateCard`, one per vendor (optionally per listing): line items such as `turnover_clean` by bedroom count, `linen_pack`, `deep_clean`, `hourly_maintenance`, `callout_fee`, plus a `late_cancel_pct` and a `cancel_window_hours`. Validity dates. Use this in place of a PO.
- `Listing`: id, owner_id, bedrooms, `approval_limit` (owner approval threshold, taken from the management agreement).
- `Reservation`: id, listing_id, check-in and check-out dates, status (confirmed or cancelled), `cancelled_at`.
- `Task`: id, type, listing_id, reservation_id, vendor_id, status, completed_at, checklist_complete, photo_count. Mirrors the fields of Guesty's Tasks API and serves as the goods receipt.
- `Approval`: task_id or work_order_id, approved_by, approved_amount. Used for extras and for maintenance above the limit.
- `Invoice` and `InvoiceLine`: lines carry service_date, listing reference, reservation or task reference (often missing, so matching has to be fuzzy on date and property), rate_code, quantity, amount.
- `Allocation`: listing_id, owner share vs PMC share (mirrors `shareSplit`), markup.

**Discrepancy types, most to least realistic**
1. **Maintenance above the approval limit without a recorded approval.** Best-evidenced: agreements set approval caps, and owners dispute these charges.
2. **Extras without approval**, such as extra hours, deep cleans or call-outs. Hourly overruns and extra stops appear in practitioner threads.
3. **Rate above the agreed card**, for example a 3-bed clean billed at the 4-bed rate.
4. **Duplicate billing**, the same task invoiced twice or across two invoices. A practitioner reports this for maintenance.
5. **Clean billed for a cancelled stay**, outside the cancellation clause.
6. **Wrong property allocation**, a line coded to the wrong listing or owner. This matters for owner statements, but I found no first-hand report.

Avoid claiming any frequency, any amount of money at risk, or that customers have asked for this.
