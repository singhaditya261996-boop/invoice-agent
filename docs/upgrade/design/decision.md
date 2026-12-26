# Design decision: Ledger, with the Workbench workflow and the Evidence desk document

Three directions were prototyped for the investigation screen ([prototypes](prototypes/), [screens](screens/)) and reviewed independently by three simulated reviewers who did not see each other's work:

| Reviewer | A Ledger | B Workbench | C Evidence desk | Pick |
|---|---|---|---|---|
| [AP analyst](review-ap-analyst.md) (overall /10) | 7 | **8** | 7 | B |
| [Product designer](review-designer.md) (/40) | **28** | 25 | 27 | A |
| [Hiring manager](review-hiring-manager.md) (/40) | 27 | 28 | **32** | C |

No direction won outright, and each reviewer independently asked for the same combination. The choice:

- **A's visual system.** Its typography, money presentation and restraint were judged the most credible for finance and the least template-like. IBM Plex Sans, with tabular figures, carries the numbers. Mono is used only for references; the designer noted big mono figures read like a typewriter. It has ruled sections instead of cards, an ink-on-paper palette, and one red reserved for money discrepancies.
- **B's workflow.** It keeps the queue on screen, with status tabs (To decide · Waiting · With approver · Done) and the due date. It shows a checks list with real outcomes (passed, failed, not checked). The AP analyst rated it highest for a full day's work.
- **C's evidence.** The source document sits beside the reconciliation for invoices that arrived as documents. Highlights are placed by matching the extracted value in the text, and are labelled as such, because the extraction does not return positions. This was the hiring manager's condition.
- **A's one-sentence verdict** opens each invoice, before any table.

## Fixes required by the reviews

- Text contrast meets WCAG AA (≥ 4.5:1) wherever it carries facts.
- The recommended action is visually primary; the others are secondary.
- A real phone layout: on a phone it is a single-invoice decision screen, not a squeezed desk.
- No figure wraps apart from its sign; no default-blue links; no empty bands.
