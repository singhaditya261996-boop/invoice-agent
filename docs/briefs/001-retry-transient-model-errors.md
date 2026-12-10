# 001 — Retry transient model errors

Status: shipped in `b465779` (1 October 2026) · Written afterwards, from the defect report and the
change, to show the format on a real fix.

## Problem

The third sitting of the live pilot hit `503 UNAVAILABLE` from an overloaded model. The client
retried throttling (`429`) but treated a `503` as permanent, so five model calls fell straight
through to the rule-based fallback and three invoices that the model could have read were sent to an
analyst for manual entry ([DEF-04](../acceptance/defect-log.md#def-04)).

Nothing unsafe happened — the fallback did its job — but each unnecessary manual entry costs an
analyst a few minutes, and a model that is available for the next request is being treated as
unavailable for good. The stubbed tests could not show this; only a live run did.

The same investigation found that latency figures were distorted: retried calls included the
backoff wait, and replayed calls returned in milliseconds ([DEF-05](../acceptance/defect-log.md#def-05)).

## Hypothesis

We believe retrying transient server errors with backoff will remove unnecessary manual entries
caused by brief provider outages. We will know when a re-run of the affected sitting reads the
invoices that previously fell back. If errors persist past the retries, the fallback still applies.

## Scope

- Treat `5xx`, `unavailable`, `overloaded` and `internal error` as retryable, alongside throttling.
- Record how many attempts each model call took.
- Exclude replayed and retried calls from the latency metric, and report how many invoices the
  median was measured on.

## Out of scope — leave alone

- The fallback itself. It is correct; the bug is that it was reached too early.
- Retry counts and backoff for throttling, which already worked.
- The Claude client: the Anthropic SDK retries transient errors itself.

## Acceptance criteria

1. A call that fails once with `503` and then succeeds returns the model's answer, with no error
   recorded and `attempts == 2`.
2. A call that keeps failing still falls back to rules after the final retry.
3. A non-transient error (for example, an invalid request) is not retried.
4. The latency median excludes any invoice with a replayed or retried call, and the report states
   the number of invoices it was measured on.

## Edge cases

- Error text varies by SDK version: match on status codes and on the provider's words for the
  condition, case-insensitively.
- A sitting where every call was replayed has no latency to report: show "not measured", not 0 s.

## Rollout and reversal

No flag: the change only affects how long the client waits before falling back. Reverting the
commit restores the previous behaviour.

## Done means

- `test_gemini_retries_transient_errors_then_succeeds` and `test_gemini_failure_falls_back_to_rules`
  pass; `test_latency_ignores_replayed_and_retried_calls` covers criterion 4 (added during the
  December acceptance pass, which found it missing).
- The pilot is re-run with `--reuse-recorded`; result: all but one of the affected invoices read.
- Failure taxonomy and evaluation summary say a live run found this.
