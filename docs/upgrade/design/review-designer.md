# Design review: three directions for the exception screen

Reviewer stance: a senior product designer who has shipped operational and financial software. This is a simulated expert critique, not user research.

Inputs reviewed: desktop and phone screenshots of A Ledger, B Workbench and C Evidence Desk, the three prototype HTML files (fonts, colour tokens, layout CSS), and the side-by-side comparisons with Mercury, Linear and Ramp. I read nothing else in `docs/upgrade/`.

## Summary

| | A Ledger | B Workbench | C Evidence Desk |
|---|---|---|---|
| Visual quality | **7** | 6 | 6 |
| Distinctiveness | **7** | 4 | **7** |
| Usability | 6 | **8** | 7 |
| Credibility as financial software | **8** | 7 | 7 |
| **Total / 40** | **28** | 25 | 27 |

**I would build on A Ledger.** It has the strongest typographic system, presents money most clearly, has the fewest desktop defects, and its look is the hardest to mistake for a template. It also has two real gaps: there is no queue on screen, and the agent's suggestion is not shown at all. The fix is to bring in B's queue and C's source-document view as components drawn in A's visual language. A cannot ship as it is, and the refinements needed are listed at the end.

None of the three works on a phone. No prototype contains a single `@media` rule, so every phone screenshot is the desktop layout squeezed into 390 px.

Three defects need fixing whichever direction is chosen:
1. **The tertiary grey fails WCAG AA everywhere.** It is the colour used for sublabels, due dates and source tags. Measured contrast: A `#8d897e` on paper is 3.35:1, and 2.91:1 on the red Difference tint. B `#8b8b93` is 3.12 to 3.38:1. C `#8b938d` is 2.75 to 3.11:1. These are small (11 to 13 px) labels that carry facts, such as "tolerance £10.00", "Due in 8 days" and "calculated", so they need 4.5:1.
2. **Every direction shows the same four buttons at equal weight.** Each screen states what the right step is ("needs the approver role"), but nothing in the button styling reflects it.
3. **The prototypes disagree on the queue position.** A and C say "3 of 20", B says "2 of 20". This is trivial, but a hiring reviewer will notice it.

---

## A Ledger (inspired by Mercury)

**Typography.** IBM Plex Sans for text and Plex Mono for figures and IDs. The best type in the set: restrained, legible, with a clear hierarchy from the small-caps eyebrow to the H1 to the meta line. The weak point is the mono hero figures at about 36 px. In a monospace font the comma and full stop get full-width cells, so "£1,250.00" reads with gaps, like a typewriter or terminal, rather than like money. A tabular-lining sans would look more finished and still align. The H1 "Northvale Facilities Management plc INV-4471" has no separator, so the invoice number reads as part of the company name.

**Colour.** Warm paper (`#fbfaf7`), near-black ink, one muted red. Disciplined, and red appears only where money is wrong (the unit-price cell and the Difference card). The one jarring note is the browser-default blue underlined links in Documents: they are the only saturated non-semantic colour on the page and look unstyled.

**Hierarchy.** Very good. The eye goes title → four-figure reconciliation strip → bold verdict sentence → evidence, and the 2 px ink rule above the reconciliation strip anchors it well. The problem is a gap of about 100 px between the verdict and "Line by line", which breaks the page into two halves and pushes the evidence below the fold at 900 px of height.

**Density and financial readability.** The best of the three. Invoiced / PO / Received / Difference is the right summary, the tolerance is shown with its rule ("smaller of 1% or £50: £10.00"), and the line table has a subtotal with a heavy rule above it, which is a real ledger convention. Defects:
- The sublabel "net, excl. VAT £250.00" is ambiguous: it can be read as saying £250 is the figure excluding VAT.
- The quantity headers wrap to two lines ("Qty / invoiced") and make the header row taller than the data row.
- In finding 01, "+" sits at the end of one line and "£250.00" starts the next. A signed amount must never break.
- "by K. / Brennan." leaves an orphaned initial.

**Layout and navigation.** It is one column with a 330 px side column, inside a 1120 px max width. At 1440 px that leaves 160 px of dead margin each side while the queue is invisible. The top navigation (Exceptions / Approved / Rejected / Audit / Policy) mixes workflow states with tools, and "Approved" is a misleading tab name in a product whose rule is that the agent does not approve.

**Interaction model.** Moving through the queue is keyboard-only (K/J plus "3 of 20"). An AP clerk triaging 20 exceptions cannot see what comes next, cannot sort by due date and cannot pick the urgent one. This is the biggest usability gap. The agent's suggested next step, the AI output, is also missing entirely. The verdict paragraph may be model-written, but it carries no provenance label, so the screen undersells the product and hides its own transparency story.

**Distinctiveness.** High. Hairline rules, an editorial eyebrow, square outlined buttons and no cards or shadows: it reads like a financial statement, not a shadcn template. If anything it is austere, and the square 2 px black-bordered buttons feel heavy and slightly brutalist.

**Against Mercury.** The reference is a marketing hero (soft lavender gradient, rounded cards, a Bill Pay dashboard), so the comparison is loose. A does not borrow Mercury's warmth, rounded cards or colour accent. It has more in common with the Financial Times or Stripe's docs. That is fine: it is more credible for an exception tool than a literal Mercury copy would be. Mercury's useful idea, KPI tiles with the count and the amount together, is present in the reconciliation strip.

**Mobile.** Broken.
- The navigation overflows horizontally and "Exceptions 20" wraps onto two lines.
- The four-column reconciliation grid is not collapsed: only two columns show and "£1,000.00" touches the screen edge.
- The meta line wraps mid-phrase ("(8 / days)", "L. / Nowak").
- The decision bar squeezes the role note into a column about 25 px wide ("Ap / £2 / ab…").
- The keyboard chips are shown on a touch device.

**Visual defects.**
- The status chip is outlined in red, so "Needs your decision" reads as a validation error.
- Default link styling.
- The sign/amount line break.
- The 100 px gap.
- The grey on the red tint is 2.91:1.

## B Workbench (inspired by Linear)

**Typography.** Geist and Geist Mono at a 13 px base. Clean and competent, and it is the default type of half the AI-built dashboards shipped in 2025-26. Bold mono inside sentence text ("**+£250.00** against a limit of **£10.00**") looks heavy and uneven next to Geist regular.

**Colour.** Zinc greys, white panels, pill badges in amber, red and green. This is the stock Tailwind/shadcn palette, and nothing in it is specific to the product. The orange "To decide" pill next to the red Difference card puts two warm alarm colours in competition. The red, orange and grey dots in the queue have no legend and no text equivalent, so the colour carries meaning on its own.

**Hierarchy.** The title leads with the problem, "Price £250.00 above the purchase order", rather than the supplier. That is the right choice for an exception tool: the user is there because of the problem. The Checks list (✕ / ✓ with source tags, "4 passed · 1 failed") is the clearest presentation of the deterministic checks in any direction. Below the suggested step there is about 250 px of empty canvas before the action bar.

**Density and financial readability.** Good, and the densest. The list shows the gross amount (£1,500.00) while the detail leads with net (£1,250.00). The detail does say "£1,500.00 incl. VAT", but net and gross in the same view without a label will confuse someone at a glance. The unit-price cell is highlighted in red, and that highlight bleeds to the cell edges while the other cells are inset, so it looks misaligned.

**Layout and navigation.** It has the right bones: a 52 px rail, a 380 px queue with status tabs (To decide / Waiting / Sent to approver / Done) and a detail pane with breadcrumbs. Of the three, this is the only layout that supports how AP work is actually done, which is batch triage by due date. The rail icons are Unicode glyphs (◧ ≡ ◷ ⚖) with no labels or tooltips. They look like placeholders.

**Interaction model.** The strongest: list-detail with keyboard navigation, status tabs that match the workflow, and a suggested next step labelled "AI-written · figures checked". The suggestion's copy is also the best in the set, a conditional instruction that names a person and an amount.

**The most visible defect.** The action bar CSS is `position:absolute; left:432px`, but it is placed relative to the detail pane, not the viewport. The 432 px offset is therefore applied twice: the bar's top border starts halfway across the pane, the buttons are pushed right, and the role note is crushed into a column about 25 px wide that reads "Ap / ab / PC / ap / rol". In a portfolio screenshot this looks broken.

**Distinctiveness.** Low. Without the copy it could be any issue tracker or CRM: the rounded 10 px card group, the pill badges, the kbd chips and the zinc palette.

**Against Linear.** It takes Linear's structure (rail, list, breadcrumbs, kbd hints) but none of its character. Linear is dark, very low-contrast and dense, with custom iconography and precise 1 px detailing. B is "Linear in light mode with stock components". It holds up as a structural reference and fails as a visual one.

**Mobile.** It shows only the queue, and amounts and due dates are clipped at the right edge ("£39,746", "Due tomo"). The detail is unreachable. The structure, though, adapts most naturally: list, then tap to push the detail, then a bottom action sheet.

## C Evidence Desk (inspired by Ramp)

**Typography.** Instrument Sans for the interface, Source Serif 4 for the rendered invoice, JetBrains Mono for figures. The serif-for-the-document, sans-for-the-tool split is an intelligent idea: it says "this is the supplier's paper, that is our analysis". But three families at once is busy, and the H1 mixes Instrument Sans and JetBrains Mono with a middle dot squeezed against both sides ("plc·INV-4471"). The meta line has the same cramped middots ("2027·PO-2026-167309·Approver").

**Colour.** Warm taupe background, cream cards, deep teal for the primary and AI elements, highlighter yellow on the source. Teal for "the system's suggestion" separates it clearly from red for "money is wrong", which is the best semantic use of colour in the set. The large taupe well behind the paper is the dominant colour on screen and slightly muddy.

**Hierarchy.** The two halves compete. The source document is on the left at equal width, the reconciliation card is on the right, and the most important figure, +£250.00, sits in the lower-right corner of the right card. The "PRICE ABOVE PO · +£250.00" badge floats at an arbitrary x-position, not aligned to the title or its baseline.

**Density and financial readability.** The three-column reconciliation (Invoice / PO / Goods receipt) is exactly how a matching analyst thinks, and the numbered callouts tie rows to places on the source document. Problems:
- The goods-receipt reference is shortened to "GR-554210" here but "GR-2026-554210" everywhere else. Reference formats must be identical.
- The goods-receipt column shows "—" for unit price but £1,000.00 for net. A goods receipt records quantities, so where that value comes from needs explaining; otherwise it looks invented.
- There is no line-level table and no VAT check. "VAT, supplier and duplicate checks passed" compresses three checks into one bullet.

**Layout and navigation.** A 50/50 split with no queue. The paper sits in a well about 1,070 px tall that is a third empty below the invoice. That is wasted space in an app where vertical room is precious.

**Interaction model.** It is the most persuasive concept for AI transparency: "here is the number on the supplier's document, here is what we compared it to". That is what a sceptical controller wants. But the callouts are static, and it is not clear whether hovering a reconciliation row highlights the document or the reverse. Without that link, the numbers are decoration.

**Distinctiveness.** Medium-high. The paper metaphor and warm palette are not the default SaaS look. The uppercase tracked section labels and 12 px-radius cards are generic.

**Against Ramp.** Closest to its reference: Ramp's hero shows the document on the left and extracted fields on the right with "Scan complete". C adapts this well and adds reconciliation against the PO and goods receipt, which Ramp's hero does not show. It is the most faithful, which also makes it the most derivative.

**Visual defects (the most of any direction).**
- Callout badge ① overlaps "Accounts" in "Bill to: Aldermoor Group plc, Accounts Payable". It is placed on the wrong line, not on the highlighted PO reference.
- Badge ② overlaps the last digit of "£1,250.00".
- The floating status badge and the cramped middots described above.
- About 360 px of empty taupe below the paper.
- `#8b938d` on `#f2efe9` is 2.75:1, the worst contrast in the set.
- Footer copy "Approve needs the approver role above the PO" is ungrammatical.

**Mobile.** The worst of the three.
- The split is not collapsed, so the reconciliation card is cut off at the right edge.
- The serif invoice's table headers collide ("DescriptionQty").
- The highlight leaves a stray yellow bar under the unit price.
- The dark navigation wraps to two lines and clips "3 of 20 to decide" at the top.
- The footer note wraps one word per line.

---

## Recommendation: A Ledger, with B's queue and C's source panel in A's language

**Why A.** Its type, rule and colour system is the one that scales into a full product without looking generic. It presents money most legibly, and its desktop defects are small and fixable. B's strength is a layout pattern and C's is a component, and both can be redrawn in A's system. A's own gaps, the missing queue and the missing AI suggestion, are exactly what the other two do well.

### Concrete refinements for A

**Typography and figures**
1. Set the hero amounts in IBM Plex Sans 500 at 32 px with `font-variant-numeric: tabular-nums lining-nums`. Keep Plex Mono only for identifiers (INV-, PO-, GR-, CC-) and timestamps. Right-align every money column, use tabular nums throughout, and give the table a single decimal axis.
2. Split the H1: "Northvale Facilities Management plc" as the H1, and `INV-4471` beside it in Plex Mono at 0.7 size in `--ink2`, separated by 12 px. Alternatively, lead with the problem as B does ("Price £250.00 above PO") with the supplier as the eyebrow.
3. Wrap every amount in `<span class="amt">` with `white-space: nowrap`, and put the sign inside the span. Use `&nbsp;` in initials ("K.&nbsp;Brennan", "L.&nbsp;Nowak").
4. Collapse the three quantity headers into one header, "Quantity", spanning three single-line columns: "Invoiced · Ordered · Received".
5. Rewrite the Invoiced sublabel as "net · £1,500.00 incl. VAT £250.00".

**Colour and contrast**

6. Darken `--ink3` from `#8d897e` to about `#6f6b61` (≥4.5:1 on paper) and use `--ink2` for any sublabel on `--badbg`.
7. Restyle Documents links in ink colour with a 1 px underline at `text-underline-offset: 3px`, darkening on hover, and put a small file-type glyph before each.
8. Change the status chip from an outlined red box to a filled tint: `--badbg` background, `--bad` text, no border, 4 px radius. Add the words "Outside tolerance" to the Difference card so colour is never the only signal.

**Layout and navigation**

9. Add a queue column, B's pattern drawn as A's ledger. At 1280 px and wider, a 300 px left column with one row per exception: supplier, reason, amount and due date, separated by hairline rules, with no cards or dots. The selected row gets a 2 px ink left rule. Below 1280 px, the column becomes a "Queue (20)" button that opens it as an overlay. Sort by due date by default, with a visible sort control.
10. Replace the top navigation with workflow states: "To decide 20 · Sent to approver · On hold · Done", with "Audit" and "Policy" separated on the right. Remove "Approved" as a tab.
11. Cut the space between the verdict and "Line by line" to 32 px so the line table starts above the fold at 1440 × 900.
12. Widen the max width to 1280 px once the queue exists, or keep 1120 for the detail column and let the queue take the rest.

**AI transparency and evidence**

13. Add the suggested next step under the verdict, with a quiet but distinct treatment: a 2 px left border in a single accent (deep teal, `#0f5e57`, borrowed from C), no fill, and the label "Suggested by the model · every figure checked against the calculation". Label the verdict paragraph's provenance as well: "Template from checks" or "Model-written".
14. Add "View invoice" to Documents. It opens a right-hand drawer, about 520 px wide, with the source PDF. Hovering the unit-price cell, the reference or the VAT in the main view draws a highlight box on the matching region of the document, and the reverse also works. Put numbered markers in the drawer's margin, never on top of the text, so C's overlap bug does not recur.
15. Make each provenance tag in "Why it was flagged" (CALCULATED, FROM GOODS RECEIPT) a link that scrolls to or highlights the evidence it cites.

**Decision bar**

16. Make the recommended action the only filled button, and make that depend on the case. Here, "Send to approver" is filled; on a case where the suggestion is a credit note, "Request credit note" is filled. Give the others a 1 px `--rule2` border and 4 px radius instead of the 2 px black square.
17. Give the role note `flex: 1 1 240px; min-width: 240px` and let it sit above the buttons when space is short. Never let it wrap one word per line.
18. Add disabled and permission states. If the user lacks the approver role, show "Approve (needs approver role)" as a disabled button with a tooltip, instead of only a footnote.

**Scale and states**

19. Design for a 30-line invoice: a sticky table header, matched lines collapsed into "27 lines match · show", and only mismatched lines expanded.
20. Design the loading, empty ("No exceptions to decide"), model-unavailable ("Suggestion unavailable, rules-only view") and post-decision states. The model-unavailable state matters most, because it shows that the rule-based fallback is real.

**Mobile (add `@media (max-width: 720px)`)**

21. Navigation becomes the product name plus a "To decide 20" menu. The meta line becomes a two-column key-value list. The reconciliation becomes a 2×2 grid with Difference full-width first.
22. The line table becomes one stacked card per line, with key-value rows, and only the mismatched field tinted.
23. The decision bar becomes a full-width primary button plus a "More" sheet holding Credit note, Hold and Reject. Hide the keyboard chips with `@media (hover: none)`.
24. The queue on a phone is its own screen; tapping a row pushes the detail (B's model).

**Hygiene**

25. Make the queue position, reference formats (GR-2026-554210 everywhere) and button copy identical across every screen and screenshot used in the portfolio.
