# Case study: InvoiceAgent

InvoiceAgent is an AI agent for accounts-payable exceptions. I took it from a PRD to a working, tested
prototype. This five-minute summary covers the problem, the main decisions, what the testing changed and
what I still haven't proved.

## In three lines

- **Problem:** AP analysts spend much of their time investigating exceptions where the answer is obvious
  once the evidence is in one place. The mistakes don't cost the same: a wrong approval loses money, while
  a wrong escalation costs about two minutes.
- **Product:** an agent that matches each invoice to its purchase order and goods receipt, finds what is
  wrong, settles only the safest cases and passes the rest to an analyst with the evidence attached.
  [Try the demo](https://singhaditya261996-boop.github.io/invoice-agent/).
- **Result:**
  - On 72 held-out invoices written by an agent that never saw the code, wrong approvals fell from 7 to 4 before I looked at them, and to 1 after I fixed what they revealed. The fixes are labelled post-hoc.
  - A third of exceptions are settled without an analyst.
  - Independent research then changed the product: what I dropped, kept and built is logged.
  - No user has tried it yet, and that is the next test.

## My role

I wrote the PRD and directed the build, using Claude Code as the engineer and an evaluation harness
as the check on its work. Decisions D-01 to D-06 are the PRD's; D-07 onwards came up during the build,
and each one records the evidence that forced it.

## Five decisions that shaped it

1. **The model is only used for language**
   ([D-03](decision-log.md#d-03-llm-used-selectively-not-end-to-end)). It reads invoices and delivery
   notes, picks a root cause and writes the explanation. Arithmetic, matching and every decision about
   what the agent may do are ordinary code, so the steps an auditor asks about are predictable.
2. **Different thresholds for different mistakes** ([D-06](decision-log.md#d-06-asymmetric-error-costs-reflected-in-the-escalation-threshold)).
   It needs 95% confidence to approve and 85% to reject a duplicate. Anything less goes to a person.
3. **Being accurate doesn't give it authority** ([D-16](decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself)).
   The agent tracks how often analysts correct it and recommends changes to its limits, but never applies
   them. However accurate it is, it doesn't approve an invoice with no PO, or one that takes a PO past its
   total plus a small tolerance (1% or £50, whichever is smaller).
4. **Shadow mode before autonomy** ([D-17](decision-log.md#d-17-shadow-mode-measures-agreement-not-overrides)).
   A customer can run the agent without letting it decide anything, and compare its suggestions with their
   own team's decisions on their own invoices.
5. **A check that did not run never counts as a pass**
   ([D-25](decision-log.md#d-25-a-check-that-did-not-run-blocks-auto-approval-at-any-threshold)). Found by
   testing a research claim instead of assuming it: a looser threshold had been approving an invoice no one
   had received.

## Where the evidence changed the plan

**I could have hit the headline target by paying the wrong amounts.** The PRD asked for 40–60% of
exceptions to be settled automatically, and the build reached 32.5%. Letting the agent settle quantity and
tax exceptions as well took it to 55% in the policy sandbox. Then I looked at those invoices. Every
quantity exception billed for goods that never arrived, and every tax exception charged the wrong VAT.
The agent's only option was to approve them, so reaching the target would have meant approving £290,284 of
wrong bills across 500 invoices. The feedback loop was already recommending it. Changing a threshold
wouldn't fix this. I defined the two missing actions (return a wrong-VAT invoice to the supplier, and pay
a short delivery for what arrived) and stopped the loop recommending autonomy until they exist
([DEF-16](acceptance/defect-log.md#def-16)).

**The evaluation found two ways to pay a supplier twice.** An invoice set aside for manual entry dropped
out of the duplicate check, and a misread date hid a resubmission
([D-09](decision-log.md#d-09-invoices-awaiting-manual-entry-stay-in-the-duplicate-check-history),
[D-10](decision-log.md#d-10-the-same-po-billed-twice-for-the-same-amount-is-a-duplicate-signal-on-any-date)).

**A low correction rate nearly led me to automate the wrong thing.** Analysts rarely override the agent on
invoices above their PO, so the first version of the feedback loop recommended letting it approve them. A
low override rate shows the agent *labels* them correctly. It doesn't show that software should pay more
than a PO allows.

**Independent research changed what I built.**
- *How it was done.* I ran desk research in a separate AI session so it could challenge the build, and checked every technical claim in it against the code first.
- *What it changed:*
  - I retired my property demo, which treated a rate card as a purchase order, because short-term rentals have no POs. A separate billback auditor replaced it.
  - I stopped claiming the brief "builds trust", because published studies show explanations can raise acceptance of wrong advice. A reliance experiment now tests it.
  - I narrowed what is distinctive to shadow mode and the policy sandbox ([evidence review](research/evidence-review.md), [what I accepted and rejected](research/research-to-implementation-log.md)).

**Market research corrected the PRD.** The PRD said 20–40% of invoices become exceptions. Industry
benchmarks put the average nearer 20% and the best teams nearer 10%, so the business case now uses 20% and
tests both ends.

**My evaluation had the same blind spots as my code.** Both assumed one invoice per PO, a complete goods
receipt and pounds. In December I had a separate AI agent audit the code without those assumptions, and
InvoiceAgent approved one £1,000 PO three times, goods that never arrived and a euro invoice against a
sterling PO. All 101 tests were passing, and eight of the audit's 17 deliberate code changes broke
nothing. The approvals are fixed, with tests that don't rely on the generator
([DEF-17 to DEF-23](acceptance/defect-log.md#def-17)).

**A live run found a problem that test stubs couldn't.** The client didn't retry when the model was
overloaded, so three invoices went to manual entry that should have been read.

## Results and how to read them

| | Result |
|---|---|
| Wrong approvals, independent held-out set (72 invoices), before looking | **7 → 5 → 4** across three versions |
| Same, after fixing what it revealed (post-hoc, not an unbiased estimate) | **1** (VAT on zero-rated goods: a documented limit) |
| Wrong approvals on the synthetic data, every run | 0 (circular: a regression gate, not accuracy) |
| Kinds of wrong approval a later audit found outside that data | **6**, all fixed and tested |
| Payment-affecting misreads caught, with misreads injected into every invoice | **369 of 369** |
| Exceptions settled without an analyst | **32.5%**. The PRD's 40–60% target is no longer pursued (see above) |
| Invoices decided without a human | 73% |
| Extraction, live pilot | 100% of fields on 27 plain-text invoices from my own generator's three layouts, read by a free-tier model that is not the shipping one. A small sample: the 95% upper bound on the error rate is about 11% |
| Value, modelled | £6,100–£15,500 a month for a 10,000-invoice team ([business case](business-case.md)) |

The data is synthetic and was generated from the rules the agent applies, so the rule-based steps were
bound to score close to 100%. It works as a regression and safety test, not as a measure of production
accuracy. **No real invoice and no real analyst has been through it.**

## What is still unproven, and what is next

The business case depends on one thing I haven't measured: whether the agent's brief helps an analyst or
leads them to accept wrong advice. The [reliance experiment](research/reliance-experiment.md) is built to
measure exactly that with 6 to 10 people, and I will publish the result whatever it shows. Then: interviews with AP teams
([research plan](research/research-plan.md)), a live evaluation on the shipping model, timing escalations
and a shadow-mode pilot with the gates in the [launch plan](launch-plan.md). After that comes the first
new action, returning tax errors to suppliers ([roadmap](roadmap.md)).

## What I would tell anyone building an agent

1. **Check what your target actually counts.** You can hit a number in a way that defeats the reason for
   having it, so read the cases behind it.
2. **Accuracy, authority and having the right action are separate questions.** An agent can be right about
   a case it shouldn't decide, or one it has no correct way to settle.
3. **Test the claim you most want to be true.** I wanted the brief to help. The evidence says explanations
   can make people accept wrong answers, so that is the first thing to measure, not to market.
