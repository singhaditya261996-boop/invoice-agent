# Design direction review: hiring-manager view

**Reviewer stance:** a simulated hiring manager for an AI "Product Builder" PM role at a hospitality software company, giving each design about 30 seconds, the way I would when opening a portfolio link. This is a simulated assessment, not real hiring-manager feedback.
**Inputs:** the desktop and mobile screenshots in `docs/upgrade/design/screens/` (a-ledger, b-workbench, c-evidence-desk). I read no other files in `docs/upgrade/`.

## Scores (1–10)

| | A · Ledger | B · Workbench | C · Evidence desk |
|---|---|---|---|
| First impression | 7 | 7 | **8** |
| Clarity of the problem | 8 | **9** | 8 |
| Evidence of product judgement | 6 | **8** | **8** |
| Memorability | 6 | 4 | **8** |
| **Total** | 27 | 28 | **32** |

**Pick: C (Evidence desk), with two things taken from B.** See the end.

---

## A · Ledger

**What I understood in the first 5 seconds:** "One invoice is £250 over its purchase order, and I need to decide." The four-number strip (Invoiced / PO / Received / Difference) gets this across at once. The bold sentence beneath it ("a price change, not a delivery problem… so it needs you") is the best plain-English summary of the three designs.

**Real product, or generic AI dashboard?** It looks real and restrained. The editorial typography and the hairline table feel closer to a finance document than to a SaaS template, so it isn't generic. But it doesn't read as an *AI* product at all.

**Product judgement:**
- Good: the answer comes before the detail. The provenance tags (CALCULATED, FROM GOODS RECEIPT) on each reason are the right idea. "Approving £250 above the PO needs the approver role" shows the candidate has thought about permissions. "Earlier bills: None on this PO" is a quiet duplicate check, and a good one.
- Weak: **the AI is invisible.** I can't tell what the model did, what the rules did, or whether the summary sentence was written by AI. For an AI PM role, that is the single thing I opened the link to see. It also shows one case at a time, so the "20 exceptions" scale only appears as a counter in the top-right corner.
- Small issue: "net, excl. VAT £250.00" under £1,250 reads oddly at a glance, as if VAT were the subject.

**Does the AI's role, and how it is checked, come across?** No. Nothing visible separates model output from deterministic checks.

**Mobile:** broken. The four-card strip overflows: only Invoiced and PO show, the PO card runs off the right edge, and Received and Difference (the actual problem) are pushed off-screen. The nav is truncated ("Au…") and the helper text in the action bar is clipped. The summary sentence still lands, which helps.

**Verdict:** the best writing, the weakest AI story. It would make a good case page *inside* a product, but it doesn't carry a portfolio.

---

## B · Workbench

**What I understood in the first 5 seconds:** "This is a tool an AP clerk works through all day." The queue does the explaining. It shows a mix of exception types (supplier differs from PO, 8 units not received, VAT at 5% instead of 20%, PO already closed, all lines 13.1% above PO), sorted by due date, with "Due tomorrow" in red. In five seconds that tells me the candidate understands the domain's breadth, not just one happy-path demo case. The status tabs (To decide / Waiting / Sent to approver / Done) show they have modelled the workflow, not just the screen.

**Real product, or generic AI dashboard?** It looks the most like real software, but it's also the most familiar layout. It is clearly in the Linear/Height mould, and I have seen this layout in many portfolios. It is credible but not distinctive.

**Product judgement:**
- Best of the three on the *checks*: "4 passed · 1 failed", a ✓/✗ list, and a source tag on every line. This is how I'd want deterministic validation shown: what passed matters as much as what failed.
- The clearest statement of the AI's role: **"AI-written · figures checked"** sits right on the suggested next step, and the suggestion itself is genuinely useful ("Ask L. Nowak whether the new rate was agreed. If so… if not, request a credit note for £250.00").
- The queue shows the gross amount (£1,500.00) and the detail headline shows the net difference. That's defensible, but a sharp interviewer might ask about it.
- The coloured status dots (red/orange/grey) have no legend, so I can't tell what they mean.
- **Visible bug:** the permission helper text in the bottom-right corner is clipped to "Ap / ab / PO / ap / rol". In a 30-second scan that reads as unfinished.
- A lot of empty space below the next-step card. The action bar floats far from the content it acts on.

**Does the AI's role, and how it is checked, come across?** Yes, best of the three in words. The badge plus the checks list say exactly "rules check, AI drafts, figures verified".

**Mobile:** the weakest. It shows only the queue, and **the amounts and due dates are cut off at the right edge** ("£39,746…", "Due tomo…"). Truncated money is disqualifying for a finance tool.

**Verdict:** the most *usable*, and it shows strong workflow thinking. But it's forgettable as a portfolio image, and the clipped text undercuts the polish.

---

## C · Evidence desk

**What I understood in the first 5 seconds:** "The system read this invoice, and here is exactly where each number came from." The source document sits on the left, with the PO reference and unit price highlighted and numbered ①②. Those numbers map to rows in a reconciliation table on the right (Invoice / Purchase order / Goods receipt), and "+£250.00 outside £10.00 tolerance" closes the loop. I understood the *AI product*, not just the AP problem, faster than with A or B.

**Real product, or generic AI dashboard?** It looks real and it's the most distinctive. Putting the document next to the reasoning is what serious document-AI tools do, and few portfolio projects show it. It's the one I'd remember after closing ten tabs.

**Product judgement:**
- **It addresses the trust problem specific to AI in AP:** "Did it read the invoice correctly?" Showing where each figure came from is the right answer, and it puts the trust mechanism in the layout rather than in a badge.
- Clear line between AI and checks: "AI-WRITTEN · EVERY FIGURE CHECKED AGAINST THE FACTS" is labelled at the point of use. "Why this is here" carries calculated / from-goods-receipt tags.
- A three-way match laid out as a table is how AP people actually think about this check. That's a good domain signal.
- "VAT, supplier and duplicate checks passed" compresses the passed checks into one line. B's explicit list is stronger evidence.
- Weak: no queue is visible, so the scale ("3 of 20 to decide") is only a counter, as in A. The left panel has a large empty area beneath the invoice.
- Rough edges: marker ① overlaps "Accounts" on the bill-to line, and ② crowds the unit price. In a design whose whole point is precise source marking, sloppy markers are the worst place for imprecision.

**Does the AI's role, and how it is checked, come across?** Yes, best of the three *visually*. You can see what the model extracted, what was compared, and that the narrative was checked.

**Mobile:** poor but recoverable. The header wraps badly ("3 of 20 / to decide" over the K/J keys) and the title breaks mid-reference ("INV- / 4471"). The reconciliation cards peek in from the right edge instead of stacking. On the invoice, "£1,250.00£1,250.00" collides and the ② marker sits on top of the number. It at least leads with the evidence, but it needs a stacked layout: the summary first, then the document, then the reconciliation.

**Verdict:** the strongest portfolio image and the clearest AI story. It needs a precision pass.

---

## Recommendation

**Pick C.** For an AI Product Builder role, the question in my head on opening the link is "does this person know how to make AI output trustworthy enough to act on?" C answers it visually in five seconds. A doesn't answer it at all, and B answers it in text, in a layout I've seen many times.

Before shipping C, take from B:
1. **The explicit checks list** (✓/✗, "4 passed · 1 failed", a source tag per line) in place of C's one-line "VAT, supplier and duplicate checks passed". Showing the passes is the evidence that the system is careful.
2. **A collapsible queue rail** with B's exception-type summaries and due-date sort, so the first screen also shows that this is a queue of 20 varied problems, not a single demo case.

And from A: **the one-sentence plain-English summary** ("Goods were received in full, so this is a price change, not a delivery problem") at the top of C's right column.

**A condition that matters more than the visuals:** C's numbered highlights imply that the system knows *where on the document* each value came from. If the extraction pipeline doesn't actually return source locations, and the highlights are hand-placed or string-matched for the demo, an engineering interviewer will find out within one question, and it will cost more credibility than any design gains. Only ship C if the highlights come from real extraction output. If they don't, either label them honestly ("matched by text search") or fall back to B with C's AI labelling.

**Fix before anyone sees it, whichever direction wins:**
- Clipped helper text in the action bar (present in all three, worst in B).
- Money and due dates truncated on mobile (B), and the four-card strip overflowing (A).
- The ①② markers overlapping text (C).
- A legend for the status dots, or drop the colour (B).
