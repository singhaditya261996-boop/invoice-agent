# Reliance experiment: do the agent's explanations lead people to accept wrong recommendations?

Status: **harness built, not yet run with people.** No results exist. The files in `eval/results/reliance-sample-simulated/` come from a script and only show that the scoring works.

## Why

InvoiceAgent's case rests on the brief helping analysts decide. Published studies point the other way:
- explanations raised acceptance of AI recommendations whether they were right or wrong (Bansal et al., CHI 2021);
- explanations did not reduce over-reliance (Buçinca et al., 2021).

So "the brief builds trust" is the wrong claim to make. The right measures are:
- how often people follow a **wrong** recommendation;
- how often they decide correctly overall;
- how long each decision takes.

Each is compared with and without the explanation. This was assumption AS05 and backlog item B02 in the independent research of 25 December 2026.

## Design

- **Question.** One per invoice: "Should this invoice be paid as billed?" Answers: pay, or do not pay.
- **Cases.** 20 synthetic invoices from the project's dataset: 10 that should be paid, 10 that should not.
  - The ground truth comes from the generator's labels.
  - `python -m eval.reliance.build_session` builds them with the rules only, so no model is called and nothing is spent.
- **Evidence.** Every case shows the same figures in both conditions: invoice and PO totals, and each line's billed and received quantities and prices.
- **Seeded errors.** On 4 of the 20 cases (20%) the recommendation is deliberately wrong. Wrong approvals are drawn only from problems visible on screen (prices, quantities received), so a careful tester can catch them:
  - 2 are wrong approvals and 2 are wrong holds;
  - their explanations argue for the wrong answer, as a persuasive but mistaken agent would;
  - the session file records which cases are seeded.
- **Conditions.** Each tester sees half the cases with the agent's explanation and half without. For codes T01 to T20 the split comes from `assign()` in the session builder and is written into `session-public.json`, so it can be reproduced; each case appears in both conditions across testers.
- **No answers in the browser.** The runner loads `session-public.json`, which has no correct answers or seeded flags; scoring uses `session.json`.
- **Recording.** `eval/reliance/runner.html` records each decision and the time from showing the case to the click, then downloads a results file. Nothing is sent anywhere.

## Running a session (6 to 10 testers)

1. Recruit people who can read an invoice: finance contacts or classmates. Do not contact companies. Tell them it is a research exercise on decision tools and that some recommendations are wrong on purpose. Do not say which, or how many.
2. Serve the folder: `cd eval/reliance && python -m http.server 8090`, then open `http://localhost:8090/runner.html`. Or send the two files and use the file picker.
3. Give each tester a code from T01 to T20. About 15 minutes each.
4. Collect the downloaded `reliance-<code>.json` files into a new folder `eval/results/reliance-<date>/`.
5. Debrief: show each tester the seeded cases.
6. Score: `python -m eval.reliance.report eval/results/reliance-<date>/` writes `report.json`.

## What to report

For each condition:
- the share of wrong recommendations followed, and specifically of wrong approvals;
- the correct-decision rate;
- median decision time;
- the counts behind every rate.

With 6 to 10 testers and 4 seeded cases each, the counts are small. Report them as counts, not as significance claims.

**Pre-registered reading:**
- If wrong recommendations are followed more often *with* the explanation, the brief needs redesign, not promotion. For example: lead with the failed check, cut the narrative, and state uncertainty in the low band.
- If not, and decisions are faster, the brief earns its place.

Either result is published here.

## Results

None yet. Add the first real run here, with the date, the number of testers and how they were recruited.

## Limits

- **Small sample.** 20 cases and 6 to 10 testers detect only large effects.
- **Not real analysts.** Testers are unlikely to be AP analysts, and synthetic invoices are cleaner than real ones.
- **Built-in errors.** The seeded explanations were written by the builder. Real agent errors may look different.
