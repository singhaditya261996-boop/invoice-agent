# Case study: InvoiceAgent

An AI agent for accounts-payable exceptions, built from a PRD to a working, evaluated product. This
page is the five-minute version: the problem, the decisions that mattered, where the evidence
changed the plan, and what is still unproven.

## In three lines

- **Problem:** AP analysts spend most of their exception time on detective work whose answer is
  obvious once the evidence is assembled, and the cost of error is lopsided: a wrong approval loses
  money, a wrong escalation costs two minutes.
- **Product:** an agent that matches each invoice to its purchase order and goods receipt, works out
  what is wrong, settles only the safest cases on its own, and hands the rest to an analyst with the
  evidence assembled. [Try the demo](https://singhaditya261996-boop.github.io/invoice-agent/).
- **Result:** no wrong approvals in any evaluation, including with deliberate misreads in every
  invoice; a third of exceptions settled without an analyst; and a set of decisions about *how much*
  an agent should be allowed to do that I would defend in front of a finance controller.

## My role

I wrote the PRD and directed the build, using Claude Code as the engineer and an evaluation harness
as the check on its work. Decisions D-01 to D-06 are the PRD's; D-07 onwards came up during the build,
and each one records the evidence that forced it.

## Five decisions that shaped it

1. **The model is used where language is, and nowhere else**
   ([D-03](decision-log.md#d-03-llm-used-selectively-not-end-to-end)). Reading invoices, interpreting
   free-text delivery notes, choosing a root cause, writing the explanation. All arithmetic, matching
   and every decision about what the agent may do are ordinary code, so the steps an auditor asks about
   are deterministic.
2. **Asymmetric thresholds** ([D-06](decision-log.md#d-06-asymmetric-error-costs-reflected-in-the-escalation-threshold)).
   95% sure to approve, 85% to reject a duplicate, and anything less certain goes to a person — because
   the errors cost different amounts.
3. **Accuracy is not authority** ([D-16](decision-log.md#d-16-autonomy-is-recommended-by-evidence-never-widened-by-the-agent-itself)).
   The agent measures how often analysts correct it and recommends where its autonomy should move, but
   never applies that itself, and some decisions — paying above the PO, paying with no PO — are never
   its to make however accurate it is.
4. **Shadow mode before autonomy** ([D-17](decision-log.md#d-17-shadow-mode-measures-agreement-not-overrides)).
   A customer can run the agent deciding nothing and see how often it agrees with their own team, on
   their own invoices, before switching anything on.
5. **The target is reached by building actions, not by widening permissions**
   ([D-18](decision-log.md#d-18-the-auto-resolution-target-is-reached-by-building-actions-not-by-widening-permissions)).
   The story below.

## Where the evidence changed the plan

**The headline target could have been met by paying the wrong amounts.** The PRD asked for 40–60% of
exceptions to be settled automatically; the build reached 32.5%. The obvious fix — let the agent also
settle quantity and tax exceptions — reached 55% in the policy sandbox. Then I looked at what those
invoices were: every quantity exception bills for goods that never arrived, and every tax exception
charges the wrong VAT. The only action the agent had was to approve the bill, so the target would have
been met by approving £290,284 of wrong bills across 500 invoices. The feedback loop was already
recommending it. The fix was a product decision, not a threshold: name the two missing actions
(return a wrong-VAT invoice to the supplier; pay a short delivery for what arrived) and stop
recommending autonomy until they exist ([DEF-16](acceptance/defect-log.md#def-16)).

**The evaluation found two ways to pay a supplier twice** before any user did: an invoice set aside
for manual entry dropped out of the duplicate check, and a misread date hid a resubmission
([D-09](decision-log.md#d-09-invoices-awaiting-manual-entry-stay-in-the-duplicate-check-history),
[D-10](decision-log.md#d-10-the-same-po-billed-twice-for-the-same-amount-is-a-duplicate-signal-on-any-date)).

**A low correction rate nearly automated the wrong thing.** Analysts rarely override the agent on
invoices above their PO, so the first version of the feedback loop recommended letting it approve them.
A low override rate means the agent *categorises* them correctly — not that a machine should pay more
than a PO allows.

**The market research corrected the PRD.** The PRD said 20–40% of invoices become exceptions;
industry benchmarks put the average nearer 20% and the best teams nearer 10%. The business case now
uses 20%, with both ends tested.

**A live run found what stubs could not.** An overloaded model returned errors the client did not
retry, and three invoices went to manual entry that should have been read. Only running against a
real API showed it.

## Results — and how to read them

| | Result |
|---|---|
| Wrong approvals, across every evaluation run | **0** |
| Payment-affecting misreads caught, with misreads injected into every invoice | **369 of 369** |
| Exceptions settled without an analyst | **32.5%** against a 40–60% target — deliberately, see above |
| Invoices decided without a human | 73% |
| Extraction, live pilot | 100% of fields on 27 invoices — a small sample, on a different model from the shipping one |
| Value, modelled | £6,100–£15,500 a month for a 10,000-invoice team ([business case](business-case.md)) |

The data is synthetic and was generated from the rules the agent applies, so the rule-based steps
score near 100% by construction: a regression baseline and a safety test, not a production accuracy
claim. **No real invoice and no real analyst has been through it.**

## What is still unproven, and what is next

The business case rests on one unmeasured assumption: that an analyst resolves an escalation much
faster with the agent's brief. Halving escalation time is worth more than every autonomy option
combined. So the next steps are measurement, not features: interviews with AP teams
([research plan](research/research-plan.md)), a live evaluation on the shipping model, escalation
time instrumented, and a shadow-mode pilot gated as in the [launch plan](launch-plan.md). Then the
first new action, returning tax errors to the supplier ([roadmap](roadmap.md)).

## Three things I would tell another PM building an agent

1. **Check what your target would count.** A metric can be hit in a way that defeats its purpose;
   read the cases it counts before celebrating the number.
2. **Accuracy, authority and the right action are three questions.** An agent can be accurate about a
   case it should not decide, or about one it has no correct way to settle.
3. **Find where the value is and where the risk is; they are often not in the same place.** Here the
   value is mostly in the explanation and the risk is mostly in the autonomy.
