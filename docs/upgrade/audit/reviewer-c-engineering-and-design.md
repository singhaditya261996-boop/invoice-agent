# Reviewer C: senior AI engineer and senior product designer

Independent review of the baseline snapshot (`baseline-snapshot/`), the baseline screenshots
(`docs/upgrade/baseline/*.png`) and a local test run: **139 passed in 8.5 s**. I did not run live
model mode. All file:line references are to the baseline snapshot.

---

## Verdict: senior AI engineer

**A disciplined deterministic core with a thin, mostly well-guarded AI layer. Three things undermine
its credibility: a confidence number that is not a probability, an evaluation that grades the code
against itself, and a real state bug in the decision panel.**

The architecture is right for AP. Rules do the arithmetic and decide what the agent may do. The
model is limited to four narrow tasks, each with a rule-based fallback:

- Extraction: schema-constrained.
- Root cause: enum-constrained to codes the rules already found.
- GR notes: the model can add a warning but cannot clear one.
- Brief narrative: discarded if it quotes a number that is not in the facts.

The safety invariants are enforced in code and in CI, and the docs are unusually honest about what
has not been done: calibration, a live run on the shipping model.

The weaknesses:

- **"Confidence" is a product of hand-set constants.** The calibrator is the identity function, yet
  the UI presents the number as a calibrated percentage.
- **Ground truth is partly computed by the code under test.** The generator's expected action calls
  `apply_autonomy_rules`, so "100% on 500 invoices" is a consistency check, not a measurement.
- **Persistence is demo-grade.** Batches live only in memory, reviews can be overwritten, analyst
  identity is free text, and the audit export is rebuilt on request.
- **There are no frontend tests.** That is how a stale-state bug in the review panel shipped. It
  pre-fills the previous invoice's category as an override, and it is visible in two baseline
  screenshots.

## Verdict: senior product designer

**Clean, legible and competent, but generic, and tuned for reading one invoice rather than working
a queue.**

The invoice detail page is the best screen. Its invoice / PO / goods-receipt line table with ≠
highlighting, and its found / checked / could-not-resolve / recommended structure, are exactly what
an AP analyst needs.

Everything around that screen works against throughput and trust:

- **Queue order.** The queue is ordered by a number that does not reflect risk, money or due date.
- **Navigation.** Every decision means navigating to a page and back. There is no split view, no
  keyboard flow and no "save & next".
- **Colour and icons mislead:**
  - green "97% High" badges on escalated invoices;
  - green ✓ next to checks that failed;
  - "Escalated" drawn in green on the dashboard;
  - a red "target missed" on a KPI the product deliberately caps.
- **Mobile.** The queue hides every column after Supplier, and the invoice page overflows sideways.
- **Generic look.** Rounded-xl cards, the system font, a blue accent, a two-letter logo tile and a
  chatty first-person agent ("I need you to review this invoice") read as AI-generated SaaS. A
  money-movement tool should look more exact.

---

## The 12 most important weaknesses (ranked)

### 1. The decision panel carries the previous invoice's state into the next one (data integrity bug)

- **Evidence:**
  - **Screenshots.** In `05-invoice-auto-approved.png` an *auto-approved E01* invoice shows
    "Exception type: **E02** · Amount over tolerance" (with no "(agent)" suffix), a "Why are you
    overriding the agent?" field and "This changes the agent's classification. It will be recorded
    as an override". `08-invoice-e05-no-po.png` shows the same on an E05 invoice. E02 is the
    category of the invoice viewed just before (04).
  - **Cause, part 1.** `App.tsx:19` renders `<InvoicePage>` with no `key`, so React reuses it
    across invoices.
  - **Cause, part 2.** `hooks.ts:40-60` keeps the old `data` while the new invoice loads, so
    `InvoicePage.tsx:20` never unmounts the panel.
  - **Cause, part 3.** `InvoicePage.tsx:332-339` initialises `decision` and `newCode` through
    `useState` initialisers, which run only once.
- **Impact:** an analyst can be shown, and submit, a reclassification they never made. Override-rate
  metrics, the feedback loop (D-16) and the audit trail would all record a false override. The
  previous invoice's content also flashes under the new URL. This is the most damaging finding for a
  product whose pitch is trust.
- **Severity:** Critical.
- **Recommendation:** `key={docId}` on `InvoicePage` (or on `ReviewPanel` and `EvidenceDrawer`).
  Clear `data` in `useAsync` when deps change. Add a regression test.
- **Expected benefit:** every review records exactly what the analyst chose.
- **Effort:** S.
- **Acceptance criteria:**
  - Open an E02 invoice, then navigate directly (hash change or back/forward) to an E01 or E05
    invoice. The select shows the new invoice's code marked "(agent)", no override warning appears,
    and no previous-invoice content renders at any point.
  - An automated browser test covers this path.

### 2. "Confidence" is not a probability, but the UI presents it as one

- **Evidence:**
  - **Hand-set evidence strengths.** Each finding carries a fixed number: 0.97, 0.93, 0.98,
    0.85/0.95, 0.9, 0.75/0.85, 0.96, 0.7-0.98 (`validator.py:107,118,162,173,227,249,257,293,310,354`).
  - **Multiplied by heuristic factors.** `classifier.py:102-117` multiplies them by match score,
    0.85 when there is no goods receipt, 0.85 when discrepancies overlap, and extraction confidence.
    For documents, extraction confidence is the model's *self-reported* number
    (`extractor.py:132`).
  - **Calibrator is the identity.** `classifier.py:54-61` uses the identity map unless
    `eval/results/calibration.json` exists, and it does not.
  - **The UI still calls it calibrated.** `InvoicePage.tsx:300` labels it "Confidence (raw →
    calibrated)".
  - **Escalated invoices show green "High".** Badges of 95-98% in green appear on escalated E05,
    E06, E07 and E08 invoices (`02-queue.png`, `04`, `08`).
  - **The 95% gate is a rule in disguise.** For structured input it reduces to "single E01 or
    clean, exact PO, GR on file".
- **Impact:**
  - An interviewer or a finance user reads "97%" as "97% likely correct" (or "97% safe to pay").
    It is neither.
  - The model card concedes calibration error of 10-14.5% against a < 5% target.
  - Green on an escalated over-tolerance invoice sends the opposite signal to the action.
- **Severity:** High.
- **Recommendation:**
  - Until a calibration table is fitted on live data with real errors, stop showing a percentage.
  - Show the *rule path* instead, e.g. "Auto-approved: exact PO match · GR on file · variance
    £5.30 ≤ tolerance £9.36". Call the number "evidence strength" if it is kept.
  - Separate *classification certainty* from *payment risk*, and colour the action by risk, never
    by certainty.
  - Remove the "→ calibrated" label while the calibrator is the identity.
- **Expected benefit:** honest uncertainty communication. It removes the easiest technical objection
  in an interview.
- **Effort:** M.
- **Acceptance criteria:**
  - No percentage appears in the UI labelled as confidence unless a fitted calibration file is
    loaded, and the UI states which one.
  - Escalated invoices never render a green status.
  - Every auto-decision lists the rules that permitted it.

### 3. The evaluation is coupled to the implementation, so its headline numbers are self-referential

- **Evidence:**
  - **Action labels come from the code under test.** `data/generator/dataset.py:11,61-63`: ground
    truth `expected_action` *calls* `app.agent.classifier.apply_autonomy_rules`.
  - **The generator shares the agent's thresholds.** It builds scenarios from the agent's own
    `Settings()` (`generate.py:115`), so the E01/E02 boundary and tolerances are shared.
  - **The documents are easy.** They are clean plain text in three fixed templates
    (`render.py:31-76`): no PDFs, scans, OCR noise, multi-page invoices, credit notes or foreign
    formats.
  - **The headline results are a consistency check or a small sample.** `offline-structured`
    reports 100% classification, precision and recall. The only real-extraction evidence is
    n = 27 on Gemini 3 Flash, not the shipping model (`eval/results/SUMMARY.md`).
  - **The repo admits it.** `CLAUDE.md` invariant 4 says the generator "shares the agent's
    assumptions".
- **Impact:** "100% on a 500-invoice benchmark" will not survive a sceptical technical interviewer.
  27/27 has a 95% CI lower bound of about 87%, and the PRD target for auto-approve precision is
  99.5%.
- **Severity:** High (credibility).
- **Recommendation:**
  - Rename the 500 set a *regression suite*.
  - Add a small, independently written held-out set of 60-100 cases, with literal expected actions
    and no import from `app/`. Include adversarial cases: prompt injection in the invoice text,
    credit notes, multi-currency, near-duplicate with a different bank, misprinted totals.
  - Report confidence intervals.
  - Render a subset to PDF with noise for extraction.
- **Expected benefit:** numbers that measure something. The one stage that is actually uncertain,
  extraction, gets real coverage.
- **Effort:** M.
- **Acceptance criteria:**
  - `data/generator` no longer imports `apply_autonomy_rules`, and a test enforces this.
  - The held-out set is scored separately, with Wilson intervals in the report.
  - The README states sample sizes and intervals beside every rate.

### 4. The hosted demo names the wrong model

- **Evidence:**
  - **Config.** `app/frontend/public/demo/config.json` has `"llm_model":"claude-opus-5"`, which the
    "How the agent decides" drawer shows as "Model: claude-opus-5" (`App.tsx:104`).
  - **Recordings.** Every recorded call in `public/demo/results/*.json` is
    `"model":"gemini-3-flash-preview"`.
  - **Cause.** `/config` returns `s.llm_model`, not `s.model_name` (`app/api/main.py:85`).
  - **Model ID.** The configured ID itself (`config.py:38`) should be checked against current model
    IDs.
- **Impact:** a reviewer who opens the audit record sees a model that contradicts the rules drawer.
  That hits the honesty the docs otherwise establish.
- **Severity:** High (credibility), trivial to fix.
- **Recommendation:** return `model_name` and the provider. In demo mode, show "Replaying recorded
  responses from <model>, recorded <date>".
- **Expected benefit:** consistent provenance.
- **Effort:** S.
- **Acceptance criteria:** the drawer, dashboard and audit record name the same model in every mode.
  A test asserts that `/config` reports the provider and model whose fixtures are replayed.

### 5. Persistence, identity and audit integrity are demo-grade, but presented as an audit trail

- **Evidence:**
  - **Batches live in memory.** `state.py:1-2,78-105`: all batches and results are lost on restart.
  - **Reviews are overwritten.** `state.py:108`: a re-review replaces the earlier one in the dict.
    The JSONL log keeps it but is never reloaded.
  - **Identity is free text.** The analyst is a client-supplied string (`schemas.py:99`), stored in
    localStorage (`InvoicePage.tsx:331`).
  - **The audit CSV is incomplete.** It is regenerated on request and omits review note, review
    timestamp, prior decisions, prompt/schema version and per-call models (`main.py:279-292,
    343-362`).
  - **CSV formula injection.** Supplier names come from documents, so a value such as `=HYPERLINK(…)`
    lands in the CSV unescaped.
  - **Any client can trigger paid live mode.** It can request `mode: "live"` per batch
    (`schemas.py:42,50`, `state.py:94`), which is a cost-exposure path the UI also offers (`01-batches.png`).
- **Impact:**
  - A controller would not accept this as an audit trail.
  - The feedback loop's evidence can be silently rewritten.
  - The UI exposes a paid mode to anyone who can reach the API.
- **Severity:** High for any production claim; Medium for a portfolio.
- **Recommendation:**
  - Use SQLite (stdlib, no new infrastructure) with an append-only `events` table: processed,
    reviewed, review-superseded. Results are reloaded on start.
  - Store prompt and schema hash plus model per LLM call.
  - Lock live mode to a server flag.
  - Escape `= + - @` in CSV cells.
  - Show "Reviewed twice: first … then …" on the invoice.
- **Expected benefit:** a defensible audit trail and safe defaults.
- **Effort:** M.
- **Acceptance criteria:**
  - After a server restart, batches and reviews are intact.
  - A second review appends and does not replace, and both appear in the export.
  - A POST with `mode=live` is rejected unless the server enables it.
  - A CSV test with a leading `=` value passes.

### 6. Queue order and columns do not match how AP actually prioritises

- **Evidence:**
  - **Sort key.** `main.py:184-185` and `BatchPage.tsx:86` sort by "least confident first".
    Because confidence is hand-set constants (#2), the order is effectively by exception code.
  - **Example.** In `02-queue.png` the £39,746 supplier-mismatch E08 invoice (the highest
    fraud-risk category: paying a different legal entity) sits in row 11, below a £2,973 quantity
    variance.
  - **Missing columns.** There is no due date, days to due, age, owner or approver, or value at risk.
  - **No throughput tools.** There are no bulk actions and no keyboard navigation. After saving,
    the analyst must click "← Review queue" (`InvoicePage.tsx:355-356`).
- **Impact:** the analyst's real priorities are late fees, early-payment discounts, fraud risk and
  SLA, and none of them is visible. Throughput is capped by page round-trips. A user with 80-150
  invoices a day, the README's own persona, would feel this immediately.
- **Severity:** High (core workflow).
- **Recommendation:**
  - Make the default order "risk": a category weight (E08/E04/E06 first) × amount, then due date.
  - Add columns: due in N days, amount, owner/approver.
  - Use a split-pane list + detail so the queue never unmounts.
  - Add `j`/`k`, `a`/`r`/`h` shortcuts and "Save & next".
- **Expected benefit:** measurable time per decision. "Time to clear 20 invoices" becomes a demo
  metric.
- **Effort:** M.
- **Acceptance criteria:**
  - The default queue order is documented and puts E08/E04 high-value items first.
  - An analyst can clear the queue without touching the mouse.
  - After saving, the next item opens automatically.

### 7. Colour, icons and comparisons contradict the data

- **Evidence:**
  - **Green ✓ on failures.** "What I checked" renders every item with a green ✓
    (`InvoicePage.tsx:162-170`), including "the invoice did not quote a valid PO reference"
    (`08`) and, in other cases, "Goods receipt: none on file, so quantities could not be confirmed"
    (`validator.py:239`).
  - **Escalated drawn green.** The dashboard colours "Escalated" green (series-3) and "Auto-rejected"
    orange (`BatchPage.tsx:193-197`, `11-dashboard.png`).
  - **A capped KPI shown as failing.** "Exceptions auto-resolved 17%, ! Target 40-60%" appears in red
    (`BatchPage.tsx:223-224`) although D-01 caps it at 32.5% by design (`SUMMARY.md` finding 3).
    The policy sandbox repeats it (`12`).
  - **Supplier ≠ uses exact string compare.** `InvoicePage.tsx:202` compares
    `inv.supplier_name !== po.supplier_name`; the backend normalises (`validator.py:153`). So
    benign "Ltd / Limited" invoices, which the backend passes, show ≠.
  - **Unit prices compared as strings.** `InvoicePage.tsx:243` compares `p.unit_price !== l.unit_price`,
    so "12.5" vs "12.50" would flag.
- **Impact:** the UI argues with its own engine. Analysts learn to ignore the signals, which defeats
  the trust design.
- **Severity:** High.
- **Recommendation:**
  - Give checks three states: passed ✓, failed ≠, could-not-check ?.
  - Make the action the only status colour (escalate = amber, reject = red, approve = neutral or
    green).
  - Show the D-01 ceiling next to the KPI target ("max 32.5% under current policy").
  - Drive ≠ flags from backend discrepancies, not re-derived client-side.
- **Expected benefit:** visual signals become reliable.
- **Effort:** S.
- **Acceptance criteria:**
  - No failed or unknown check shows a ✓.
  - No ≠ appears where the backend recorded no discrepancy (test on a CLEAN_BENIGN_NAME invoice).
  - Escalated is never green.

### 8. The decision panel is a generic form, not a resolution tool

- **Evidence:**
  - **No consequence preview.** Approve, Reject and Hold are equal-weight buttons (`04`).
    Approve does not say "pay £23,108.67 to Marlow & Finch".
  - **Silent required field.** The required "Your name" field sits at the bottom, and Save stays
    disabled with no explanation (`InvoicePage.tsx:345,432-446`).
  - **Hold is a dead end.** It has no reason, follow-up date or assignee.
  - **The recommendation goes nowhere.** "Verify with L. Nowak or request a credit note" is not
    connected to any action: no drafted query, no "request credit note for £2,228.69", no
    "approve at PO price".
  - **Override logic is duplicated.** It exists in the client (`InvoicePage.tsx:341-344`) and the
    server (`main.py:226-228`).
- **Impact:** most of an analyst's real work after triage, chasing an approver, supplier or
  receiver, happens outside the product. The panel records the outcome but does nothing to speed
  up resolution.
- **Severity:** Medium-High.
- **Recommendation:**
  - Make the recommended resolution the primary action, with outcome-specific buttons ("Request
    credit note £2,228.69", "Send to approver L. Nowak", "Approve as billed £23,108.67").
  - Hold should require a reason and a follow-up date.
  - Take identity from a session or the batch header.
  - Return validation reasons from the server and show them inline.
- **Expected benefit:** the product covers the full exception lifecycle, which is the PM story an
  interviewer wants to hear.
- **Effort:** M.
- **Acceptance criteria:**
  - Each exception code offers at least one resolution action with its amount and counterparty.
  - A disabled Save always shows why.
  - Hold captures a reason and a date and appears in an "On hold" queue preset.

### 9. Currency is hard-coded to GBP in the UI, and extraction silently defaults to it

- **Evidence:**
  - `format.ts:49-54` formats every amount with `currency: "GBP"`.
  - The backend models a `currency` per invoice and PO and flags mismatches (`validator.py:166-174`).
  - `extractor.py:124` uses `currency=data["currency"] or "GBP"`, so a missing currency is assumed
    rather than flagged.
- **Impact:** a EUR invoice would display as £ next to a GBP PO. That is exactly the case the
  currency check exists for, and a finance reviewer would spot it.
- **Severity:** Medium (financial correctness).
- **Recommendation:** format with the record's currency. Treat a missing currency as an unreadable
  field, which routes to manual entry.
- **Expected benefit:** correct financial display.
- **Effort:** S.
- **Acceptance criteria:**
  - A test invoice in EUR renders € amounts with the currency mismatch flagged.
  - Extraction with an empty currency yields `needs_manual_entry`.

### 10. Model outputs are only partly grounded, and one model step has no evidence it is needed

- **Evidence:**
  - **Extraction is ungrounded.** Extraction (`extractor.py:24-31,108-141`) is the real trust
    boundary. Extracted values carry no source quote or span, and the model's self-reported
    `confidence` is trusted.
  - **Injection is untested.** Document text is pasted into the prompt (`extractor.py:106`) with no
    injection test. A document that induces PO-consistent but false fields would pass the
    arithmetic checks.
  - **The root-cause step is unproven.** The LLM root-cause step (`classifier.py:135-156`) has no
    ablation against the deterministic `PRIORITY` rule (`classifier.py:27`), which already scores
    100% offline. It adds nondeterminism without measured lift.
  - **The brief guard checks digits only.** It compares numbers (`reporter.py:72-78,139-141`), so
    an invented non-numeric claim ("the supplier has confirmed…") passes.
  - **Calls are not versioned.** `LLMCall` stores no prompt version. Fixture keys hash the prompt
    (`llm.py:52-55`), so any prompt edit silently turns demo replay into rule fallbacks.
- **Impact:** the AI layer is defensible but not yet *demonstrably* necessary or grounded. Those are
  the exact questions an AI-engineering interviewer asks.
- **Severity:** Medium.
- **Recommendation:**
  - Require a `source_text` per material field, and check it appears verbatim (after normalisation)
    in the document. Treat a miss as unreadable.
  - Add injection cases to the held-out set.
  - Publish a rules-vs-LLM ablation for root cause and GR notes. Drop the step if there is no lift.
  - Check names and entities in the narrative against the facts.
  - Store a prompt and schema hash per call, and fail the build when demo fixtures no longer match
    the prompts.
- **Expected benefit:** every model use is justified by data and validated at its output.
- **Effort:** M.
- **Acceptance criteria:**
  - The eval report has an "LLM vs rules" table per step.
  - Extraction with a hallucinated field that is not in the text goes to manual entry (test).
  - A prompt edit without re-recorded fixtures fails CI.

### 11. No frontend tests, and no test of the critical user journey

- **Evidence:**
  - `app/frontend/package.json` has no test script.
  - CI builds the frontend but runs no UI test (`.github/workflows/ci.yml`).
  - The 139 Python tests cover the API thoroughly (`tests/test_api.py`) but cannot see client
    state. #1 and #7 are both client-side.
- **Impact:** the journeys that matter most to a reviewer are untested. Those are queue → invoice →
  decide → next, override with a reason, and the policy sandbox.
- **Severity:** Medium-High.
- **Recommendation:**
  - Add a Playwright smoke suite against the static demo build (no backend needed) covering three
    journeys.
  - Add Vitest for the override and `canSubmit` logic, or move that logic server-side and test it
    once.
- **Expected benefit:** regressions like #1 are caught in CI.
- **Effort:** S-M.
- **Acceptance criteria:** CI runs the UI tests. The #1 regression test fails on the baseline and
  passes after the fix.

### 12. Mobile layout and accessibility gaps

- **Evidence:**
  - **Mobile queue.** It shows only Invoice and Supplier. Total, type, action and confidence are off
    canvas (`17-mobile-queue.png`; `BatchPage.tsx:127` `min-w-[900px]`).
  - **Mobile invoice page.** It overflows horizontally: the header ends at about 390 px while the
    content runs to about 685 px (`16-mobile-invoice.png`).
  - **Drawer.** It has no focus trap and does not restore focus (`ui.tsx:135-152`).
  - **Segmented control.** It uses `role="radio"` without roving tabindex or arrow keys
    (`ui.tsx:56-75`).
  - **Unrendered icons.** Band shape icons are defined but never rendered (`ui.tsx:77-96`), so
    "never colour alone" relies on the text label.
  - **Loading states.** They are plain centred text, and stale content shows during a fetch.
- **Impact:** approvers often act on a phone, and the mobile view cannot show the amount or status.
  The accessibility claims in `trust-design.md` are only partly true.
- **Severity:** Medium.
- **Recommendation:**
  - Render the queue as a stacked card list below `md`, showing amount, code, action and due date.
  - Fix the overflow.
  - Add focus management to the drawer and keyboard handling to the segmented control.
  - Use skeleton rows for loading.
- **Expected benefit:** the product is usable on the devices approvers use, and the accessibility
  claims hold.
- **Effort:** S-M.
- **Acceptance criteria:**
  - At 375 px no horizontal scroll, and each queue item shows amount and status.
  - axe-core reports no serious violations on the queue, invoice and dashboard.
  - Tab never leaves an open drawer.

---

## What looks generic, and what a best-in-class operational tool would do instead

| Area | Today | Linear / Ramp / Mercury / Stripe pattern |
|---|---|---|
| Layout | Separate list and detail pages, with a card stack on detail | Split-pane: dense list on the left, detail on the right, list never reloads |
| Speed | Mouse only, page round-trips | Keyboard-first (`j`/`k`, `a`/`r`/`h`, `⌘K`), optimistic updates, "Save & next" |
| Money | Proportional font in places; every amount rendered as GBP | Tabular figures throughout, real currency codes, variance shown as the hero number ("+£2,228.69 · 13.1% over PO") |
| Status | Rounded pills with confidence %, green on escalations | One status colour by action or risk; certainty shown as a rule path, not a %. Stripe Radar-style "why" chips |
| Copy | First-person chat voice ("I need you to review…") | Terse, declarative: "Over PO by £2,228.69 · approver L. Nowak" |
| Visual identity | System font, blue accent, rounded-xl cards, "IA" tile | A considered type pair, tighter radius, less chrome, more data per screen |
| Empty states | "No batches yet. Start one above." | A guided first run: "Load 27 sample invoices", with the demo's purpose stated in one line |
| Resolution | Approve / Reject / Hold | Outcome-specific actions with counterparty and amount, plus assign, snooze and comment |

---

## The 3 strongest aspects

1. **Safety architecture that is enforced, not asserted.**
   - The model cannot decide: `apply_autonomy_rules` runs last (`classifier.py:129`).
   - Root cause is enum-constrained to findings the rules produced (`classifier.py:145`).
   - GR notes can raise a warning but never clear one (`validator.py:67-81`).
   - Brief numbers are filtered (`reporter.py:139-141`).
   - Shadow mode cannot be switched off by a request (`state.py:96`).
   - Hand-written payment-safety tests and an extraction-error simulation sit in CI (zero false
     approvals under 100% injected misreads).
   - Failures observed against a real API (quota, 503) degraded to manual entry rather than to
     guesses.
2. **The invoice evidence view.**
   - It compares invoice / PO / goods receipt line by line, with ≠ highlighting (`04`).
   - Its found / checked / could-not-resolve / recommended structure is right.
   - Source, PO and GR drawers are one click away.
   - The audit record lists every model call, with fallback reasons.

   This is the core of a credible AP product and the screen to build the demo around.
3. **Product-governance depth that few portfolio projects have.**
   - A policy sandbox that replays a batch under alternative thresholds at zero model cost.
   - Shadow mode with an agreement report.
   - Override reason codes feeding an autonomy recommendation with sample-size bounds (D-16).
   - A decision log whose documents are candid about what is unproven: calibration, and the
     shipping-model run.

   These show judgement about *when* to give an AI system authority, which is the hardest part of
   the job.
