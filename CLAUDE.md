# Working on InvoiceAgent

Instructions for AI coding agents (and people) changing this repo. Read this before writing code.

InvoiceAgent triages accounts-payable invoice exceptions: extract → match → validate → classify →
report. Rules do the arithmetic and decide what the agent may do on its own; a model is used only
where language understanding is needed. Product reasoning lives in `docs/`, starting with
[docs/decision-log.md](docs/decision-log.md).

## Commands

```bash
make setup                     # venv + frontend dependencies
make test                      # pytest (~6 s)
make eval                      # all 500 invoices, rules only, free
make demo                      # API :8000 + UI :5173, replaying recorded model responses
python -m eval.run_eval --mode offline --check                           # CI gate 1
python -m eval.run_eval --simulate-extraction-errors 0.5 --check --name ci-robustness   # CI gate 2
cd app/frontend && npm run build                                         # type-check + build
```

A change is not done until `make test`, both `--check` gates and the frontend build pass. CI runs
all four.

## Where things are

| Path | What |
|---|---|
| `app/agent/` | The pipeline. `classifier.py` holds the autonomy rules; `llm.py` the model clients |
| `app/config.py` | Every threshold, each traced to a decision. Change the decision log first |
| `app/api/` | FastAPI endpoints; `policy.py` is the policy sandbox |
| `app/feedback.py` | Override-rate analysis and autonomy recommendations (D-16) |
| `app/frontend/` | React UI. `staticApi.ts` serves the hosted demo with no backend |
| `eval/` | Evaluation runner, scoring, extraction-error simulation; `eval/results/` holds past runs |
| `data/generator/` | Synthetic dataset generator. `data/synthetic/` is its output |
| `docs/briefs/` | Briefs for changes, in the format below |
| `docs/acceptance/` | Test scenarios per user story, sign-off record, defect log |

## Invariants — do not break these

1. **The model never decides what the agent may do.** `apply_autonomy_rules()` runs after the
   model answers, and the model may only choose among findings the deterministic checks produced.
   Do not move an autonomy decision into a prompt.
2. **No figure in a brief comes from the model.** The factual sections are template-filled from checks.
   The model writes only the narrative sentences, and `reporter.py` discards them if they quote a
   number that is not in the facts.
3. **Every model step has a rule-based fallback.** A failed, refused or unavailable call degrades to
   rules and is recorded in the audit trail. It never raises to the user.
4. **No false approvals.** Both CI gates assert zero, and so does `tests/test_payment_safety.py` for
   cases the synthetic data cannot contain. If a change makes either fail, the change is wrong. Passing
   them is not proof: add hand-written cases there rather than relying on the generator, which shares
   the agent's assumptions.
5. **Thresholds live in `app/config.py` and nowhere else**, and each one names its decision.
6. **The agent never widens its own autonomy.** The feedback loop recommends; a person applies.

## Leave alone unless the task is about them

- `data/synthetic/` — generated. Change the generator and run `make data`; a test fails if the
  committed data drifts from it.
- `data/fixtures/llm_responses.json` — recorded model output that demo mode replays. Never hand-edit.
- `app/frontend/public/demo/` — regenerate with `python -m scripts.build_demo_data`.
- `eval/results/<run>/` — records of past runs. Add a new run directory; do not rewrite old ones.
- `.env` — secrets. Never read it into output, commit it or copy keys elsewhere.

## Money

`--mode live` calls a paid API. Do not run it unless the task asks for it. Run `--estimate` first,
always pass `--max-cost-usd`, and prefer `--reuse-recorded` so repeat runs only pay for what is new.

## How a change should look

1. Start from a brief in `docs/briefs/` (template in its README). If there is no brief, write one
   and get it agreed before building anything non-trivial.
2. Write or update the acceptance scenarios in `docs/acceptance/test-scenarios.md` before the code.
3. Ship the smallest slice that meets the brief. New behaviour that changes what gets paid goes
   behind a setting that defaults to today's behaviour.
4. Add a test for every acceptance criterion and every defect fixed. Name the defect in the test.
5. If the change makes a product trade-off, add a decision to the log with the evidence behind it.
6. Update any doc that states a number you changed. Live-model figures always name the model.

## Stop and ask a human when

- a change would let the agent approve or reject something it currently escalates;
- a gate fails and the fix would be to loosen the gate;
- the brief and the decision log disagree;
- the task needs a live API run, a new dependency, or a change to recorded fixtures.
