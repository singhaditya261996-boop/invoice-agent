# Launch plan

How InvoiceAgent would go from a prototype to doing work on its own for a real AP team: what we
measure, what each stage allows, what has to be true to move on, and what sends it back.

The principle: **evidence before autonomy, and the smallest blast radius first.** Each stage lets the
agent do slightly more, and only once the previous stage has shown, on that customer's own invoices,
that it is safe to.

## What we measure

**North star: analyst hours per 1,000 invoices.** It captures both ways the product saves time —
settling exceptions on its own, and making escalations faster — and it cannot be improved by
loosening the rules without someone noticing, because the guardrails below move too. Auto-resolution
rate on its own is a poor north star: [D-18](decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions)
showed it can be raised by paying the wrong amounts.

| Kind | Metric | Target | Measured today? |
|---|---|---|---|
| Input | Straight-through rate (decided without a human) | rises stage by stage | Yes |
| Input | Median time to resolve an escalation | under 5 min (PRD) | **No — needs "opened" and "decided" events** |
| Input | Shadow agreement on proposed approvals | 95% or more | Yes (D-17) |
| Guardrail | False approval rate | under 0.5% (PRD) | Yes, as reversed auto-approvals |
| Guardrail | Payments of the wrong amount | zero | Yes, by design (D-18); confirmed by reversals |
| Guardrail | Wrongful rejections | under 2% of auto-rejections | Yes, as reversed auto-rejections |
| Guardrail | Analyst override rate | under 15% (PRD) | Yes |
| Health | Extraction accuracy on the customer's invoices | over 95% | Only in evaluation runs |

**Why sample sizes matter.** "No problems yet" means little on a small sample. With zero failures,
the 95% upper bound on the true rate falls below 2% after **189** observations and below 0.5% —
the PRD's false-approval target — after **765**. These are the numbers in the gates below. They use
the same Wilson bound as the feedback loop ([D-16](decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself)).

## Stages

| Stage | The agent may | Moves on when | Rolls back when |
|---|---|---|---|
| **0. Replay** | Nothing: run on three months of the customer's past invoices | Extraction over 95%; zero false approvals; calibration error under 5% | — |
| **1. Shadow** ([D-17](decision-log.md#d-17-shadow-mode-measures-agreement-not-overrides)), at least 4 weeks | Propose only; every invoice goes to an analyst | 189 proposed rejections reviewed with none wrongful; agreement on proposed approvals at 95% or more | — |
| **2. Duplicates** | Reject clear duplicates (E04); keep proposing approvals in shadow | 4 weeks with wrongful rejections under 2% (upper bound); **765** proposed approvals reviewed with none the analyst would not have paid | Wrongful-rejection bound above 2% |
| **3. Approvals, capped** | Also approve clean and within-tolerance invoices, **under a per-invoice value cap** that rises in steps | 8 weeks within every guardrail; cap raised one step at a time | Any trigger in the [rollback criteria](evaluation-framework.md#5-rollback-criteria); any wrong-amount payment |
| **4. Widen** | New categories, one at a time, when the feedback loop recommends it *and* the action that settles them exists (D-16, D-18) | Per category, the same gates as stage 2–3 | Per category: the loop recommends narrowing |

Duplicates go first because a wrong rejection costs a supplier a resubmission and a wrong approval
costs money (D-06). The value cap in stage 3 bounds the worst case while trust is being earned: the
first wrong approval should be a small one. **It is not built** ([roadmap](roadmap.md)).

Shadow mode costs analyst time — they review everything, as they do today — which is why it is
time-boxed and doubles as the baseline measurement period: escalation time measured in stage 1 is
the "before" for stage 3.

## Reviews

- **Weekly:** dashboard review with the AP manager — straight-through rate, guardrails, reversed
  decisions, override reasons.
- **Day 30, 60 and 90 of each stage:** a written decision to **scale** (move to the next stage),
  **iterate** (stay and fix something named), or **stop**.
- **Stop criteria, set in advance:**
  - agreement on proposed approvals below 90% after 4 weeks of shadow — the agent is not ready, and
    the reasons analysts gave say where;
  - escalation time not falling by day 60 of stage 1 — the brief is not doing its job, and since the
    [business case](business-case.md) rests on it, widening autonomy would be the wrong response.

## Needs building before launch

| Needed by | What | Why |
|---|---|---|
| Stage 0 | Live evaluation on the shipping model; calibration fitted | Confidence bands are not yet trustworthy (D-04) |
| Stage 1 | "Opened" and "decided" timestamps on each invoice | Escalation time is the north star's biggest input |
| Stage 1 | Persistence, authentication, access control | Batches live in memory (D-14) |
| Stage 3 | Per-invoice value cap on autonomy | Bounds the cost of the first mistake |
| Stage 3 | Loss feedback from the ERP | The £10,000-loss rollback trigger cannot be computed without it |
