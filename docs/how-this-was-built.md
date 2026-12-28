# How this was built, and who did what

Recruiters asked for a portfolio piece "built yourself" with AI tools. This page says plainly which parts were done by the author and which by AI.

## Tools

- **Claude Code**, an AI coding agent, wrote most of the code, tests and first drafts of the documents in this repository, working in sessions directed by the author. Commits it made carry a `Co-Authored-By: Claude` trailer, so `git log` shows which commits it wrote.
- **A separate Claude research session** produced the independent desk research of December 2026: customer evidence, competitors, the property workflow and commercial viability. The author ran it apart from the development work, so its findings could challenge the build. How they were used: `docs/research/research-to-implementation-log.md`.
- **Gemini 3 Flash** (free tier) read invoice documents in the 27-invoice live pilot. Its recorded responses are what demo mode replays.

## What the author decided

Verifiable from the project history:
- the product brief and PRD the build started from;
- which improvements to make, in what order, and with what constraints. Examples:
  - no branding for any one company;
  - no paid API runs without approval;
  - no fabricated evidence;
  - keep shadow mode and the policy sandbox prominent;
  - never auto-approve when a mandatory check did not run;
- approval of scope changes, such as adding the billback auditor and owner-charge explanations;
- when to merge, push or deploy. None of these happen without the author's explicit approval;
- commissioning an independent research exercise, and directing that the build be reassessed against it.

## What the AI did

- **Code and tests.** Wrote the code, tests, evaluation scripts, prototypes and screenshots.
- **First drafts.** Drafted decision-log entries, briefs and reports for the author.
- **Reviews.** Ran simulated reviews: subagents playing a hiring manager, a designer, an AP analyst and others. These are **simulated perspectives, not real people**, so their reports are not published here.

## What no one has done yet

- No user, customer or company has used this product or been interviewed about it.
- The reliance experiment (`docs/research/reliance-experiment.md`) is built but has not been run with people.

*The author should edit this page to reflect their own account of the work. It was drafted from the project history.*
