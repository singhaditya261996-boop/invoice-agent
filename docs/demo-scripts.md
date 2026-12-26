# Demo scripts

Both scripts use `make demo` (no API key, no cost) or the hosted demo. Open the start page first.

## 60 seconds

1. **(10 s) The problem.** "AP teams spend most of their time on invoices that fail automated matching. A wrong approval costs money; a wrong escalation costs two minutes. So this agent is built to be very sure before it pays anything."
2. **(20 s) One exception.** Open *Facilities services*, invoice BW-26-1102.
   - "The answer comes first: £250 above the PO. Invoiced £1,200, authorised £950."
   - "Every figure says where it came from. The suggested step is a credit note, and an analyst can't approve this, because it's above the PO."
   - Press C to show the drafted supplier message.
3. **(15 s) What it won't do.** Open HPM-4422. "There's no PO, so ten checks couldn't run. They're shown as *not checked*, never as passes, and the agent can't auto-approve it at any threshold. Checking that rule found a real bug: a looser threshold used to approve an invoice with no goods receipt."
4. **(15 s) Why it might matter.** Open *Policy sandbox*. "Explanations and confidence routing are now common in AP tools. What I didn't find elsewhere is this: replay a batch under proposed rules and see exactly what would be paid unseen, and shadow mode, which reports agreement before the agent gets any authority."

## 3 minutes

1. **(20 s) Framing.**
   - Invoice exceptions; the cost asymmetry; the rules decide what the agent may do, and the model only reads documents and words briefs.
   - "Untested with users: everything here is synthetic data."
2. **(50 s) The investigation screen** (BW-26-1102).
   - The verdict in money and the three-way match strip.
   - Checks grouped as passed, failed and not checked.
   - The source document beside the data, with flagged values highlighted by text match.
   - Provenance labels on every figure and sentence.
   - Press C, type a note, press ⌘Enter, and the next invoice opens.
   - Switch the role to Approver and show approval needs the confirmation stating what will be paid. Show that the person who sent it can't approve it.
3. **(30 s) Not-checked and the bug it found** (HPM-4422).
   - D-25: a check that didn't run blocks auto-approval at any threshold.
   - "I found this by testing an independent researcher's claim instead of assuming it."
4. **(30 s) Governance** (AP sample, then Analytics and Policy sandbox).
   - Let the agent settle tax errors: five wrong bills worth £14,199 would be paid unseen.
   - Shadow mode measures agreement before any autonomy.
   - Controller summary with rule versions.
5. **(30 s) Evaluation honesty** (`eval/v2/REPORT.md`).
   - The 500-invoice benchmark is circular, so it is a regression gate only.
   - On an independently written held-out set: 7 wrong approvals, then 5, then 4 before I looked. After looking, I fixed three, and the post-hoc figure is labelled as such.
   - The remaining one, VAT on zero-rated books, is a documented limit, because rules can't know what goods are.
6. **(20 s) Domain translation** (start page, then *Short-term rentals: billback audit*).
   - Research showed rentals have no purchase orders, so I retired my first property demo.
   - The billback auditor checks completed task, vendor invoice, rate card and owner markup, for example a £1,200 repair against a £950 quote.
   - The owner's explanation is blocked until a manager resolves it. Every figure traces to a record.
7. **(10 s) Next.** Run the reliance experiment with 6 to 10 people: do the briefs make people accept wrong advice? Publish the result whatever it shows.
