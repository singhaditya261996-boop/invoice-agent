# Research to implementation: what was accepted, rejected or deferred, and why

*25 December 2026. Input: the ten deliverables of an independent desk-research exercise:*
- *executive summary, evidence database, competitor matrix, Guesty analysis, property workflow analysis, design reference library, commercial assessment, backlog, assumptions register and implementation brief;*
- *all read from the owner's Drive folder.*

*The owner set the priorities: tasks 1 to 7 of the brief, with tasks 5 and 6 approved. Constraints:*
- *keep the property work separate from the AP pipeline;*
- *keep shadow mode and the policy sandbox prominent;*
- *never auto-approve when a mandatory check did not run;*
- *keep the redesigned interface;*
- *fabricate nothing.*

**Reading limits.** The Drive reader returned the documents in full, but only the first rows of each spreadsheet. Seen in full: backlog items B01 to B08, all 18 assumptions, and the design library's principles, anti-patterns and gap check. Later backlog rows (B09 to B25) are known only through the implementation brief and the summary, which name B09, B10, B11, B13 and B14. Competitor URLs live in the matrix rows that were not visible, so they are cited by name, not invented.

## 1. Technical claims checked against the code first

The brief's "current state" was read from commit `0967933` (20 December). Checked against `portfolio/upgrade` before building:

| Claim in the brief | Finding | Consequence |
|---|---|---|
| The validator records performed checks only; skipped checks appear nowhere | **True.** A missing goods receipt appeared only as a sentence. PO-dependent checks vanished when no PO matched | Task 1 built |
| The invoice page ticks every performed check | **Out of date.** The redesign (`e77b1e5`) already showed passed, failed and not-checked, but only for a missing goods receipt | Replaced with structured data |
| Auto-approval is safe when a check did not run | **Not claimed, but tested: false.** Approval was blocked only by a confidence factor. At an 85% threshold, which the sandbox offers, a clean invoice with no goods receipt was approved automatically | Fixed structurally (D-25). Hand-written tests at thresholds 0.95, 0.85, 0.5 and 0 |
| The audit record has no actor type, settings or policy version | **True** | Task 2 built |
| Duplicates are checked within a batch only | **True** | Task 3 built |
| No keyboard shortcuts, auto-advance or undo | **Partly out of date.** Shortcuts (J/K, A/C/S/H/R) and advance-after-decision shipped in `e77b1e5`. There is no undo window; history and "Change decision" exist instead | Undo deferred |
| Raw confidence percentages are shown | **Out of date.** Bands only since `e77b1e5` (D-22) | None |
| No variance or tolerance column in the line table | **True.** Mismatched cells are shaded, but no variance or tolerance is shown | Deferred |

## 2. Implementation brief tasks

| Task | Decision | Where | Why |
|---|---|---|---|
| 1. Not-checked state (B01) | **Accepted, extended** | `SkippedCheck` in `app/models.py`, `_skipped` in the validator, `apply_autonomy_rules(..., unchecked)`, grouped UI, audit column | The brief suggested a setting if outcomes changed. None changed under defaults (340/25/135 on all 500, gates pass), and the owner ruled it out, so the block is unconditional (D-25) |
| 2. Audit actor and rule versions (B09) | **Accepted** | `settings_version`, `policy_version` in `app/config.py`; audit columns; `/controller-summary` | Matches the controller-control evidence (AP-069). The summary states what the log does not cover |
| 3. Cross-batch duplicates and recurring bills (B04) | **Accepted, with one part behind a setting** | Shared history across uploaded batches, rebuilt on restart; duplicate-flag counts on the dashboard; `recognise_recurring_bills` | Dropping the duplicate warning for recurring bills could let them be paid without it, so per CLAUDE.md rule 3 it defaults off. The warning now names the likely recurring bill. Demo replays do not share history, or every replayed invoice would be its own duplicate (D-26) |
| 4. Reliance experiment harness (B02) | **Accepted** | `eval/reliance/`, `docs/research/reliance-experiment.md`, simulated sample run | **No results claimed.** The sample run is script-generated and labelled so in the files and in the report output |
| 5. Billback auditor (B05) | **Accepted, approved by the owner** | `scenarios/str_billback/`, `/billback` router, billback page, brief 005 | Built as a separate module with Guesty-shaped field names. It never imports `app.agent` (a test enforces this) and can be switched off (D-27) |
| 6. Owner-charge explanation (B08) | **Accepted, approved by the owner** | `scenarios/str_billback/explain.py`, owner-charge panel | Every figure traced to a record. Model rewording is discarded if it adds a number. Approval is refused while the record behind the charge is flagged. Nothing is sent |
| 7. Documentation corrections (B03, B06) | **Accepted** | `docs/competitive-landscape.md`, `docs/research/evidence-review.md`, README | Distinctive claims narrowed to shadow mode and the sandbox; explanation and confidence routing called common |
| README section on what Guesty already does | **Partly accepted** | Brief 005 and the evidence review | The owner asked that the project not be branded for any one company, so the README says "vacation-rental platform". The Guesty-specific comparison sits in the brief and the evidence review, as cited fact |
| "Never write an em dash" | **Partly accepted** | New text from this round | Followed in new code comments and most new documents. Existing documents were not rewritten for punctuation alone |
| "Ask before tasks 5 and 6" | **Done** | | The owner approved them in the message that delivered the research |

## 3. Decisions that changed because of the research

| Earlier decision | Now | Evidence |
|---|---|---|
| Property example treating a rate card as a PO (Phase 9 of the upgrade) | **Retired.** Its data is re-homed as a facilities-services AP sample. The property story is the separate billback auditor | Guesty has no PO object; PO matching for STR is listed under "features to avoid" |
| "Briefs build trust" framing | **Withdrawn.** Measure wrong approvals and decision time instead | Bansal 2021, Buçinca 2021, Steyvers |
| Distinctive: authority separate from confidence, sandbox, evidence-earned autonomy | **Narrowed** to shadow mode with agreement rates, and the sandbox | Basware, Nanonets, Phacet, Yardi releases |
| Within-batch duplicate checks (D-09, D-10) | **Extended** across uploaded batches | AP-051, AP-052 |
| D-14 / D-23 persistence | Unchanged; now also the store for cross-batch history | |

**Kept, as the owner asked:**
- Shadow mode and the policy sandbox stay on every batch.
- The redesigned interface was kept, and the new states were added within it.

## 4. Valuable next (deferred, in order)

| Item | Decision | Why deferred |
|---|---|---|
| Undo window on decisions (B07) | Deferred | Every decision is already kept and reversible through history. An undo window changes the confirmation design, which the reliance test should inform first |
| Plain-language bands that name the check that set the band (B11) | Partly done | Bands are shown without percentages. Naming the deciding check needs a per-check confidence breakdown the classifier does not yet produce |
| Waiting state that re-runs when a goods receipt arrives (B10) | Deferred | A "Waiting" status exists (hold). Automatic re-run needs a receipt feed, which no data source provides |
| Variance and tolerance columns in the line table | Deferred | Small UI change. Lower value than the safety fixes |
| Read-only Xero connection for shadow mode on real data (B13) | Deferred: owner decision | Needs a developer account and real data, and is a step outside synthetic-only work |
| Supplier statement reconciliation (B14) | Deferred | A separate product niche. Worth an interview before any build |

## 5. Rejected or not built, as the research advised

- **Rejected or not built:**
  - better extraction or OCR across formats;
  - executing payments;
  - PO matching presented as relevant to vacation rentals;
  - OTA payout or bank reconciliation for Guesty;
  - fraud and bank-detail change detection;
  - a chat assistant over invoices;
  - multi-currency conversion;
  - logins and single sign-on before a design partner. The role switcher is labelled as a stand-in.
- **Reconsidered:**
  - the 40% to 60% auto-resolution target is not pursued;
  - the "return tax errors to the supplier" action (E07, D-18) stays unbuilt until interviews show AP teams return rather than correct wrong-VAT invoices.

## 6. Still unvalidated

Nothing in this round adds customer evidence. The highest-risk assumptions in the research's register remain untested:
- **Switching:** AS03.
- **Property managers' need:** AS04.
- **Explanations and trust:** AS05, now testable with the harness.
- **Differentiation:** AS06.
- **Brief speed:** AS08.
- **SME use of POs:** AS11.
- **Synthetic accuracy:** AS17.
- **Shadow mode as a purchase accelerator:** AS18.
