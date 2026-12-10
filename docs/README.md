# Product documentation

The thinking behind InvoiceAgent, in the order worth reading it.

| Document | What it covers |
|---|---|
| [case-study.md](case-study.md) | **Start here.** The five-minute version: problem, decisions, where the evidence changed the plan, what is unproven |
| [walkthrough.md](walkthrough.md) | One real invoice traced through all five steps, with the agent's actual output at each |
| [prd.md](prd.md) | The problem, the users, scope, user stories and success metrics — and what changed once it was built |
| [decision-log.md](decision-log.md) | Every product trade-off and why it went that way, including the six decisions the build forced |
| [trust-design.md](trust-design.md) | How the interface earns an analyst's trust: showing the working, confidence bands, cheap overrides |
| [evaluation-framework.md](evaluation-framework.md) | How the agent is measured, what has been measured, and what the numbers do not mean |
| [failure-taxonomy.md](failure-taxonomy.md) | How it can fail, what stops each failure, and whether that has been tested |
| [model-card.md](model-card.md) | The honest summary: intended use, performance, limitations, and what would have to be true before deploying it |
| [business-case.md](business-case.md) | Where the value would come from, how big it is, and the assumption it rests on |
| [launch-plan.md](launch-plan.md) | Metrics, guardrails and the staged gates from shadow mode to autonomy |
| [roadmap.md](roadmap.md) | Now / Next / Later / Not doing, and how the order was decided |
| [competitive-landscape.md](competitive-landscape.md) | Who else handles AP exceptions with AI, and what might be distinctive here |
| [research/research-plan.md](research/research-plan.md) | The riskiest assumptions, how each will be tested, and the interview guide — not yet run |
| [acceptance/test-scenarios.md](acceptance/test-scenarios.md) | Acceptance criteria and test scenarios for every user story, and the latest release sign-off |
| [acceptance/defect-log.md](acceptance/defect-log.md) | Every defect found so far: how it was found, the fix, and the retest |
| [briefs/](briefs/) | Briefs for changes, in a format written for engineers and AI agents alike |

Results referenced throughout: [eval/results/SUMMARY.md](../eval/results/SUMMARY.md).
Test-data design and its deviations from the spec: [data/generator/README.md](../data/generator/README.md).

Three things to know before reading any performance number:

1. The evaluation data is synthetic and was generated from the same rules the agent applies, so
   rule-based steps score near 100% by construction.
2. The full live evaluation on the shipping model has not been run. Extraction accuracy and latency
   come from a 27-invoice pilot on an alternative model, and cost is a projection.
3. No real invoice has been through this system.
