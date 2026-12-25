# Evidence review: what public evidence said, what it contradicted, and what changed

*25 December 2026. Source: an independent desk-research exercise run separately from development:*
- *157 customer-problem observations, 31 competitors, 26 property platforms, 28 interface references and 97 commercial sources;*
- *no interviews, no companies contacted.*

*Evidence IDs (AP-, PM-, GU-, UI-) refer to its evidence database and design reference library. Those spreadsheets hold the URLs; they are kept outside this repository. URLs below are the ones read directly. What was accepted, rejected or deferred is in the [research-to-implementation log](research-to-implementation-log.md).*

## What the evidence supported

- **Duplicates are the costliest error, and current warnings are noisy.**
  - A city audit in Richmond, Virginia found 50 duplicate payments worth $5.76m over two fiscal years (AP-052).
  - A state auditor estimates 0.8% to 2% of payments (AP-051).
  - Xero users say most duplicate flags are recurring bills, so staff learn to ignore them (AP-003 to AP-005).
  - *Led to:* cross-batch duplicate checks and recurring-bill handling (D-26).
- **Reviewers need to know what was not checked.**
  - Users of large AP suites report not knowing which tolerance rule blocked an invoice (AP-019, AP-031, AP-032).
  - Design guidance treats "could not check" as its own state, never a pass. Sources: [Google PAIR](https://pair.withgoogle.com/chapter/explainability-trust/); [Microsoft HAX](https://www.microsoft.com/en-us/haxtoolkit/library/).
  - *Led to:* not-checked states that block auto-approval (D-25). Checking this found a real defect: a lowered threshold approved an invoice with no goods receipt.
- **Controllers ask for demonstrable control before autonomy.** 68% of buyers in a Basware survey run by Forrester (AP-069). *Led to:* actors and rule versions on every audit row, and a controller summary (brief 004).
- **Shadow mode with agreement rates, and a policy sandbox, were not found at any of the 19 AP vendors reviewed.** The nearest is Basware's "Scenario Simulation", on a roadmap page. This is the only part of InvoiceAgent the review could not find elsewhere.

## What the evidence contradicted

- **"The brief builds trust."**
  - Bansal et al. (CHI 2021) found explanations raised acceptance of AI recommendations whether right or wrong.
  - Buçinca et al. (2021) found explanations did not reduce over-reliance.
  - Steyvers et al. (Nature Machine Intelligence) found longer explanations raised confidence without raising accuracy.
  - *Changed:* trust is no longer claimed. A reliance experiment now measures wrong approvals and decision time with and without the brief ([protocol](reliance-experiment.md)). It has not been run with people yet.
- **"Explanations and confidence routing are distinctive."**
  - Basware, Nanonets, Phacet Labs, Yardi and Microsoft Business Central now sell them.
  - *Changed:* the [competitive landscape](../competitive-landscape.md) narrows the distinctive claim to shadow mode and the sandbox.
- **"Small businesses raise purchase orders."**
  - QuickBooks answers call POs optional, users call them redundant (AP-008, AP-009, AP-042), and Xero only shipped PO-to-bill linking in June 2026.
  - *Changed:* nothing is claimed about SMEs. The product is framed for teams that already match against POs and receipts.
- **"Property managers need invoice-to-PO matching."**
  - Short-term rental spend has no purchase orders, and Guesty's Open API has no PO object.
  - Short-term rental managers' biggest finance pains are OTA payout reconciliation, owner statements and trust accounting. Those are served by existing tools (PM-007, PM-012, PM-021).
  - The supplier-side gap is narrower: getting each completed task's cost to the owner with evidence. Expense-on-task exists in Guesty without a documented rate check or approval step. One reviewer said they cannot bill back a completed maintenance task (GU-001).
  - *Changed:* the earlier property example, which treated a rate card as a PO, is retired. A separate [billback auditor](../briefs/005-billback-auditor.md) checks task, vendor invoice, rate card and owner markup instead.
- **"Building more features improves the application."** The posting asks for finding the real problem, testing the riskiest part first and dropping what fails ([Guesty job posting](https://www.guesty.com/careers-open-positions/co/london-uk/A2.77F-3E.502/product-manager-builder-ai/)). *Changed:* this review and the log of what was dropped exist; new AP features were stopped.

## What was dropped or reframed

| Dropped or reframed | Why |
|---|---|
| Purchase-order matching presented as relevant to short-term rentals | No PO object in Guesty's API; rentals spend against tasks and rate cards |
| The property example that mapped rate card to PO and task log to goods receipt | Same reason. Its data now serves as a plain facilities-services AP sample |
| OTA payout and bank reconciliation as a property pitch | The largest pain, but already served, including by Guesty's own AI reconciler agents |
| "Explanations build trust" | Contradicted by published studies; replaced by a measurable reliance test |
| Explanation and confidence routing as differentiators | Now common in 2026 releases |
| The 40% to 60% auto-resolution target as a goal to chase | The evidence favours measuring wrong approvals and decision time. Autonomy is not widened to approach it (D-16, D-18) |

## What this review cannot say

- **No primary research.** No interviews or customers, so every statement about what people would buy is inference.
- **Gaps in the sources.** Reddit and LinkedIn could not be read. Some review quotes are review sites' AI summaries. Several property-forum threads looked seeded by people researching products, and were graded down.
- **Vendor claims.** Competitor capabilities are mostly vendor claims.
- **Counts are not frequency.** Evidence counts reflect where the searches looked, not how common a problem is.

The tests that would change these conclusions are listed in the research's assumptions register. The two most important:
- whether 2 of 3 controllers would require a shadow-mode agreement report before enabling autonomy;
- whether 8 to 10 short-term rental managers rank vendor bill handling in their top three monthly time costs.
