# InvoiceAgent

[![CI](https://github.com/singhaditya261996-boop/invoice-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/singhaditya261996-boop/invoice-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

InvoiceAgent is an AI agent that sorts out the accounts-payable invoices that fail automated matching.

**[Try the live demo](https://singhaditya261996-boop.github.io/invoice-agent/).** It needs no install or API key. You can work the
review queue on a recorded batch of 27 invoices, read the agent's briefs and overrule its decisions.

**[Read the case study](docs/case-study.md)** for the problem, the main decisions and what the testing changed. It takes about five minutes.

![A price above the PO resolved with a credit note, a missing PO shown as not checked, the policy sandbox, and the billback audit](docs/images/demo.gif)

## A five-minute tour

1. **Use it (2 min).** Open the [demo](https://singhaditya261996-boop.github.io/invoice-agent/),
   open the invoice at the top of the queue (sorted by due date) and change its
   category. A reason code is asked for only once you actually disagree with the agent.
2. **Change the rules (1 min).** In the *Policy sandbox*, let the agent settle tax errors on its own.
   It names the invoices that would be paid without anyone looking, and then why that would be wrong.
3. **Read the decision I would defend hardest (1 min).**
   [D-16](docs/decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself)
   explains why the agent can't give itself more authority, including the time the evidence pointed
   towards automating the wrong thing.
4. **See how it is checked (1 min).** The [acceptance sign-off](docs/acceptance/test-scenarios.md)
   and the [defect log](docs/acceptance/defect-log.md) list twenty-nine defects so far. Most were found by
   the evaluation, an independent held-out set or a live run, not by unit tests.

Going deeper: [one invoice, end to end](docs/walkthrough.md) · [decision log](docs/decision-log.md) ·
[model card](docs/model-card.md).

## The problem

Large AP teams process thousands of invoices a month against purchase orders, and about one in five of them
fail automated three-way matching. Those exceptions land on an analyst's desk, where most of the
work is mechanical detective work: finding which PO an invoice belongs to, working out why the
amounts differ, spotting duplicates, and deciding who should resolve it. An analyst handling 80–150
invoices a day spends the bulk of their time on cases whose answer is obvious once the evidence is
assembled.

Existing AP automation is good at clean matches, because those can be handled with rules. It struggles
with the cases in between: a PO reference that is slightly wrong, an amount that differs for a fair
reason, or an invoice for something nobody raised a PO for. These take up most of an analyst's time and
are where mistakes cost most. The mistakes don't cost the same, either. Approving a duplicate loses real
money, while escalating a clean invoice by mistake costs about two minutes. The agent is designed around
that difference.

## The product

InvoiceAgent reads each invoice, matches it to a purchase order and goods receipt, works out why
they disagree, and then either resolves the case or hands it to an analyst with the evidence already
assembled. It is built for the AP analyst who works the exception queue, with a dashboard for the
manager who owns the SLA and an audit trail for the controller who owns the controls.

**What it may do on its own.** Very little, and the limits are enforced in code, not by the model:

| Outcome | When | Threshold |
|---|---|---|
| Approve | Clean, or an amount inside tolerance | ≥ 95% confidence |
| Reject | Duplicate invoice | ≥ 85% confidence |
| Escalate | Everything else, and anything it is unsure about | — |

Tolerance is 1% or £50, whichever is smaller, configurable per supplier or cost centre. The
thresholds are asymmetric on purpose: the agent must be very sure to approve, only moderately sure
to reject a duplicate, and escalates whatever it cannot settle.

![The analyst's view of an escalated invoice](docs/images/invoice-review.png)

The analyst gets one screen per exception:
- **The answer first.** A one-sentence verdict in money ("£250.00 above the PO"), then the invoiced, authorised and received amounts and what is at stake.
- **The checks.** Grouped as passed, found a problem, and *not checked* with the reason. A check that could not run never counts towards approval ([D-25](docs/decision-log.md#d-25-a-check-that-did-not-run-blocks-auto-approval-at-any-threshold)).
- **The documents** beside the data.
- **A label on everything**, saying where it came from: read from the invoice, from a record, calculated, written from checks, or AI-written.

Five decisions match how exceptions are actually settled: approve, hold, request a credit note, send to an approver, reject. Paying above the PO needs an approver, and not the person who sent it. Every decision is kept.

The queue is sorted by due date, with tabs for what is waiting on someone. Analysts move with J and K and decide with single keys:

![An invoice approved automatically, shown as decided with its checks](docs/images/review-queue.png)

Managers get a different view. It shows where exceptions come from, how many the agent settles alone and
whether analysts are quietly correcting it:

![The dashboard](docs/images/dashboard.png)

Every AP team will argue about how much the agent should do by itself. The policy sandbox re-runs the
whole batch under different rules so you can see what each setting gains and what it costs:

![The policy sandbox](docs/images/policy-sandbox.png)

If you let the agent settle tax errors, auto-resolution rises from 17% to 38%. The sandbox then lists the
five invoices, worth £14,199, that would be paid without anyone looking. All five would be paid as
billed, and all five bills are wrong. This settled the biggest open question in the project
([D-18](docs/decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions)).
The sandbox uses recorded responses, so trying things out costs nothing.

The agent also uses override rates for each category to recommend where its limits should change next:

![Autonomy recommendations from measured override rates](docs/images/feedback-loop.png)

Before a real customer switches any of that on, they can run the agent in **shadow mode**. It decides
nothing. Every invoice goes to an analyst, the agent's proposal is saved next to the analyst's decision,
and the dashboard shows how often they agree. It also lists every invoice the agent would have paid that
a person stopped, with its value
([D-17](docs/decision-log.md#d-17-shadow-mode-measures-agreement-not-overrides)).

![Shadow mode: the agent's proposals against analysts' decisions](docs/images/shadow-mode.jpg)

**Where it stands in the market.** Plain-language explanations and confidence routing are now common in AP software: Basware, Nanonets, Phacet, Yardi and Microsoft shipped them in 2026. Shadow mode with agreement rates, and the policy sandbox, were not found at any of 19 AP vendors in an independent review, which makes them the only plausibly distinctive part. That has not been tested with any buyer. See the [competitive landscape](docs/competitive-landscape.md) and the [evidence review](docs/research/evidence-review.md).

### A separate scenario: billback audit for short-term rentals

Short-term rental managers have no purchase orders. Their supplier-side gap is narrower: each completed cleaning or maintenance task should reach the owner as a charge that matches the vendor's invoice, the agreed rate and the management agreement.

The **billback auditor** (`scenarios/str_billback`) checks that chain on synthetic data shaped like a vacation-rental platform's public API. It runs seven deterministic checks:
- missed billback;
- above the rate card or quote;
- invoice disagrees with the expense;
- wrong listing;
- duplicate expense;
- markup differs from the agreement;
- expense for a task that is not done.

It also drafts an owner-facing explanation for each charge, in which every figure traces to a record. A manager approves or edits it, and nothing is sent.

It is separate from the AP pipeline, can be switched off, and is a demonstration, not a validated product: see [brief 005](docs/briefs/005-billback-auditor.md) for what platforms already do and what this adds.

![Billback audit: a £1,200 repair against a £950 quote, with the owner's explanation blocked until it is resolved](docs/images/billback.png)

## How it works

Each invoice goes through five steps:

```
Invoice ─▶ 1 Extract ─▶ 2 Match ─▶ 3 Validate ─▶ 4 Classify ─▶ 5 Report ─▶ approve / reject / escalate
             fields       find PO     compare       pick one      write the
             from the     for this    against PO    exception     brief and
             document     invoice     and receipt   and score it  the evidence
```

**The AI model is used in only four places:** reading documents, reading free-text delivery notes,
picking the root cause when several things are wrong, and writing the explanation in the brief.
The rest is ordinary code:

| Step | Model? | Why |
|---|---|---|
| Extract fields from a document | **Yes** | Invoice layouts vary too much for templates |
| Match to a PO | No | String and similarity matching is deterministic and auditable |
| Compare amounts, quantities, VAT, duplicates | No | Arithmetic should never be a guess |
| Read "Box 3 damaged, returned 5 units" | **Yes** | Free text needs language understanding |
| Classify one clear discrepancy | No | A direct mapping from finding to category |
| Choose between several discrepancies | **Yes** | Which one is the root cause takes judgement |
| Produce the brief's figures | No | Every number traces to a check, and an explanation quoting any other number is discarded |
| Write the brief's explanation | **Yes** | Explaining a finding to a person |

Two rules apply throughout. **The model can't give itself more authority.** The autonomy rules run after
it answers, and it can only choose between problems the code has already found. **Every model step has a
rule-based fallback.** If the API is down, refuses or runs out of quota, the agent carries on and records
that in the audit log. This happened during the live pilot described below.

An escalation brief, as the agent writes it:

> **Invoice MFL26-7941 from Marlow & Finch Legal Services LLP contains a subtotal that exceeds the
> purchase order by £2,228.69.**
>
> *What I could not resolve:* I matched the invoice to PO-2026-394468, but the subtotal of
> £19,257.23 is 13.09% higher than the authorised PO total of £17,028.54. I am uncertain why this
> discrepancy exists as the goods receipt notes the order was delivered in full.
>
> *Recommended action:* Please verify the price increase with the PO approver, L. Nowak, or request
> a credit note for the £2,228.69 difference.

## Key product decisions

- **Don't chase an auto-resolution target by widening permission.** The PRD asked for 40–60%; that target
  is no longer pursued, because wrong approvals and decision time are the measures that matter. Letting the
  agent settle quantity and tax exceptions would reach 55%, but only by paying
  £290,284 of bills that are wrong. The better route is two new actions: send a tax error back to the
  supplier, and pay a short delivery for what actually arrived.
  ([D-18](docs/decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions))
- **Use the model only for language.** It's cheaper and easier to debug, and the steps a finance
  controller will ask about stay predictable.
  ([D-03](docs/decision-log.md#d-03-llm-used-selectively-not-end-to-end))
- **Confirming the agent is not the same as overriding it.** A reason code is required only for a
  real correction, so the override rate stays a measure of agent accuracy rather than of clicks.
  ([D-12](docs/decision-log.md#d-12-confirming-an-escalation-is-a-review-not-an-override))
- **The agent has to earn more autonomy.** Override rates suggest widening or narrowing its limits, but
  only once there is enough data to be confident. It never applies a change itself, and some categories
  are never eligible.
  ([D-16](docs/decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself))
- **The evaluation found two ways of paying a duplicate, and both are now closed.** An invoice waiting
  for manual entry still counts in duplicate checks, and the same PO billed twice for the same amount is
  treated as suspicious whatever the date.
  twice for the same amount is suspicious on any date.
  ([D-09](docs/decision-log.md#d-09-invoices-awaiting-manual-entry-stay-in-the-duplicate-check-history),
  [D-10](docs/decision-log.md#d-10-the-same-po-billed-twice-for-the-same-amount-is-a-duplicate-signal-on-any-date))

- **My first design was wrong.** The first version of the feedback loop recommended automating invoices
  that were over their PO, because analysts rarely overrode the agent on them. But that only shows the
  agent *labels* them correctly. It doesn't show that software should be allowed to pay more than the PO.
  Some categories now stay with a person however good the numbers look.
  ([D-16](docs/decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself))

**What I chose not to build**

- **A single model call for the whole invoice.** It would have been quicker to prototype, but the steps
  an auditor asks about would no longer give the same answer every time.
  ([D-03](docs/decision-log.md#d-03-llm-used-selectively-not-end-to-end))
- **An agent that applies its own recommendations.** It suggests a change and shows the cost in the
  sandbox. A manager decides. ([D-16](docs/decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself))
- **"Conditional" autonomy for quantity and tax exceptions.** The data spec allowed it and it would have
  raised auto-resolution from 32.5% to 55%, but the only thing the agent could do was pay the wrong amount.
  ([D-18](docs/decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions))
- **ERP connectors, multi-currency and logins.** A real product would need them, but they wouldn't help
  test whether the agent's judgement can be trusted, which is the point of this prototype.
The [decision log](docs/decision-log.md) has the rest, including questions still open. There is also a
[walkthrough of one invoice from start to finish](docs/walkthrough.md).

## Evaluation results

**Start with the independent set.** I had a separate AI agent write 124 test scenarios (141 invoices) from the
data schema and a written AP policy alone, never seeing the code. They are split into a development half and a
held-out half ([report](eval/v2/REPORT.md)).

| Version | Held-out wrong approvals (72 invoices) | Held-out recall | Wrong rejections |
|---|---|---|---|
| Original | 7 | 0.83 | 0 |
| After the December safety fixes | 5 | 0.88 | 0 |
| After the portfolio upgrade, scored before looking (unbiased) | **4** | 0.90 | 0 |
| After fixing three of those four (post-hoc, not unbiased) | 1 | 0.98 | 0 |

The development half had already reached zero wrong approvals when the held-out half found four more.
The one left is VAT charged on zero-rated books. Rules cannot know what the goods are, so that is
recorded as a limit ([D-22](docs/decision-log.md#d-22-certainty-is-shown-as-a-band-and-correct-reduced-rate-vat-still-goes-to-a-person)), not patched with a keyword.

Two older kinds of test are below. One runs all 500 synthetic invoices using only the rules. The other is a small
live pilot in which a model reads the invoice documents.

| | Rules only, 500 invoices | Live pilot, 27 invoices |
|---|---|---|
| Extraction accuracy | not exercised | 100% of fields on 27 invoices (see note below) |
| Match accuracy | 100% | 100% |
| Classification accuracy | 100% | 100% |
| Action accuracy | 100% | 100% |
| Auto-approval precision | 100% | 100% |
| Escalation recall | 100% | 100% |
| False approvals | **0** | **0** |
| Median latency | n/a | 23.8 s on 5 invoices; not yet measured on the shipping model |
| Cost per invoice | n/a | £0 on a free tier; not yet measured on the shipping model |

**What the extraction figure covers.** The 27 invoices are plain-text renderings of three layouts from my own
generator (`data/generator/render.py`), not scanned or PDF invoices from real suppliers. They were read by
Gemini 3 Flash on a free tier, which is not the model the product would ship with. Zero errors in 27 means
that, with 95% confidence, the invoice-level error rate on documents like these is below about 11%. It says
nothing about real supplier documents.

**Robustness.** I deliberately introduced reading errors into up to 100% of invoices, reported with the
high confidence an overconfident model would give. The arithmetic checks and three-way match caught
**all 369 errors that could have changed a payment**, and none of those invoices was auto-approved.

**What those numbers missed.** In December I had a separate AI agent audit the code, using cases the
synthetic data never contains. InvoiceAgent approved one PO three times, goods missing from the receipt, a
euro invoice against a sterling PO, and invoices whose lines didn't add up. These are fixed, with tests
that don't rely on the generator ([DEF-17 to DEF-23](docs/acceptance/defect-log.md#def-17)). Zero wrong approvals on synthetic data was
never proof that there were none.

**How to read these numbers.** The synthetic data was generated from the same rules the agent applies, so
the rule-based steps were bound to score close to 100%. Treat it as a regression and safety test, not an
estimate of accuracy in production. The live pilot used **Gemini 3 Flash** because it was free, which is
not the model the product would ship with.

27 invoices is a small sample. The free tier allows 20 requests per model per day, so the pilot took four
sittings, each reusing the responses recorded before. Some invoices hit the quota partway through and an
overloaded model returned 503 errors. Each time the agent sent the invoice to manual entry and didn't
guess. That was with a real API, not a test stub.

The latency figure comes from the one sitting that wasn't throttled (five invoices). The sample is too
small to report an auto-resolution rate.

Full results, including what each run does not show:
[eval/results/SUMMARY.md](eval/results/SUMMARY.md).

## Limitations and risks

- **No real invoice has been through this system.** All the numbers above come from synthetic data.
- **Reading documents is the weakest and least tested part:** 27 invoices on one model.
- **Confidence scores aren't calibrated yet.** The method is built and tested (error is 14.5% as it stands
  and 0.4% when fitted), but fitting it needs a live run on the full set. Until then the green and amber
  bands understate how sure the agent should be.
  ([D-04](docs/decision-log.md#d-04-confidence-scores-are-calibrated-not-raw-model-probabilities))
- **It can't reach the auto-resolution target** with its current actions. It needs two new ones (D-18),
  which are on the [roadmap](docs/roadmap.md).
- **It doesn't learn on its own.** Override rates produce recommendations, and a person applies them.
- **Many ordinary invoices still go to a person, sometimes with the wrong reason:** part-bills, VAT other
  than 20%, credit notes, delivery charges and PO numbers in other formats.
- **Duplicate history covers invoices this tool has processed**, across uploaded batches, not invoices paid elsewhere.
- **Nobody has used it.** No interviews, no pilot. Whether the brief helps people or makes them accept wrong advice is
  now testable ([reliance experiment](docs/research/reliance-experiment.md)) but not yet tested.
- **Fraudulent invoices designed to fool it are out of scope.** Other currencies are escalated, not
  converted.
- There is no login: the name and role are chosen in the browser, and the server enforces what each role may do.

See also the [model card](docs/model-card.md) and [how it fails](docs/failure-taxonomy.md).

## What I would do next

1. **Run the full live evaluation** on the model it would ship with, calibrate the confidence scores on
   its mistakes and check the bands again. Everything marked "not measured" above depends on this.
2. **Build the action that sends a tax error back to the supplier** (D-18), the first way past 32.5%.
   I also need to decide whether low reading confidence should still block auto-approval when the
   arithmetic checks already catch errors (D-11).
3. **Let it learn some things itself.** It already recommends autonomy levels by category. It doesn't yet
   learn anything, such as a supplier's usual tolerance from "contractual adjustment" overrides.
4. **Run the reliance experiment with 6 to 10 people** and publish the result whatever it shows.
5. **Run a shadow-mode pilot on real invoices.** Shadow mode is built. It needs a customer's invoices and
   analysts, and a few weeks of data, before anything is automated.
6. **Connect to an ERP** to replace batch upload, then let suppliers fix the errors that are theirs.

## How changes are made

Each change starts with a short [brief](docs/briefs/) that an engineer or an AI agent can work from: the
problem and evidence, a hypothesis, scope, what to leave alone, acceptance criteria and edge cases. The
criteria become [test scenarios for each user story](docs/acceptance/test-scenarios.md). A change only
ships when the tests, both evaluation gates and the frontend build pass, and CI checks all four.
[CLAUDE.md](CLAUDE.md) tells a coding agent which rules it must not break and when to stop and ask.
Every bug found so far is in the [defect log](docs/acceptance/defect-log.md), with how it was found and
retested.

## Try it

The [hosted demo](https://singhaditya261996-boop.github.io/invoice-agent/) runs in the browser with
no backend. To run the whole system locally, demo mode replays recorded model responses, so it needs
no API key and costs nothing:

```bash
make setup    # Python venv + frontend dependencies
make demo     # API on :8000, UI on :5173
```

The start page offers two one-click samples: **40 AP invoices**, and a hand-built **property-management**
example (cleaning and maintenance invoices against rate cards and completed tasks). Or choose **Demo**
and **Documents** with 24 invoices to replay the recorded pilot (27 once
the originals of sampled duplicates are added), or
**Rules only** with **Structured** input to run all 500 with no model at all.

`make test` runs the suite, `make eval` scores all 500 invoices with the rules only, and `make data`
regenerates the dataset.

Evaluation runs:

```bash
python -m eval.run_eval --mode offline                       # all 500, rules only, free
python -m eval.run_eval --simulate-extraction-errors 0.3     # robustness, free
python -m eval.run_eval --estimate --input documents         # projected live cost, free
PYTHONPATH=. python eval/v2/run_v2.py --split dev             # independent suite, free
```

End-to-end browser journeys (needs `make demo` running and Playwright installed separately):
`PLAYWRIGHT=<path to playwright/index.mjs> node app/frontend/e2e/journeys.mjs`.

For a live run, put `ANTHROPIC_API_KEY` in `.env` and add
`--mode live --input documents --limit 40 --max-cost-usd 5`. Live runs stop at the spending cap.
To use Gemini instead, install the extra (`pip install -e ".[dev,google]"`), set `GOOGLE_API_KEY`,
and pass `--provider google`.

## Repo tour

```
docs/              product thinking: PRD, decision log, evaluation framework, failure taxonomy,
                   trust design, model card
docs/case-study.md the five-minute version of this project
docs/business-case.md, launch-plan.md, roadmap.md, competitive-landscape.md
                   value, rollout gates, what comes next, and the market
docs/research/     assumption map, research plan and interview guide (not yet run)
docs/briefs/       briefs for changes, written for engineers and AI agents alike
docs/acceptance/   test scenarios per user story, release sign-off, defect log
CLAUDE.md          instructions for AI coding agents working in this repo
app/agent/         the five-step pipeline, the tools it calls, and the model clients
app/api/           FastAPI endpoints
app/frontend/      React + Tailwind UI
data/generator/    synthetic data generator and its design notes
eval/              evaluation runner, scoring, extraction-error simulation, results
tests/             pipeline, API, feedback loop, generator invariants, evaluation harness, docs
```

## Tech stack

Python, FastAPI, Pydantic, RapidFuzz. Claude (Anthropic SDK) as the default model, with Gemini as an
alternative provider behind the same interface. React, TypeScript and Tailwind for the UI. pytest.
