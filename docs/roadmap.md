# Roadmap

What comes next, in what order, and why. Ordered by what unblocks the [launch plan](launch-plan.md),
not by what is most interesting to build. Nothing that widens the agent's autonomy is scheduled
ahead of the evidence that would justify it.

## Now — learn whether it works for real

| Item | Why now | How we will know it worked |
|---|---|---|
| **Talk to AP teams** ([research plan](research/research-plan.md)) | The business case rests on one unmeasured assumption — that the brief makes escalations faster — and no analyst has used the product | Five sessions; the timed task in the guide shows a difference, or does not |
| **Live evaluation on the shipping model; fit calibration** | Every live figure so far is from 27 invoices on another model (D-15), and the confidence bands are not yet trustworthy (D-04) | Extraction, latency and cost measured on 500 documents; calibration error under 5% |
| **Measure escalation time** | The north star's largest input is not instrumented | "Opened" and "decided" events on every invoice; a median on the dashboard |
| **Shadow-mode pilot with one design partner** | Built (D-17); the only way to get evidence on a customer's own invoices without risk | Launch-plan stage 1 gates met, or a clear reason they were not |

## Next — the first step past the 32.5% ceiling

| Item | Why next | Size of the prize |
|---|---|---|
| **Return tax errors to the supplier** (E07, [D-18](decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions)) | The cheapest correct action that adds autonomy: a rejection with a reason, no change to how anything is paid, and a wrong one costs a resubmission rather than money | 32.5% → 42.5% of exceptions; £900–£1,900 a month at the business case's base, the less the faster escalations become |
| **Per-invoice value cap on autonomy** | Launch-plan stage 3 cannot start without it: it bounds the cost of the first wrong approval | Enables stage 3 |
| **Per-customer configuration** | Customers will differ on tolerances, autonomy and policy — for instance, paying short deliveries in full and claiming a credit note, which would change D-18 for that customer only | One product, configured per customer, rather than forks |
| **Persistence, authentication, access control** | A deployment prerequisite (D-14) | Required for stage 1 with real data |

## Later — needs a customer's systems

| Item | Why later |
|---|---|
| **Pay short deliveries for what arrived** (E03, D-18) | Needs part-payment against the goods receipt, which lives in the ERP. 42.5% → 55% |
| **ERP integration** | Replaces batch upload. Large, and specific to each customer's ERP; only worth building against a committed customer |
| **Learned supplier tolerances** | "Contractual adjustment" overrides could propose per-supplier tolerances. Needs months of override data first |
| **Supplier self-service** | Missing PO references and tax errors are the supplier's to fix; letting them do it removes the exception at source |

## Not doing — and what would change that

| Not doing | Because | Would revisit if |
|---|---|---|
| Autonomy for E02, E05, E06, E08 | Paying above the PO, without a PO, to a closed PO or to a different entity is a question of authority, not accuracy (D-16) | Never as a default; possibly as a customer's own recorded policy |
| Lowering the approval bar below 95% | The sandbox shows no gain: on the synthetic data, no invoice sits between 90% and 95% | Live data puts invoices in that band |
| Paying invoices | The agent recommends; payment stays in the ERP, where the controls are | — |
| Fraud detection beyond duplicates | A different product for a different buyer | A design partner asks for it and it shares the evidence pipeline |
| Multi-currency | No customer evidence that it matters for the first pilot | A design partner with material non-GBP spend |

## How the order was decided

1. **Evidence before autonomy.** The "Now" column is all measurement. Nothing that lets the agent do
   more is scheduled before the measurements that would justify it.
2. **Cheapest correct action first.** E07 before E03, because returning an invoice needs no change to
   payments.
3. **Value where it is, risk where it is.** The [business case](business-case.md) found that most of
   the value is in faster escalations and most of the risk is in autonomy, so the first build after
   measurement is instrumentation, not a wider boundary.
