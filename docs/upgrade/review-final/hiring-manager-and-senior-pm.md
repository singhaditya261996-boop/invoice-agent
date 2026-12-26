# Final review: hiring manager (PM Builder, AI) and senior PM

ORIGINAL = `5c7c659`. IMPROVED = `186acf5` on `portfolio/upgrade`. Reviewed 25 December 2026.

**Checked, not taken on trust.** I re-ran v2 offline without writing files:
- dev: 0 false approvals out of 69 invoices.
- held-out: 1 false approval out of 72 (`tax-02`), recall 0.975.

Both match `eval/v2/REPORT.md`. Other checks:
- `pytest`: 191 passed.
- The defect log has 29 unique DEF IDs.
- The reliance experiment reports no results, and its sample run is labelled simulated.

I found nothing fabricated.

## Scores (1–10; for noise, higher means less noise)

| Criterion | Orig | Impr | Reason |
|---|---|---|---|
| Problem discovery and evidence | 3 | 5 | Cited desk evidence drove real pivots. Still no contact with any user, and the sources sit outside the repo |
| Story in the first 2 minutes | 6 | 5 | Same opening, but the tour, the case study and the live demo are now stale. The Guesty-relevant part starts at README:112 |
| Product judgement | 7 | 8 | The accept/reject/defer log, and retiring "rate card = PO", are senior moves |
| Honesty about limits | 7 | 8 | Unbiased vs post-hoc held-out labelling is exemplary. Docked for stale synthetic headlines and AI research called "independent" |
| AI judgement | 8 | 9 | D-20 (the model may raise a warning, never clear one), D-25, and owner explanations whose figures are checked |
| Fit to Guesty role | 4 | 6 | The billback module and the evidence-led pivot help. No interviews, which the posting asks for |
| Fit to other AI PM roles | 7 | 8 | The eval design and the guarded autonomy carry over to any AI role |
| Written communication | 7 | 7 | Plain sentences, but the documents contradict each other, and README:193–194 has a duplicated fragment |
| Noise | 5 | 3 | Markdown grew from 3,874 to 7,222 lines, in 55 files. The audit's own item #19 (too much documentation) got worse |

## The five highest-value remaining issues

**1. The entry points are stale.**
- *Case study.* `docs/case-study.md` is unchanged since `5c7c659`. Its "Result" (lines 15–18) leads with 0 wrong approvals on 500 synthetic invoices, which D-24 retired as an accuracy measure. Its "next" (line 104) is the tax-return action the research log shelved.
- *Tour.* README tour step 1 (line 18) says the top of the queue is "least sure about", but the queue is now sorted by due date (line 78).
- *Live demo.* The link serves `main@0967933`: the old UI, with no billback.
- *Fix:*
  - rewrite the case study's Result and Next around held-out 4 → 1 (post-hoc) and the research pivot;
  - fix tour step 1;
  - the owner merges so Pages redeploys. Until then, label the link "previous version".

**2. Contradictions on the 40–60% target.**
- The research log (`research-to-implementation-log.md:83-84`) and `evidence-review.md:52` say the target is not pursued.
- These still treat it as live:
  - README lines 285 and 303;
  - case-study line 104;
  - D-18;
  - the sandbox, which shows a red "! Target 40–60%" (`PolicyPanel.tsx:52`, `after-06-policy.png`).
- *Fix:*
  - remove the badge;
  - mark D-18 as superseded;
  - align the README and the case study.

**3. The claimed differentiator opens on "Nothing changes".**
- The sandbox is called the "only plausibly distinctive part" (README:110). It initialises to `BASELINE` (`PolicyPanel.tsx:12`), so the first view says nothing changes (`after-06-policy.png`).
- This was audit item #17, and it is still open.
- *Fix:* open on "+ tax", so the first screen names the five invoices (£14,199) that would be wrongly paid.

**4. Noise, and job-application material in a public repo.**
- `docs/upgrade/` holds about 1,300 lines of simulated AI-reviewer audits plus design reviews.
- `PROGRESS.md:7` mentions "Guesty preparation, interview question bank".
- `evidence-review.md:41` cites the Guesty job posting as product evidence.
- `research-to-implementation-log.md:42` records the "no Guesty branding" instruction.
- *Impact:* to Guesty it reads as tailoring, and to everyone as volume over judgement.
- *Fix:*
  - move `docs/upgrade/` out, or reduce it to one archive link;
  - delete the posting row and the branding line;
  - cut the README to about 150 lines.

**5. Where the evidence came from is understated.**
- README:110, `evidence-review.md:3` and `competitive-landscape.md:39` say "independent review". It was a separate Claude session, disclosed only in `docs/how-this-was-built.md`, which the README does not link.
- Evidence IDs (AP-051, GU-001 and others) resolve to spreadsheets outside the repo.
- The "19 AP vendors" are never listed.
- README:35 still asserts a 20–40% exception rate, which the project's own research corrected to about 20% (case-study:67–69).
- *Fix:*
  - say "AI desk research, not interviews";
  - add an appendix with the URLs behind the cited IDs and the vendor list;
  - correct README:35.

## What reads as overclaiming

- **Case study "Result".** It leads with 0 wrong approvals and 32.5% auto-resolution, both on rule-generated data.
- **README problem section.** It states 20–40% exceptions and 80–150 invoices per analyst per day, with no source.
- **"Independent" research and "independent" held-out set.** Both were written by Claude, the same model family that built the code. Say so where the claim is made.
- **README eval table (lines 239–249).** Six 100% rows are visually louder than the held-out table.

Not overclaimed: the held-out figures, the reliance protocol, the billback "demonstration, not a validated product" framing, and the hedged competitive claims.

## Be ready to defend

1. **Why AP for a hospitality platform?** Why build billback when Topkey already sells it into Guesty, and Guesty documents cleaning-fee auditing agents (brief 005:46–49)?
2. **No user contact.** The reliance test needs 6 people for one afternoon. Why wasn't it run?
3. **The held-out set.** It was authored by Claude. Which fixes were post-hoc, and why is `tax-02` still open?
4. **What you decided versus what Claude produced.** Name a decision where you overruled the AI.
5. **A controls gap.**
   - At `186acf5`, an analyst can approve a no-PO invoice with 10 checks not run, with no note (`app/api/main.py:282-293`; `after-09-not-checked.png`).
   - An uncommitted D-28 change in the working tree routes E03, E05 and E06 to an approver and requires a note.
   - Commit it with tests, or be ready to explain the gap.
6. **Placeholders.**
   - The 5% billback tolerance, £10k approval limit and 25-day recurring interval are all placeholders.
   - Segregation of duties is enforced by a typed name.
7. **Dropping the 40–60% target.** What metric replaces it?

## Verdict

**Progress to a first interview.**

Few portfolio projects:
- measure their own blind spots (dev at 0 false approvals while held-out found 4);
- label post-hoc results honestly;
- keep the model away from authority by design;
- change course on evidence.

That is Guesty's "test the riskiest part first, drop what fails, check AI output", demonstrated.

The caveat is that it is all desk work and AI-on-AI review, and its size argues against "lean". Before applying:
- fix issues 1–3 (about two hours);
- strip `docs/upgrade/`;
- run the reliance test with 6 people.

One real result, even a null one, would turn this into a strong yes.
