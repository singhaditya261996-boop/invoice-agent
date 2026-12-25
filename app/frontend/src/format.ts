import type { Action, Band, Code, Decision, Mode, OverrideReason } from "./api";

export const CODE_LABELS: Record<Code, string> = {
  clean: "Clean match",
  E01: "Amount within tolerance",
  E02: "Amount over tolerance",
  E03: "Quantity variance",
  E04: "Duplicate invoice",
  E05: "Missing PO reference",
  E06: "PO already closed",
  E07: "Tax calculation error",
  E08: "Supplier name mismatch",
};

export const ACTION_LABELS: Record<Action, string> = {
  auto_approve: "Auto-approved",
  auto_reject: "Auto-rejected",
  escalate: "Escalated",
};

/** D-17 shadow mode: what the agent would have done, in the queue and on the invoice. */
export const PROPOSAL_LABELS: Record<Action, string> = {
  auto_approve: "Would approve",
  auto_reject: "Would reject",
  escalate: "Would escalate",
};

export const DECISION_LABELS: Record<Decision, string> = {
  approve: "Approve", reject: "Reject", hold: "Hold", send_to_approver: "Send to approver",
  request_credit_note: "Request credit note",
};

/** Past tense, for history and confirmations. */
export const DECISION_DONE: Record<Decision, string> = {
  approve: "Approved", reject: "Rejected", hold: "Put on hold", send_to_approver: "Sent to approver",
  request_credit_note: "Credit note requested",
};

export const DECISION_HELP: Record<Decision, string> = {
  approve: "Release for payment at the invoiced amount.",
  reject: "Refuse the invoice. The supplier must reissue it.",
  hold: "Waiting for something: a goods receipt, or an answer from the supplier.",
  send_to_approver: "Pass to someone with authority to approve it.",
  request_credit_note: "Ask the supplier to credit the difference.",
};

export type Status = "to_decide" | "waiting" | "with_approver" | "done" | "auto_approved" | "auto_rejected";

export const STATUS_LABELS: Record<Status, string> = {
  to_decide: "To decide", waiting: "Waiting", with_approver: "With approver", done: "Done",
  auto_approved: "Approved automatically", auto_rejected: "Rejected automatically",
};

/** Words that change with the dataset: a property manager has rate cards and task logs, not POs and goods receipts. */
export function terms(domain: string | undefined) {
  return domain === "property"
    ? { po: "Rate card or work order", poShort: "Rate card", received: "Completed tasks", receivedShort: "Done",
        gr: "Task log", costCentre: "Property" }
    : { po: "Purchase order", poShort: "PO", received: "Goods received", receivedShort: "Received", gr: "Goods receipt",
        costCentre: "Cost centre" };
}

export const BAND_LABELS: Record<Band, string> = { green: "High", amber: "Medium", red: "Low" };

export const MODE_LABELS: Record<Mode, { label: string; help: string }> = {
  demo: { label: "Demo", help: "Cached model responses. No API cost, deterministic." },
  live: { label: "Live", help: "Real Claude API calls. Needs an API key on the server; costs money." },
  offline: { label: "Rules only", help: "No model. Rule-based fallbacks for every AI step." },
};

export const REASON_LABELS: Record<OverrideReason, string> = {
  agent_misidentified_po: "Agent matched the wrong PO",
  amount_difference_is_contractual_adjustment: "Amount difference is a contractual adjustment",
  not_actually_a_duplicate: "Not actually a duplicate",
  wrong_exception_category: "Wrong exception category",
  partial_delivery_confirmed_offline: "Partial delivery confirmed offline",
  supplier_name_variant_acceptable: "Supplier name variant is acceptable",
  extraction_error: "Invoice was read incorrectly",
  other: "Other (explain in note)",
};

const gbpFormat = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });

/** Money in the invoice's own currency. Never assume pounds. */
export function money(value: string | number | null | undefined, currency = "GBP", signed = false): string {
  if (value === null || value === undefined || value === "") return "—";
  const n = Number(value);
  const text = new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(Math.abs(n));
  return `${n < 0 ? "−" : signed && n > 0 ? "+" : ""}${text}`;
}

export function dueLabel(due: string | null | undefined, today = new Date()): { text: string; late: boolean } {
  if (!due) return { text: "", late: false };
  const days = Math.round((new Date(due).getTime() - new Date(today.toDateString()).getTime()) / 86_400_000);
  // Synthetic data can be months old; "300 days overdue" on every row is noise, so show the date instead.
  if (days < -60) return { text: `Due ${new Date(due).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}`, late: false };
  if (days < 0) return { text: `${-days} day${days === -1 ? "" : "s"} overdue`, late: true };
  if (days === 0) return { text: "Due today", late: true };
  if (days === 1) return { text: "Due tomorrow", late: true };
  return { text: `Due in ${days} days`, late: false };
}

export function gbp(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  return gbpFormat.format(Number(value));
}

export function pct(value: number, digits = 0): string {
  return `${(value * 100).toFixed(digits)}%`;
}

export function date(value: string): string {
  return new Date(value).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export function codeLabel(code: Code | null): string {
  return code ? CODE_LABELS[code] : "Not classified";
}
