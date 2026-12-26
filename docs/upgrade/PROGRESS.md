# Portfolio upgrade: progress log

Working log for the December 2026 upgrade, so the work can resume after a context reset. Newest entries at the bottom.

- **Branch:** `portfolio/upgrade`, cut from `fix/crash-and-delivery-notes` (PR #5, not yet merged) at `5c7c659`.
- **Rules:** do not push or deploy without the owner's approval; no paid APIs; no real financial documents; never fabricate evidence.
- **Private material** (interview preparation, design reference screenshots) lives outside the repo in `/Users/aditya/PM-Repo/portfolio-private/`, because the repo is public.

## Phases

| # | Phase | Status | Output |
|---|---|---|---|
| 1 | Understand existing product | done | `baseline/` screenshots (17), notes below |
| 2 | Independent audit (6 perspectives) | done | `audit/` (3 reviewer files covering 6 perspectives, `synthesis.md` top-20) |
| 3 | Customer and competitor research | done | `research/` |
| 4 | Redefine product experience | done | `design/decision.md`, workflow in this log |
| 5 | UI/UX redesign (3 directions) | done (refinement continues) | `design/prototypes/`, `design/screens/`, reviews, `decision.md`; implemented in `app/frontend` |
| 6 | AI reliability and explainability | mostly done | provenance labels, no percentages, rule-suggested next step |
| 7 | Exception investigation experience | done | workbench + investigation + decision bar |
| 8 | Evaluation v2 (dev + held-out) | dev scored; held-out pending final run | `eval/v2/` |
| 9 | Property-management scenario | done | `data/property/` |
| 10 | Engineering quality | in progress | persistence, tests, e2e journeys |
| 11 | Portfolio materials | todo | |
| 12 | Independent final review | todo | |

## Log

### 25 Dec — Phase 1

- Ran API (demo mode, recorded Gemini responses) and UI; captured 17 baseline screens in `baseline/`. No console errors.
- My own first read of the baseline:
  - The queue labels every row "Escalated" and shows a confidence like "93% High", which reads as a probability. It isn't calibrated (D-04), and it is confidence in the *category*, not in whether to pay. An escalated invoice showing "97% High" confuses the decision.
  - The investigation screen leads with prose. The money question (invoice vs PO vs received, difference) is in a table near the bottom.
  - Exception codes (E02, E05) are internal jargon in the main UI.
  - The decision panel offers Approve / Reject / Hold, needs a typed name, and keeps only the latest review: no history.
  - Batches live in memory, so decisions on a batch are lost on restart.
- Known from the December audit: the benchmark is circular (generator shares the agent's assumptions); PRs #4 and #5 fixed eight wrong-approval or data-loss defects.

### 25 Dec — Phases 2–5

- Audit by three subagents (product/hiring, AP/finance ops, engineering/design); synthesis in `audit/synthesis.md`.
- Research by two subagents: AP competitors and customer problems; property-management scenario (verdict: realistic as a hypothesis only; sources mostly US).
- Three prototypes (`design/prototypes/a-ledger.html`, `b-workbench.html`, `c-evidence-desk.html`), screenshotted, reviewed by three simulated reviewers (AP analyst picked B, designer A, hiring manager C). Chosen: a hybrid, A's visual system + B's workflow + C's evidence pane. Reasons in `design/decision.md`. Alternatives kept.

### 25 Dec — Backend workflow (commit `54bd056`)

- Five decisions: approve, reject, hold, send to approver, request credit note. A note is required for reject, hold and credit note.
- **D-21 (to write up):** approving needs the approver role when the invoice is above the PO, or over the analyst limit (£10,000). Whoever sent it to the approver cannot approve it. Repeat submissions within 10 s are recorded once.
- Full decision history per invoice, plus an export of every decision. CSV cells are escaped against formula injection.
- Batches persist to `var/batches/` (gitignored) and are restored on start, including duplicate history. This supersedes D-14 (in-memory only).
- `app/reasons.py` adds the plain-language reason, the money at stake, checks with real outcomes (a missing goods receipt is "not checked", not a green tick), price patterns, and a status per invoice.
- Engine fixes from v2 dev misses: wider delivery-note warning words; incomplete invoice details escalate; corrected VAT advice. tax-03 (zero-rated books) still escalates on purpose: approving it would widen autonomy (**D-22, to write up**).
- Live mode can no longer be requested by a client unless the server itself runs live.
- v2 dev split after these fixes: strict 0.913, acceptable 0.9855, false approvals 0, recall 1.0; the only miss is tax-03. Held-out not looked at yet.

### 25 Dec — Frontend redesign (commit `e77b1e5`)

- Implemented the hybrid in `app/frontend`. Visual passes 1–2 done from screenshots (scratchpad `pass1/`, `pass2/`). Fixed:
  - noise from relative due dates on old synthetic data;
  - property wording;
  - action-bar overflow on phone and at 1280 px;
  - "Confidence 96%" in brief text;
  - reduced-rate VAT recommended for rejection.
- Rule-suggested next step (`reasons.recommended`), shown as the primary button and never applied automatically.
- E2E journey script `app/frontend/e2e/journeys.mjs`: 15 checks, all pass. Playwright is **not** added as a dependency (that needs agreement); the script takes the module path.
- **Decision for the owner:** 5 recorded VAT briefs in the hosted demo no longer replay, because the advice they paraphrased was wrong and has been corrected. They fall back to template text, recorded in the audit trail. Re-recording needs a live API run of a few pence, which needs approval.

### 25 Dec — Visual pass 3, v2 evaluation (commits `4e4f7be`, `3b5e06f`)

- Pass 3 changes:
  - auto-decided invoices collapse to a "Reverse or change" bar;
  - probability wording removed from analytics and policy;
  - property wording fixed.
- v2 held-out on `4e4f7be`: **4 false approvals** (unbiased).
- Three of the four fixed post-hoc in `3b5e06f`: held-out now shows 1, labelled post-hoc.
- Remaining: zero-rated goods charged VAT, a documented limit.
- Full table in `eval/v2/REPORT.md`.
- 500-invoice benchmark run saved as `eval/results/upgrade-3b5e06f-offline/`. Both gates pass, 161+ tests pass, 15/15 e2e journeys pass.

### 25 Dec: independent research integrated (commits `b85b885`, `8dff4a9` and the docs commit)

- Read all 10 research deliverables from the owner's Drive. Spreadsheets were visible only in part (first rows); see the log.
- Every technical claim was checked against the code first. Verifying B01 found a real defect: an 85% threshold auto-approved an invoice with no goods receipt. Fixed structurally (D-25).
- Built, in the owner's priority order:
  - not-checked states;
  - audit actors and rule versions, plus a controller summary;
  - cross-batch duplicates, with recurring bills named and recognisable behind a setting;
  - the reliance-experiment harness: no results, a simulated sample only;
  - the billback auditor as a separate module, with owner-charge explanations;
  - documentation and positioning corrections.
- Retired the property example that treated a rate card as a PO. Its data became a facilities-services AP sample.
- Decisions D-25 to D-27. Briefs 004 and 005. Acceptance R.1 to R.12 and B.1 to B.7.
- Log of what was accepted, rejected and deferred: `docs/research/research-to-implementation-log.md`.
- Results: 191 tests pass, both gates pass, the frontend builds, 19 of 19 e2e journeys pass. Default outcomes on all 500 invoices are unchanged.

### 25 Dec: final review and fixes

- Three fresh reviewers covered six perspectives. Reports are in `review-final/`. They are simulated perspectives, not people.
- **Verdict.** The hiring manager and senior PM would progress the candidate to a first interview. Main reservations: no real users, and too much documentation.
- **Fixed from the reviews:**
  - approval authority for no-PO, closed-PO and undelivered spend, with a note required to approve any exception (D-28, DEF-30);
  - resubmissions after rejection (DEF-31);
  - a double auto-approval across batches, now a shared live history;
  - billback explanations going stale after a correction, and edits lost on approval;
  - an exact resend losing its flag under recurring recognition;
  - decision-time rule versions in the audit;
  - misleading analytics ticks;
  - the reliance harness: visible seeded errors, the tested assignment, no answers in the browser;
  - stale case study and README claims;
  - public mentions of the target employer.
- **Final results.**
  - 202 tests pass.
  - Both gates pass.
  - 21 of 21 browser checks pass on a fresh state.
  - v2 dev has 0 wrong approvals; held-out has 1, post-hoc (tax-02).
  - Default outcomes on the 500-invoice benchmark are unchanged.

### Owner decisions outstanding

1. **Agent approval limit.** Turn on `agent_approval_limit` (for example £10,000)? It removes 103 of 340 automatic approvals on the synthetic set.
2. **Recurring bills.** Turn on `recognise_recurring_bills`?
3. **VAT briefs.** Re-record 5 VAT briefs for the hosted demo with a paid live run (a few pence).
4. **Playwright.** Add it as a dev dependency so the browser journeys run in CI.
5. **Merging and deploying.**
   - Merge PR #5 and this branch.
   - Redeploy the hosted demo, which still serves the old interface from `main`.
   - Pushing again, merging and deploying all need approval.
