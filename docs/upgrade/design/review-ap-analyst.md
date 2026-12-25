# Design review: exception detail screen, from an AP analyst's point of view

Reviewer perspective: a UK accounts-payable analyst who works an exception queue all day (50+ a day,
mix of price, quantity, VAT, PO and supplier mismatches). This is a simulated practitioner review, not
real user research. I looked only at the six screenshots and the three prototype HTML files.

Same example in all three: Northvale INV-4471, unit price £1,250 against a PO price of £1,000, goods
received in full, £10 tolerance.

## Scores (1–10)

| | A Ledger | B Workbench | C Evidence desk |
|---|---|---|---|
| Speed of understanding | 8 | 9 | 8 |
| Evidence comparison | 7 | 7 | 9 |
| Throughput for a full day | 6 | 9 | 6 |
| Trust | 8 | 7 | 9 |
| **Overall** | **7** | **8** | **7** |

**Pick: B (Workbench)**, with C's source document and A's documents and history panel added.

---

## A: Ledger

**What works**
- The four figures across the top (Invoiced, PO, Received, Difference) are what my brain does
  first on every price exception. The Difference box shows "25.0% · tolerance £10.00", so I can see at once how
  far outside tolerance it is.
- The sentence "price change, not a delivery problem" is the correct diagnosis. That's the
  first thing I'd work out myself, because it decides who I contact (the approver or buyer, not the goods-in team).
- "Why it was flagged" spells out the tolerance rule ("the smaller of 1% or £50"). That's useful
  when an approver asks me why something is stuck.
- The Documents panel has links to the invoice PDF, PO and GRN, plus "Earlier bills: none on this PO". The History panel
  has timestamps. That's the audit trail I'd otherwise rebuild from the ERP.
- The PO card says "approved 14 Nov by L. Nowak", so I know who agreed the original price.

**What would annoy me**
- No queue on screen. I'm pressing K/J blind and can't see what's next or what's due tomorrow.
  After an hour I'd lose track of where I am in the batch.
- It's a long page. The AI suggested next step and check 04 are below the fold at 1440px. I'd scroll on
  every invoice.
- "net, excl. VAT £250.00" reads as if £250 was excluded from something. B's "£1,500.00 incl. VAT"
  is clearer.
- The subtotal row puts £1,000 under "PO price" and £1,250 under "Net". It mixes columns, so I'd look twice.
- Phone: Received and Difference cards are pushed off-screen. The one number that matters isn't
  visible. The approver-role hint is clipped on the right.

## B: Workbench

**What works**
- The queue stays on the left, with supplier, gross amount, a one-line reason and days to due date. "Due tomorrow"
  shows in red. That's how I actually plan the day: by due date and payment run, then by value. I can
  see Redmere Cloud (£39.7k, due tomorrow) is more urgent than the one I'm on.
- Status tabs (To decide / Waiting / Sent to approver / Done) match my real states. Most of my day
  is chasing things in "Waiting", so a separate tab for it is right.
- The headline names the problem: "Price £250.00 above the purchase order". I know what I'm
  dealing with before I read anything else.
- The checks list ("4 passed · 1 failed") with a source tag on each line is the fastest way
  to rule out the other causes (VAT, duplicate, supplier). Ruling those out is half the job.
- The AI next step is short, practical and clearly labelled ("AI-written · figures checked"). Its
  "if agreed, approve with a PO update; if not, credit note" is exactly my decision tree.
- It uses the least scrolling per invoice of the three. Over 50+ invoices that adds up.

**What would annoy me / is missing**
- I can't see the invoice itself anywhere. For a price exception I always open the PDF to check
  the price wasn't misread and look for a note like "rates revised from 1 Nov". Without it, I
  go to another system for every single one.
- No documents links, no history, no "who approved the PO". A and C have some of these, B dropped them.
- The queue shows gross (£1,500.00) and the detail shows net (£1,250.00) with no label in the list.
  Small, but it makes you double-check.
- The footnote text on the action bar is clipped off the right edge on desktop ("Ap… ab… PO…").
- Phone: you only get the list, and amounts and due dates are cut off. You can't get to the detail.

## C: Evidence desk

**What works**
- The source invoice is on screen, with the PO reference and unit price highlighted and numbered
  so they link to the reconciliation rows. That's the best trust signal of the three. I can see
  that the extraction read the document correctly, which is what I'd verify by hand.
- The reconciliation table has one column per document (Invoice | PO | Goods receipt) and one row per attribute.
  That's the cleanest three-way match layout and how I'd draw it on paper.
- "Difference, outside £10.00 tolerance +£250.00" in one line is a good summary.
- The AI suggestion is the shortest and most direct.

**What would annoy me / is missing**
- No queue, so it has the same blind-navigation problem as A.
- The document takes about half the width, with a large empty area below it. On routine exceptions
  (a VAT rounding issue, a duplicate) I don't need the image, and it pushes the numbers into a narrower column.
- Only three summary bullets. The pass/fail check list from B is more useful than "VAT, supplier and duplicate
  checks passed" in one line.
- No documents or history panel.
- "GR-554210" is shortened here, but the header and the other designs use "GR-2026-554210". If I copied it into
  a search, it might not match.
- Phone: the reconciliation panel is off-screen, and the invoice table columns run into each other
  ("DescriptionQty"). The nav wraps badly.

---

## What all three get right
- Keyboard shortcuts for navigation (K/J) and for the four actions (S/C/H/R). This matters more than anything
  visual for a full day.
- The four actions (Send to approver, Request credit note, Hold, Reject) are the right set for a price
  exception. The note that approving over the PO needs the approver role is correct segregation of duties.
- Each statement says where it came from ("calculated", "from goods receipt"). I'd trust this more than a bare
  AI summary.

## What's missing in all three
1. **Supplier price history.** Has Northvale billed £1,250 on other POs recently? Is there a price increase
   letter on file? This is the first question I'd ask. (Marlow & Finch, "all lines 13.1% above PO",
   looks like an annual uplift too. I'd want to handle same-supplier uplifts together.)
2. **An option to amend the PO and approve, or pay to PO.** "Send to approver" covers it, but many teams let the
   analyst short-pay to the PO value and raise a debit note, or get the buyer to amend the PO.
3. **Notes and reason codes.** Hold needs a reason and a chase-by date. Without them the Waiting tab is
   useless after a week.
4. **A drafted supplier message for the credit note request,** with the figures pre-filled from the checks. That's
   the slowest part of my day.
5. **Payment run date and early-payment discount.** "Due in 8 days" helps, but I plan around the next
   payment run, not the invoice due date.
6. **What happens after I act.** It should auto-advance to the next exception and offer undo for a few seconds. None
   of the designs shows this.
7. **Who else is on it.** On a team queue I need to know if a colleague already has this one open.
8. **Bank-detail and supplier-master change flags.** These aren't relevant to this example, but they should appear in the checks
   list when they fire. They're the exceptions that matter most for fraud.

## Phone
I wouldn't work the queue on a phone. The approver (L. Nowak) would open a "Send to approver" link on
one, though. All three phone layouts are broken in some way. The phone view should be designed as an
approver's single-decision view (headline, the four figures, AI next step, approve or reject), not a squeezed
version of the analyst desk.

## Recommendation
Build **B**, and add these:
- **From C:** the source document with numbered highlights, as a toggle or split pane (e.g. press `D`),
  shown by default only for price and extraction-confidence exceptions. Also use C's
  one-column-per-document reconciliation layout in place of B's line table when there's one line.
- **From A:** the Documents and History panel (as a collapsible right rail or a tab), "approved 14 Nov
  by L. Nowak" on the PO card, and the explicit tolerance rule text in the failed check.
- **Fix:** label gross vs net in the queue, fix the clipped action-bar note, and use the full GRN reference
  everywhere.
