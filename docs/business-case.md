# Business case

Where InvoiceAgent's value would come from, how big it is, and which assumption it rests on. Every
input is either measured in this repo or labelled as an assumption with its source.

## Commercial assumptions: December 2026 update

Read this before the figures below. An independent review (see `research/evidence-review.md`) tested the commercial case against public evidence. Each assumption is labelled with its status, and none has been tested with a customer.

| Assumption | Status | What would change it |
|---|---|---|
| The brief makes analysts resolve escalations faster (the largest input below) | **Untested, and contested.** Published studies found explanations raise acceptance of AI advice whether right or wrong | The reliance experiment (`research/reliance-experiment.md`): wrong-approval rate and time, with and without the brief |
| Teams would switch AP tools for this | **Treated as false.** Switching is costly; integration ranks far above AI features in buyer surveys | Nothing short of a design partner. Position as an add-on beside the current tool |
| The governance layer (shadow mode, policy sandbox, controller summary) is what a buyer would pay for | **The only plausible wedge; weak.** Not found at 19 AP vendors, but any vendor could add it | 2 of 3 controllers say a shadow-mode agreement report would change their sign-off on autonomy |
| Small businesses use POs | **Weak.** Many SMEs do not raise POs | Interviews with Xero or QuickBooks users who do |
| Synthetic accuracy reflects production | **False.** The generator shares the agent's assumptions; an independent held-out set found wrong approvals the benchmark did not | A shadow pilot on real invoices |

**Strongest commercial path** (the review's conclusion, agreed here): a feature or integration for existing AP platforms, built around the governance layer, not a standalone AP product. As a standalone company the evidence is close to "no sufficiently attractive opportunity". Treat the figures below as a model of *where* value would come from, not a forecast.

## The short version

For an AP team handling **10,000 invoices a month**, exception handling costs about **£18,700 a
month** in analyst time today. InvoiceAgent would save **£6,100–£15,500 a month** of that — about
1.6–4 analysts' worth of capacity — for **£110–£520 a month** in model costs.

The range is wide because the biggest input is unmeasured: how much faster an analyst resolves an
escalation when the agent has already assembled the evidence. **That assumption is worth more than
the autonomy boundary.** Halving escalation time saves £6,300 a month; taking auto-resolution from
32.5% to 55% saves £4,200, and only £1,050 once escalations are quick. The product's value is mostly
in the brief, and its risk is mostly in the autonomy. That shapes what to measure first
([launch plan](launch-plan.md)) and what to ask first ([research plan](research/research-plan.md)).

## Inputs

| Input | Value | Source |
|---|---|---|
| Invoices per month | 10,000 | Assumption: a mid-sized enterprise AP team |
| Share that become exceptions | 20% (12–30% tested) | Ardent Partners benchmarks put the average at roughly 18–22% and best-in-class at 9–12%, depending on the edition ([sources](competitive-landscape.md#sources)). The PRD's "20–40%" was high |
| Analyst time per exception today | 20 min | PRD baseline (15–25 min) |
| Analyst time per escalation with a brief | 20, 10 or 5 min | **Unmeasured.** 20 = no improvement; 5 = the PRD target |
| Exceptions settled without an analyst | 32.5% | Measured, rules only, synthetic data. 42.5% and 55% are the [D-18](decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions) options, which need new actions |
| Analyst cost | £28 an hour | Assumption: £35,000 salary plus 30% on-costs over 1,650 productive hours |
| Model cost per invoice | £0.011–£0.052 | Projected for the shipping model ([D-13](decision-log.md#d-13-claude-opus-5-with-server-side-refusal-fallbacks)) |

Sanity check: Ardent's average cost to process an invoice, about $9.40, puts this team's whole AP
operation near £74,000 a month. Exception handling at £18,700 is a quarter of that, which is
plausible for the most manual part of the process.

## Analyst hours and cost saved per month

At a 20% exception rate: 2,000 exceptions and 667 analyst hours a month today.

| Settled without an analyst | Escalations take 20 min | 10 min | 5 min |
|---|---|---|---|
| 32.5% (today's actions) | 217 h · £6,070 | 442 h · £12,370 | 554 h · £15,520 |
| 42.5% (+ return tax errors, D-18) | 283 h · £7,930 | 475 h · £13,300 | 571 h · £15,980 |
| 55% (+ pay short deliveries as received) | 367 h · £10,270 | 517 h · £14,470 | 592 h · £16,570 |

Read down a column and the gain from autonomy shrinks as escalations get cheaper. Read across a row
and the gain from the brief stays large. Autonomy's marginal value falls; its risk does not.

**Exception rate, at 32.5% settled and 10-minute escalations:** 12% → £7,420 a month; 20% →
£12,370; 30% → £18,550. The case survives a best-in-class team, at a smaller size.

## What this leaves out

- **Build, integration and change management,** which would dominate the cost side. ERP integration
  is not built ([roadmap](roadmap.md)).
- **Avoided losses.** Duplicates caught before payment are money not lost, but there is no honest
  base rate here for how many a team would otherwise have paid.
- **Payment timing.** Faster exceptions mean fewer late payments and more early-payment discounts.
  Real, but customer-specific.
- **Headcount.** The savings are capacity. The AP analyst's stated fear is being held accountable for
  the agent's mistakes; a business case framed as headcount reduction would make adoption harder.

## What would change the conclusion

- **Escalations do not get faster** (analysts re-check everything regardless). Value falls to
  £6,100 a month at a 20% exception rate, from autonomy alone. Still positive, but a smaller product.
- **Real exception mixes differ.** If E01 and E04 are a smaller share than the PRD's mix, 32.5%
  falls. The pilot measures this directly.
- **A false approval.** One auto-approved loss above £10,000 is a rollback trigger, and the case
  does not survive a loss rate that triggers it often.
