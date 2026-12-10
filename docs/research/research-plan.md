# Research plan

**Status: planned, not yet run.** No AP analyst, manager or controller has used InvoiceAgent. Every
statement about users in this repo is an assumption until these sessions happen. This plan says which
assumptions matter most, how each will be tested, and which product decision each one can change.

## Riskiest assumptions

Ranked by how much of the product rests on each, and how little evidence there is today.

| # | We are assuming | Evidence today | If wrong | How we will test it | Decision it informs |
|---|---|---|---|---|---|
| A1 | **Analysts resolve an escalation much faster with the brief** than from scratch | None | Most of the [business case](../business-case.md) goes; value falls to autonomy alone | Timed task: the same exception with and without the brief (guide, task 2) | Whether to invest next in the brief or in autonomy |
| A2 | **Controllers will accept automatic approval** under a confidence threshold with an audit trail | None; a persona assumption in the PRD | Stage 3 of the [launch plan](../launch-plan.md) never happens | Controller interviews: what evidence would they need, and who signs it off? | The launch gates; whether a value cap is enough |
| A3 | **Real exception mixes look like the PRD's** — enough E01 and E04 to matter | PRD distribution; benchmarks give the overall exception rate, not the mix | 32.5% falls; the case shrinks | Ask each team for last month's exceptions by cause; pilot data | Which actions to build first (D-18 order) |
| A4 | **AP teams return wrong-VAT invoices** rather than correcting them themselves | None | The E07 action on the roadmap is the wrong one | "Tell me about the last invoice with the wrong VAT" | [D-18](../decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions) |
| A5 | **Short deliveries are part-paid,** not paid in full with a credit note claimed later | None | D-18's E03 action changes, possibly per customer | "Tell me about the last short delivery" | D-18; per-customer configuration |
| A6 | **Eight reason codes cover why analysts override** | Designed from the exception taxonomy | Overrides land in "Other" and the feedback loop learns nothing | Ask for the last five corrections they made; sort them into the codes | D-05 |
| A7 | **Seeing the proposal does not make analysts agree with it** (shadow mode) | None | Shadow agreement is inflated; launch gates pass when they should not | Half the sessions see the proposal first, half decide blind (task 3) | [D-17](../decision-log.md#d-17-shadow-mode-measures-agreement-not-overrides) |
| A8 | **Extraction holds up on real invoices** | 27 synthetic text documents, one model | Everything downstream is wrong more often | Not a research question: the live evaluation on the roadmap | — |

## Who

| Role | Number | Why |
|---|---|---|
| AP analysts who work an exception queue | 3 | Primary users; A1, A4–A7 |
| AP manager or team lead | 1 | Owns the SLA and would run the pilot; A3 |
| Financial controller or internal auditor | 1 | Has to sign off any autonomy; A2 |

**Screener.** Works or has worked in accounts payable in the last two years; handles or supervises
PO-backed invoices; organisation processes at least 1,000 invoices a month. Exclude anyone who works
for an AP software vendor. Vary the ERP (SAP, Oracle, Dynamics, NetSuite) and the industry.

**Recruiting.** Personal network and LinkedIn first; AP and finance-operations communities second.
30–45 minutes, remote, recorded with consent.

## Method

1. **Interview (20 min):** the last real exceptions they handled, walked through step by step.
   Stories rather than opinions; no product shown yet.
2. **Tasks on the hosted demo (20 min):** three tasks with thinking aloud
   ([interview guide](interview-guide.md)).
3. **Controller variant:** replaces the tasks with the audit trail, the policy sandbox and the launch
   gates: "what would you need to see before signing this off?"

## Synthesis

- Notes into one row per observation, tagged with the assumption it bears on.
- For each assumption: **supported**, **contradicted** or **still unknown**, with the quotes and the
  number of participants behind it.
- Findings written up in this folder, and every decision they change recorded in the
  [decision log](../decision-log.md) with the evidence — the same rule as for evaluation findings.

## What would change the roadmap

- **A1 contradicted:** the brief, not autonomy, becomes the next build; the roadmap's "Next" column is
  reordered.
- **A2 contradicted:** autonomy may never ship for some customers; the product is an exception
  workbench, and the business case is the brief alone.
- **A4 or A5 contradicted:** D-18's actions change, which is cheaper to learn now than after building
  them.
