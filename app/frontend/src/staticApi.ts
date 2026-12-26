// Backend-free implementation of the API client for the hosted demo (VITE_DEMO_DATA=1).
//
// The data in public/demo was produced by driving the real API through its own endpoints, so these
// responses match the live ones. What cannot be faked is persistence: reviews are kept in this
// browser only, and anything that would process a new invoice is unavailable without a server.

import type {
  Action, BatchSummary, BillbackEvent, BillbackView, Dashboard, Decision, FeedbackReport, GoodsReceipt,
  PolicySimulation, PurchaseOrder, ResultDetail, ResultFilters, ResultRow, Review, ReviewBody, Role,
} from "./api";
import type { Status } from "./format";
import { ApiError } from "./api";
import { scenarioKey, type PolicyIndices } from "./policy";

const BASE = `${import.meta.env.BASE_URL}demo/`;
const HISTORY_KEY = "invoice-agent.demo-history";

async function file<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new ApiError(res.status, `not found in the demo data: ${path}`);
  return res.json() as Promise<T>;
}

/** Every decision made in this browser, per invoice, oldest first. */
function storedHistory(): Record<string, Review[]> {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) ?? "{}") as Record<string, Review[]>;
  } catch {
    return {};
  }
}

function storeReview(review: Review): void {
  const all = storedHistory();
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify({ ...all, [review.doc_id]: [...(all[review.doc_id] ?? []), review] }));
  } catch {
    /* private browsing: the review still applies to this page view */
  }
}

// Mirrors app/reasons.py status(): the hosted demo has no server to compute it.
function statusOf(action: Action, review: Review | undefined): Status {
  if (!review) return action === "auto_approve" ? "auto_approved" : action === "auto_reject" ? "auto_rejected" : "to_decide";
  return ({ approve: "done", reject: "done", hold: "waiting", request_credit_note: "waiting",
    send_to_approver: "with_approver" } as const)[review.decision];
}

const BILLBACK_KEY = "invoice-agent.demo-billback";

function billbackEvents(): BillbackEvent[] {
  try {
    return JSON.parse(localStorage.getItem(BILLBACK_KEY) ?? "[]") as BillbackEvent[];
  } catch {
    return [];
  }
}

function storeBillback(e: BillbackEvent): BillbackEvent {
  try {
    localStorage.setItem(BILLBACK_KEY, JSON.stringify([...billbackEvents(), e]));
  } catch {
    /* storage unavailable */
  }
  return e;
}

const unavailable = (what: string) =>
  Promise.reject(new ApiError(501, `${what} needs the API. Run it locally with "make demo" — the hosted demo `
    + `replays a fixed batch.`));

const NEEDS_NOTE: Decision[] = ["reject", "hold", "request_credit_note"];

export const staticApi = {
  config: () => file<unknown>("config.json") as Promise<never>,
  batches: () => file<BatchSummary[]>("batches.json"),
  batch: async (_id: string): Promise<BatchSummary> => {
    const b = await file<BatchSummary>("batch.json");
    const rows = await staticApi.results(_id, { limit: 1000 });
    const counts: Partial<Record<Status, number>> = {};
    for (const r of rows) counts[r.status] = (counts[r.status] ?? 0) + 1;
    return { ...b, counts, pending_review: counts.to_decide ?? 0 };
  },

  results: async (_id: string, f: ResultFilters): Promise<ResultRow[]> => {
    const history = storedHistory();
    let rows = (await file<ResultRow[]>("results.json")).map((r) => {
      const review = history[r.doc_id]?.at(-1);
      return review ? { ...r, review: review.decision, is_override: review.is_override, status: statusOf(r.action, review) } : r;
    });
    rows = rows.filter((r) =>
      (f.code === undefined || r.code === f.code)
      && (f.action === undefined || r.action === f.action)
      && (f.band === undefined || r.band === f.band)
      && (f.status === undefined || r.status === f.status)
      && (f.reviewed === undefined || (r.review !== null) === f.reviewed));
    if (f.sort === "confidence") rows.sort((a, b) => a.confidence - b.confidence);
    if (f.sort === "due") rows.sort((a, b) => (a.due_date ?? "9999").localeCompare(b.due_date ?? "9999")
      || Number(b.total_amount ?? 0) - Number(a.total_amount ?? 0));
    const offset = f.offset ?? 0;
    return rows.slice(offset, offset + (f.limit ?? 100));
  },

  result: async (_id: string, doc: string): Promise<ResultDetail> => {
    const detail = await file<ResultDetail>(`results/${doc}.json`);
    const history = [...(detail.history ?? []), ...(storedHistory()[doc] ?? [])];
    const review = history.at(-1) ?? null;
    return { ...detail, history, review, status: statusOf(detail.result.classification.action, review ?? undefined) };
  },

  decisions: async (_id: string): Promise<Review[]> => Object.values(storedHistory()).flat(),
  decisionsUrl: (_id: string) => `${BASE}decisions.csv`,

  dashboard: async (_id: string): Promise<Dashboard> => {
    const dashboard = await file<Dashboard>("dashboard.json");
    const reviews = Object.values(storedHistory()).map((h) => h.at(-1)!).filter(Boolean);
    if (reviews.length === 0) return dashboard;
    const overrides = reviews.filter((r) => r.is_override);
    const reversed = overrides.filter((r) =>
      (r.original_action === "auto_approve" && r.decision !== "approve")
      || (r.original_action === "auto_reject" && r.decision !== "reject"));
    const reasons: Record<string, number> = {};
    for (const r of overrides) if (r.reason) reasons[r.reason] = (reasons[r.reason] ?? 0) + 1;
    return {
      ...dashboard,
      reviewed: reviews.length,
      pending_review: Math.max(0, dashboard.pending_review
        - reviews.filter((r) => r.original_action === "escalate").length),
      overrides: overrides.length,
      override_rate: overrides.length / dashboard.invoices,
      reversed_autonomous_decisions: reversed.length,
      override_reasons: reasons,
    };
  },

  // The same rules the server enforces (app/api/main.py), so the hosted demo cannot do what the product forbids.
  review: async (_id: string, doc: string, body: ReviewBody): Promise<Review> => {
    const detail = await staticApi.result(_id, doc);
    const c = detail.result.classification;
    if (NEEDS_NOTE.includes(body.decision) && (body.note ?? "").trim().length < 3) {
      throw new ApiError(422, "say why: a note is required to reject, hold or request a credit note");
    }
    if (body.decision === "approve" && detail.needs_approver && body.role !== "approver") {
      throw new ApiError(403, `approving needs the approver role: ${detail.needs_approver} (D-21)`);
    }
    const code = detail.result.classification.code;
    if (body.decision === "approve" && code !== null && code !== "clean" && code !== "E01"
      && (body.note ?? "").trim().length < 3) {
      throw new ApiError(422, "say why: a note is required to approve an invoice with an exception (D-28)");
    }
    const sender = [...detail.history].reverse().find((h) => h.decision === "send_to_approver");
    if (body.decision === "approve" && sender && sender.analyst.trim().toLowerCase() === body.analyst.trim().toLowerCase()) {
      throw new ApiError(403, "the person who sent this for approval cannot also approve it (D-21)");
    }
    const newCode = (body.new_code ?? c.code) as Review["new_code"];
    const isOverride = (c.code !== null && newCode !== c.code)
      || (c.action === "auto_approve" && body.decision !== "approve")
      || (c.action === "auto_reject" && body.decision !== "reject");
    if (isOverride && !body.reason) {
      throw new ApiError(422, "a reason code is required when overriding the agent (D-05)");
    }
    const last = detail.history.at(-1);
    if (last && last.decision === body.decision && last.analyst === body.analyst && (last.note ?? null) === (body.note ?? null)
      && Date.now() - new Date(last.created_at).getTime() < 10_000) return last;
    const review: Review = {
      doc_id: doc, original_code: c.code, original_action: c.action as Action, new_code: newCode,
      decision: body.decision, is_override: isOverride, reason: body.reason ?? null, note: body.note ?? null,
      analyst: body.analyst, role: body.role, created_at: new Date().toISOString(),
    };
    storeReview(review);
    return review;
  },

  // Billback scenario: the frozen view plus decisions kept in this browser.
  billback: async (): Promise<BillbackView> => {
    const v = await file<BillbackView>("billback.json");
    const events = billbackEvents();
    const items = v.items.map((i) => {
      const history = [...i.history, ...events.filter((e) => e.kind === "item" && e.subject === i.id)];
      return { ...i, history, resolution: history.at(-1) ?? null };
    });
    const resolution = new Map(items.filter((i) => i.resolution).map((i) => [i.id, i.resolution!]));
    const charges = v.owner_charges.map((c) => {
      const mine = events.filter((e) => e.kind === "explanation" && e.subject === c.chargeId);
      const last = mine.at(-1);
      const edit = [...mine].reverse().find((e) => e.decision === "edit");
      const res = resolution.get(c.itemId);
      const unresolved = res ? [] : c.unresolved;  // mirrors scenarios/str_billback/api.py
      if (res?.decision === "correct" && !(edit && edit.created_at > res.created_at)) {
        unresolved.push("the record was corrected; edit the explanation to match before approving");
      }
      return { ...c, unresolved, state: (last?.decision ?? c.state) as typeof c.state, text: edit?.text ?? c.text,
        edited_by: edit ? edit.analyst : c.edited_by };
    });
    return { ...v, items, owner_charges: charges,
      summary: { ...v.summary, resolved: items.filter((i) => i.status !== "clean" && i.resolution).length } };
  },
  billbackReview: async (id: string, body: { decision: "approve" | "correct"; note?: string; corrected_amount?: string;
    analyst: string; role: Role }): Promise<BillbackEvent> => {
    const item = (await staticApi.billback()).items.find((i) => i.id === id);
    if (item && item.status !== "clean" && (body.note ?? "").trim().length < 3) {
      throw new ApiError(422, "say why: a note is required to approve or correct a flagged or unchecked record");
    }
    return storeBillback({ subject: id, kind: "item", decision: body.decision, note: body.note ?? null,
      corrected_amount: body.corrected_amount ?? null, text: null, analyst: body.analyst, role: body.role,
      actor_type: "person", settings_version: "hosted-demo", created_at: new Date().toISOString() });
  },
  billbackExplanation: async (chargeId: string, body: { decision: "approve" | "edit"; text?: string; analyst: string }) => {
    const c = (await staticApi.billback()).owner_charges.find((x) => x.chargeId === chargeId);
    if (body.decision === "approve" && c?.unresolved.length) {
      throw new ApiError(409, "resolve the flagged record behind this charge first: " + c.unresolved.join("; "));
    }
    return storeBillback({ subject: chargeId, kind: "explanation", decision: body.decision, note: null,
      corrected_amount: null, text: body.text ?? null, analyst: body.analyst, role: "analyst", actor_type: "person",
      settings_version: "hosted-demo", created_at: new Date().toISOString() });
  },
  billbackAuditUrl: () => `${BASE}billback.json`,

  purchaseOrder: (_id: string, po: string) => file<PurchaseOrder>(`purchase-orders/${po}.json`),
  goodsReceipt: (_id: string, po: string) => file<GoodsReceipt>(`goods-receipts/${po}.json`),
  source: async (_id: string, doc: string) => {
    const res = await fetch(`${BASE}sources/${doc}.txt`);
    if (!res.ok) throw new ApiError(res.status, "source not found");
    return { type: "text/plain", text: await res.text() };
  },
  // A simulated review history, so the demo can show the loop working: one batch cannot supply the
  // 40 reviews per category the recommendation requires.
  feedback: (_id: string) => file<FeedbackReport>("feedback.json"),

  // Precomputed at build time: the hosted demo has no server to re-run a batch.
  simulate: (_id: string, indices: PolicyIndices) =>
    file<PolicySimulation>(`policy/${scenarioKey(indices)}.json`),
  auditUrl: (_id: string, _action?: Action) => `${BASE}audit.csv`,

  // The hosted batch is not shadowed (brief 002), so the dashboard never asks for this.
  shadow: () => unavailable("Shadow mode"),
  createDemo: () => unavailable("Starting a batch"),
  createBatch: () => unavailable("Uploading a batch"),
  scoreInvoice: () => unavailable("Scoring a new invoice"),
  uploadDocument: () => unavailable("Uploading a document"),
};
