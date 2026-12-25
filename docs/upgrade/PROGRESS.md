# Portfolio upgrade: progress log

Working log for the December 2026 upgrade, so the work can resume after a context reset. Newest entries at the bottom.

- **Branch:** `portfolio/upgrade`, cut from `fix/crash-and-delivery-notes` (PR #5, not yet merged) at `5c7c659`.
- **Rules:** do not push or deploy without the owner's approval; no paid APIs; no real financial documents; never fabricate evidence.
- **Private material** (Guesty preparation, interview question bank, design reference screenshots) lives outside the repo in `/Users/aditya/PM-Repo/portfolio-private/`, because the repo is public.

## Phases

| # | Phase | Status | Output |
|---|---|---|---|
| 1 | Understand existing product | done | `baseline/` screenshots (17), notes below |
| 2 | Independent audit (6 perspectives) | in progress | `audit/` |
| 3 | Customer and competitor research | in progress | `research/` |
| 4 | Redefine product experience | todo | |
| 5 | UI/UX redesign (3 directions) | todo | `design/` |
| 6 | AI reliability and explainability | todo | |
| 7 | Exception investigation experience | todo | |
| 8 | Evaluation v2 (dev + held-out) | todo | `eval/v2/` |
| 9 | Property-management scenario | todo | |
| 10 | Engineering quality | todo | |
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
