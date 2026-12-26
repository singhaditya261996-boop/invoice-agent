# Reviewer A: product and hiring audit (baseline)

Independent review of the baseline snapshot (code, docs, eval results, 17 baseline screenshots).
It was written without reading other reviewers' files. These are one reviewer's simulated expert
judgements, not customer or hiring-manager validation.

Evidence paths are relative to the repo root. Screenshots are in `docs/upgrade/baseline/`.

---

## Verdict 1: senior AI Product Manager

**A careful, honest prototype with unusually good judgement about how much an AI agent should be
allowed to do. As a product it is still unproven, because the part it says creates the value has
never been tested.**

The strongest product thinking is about autonomy and failure: D-16, D-18, asymmetric thresholds,
shadow mode, and a model that cannot clear a warning (D-20). That is senior work. Three gaps stop it
reading as a product rather than a well-governed rules engine:

1. **The value driver is unvalidated and weakly built.** `docs/business-case.md` says most of the
   value is in the escalation brief. Nobody has tested that claim, and the brief misses an obvious
   root cause in the demo's flagship example (see W4).
2. **The demo shows the distinctive features as empty states.** These are the feedback loop,
   shadow mode and the sandbox (see W2).
3. **The trust signals are not trustworthy yet.** Nearly every case shows "High" confidence, and
   targets are ticked when nothing has been measured (see W3).

The documentation is thorough to a fault. It reads as more process than product.

## Verdict 2: hiring manager, Product Manager – Builder (AI), Guesty

**I would progress this candidate to the AI interview, with reservations. The project is real,
shipped and public, and it shows the rarest signal on the list: "you know where AI fails: you check
its work". It is weak on the other half of the role, which is finding the real problem with users
and learning from real usage.**

- ✅ *Built something you can show:* a public demo that needs no install, CI, tests and an eval
  harness.
- ✅ *Checks AI's work:* an outside AI audit found six kinds of wrong approval. All six were fixed
  with hand-written tests (`docs/acceptance/defect-log.md` DEF-17–23,
  `tests/test_payment_safety.py`), and a guard discards any model sentence that quotes an
  unverified number (`app/agent/reporter.py`).
- ✅ *Comfortable with APIs, data and code:* FastAPI, a provider abstraction, retry handling found
  in a live run, a synthetic data generator.
- ❌ *Strong at user interviews; turns messy input into a sharp problem:* **zero interviews**. The
  problem came from a self-written PRD (`docs/case-study.md`: "D-01 to D-06 are the PRD's").
  `docs/research/research-plan.md` is marked "planned, not yet run".
- ❌ *Ship it, learn from real usage:* the demo has no usage signal or feedback capture. No real
  user has touched it.
- ⚠️ *Clear, concise English:* the prose is clear sentence by sentence, but there is a great deal
  of it: about 2,900 lines of docs, 20 decisions and 25 defects. A Guesty PM would want the sharp
  version.
- ⚠️ *Interview risk:* in a 20-minute AI interview about "real things you've done", any of those
  documents is fair game. The code was written by Claude Code under direction, so the candidate
  must be able to explain the confidence formula, the 32.5% cap, D-18 and DEF-17 unaided.
- ⚠️ *Domain distance:* enterprise AP is not hospitality. That is acceptable, but the candidate
  should be ready to say what transfers: vendor invoices across many properties, owner statements,
  payout reconciliation. The product itself should not be rebranded.

---

## The 10 most important weaknesses

### W1. No user evidence at all. The problem is asserted, not discovered.
- **Evidence:** `docs/research/research-plan.md` (A1–A7: "Evidence today: None";
  "Status: planned, not yet run"). `docs/case-study.md` ("No real invoice and no real analyst has
  been through it"; the PRD written by the candidate is the origin of the problem). README
  "Limitations".
- **User impact:** the queue order, the brief format, the reason codes and the 20-minute baseline
  are all guesses. For Guesty this misses an explicit requirement ("strong at user interviews").
- **Severity:** **critical** (hiring), high (product).
- **Recommendation:** run 3–5 real sessions with AP practitioners, even informal ones from the
  candidate's network. Use the existing `docs/research/interview-guide.md`, with consent, and
  anonymise the notes. At minimum, time A1 (the same escalation with and without the brief) on
  three people. Publish the findings, contradictions included, and trace at least one product
  change to them. **This cannot be delegated to an agent and must never be simulated or presented
  as real.**
- **Expected benefit:** turns the biggest gap against the job description into a talking point
  ("I tested my riskiest assumption and here is what changed").
- **Effort:** M (candidate's own time, 1–2 weeks of elapsed time).
- **Acceptance criteria:** `docs/research/findings.md` exists with the participant count and roles,
  a supported, contradicted or unknown verdict for each assumption with quotes, and at least one
  decision-log entry citing it. If none has been run, every user-facing doc keeps saying so.

### W2. The hosted demo shows its most distinctive features as empty or unreachable
- **Evidence:**
  - `11-dashboard.png`: "Why analysts overrode the agent: No overrides yet"; "Where autonomy should
    move next: Nothing to change yet… once a category has 40 reviews". The demo batch has 27
    invoices, so this panel can never fill.
  - `12-policy-sandbox.png` opens on "Nothing changes on this batch."
  - `15-shadow-dashboard.png`: every shadow metric is "0 of 27" or "—".
  - Shadow mode cannot be reached on the hosted demo at all, because batch setup is hidden
    (`app/frontend/src/App.tsx` `OpenDemoBatch`; `BatchesPage.tsx` line 62 `hidden`).
  - The README relies on static images (`docs/images/feedback-loop.png`, `shadow-mode.jpg`) for
    what the live demo cannot show.
- **User impact:** a reviewer who clicks around sees a table and some empty panels, and misses
  D-16, D-17 and D-18, which are the project's best ideas.
- **Severity:** **high**.
- **Recommendation:** add clearly labelled demo states:
  - a 500-invoice rules-only batch with **simulated** analyst reviews, flagged in the UI as
    simulated, so overrides, the autonomy recommendations and shadow agreement have data;
  - a sandbox that opens on a preset comparison ("Let the agent settle tax errors → 5 invoices,
    £14,199 paid unseen, all wrong");
  - a shadow-mode batch on the hosted demo.
- **Expected benefit:** the demo proves the product thinking without the README.
- **Effort:** M.
- **Acceptance criteria:**
  - On the hosted demo, each of the dashboard panels, the autonomy recommendations, the shadow
    comparison and the sandbox shows non-empty content within two clicks.
  - Every piece of simulated data carries a visible "simulated" label.

### W3. Trust signals that do not mean what they appear to mean
- **Evidence:**
  - `02-queue.png`: 18 of 20 escalated invoices show "High" confidence (93–98%), so "Least
    confident first" sorting does nothing useful.
  - `04-invoice-escalated-e02.png` shows "97% High" next to "I need you to review this invoice".
  - `11-dashboard.png`: "How confident it was: High 93%" while 74% were escalated; "Analyst
    overrides 0.0% ✓ Target under 15%" with **0 reviewed**; "AI cost £0.00 ✓" on a replay.
  - The score is a product of hand-set factors (`app/agent/classifier.py` lines 103–123), and the
    README says it is not calibrated. D-04 is titled "Confidence scores are calibrated" but no
    calibration table is installed (`eval/results/SUMMARY.md` finding 4).
- **User impact:** an analyst learns that "High" means nothing, or wrongly reads it as "safe to
  approve". A controller sees green ticks for things nobody has measured.
- **Severity:** **high**.
- **Recommendation:**
  - Relabel the score as what it is ("how sure it is of the category", not of the decision), or
    replace it with a plain reason ("over PO by £2,229").
  - Sort the queue by money at risk and payment due date by default.
  - Suppress pass/fail ticks when n = 0 or the data is replayed ("not measured yet").
  - Rename D-04, or mark it "not yet applied".
- **Expected benefit:** the UI stops overstating certainty, which is the core of a trust product.
- **Effort:** S–M.
- **Acceptance criteria:**
  - No KPI shows a ✓ or ! when its sample is 0 or replayed.
  - The queue's default sort is a stated, useful one.
  - The confidence label says what it measures, and the tooltip says it is uncalibrated.

### W4. The escalation brief, named as the main value driver, misses the obvious root cause and reads like a template
- **Evidence:**
  - `04-invoice-escalated-e02.png`: both lines are priced exactly 13.09% above the PO price
    (£389.61 vs £344.52; £1,641.61 vs £1,451.61). That is a uniform rate rise, visible in the
    line table. Yet the brief says "I cannot account for the 13.09% price increase".
  - `05-invoice-auto-approved.png`: "Amount mismatch within tolerance: 1 finding(s)." appears
    word for word in both the headline and "Why I approved it".
  - The recommended action is generic: "verify… or request a credit note".
- **User impact:** the analyst does the detective work the product promises to remove. The
  business case says escalation time (A1) is worth more than every autonomy option combined
  (`docs/business-case.md`), so this is where quality matters most.
- **Severity:** **high**.
- **Recommendation:**
  - Add deterministic line-level variance facts: a uniform price uplift, which lines differ, and
    each line's share of the gap. Let the narrative use them.
  - Make the next step concrete: draft the supplier query or approver message for the analyst to
    send.
  - Write auto-approval summaries in plain English.
  - Add a small brief-quality eval: a rubric covering the root cause named, the action specific,
    and no unsupported claims, graded on the 27 demo invoices.
- **Expected benefit:** visible, testable AI value where the business case says value is.
- **Effort:** M.
- **Acceptance criteria:**
  - On DOC-0004 the brief names the uniform per-line uplift.
  - No brief contains "finding(s)" or a headline duplicated in its body.
  - A brief rubric score is reported in `eval/results/`.

### W5. The evaluation headline invites scepticism, and some of its claims contradict each other
- **Evidence:**
  - The README results table shows a column of 100%s, with "100% of fields, all 27 invoices" in
    bold. The documents are clean, generator-rendered monospaced text (`10-evidence-source.png`,
    `app/frontend/public/demo/sources/*.txt`), not PDFs or scans.
  - The pilot ran on Gemini 3 Flash, but the hosted demo's "How the agent decides" says
    "Model: claude-opus-5" (`13-how-agent-decides.png`, `app/frontend/public/demo/config.json`).
  - `eval/results/SUMMARY.md` lines 94–98 still say the pilot covered "19 invoices" with a
    "42.9 s median", contradicting the 27 invoices and 23.8 s above them.
  - The README admits the circularity, but only after the table.
- **User impact:** a sceptical engineer or hiring manager discounts everything after seeing a
  column of 100%s. The model label is a factual inconsistency in a project that sells
  transparency.
- **Severity:** **high**.
- **Recommendation:**
  - Lead with the numbers that carry information: the six failures the outside audit found, the
    369 of 369 payment-affecting misreads caught, and the 32.5% cap.
  - Add a held-out "hard set" not produced by the generator: hand-written edge cases, messy
    layouts, a few rendered PDFs or images. Report its failures.
  - Show the replayed model's real name in demo mode.
  - Fix the stale lines in SUMMARY.md.
- **Expected benefit:** the evaluation becomes credible precisely because it shows failures.
- **Effort:** M.
- **Acceptance criteria:**
  - Each headline metric sits next to a one-line caveat.
  - A non-generator evaluation set exists and has reported results.
  - The demo shows the model that produced the replayed responses.
  - No doc contradicts another on pilot size or latency.

### W6. Over-documentation hides the builder story and raises interview risk
- **Evidence:**
  - About 2,900 lines across `docs/`, against roughly 3,000 lines of application code.
  - The README is 334 lines with five separate "start here" routes (demo, case study, tour,
    walkthrough, decision log).
  - There are 20 decisions and 25 defects, plus a PRD, model card, trust design, launch plan,
    business case, roadmap, competitive landscape and briefs.
  - Copy errors show the volume is not being proofread: the README "Key product decisions" bullet
    contains a duplicated fragment ("twice for the same amount is suspicious on any date."), and a
    missing blank line runs "The decision log has the rest" into the list above it.
- **User impact:** reviewers skim and miss the point. For Guesty, which wants "clear concise
  English" and a bias to shipping, the volume signals process over product. In the interview the
  candidate is accountable for every claim in every document.
- **Severity:** **medium–high**.
- **Recommendation:**
  - Cut the README to one screen: the problem, who it serves, the demo, three decisions, one thing
    that was wrong, and results with the caveat. Link the rest from `docs/README.md`.
  - Merge overlapping docs (trust design, model card, failure taxonomy).
  - Write a private one-page talk track the candidate can deliver without notes.
- **Expected benefit:** faster comprehension and a defensible scope.
- **Effort:** S.
- **Acceptance criteria:**
  - The README above the first image is 250 words or fewer.
  - No README copy errors remain.
  - The candidate can explain the confidence formula, the 32.5% cap, D-16, D-18 and DEF-17
    verbally without notes.

### W7. First-time experience: dropped into a jargon-dense table with no orientation; the queue breaks on mobile
- **Evidence:**
  - The hosted demo goes straight to `02-queue.png`: 20 rows of E02, E05 and so on, PO and DOC
    IDs, and percentages. There is no "start here" and no explanation of what an exception is or
    what to do. The five-minute tour exists only in the README.
  - `17-mobile-queue.png`: the table is clipped after the Supplier column, so the amount, type,
    decision and finding cannot be seen.
- **User impact:** the time to a meaningful outcome depends on reading the README first. Many
  reviewers open the link on a phone.
- **Severity:** **high** for demo quality.
- **Recommendation:**
  - Add a dismissible in-app guided path that mirrors the README tour: open the top invoice,
    overrule the agent, try the sandbox preset.
  - Put plain-language labels next to the codes.
  - Make the queue responsive, as a card list below about 640 px.
- **Expected benefit:** a first-time visitor reaches the "aha" moment (seeing the cost of more
  autonomy) without the docs.
- **Effort:** M.
- **Acceptance criteria:**
  - A first-time visitor completes the guided path in 2 minutes or less, without the README.
  - At 375 px the queue shows the invoice, amount, decision and finding with no horizontal scroll.

### W8. The analyst workflow is not built for a queue of 80–150 a day
- **Evidence:**
  - `app/frontend/src/pages/InvoicePage.tsx` `ReviewPanel`: there is no save-and-next, no keyboard
    shortcuts, and "Your name" is free text.
  - `02-queue.png` columns have no due date, days to due, ageing or money at risk, although the
    source invoices carry due dates (`sources/DOC-0041.txt`) and the manager persona owns an SLA.
  - There is no bulk confirmation of auto-decisions.
- **User impact:** clicks and context switches per invoice. It is not credible to AP
  professionals as a daily tool.
- **Severity:** **medium**.
- **Recommendation:**
  - Save and open the next invoice in the queue.
  - Add A/R/H shortcuts.
  - Add due-date and value columns with a risk sort.
  - Allow a batch "confirm auto-approvals" with sampling.
- **Expected benefit:** measurable time per decision, which is the metric the business case
  depends on.
- **Effort:** S–M.
- **Acceptance criteria:**
  - An escalation can be decided and the next one opened with the keyboard alone.
  - The queue shows a due date and sorts by it.

### W9. The target customer and commercial wedge are vague, and the repo's own research says so
- **Evidence:**
  - `docs/competitive-landscape.md`: "It is not a new category… It is a feature set, not a
    company." Coupa, Tipalti, Stampli, Vic.ai and AppZen all describe the same pattern.
  - `docs/business-case.md` targets a "mid-sized enterprise" with 10,000 invoices a month, the
    segment the suites already own. The value range (£6,100–£15,500) hinges on the unmeasured A1.
  - There is no pricing hypothesis and no named buyer in the README. The landscape doc says the
    buyer is the controller, but the product is designed around the analyst.
- **User impact:** a sceptical buyer asks "why not my AP suite's agent?" and gets no answer.
- **Severity:** **medium**.
- **Recommendation:**
  - Choose one ideal customer: either the governance and trust layer sold to controllers, or
    mid-market teams on an ERP without an AP suite.
  - State the single pilot metric (escalation handling time) and a rough price hypothesis.
  - For job applications, add a short private note on how the patterns transfer to other
    domains, such as multi-property vendor invoices and payout reconciliation, without rebranding
    the product.
- **Expected benefit:** a sharper answer to "who would buy this and why now?"
- **Effort:** S.
- **Acceptance criteria:**
  - The README names one ideal customer, one buyer, one pilot success metric and a price
    hypothesis, each labelled as an assumption.

### W10. The AI contribution is hard to see, so it reads as a rules engine with an LLM add-on
- **Evidence:**
  - The README "How it works" table shows the model in four places, but on the demo's clean text
    inputs its effect is invisible.
  - Only the GR-notes checkmark says "read by the AI model". Model-written sentences are not
    marked, and the number-guard's discards are not shown (`04-invoice-escalated-e02.png`).
  - No demo case shows messy input that rules fail on and the model handles.
- **User impact:** for an "AI-first" builder role, the reviewer cannot see the AI earning its
  place or failing safely.
- **Severity:** **medium**.
- **Recommendation:**
  - Mark model-authored text in the brief.
  - Show the fallback ("model unavailable → rules said X") and any sentence the guard rejected.
  - Include two or three messy demo inputs, such as a free-text note like "Box 3 damaged,
    returned 5", a scanned layout, or a PO number written differently, with a side-by-side
    comparison of rules only and rules plus model.
- **Expected benefit:** directly demonstrates "where AI helps, where it fails, how I check it".
- **Effort:** M.
- **Acceptance criteria:**
  - Every brief visibly separates rule-derived facts from model-written text.
  - At least two demo invoices show a case where the model changed the outcome, and one where the
    guard or fallback stopped it.

---

## The 3 strongest aspects

1. **Real evidence of checking AI's work.** An outside AI audit found six kinds of wrong approval
   that the synthetic data could not contain. All were fixed with hand-written tests
   (`tests/test_payment_safety.py`, DEF-17–23). A live run exposed a missing 503 retry. The model
   cannot clear a delivery warning (D-20), and model sentences quoting unverified numbers are
   discarded. Both CI gates assert zero false approvals. This is the best match to Guesty's "you
   know where AI fails".
2. **Mature autonomy judgement, made concrete.** D-18, refusing to reach the 40–60% target by
   paying £290,284 of wrong bills, is a memorable interview story. So is D-16, where the candidate
   realised a low override rate shows correct labelling, not permission to pay. The policy sandbox
   turns "how much autonomy?" into named invoices and pounds. Asymmetric thresholds and treating
   authority separately from confidence are sound.
3. **A shipped, honest artefact with a well-designed review screen.** The public demo needs no
   install or key. The brief is structured as found, could not resolve, recommended action,
   checked and evidence. The line table highlights differences. Overrides need a reason code only
   when the analyst actually disagrees (D-12). Limitations are stated plainly: research not run,
   circular synthetic data, "a feature set, not a company". That candour builds trust, as long as
   the headline numbers and UI labels are brought into line with it (W3, W5).
