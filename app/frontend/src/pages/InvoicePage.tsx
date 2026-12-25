import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import {
  api, type Code, type Decision, type GoodsReceipt, type InvoiceResult, type OverrideReason, type PurchaseOrder,
  type ResultDetail, type Review,
} from "../api";
import { Button, ErrorNote, Kbd, Loading, Source, inputClass } from "../components/ui";
import {
  CODE_LABELS, codeLabel, date, DECISION_DONE, DECISION_HELP, DECISION_LABELS, dueLabel, money, pct, PROPOSAL_LABELS,
  REASON_LABELS, STATUS_LABELS, terms, type Status,
} from "../format";
import { useAsync } from "../hooks";
import { loadDraft, saveDraft, useIdentity } from "../identity";

/** Decisions that stop or delay payment must say why (D-21). */
const NEEDS_NOTE: Decision[] = ["reject", "hold", "request_credit_note"];
const ORDER: Decision[] = ["approve", "request_credit_note", "send_to_approver", "hold", "reject"];
const KEYS: Record<Decision, string> = {
  approve: "A", request_credit_note: "C", send_to_approver: "S", hold: "H", reject: "R",
};
const NOTE_HINT: Record<Decision, string> = {
  approve: "Why it is acceptable to pay as billed",
  reject: "Why it is refused, e.g. duplicate of INV-1042",
  hold: "What you are waiting for, and from whom",
  send_to_approver: "Optional: what the approver should look at",
  request_credit_note: "What the credit note should cover",
};

/** Kept as a seam: every batch is accounts payable now, so text is shown as written. */
export function localise(text: string, _domain?: string): string {
  return text;
}

export function StatusChip({ status }: { status: Status }) {
  const tone: Record<Status, string> = {
    to_decide: "border-ink text-ink",
    waiting: "border-wait/40 bg-wait-bg text-wait",
    with_approver: "border-wait/40 bg-wait-bg text-wait",
    done: "border-ok/30 bg-ok-bg text-ok",
    auto_approved: "border-baseline text-ink-2",
    auto_rejected: "border-baseline text-ink-2",
  };
  return (
    <span className={`inline-block whitespace-nowrap rounded-[2px] border px-1.5 py-px text-[11px] font-medium ${tone[status]}`}>
      {STATUS_LABELS[status]}
    </span>
  );
}

// ------------------------------------------------------------------------ the investigation screen

export function Investigation({ batchId, docId, domain, onDecided, backHref }: {
  batchId: string; docId: string; domain?: string; onDecided: (d: Decision) => void; backHref: string;
}) {
  const detail = useAsync(() => api.result(batchId, docId), [batchId, docId]);
  if (detail.error) return <div className="p-6"><ErrorNote message={detail.error} /></div>;
  if (!detail.data) return <Loading />;
  return (
    <Loaded d={detail.data} batchId={batchId} domain={domain} backHref={backHref}
      onDecided={(decision) => { detail.reload(); onDecided(decision); }} />
  );
}

function Loaded({ d, batchId, domain, onDecided, backHref }: {
  d: ResultDetail; batchId: string; domain?: string; onDecided: (d: Decision) => void; backHref: string;
}) {
  const r = d.result;
  const inv = r.extraction.invoice;
  const po = r.match?.matched_po ?? null;
  const gr = r.validation?.goods_receipt ?? null;
  const t = terms(domain);
  const cur = inv?.currency ?? "GBP";
  const due = dueLabel(inv?.due_date);

  return (
    <div className="xl:grid xl:grid-cols-[minmax(0,1fr)_360px]">
      <div className="min-w-0">
        <article className="space-y-7 px-4 pb-48 pt-4 sm:px-7 lg:pb-8 lg:pt-6">
          <a href={backHref} className="link text-sm text-ink-2 lg:hidden">← Queue</a>
          <header>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className="eyebrow">Supplier invoice</span>
              <span className="ref text-ink-2">{r.invoice_number?.trim() || "no number"}</span>
              <StatusChip status={d.status as Status} />
            </div>
            <h1 className="mt-1 text-[22px] font-semibold leading-tight tracking-tight">
              {inv?.supplier_name ?? "Invoice not read"}
            </h1>
            {inv && (
              <p className="mt-1 text-ink-2">
                <span className="money font-medium text-ink">{money(inv.total_amount, cur)}</span> incl. VAT
                {" · "}dated {date(inv.invoice_date)}
                {due.text && <> · <span className={due.late ? "font-medium text-bad" : ""}>{due.text}</span></>}
                {po && <> · {t.poShort} <span className="ref">{po.po_number}</span></>}
                {po && <> · {t.costCentre}: {po.cost_centre}</>}
              </p>
            )}
          </header>

          <Verdict d={d} domain={domain} cur={cur} />
          {inv && <Reconciliation r={r} po={po} gr={gr} difference={d.difference} cur={cur} domain={domain} />}

          <div className="grid gap-7 md:grid-cols-2">
            <Checks d={d} domain={domain} />
            <Findings r={r} patterns={d.patterns} domain={domain} />
          </div>

          {inv && <Lines r={r} po={po} gr={gr} cur={cur} domain={domain} />}
          <History d={d} />
          <AuditRecord r={r} />
          <div className="xl:hidden"><Evidence batchId={batchId} d={d} domain={domain} /></div>
        </article>
        <DecisionBar key={r.doc_id} d={d} batchId={batchId} domain={domain} onDecided={onDecided} />
      </div>
      <aside className="hidden border-l border-line xl:block">
        <div className="sticky top-0 max-h-screen overflow-auto px-5 py-6">
          <Evidence batchId={batchId} d={d} domain={domain} />
        </div>
      </aside>
    </div>
  );
}

// ------------------------------------------------------------------------ verdict and reconciliation

function Verdict({ d, domain, cur }: { d: ResultDetail; domain?: string; cur: string }) {
  const r = d.result;
  const b = r.brief;
  const hasMoney = d.difference !== null && Number(d.difference) !== 0;
  const clean = r.classification.code === "clean";
  const shown = money(Math.abs(Number(d.difference ?? 0)), cur);
  return (
    <section aria-label="Verdict" className="border-l-[3px] pl-4"
      style={{ borderColor: clean ? "var(--color-ok)" : hasMoney ? "var(--color-bad)" : "var(--color-ink)" }}>
      <p className={`text-[21px] font-semibold leading-snug tracking-tight ${hasMoney ? "text-bad" : ""}`}>
        {localise(d.reason, domain)}
        {hasMoney && !d.reason.includes(shown) && <span className="money"> ({money(d.difference, cur, true)})</span>}
      </p>
      <p className="mt-1.5 max-w-2xl text-ink-2">
        {b ? stripPrefix(localise(b.summary, domain)) : r.classification.rationale}{" "}
        <Source kind={b?.narrative_source === "ai" ? "ai" : "rules"} className="ml-1 align-[1px]" />
      </p>
      <p className="mt-2 text-sm text-ink-2">
        <span className="font-medium text-ink">Suggested next step: {DECISION_LABELS[d.recommended]}.</span>{" "}
        {localise(d.recommended_why, domain)} <Source kind="rules" className="ml-1" />
      </p>
    </section>
  );
}

function stripPrefix(summary: string): string {
  return summary.replace(/^Invoice .+? from .+?: /, "");
}

const key = (s: string) => s.toLowerCase().replace(/[^\w\s]/g, " ").replace(/\s+/g, " ").trim();

function receivedValue(po: PurchaseOrder | null, gr: GoodsReceipt | null): number | null {
  if (!po || !gr) return null;
  const got = new Map(gr.line_items.map((l) => [key(l.description), Number(l.quantity_received)]));
  return po.line_items.reduce((sum, l) => sum + (got.get(key(l.description)) ?? 0) * Number(l.unit_price), 0);
}

function Reconciliation({ r, po, gr, difference, cur, domain }: {
  r: InvoiceResult; po: PurchaseOrder | null; gr: GoodsReceipt | null; difference: string | null; cur: string;
  domain?: string;
}) {
  const inv = r.extraction.invoice!;
  const t = terms(domain);
  const received = receivedValue(po, gr);
  const diff = difference === null ? null : Number(difference);
  const cells: { label: string; value: ReactNode; source: "extracted" | "document" | "calculated"; flag?: boolean }[] = [
    { label: "Invoiced, net", value: money(inv.subtotal, cur), source: "extracted" },
    { label: `${t.poShort}, authorised`, value: po ? money(po.total_amount, cur) : "No match", source: "document",
      flag: !!po && Number(po.total_amount) !== Number(inv.subtotal) },
    { label: `${t.received}, valued`, value: received === null ? (po ? "Nothing on file" : "—") : money(received, cur),
      source: "calculated", flag: received !== null && Math.abs(received - Number(inv.subtotal)) > 0.005 },
    { label: "At stake", value: diff === null ? "—" : diff === 0 ? money(0, cur) : money(diff, cur, true),
      source: "calculated", flag: !!diff },
  ];
  return (
    <section aria-label="Reconciliation">
      <h2 className="section-title">Three-way match</h2>
      <dl className="grid grid-cols-2 border-y border-ink sm:grid-cols-4">
        {cells.map((c, i) => (
          <div key={c.label} className={`px-3 py-3 ${i % 2 ? "border-l border-line" : ""}
            ${i >= 2 ? "border-t border-line sm:border-t-0" : ""} ${i === 2 ? "sm:border-l" : ""}
            ${i === 3 ? "bg-wash" : ""}`}>
            <dt className="text-xs text-ink-2">{c.label}</dt>
            <dd className={`money mt-0.5 text-lg font-semibold leading-tight
              ${c.flag && i === 3 ? "text-bad" : c.flag ? "underline decoration-bad decoration-2 underline-offset-4" : ""}`}>
              {c.value}
            </dd>
            <dd className="mt-0.5"><Source kind={c.source} /></dd>
          </div>
        ))}
      </dl>
      <p className="mt-1.5 text-xs text-muted">Net amounts, before VAT. Underlined figures differ from what was invoiced.
        {" "}"At stake" is the amount behind the main finding, worked out by the checks.</p>
    </section>
  );
}

// ------------------------------------------------------------------------ checks and findings

function Checks({ d, domain }: { d: ResultDetail; domain?: string }) {
  const groups: { key: "failed" | "not_checked" | "passed"; title: string; icon: string; tone: string }[] = [
    { key: "failed", title: "Found a problem", icon: "✕", tone: "text-bad" },
    { key: "not_checked", title: "Not checked", icon: "–", tone: "text-wait" },
    { key: "passed", title: "Passed", icon: "✓", tone: "text-ok" },
  ];
  return (
    <section aria-label="Checks">
      <h2 className="section-title">Checks</h2>
      <div className="space-y-4">
        {groups.map((g) => {
          const items = d.checks.filter((c) => c.outcome === g.key);
          if (!items.length) return null;
          const reasons = [...new Set(items.map((c) => c.source))];
          if (g.key === "not_checked" && items.length > 2 && reasons.length === 1) {
            // One cause, many checks: say it once, list the checks underneath.
            return (
              <div key={g.key}>
                <h3 className={`mb-1 text-xs font-semibold ${g.tone}`}>{g.title} · {items.length}</h3>
                <p className="flex gap-2.5"><span aria-hidden className={`w-3 shrink-0 text-center font-semibold ${g.tone}`}>–</span>
                  <span>{items.length} checks could not run: {reasons[0]}. Verify by hand.
                    <details className="text-xs text-ink-2"><summary className="cursor-pointer">Which checks</summary>
                      {items.map((c) => c.label).join(" · ")}</details></span></p>
              </div>
            );
          }
          return (
            <div key={g.key}>
              <h3 className={`mb-1 text-xs font-semibold ${g.tone}`}>{g.title} · {items.length}</h3>
              <ul className="space-y-1.5">
                {items.map((c, i) => (
                  <li key={i} className="flex gap-2.5">
                    <span aria-hidden className={`w-3 shrink-0 text-center font-semibold ${g.tone}`}>{g.icon}</span>
                    <span className="min-w-0 flex-1">
                      <span className={g.key === "failed" ? "font-medium" : ""}>{localise(c.label, domain)}</span>
                      <span className="block text-xs text-muted">
                        {g.key === "not_checked" ? `Could not run: ${c.source}. Verify by hand.` : localise(c.source, domain)}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
      {d.checks.some((c) => c.outcome === "not_checked") && (
        <p className="mt-2 text-xs text-ink-2">A check that could not run never counts towards approval. The agent will not
          approve this on its own.</p>
      )}
    </section>
  );
}

function Findings({ r, patterns, domain }: { r: InvoiceResult; patterns: string[]; domain?: string }) {
  const b = r.brief;
  const ai = b?.narrative_source === "ai";
  return (
    <section aria-label="Findings" className="space-y-4">
      <div>
        <h2 className="section-title">What the checks found</h2>
        {b ? (
          <ul className="list-disc space-y-1 pl-4">
            {b.what_i_found.map((x, i) => <li key={i}>{localise(x, domain)}</li>)}
          </ul>
        ) : <p>{r.classification.rationale}</p>}
        <Source kind="rules" className="mt-1" />
      </div>
      {patterns.length > 0 && (
        <div>
          <h3 className="eyebrow mb-1">Pattern</h3>
          {patterns.map((p, i) => <p key={i}>{localise(p, domain)}</p>)}
          <Source kind="calculated" />
        </div>
      )}
      {b && (
        <div className={ai ? "rounded-[3px] bg-ai-bg/60 p-3" : ""}>
          <h3 className="eyebrow mb-1">Still open</h3>
          <p>{localise(b.what_i_could_not_resolve, domain)}</p>
          <h3 className="eyebrow mb-1 mt-3">Advice</h3>
          <p>{localise(b.recommended_action, domain)}</p>
          <Source kind={ai ? "ai" : "rules"} className="mt-1" />
        </div>
      )}
    </section>
  );
}

function Lines({ r, po, gr, cur, domain }: {
  r: InvoiceResult; po: PurchaseOrder | null; gr: GoodsReceipt | null; cur: string; domain?: string;
}) {
  const inv = r.extraction.invoice!;
  const t = terms(domain);
  const poLines = new Map(po?.line_items.map((l) => [key(l.description), l]));
  const grLines = new Map(gr?.line_items.map((l) => [key(l.description), l]));
  const taxFlag = r.validation?.discrepancies.some((x) => x.check === "tax");
  return (
    <section aria-label="Lines">
      <h2 className="section-title">Line by line</h2>
      <div className="-mx-4 overflow-x-auto sm:mx-0">
        <table className="w-full min-w-[620px] text-sm">
          <thead className="text-left text-xs text-ink-2">
            <tr className="border-b border-ink">
              <th className="py-1.5 pl-4 pr-2 font-medium sm:pl-0">Line</th>
              <th className="px-2 text-right font-medium">Billed</th>
              <th className="px-2 text-right font-medium">Ordered</th>
              <th className="px-2 text-right font-medium">{t.receivedShort}</th>
              <th className="px-2 text-right font-medium">Price</th>
              <th className="px-2 text-right font-medium">{t.poShort} price</th>
              <th className="py-1.5 pl-2 pr-4 text-right font-medium sm:pr-0">Net</th>
            </tr>
          </thead>
          <tbody>
            {inv.line_items.map((l, i) => {
              const p = poLines.get(key(l.description));
              const g = grLines.get(key(l.description));
              const qtyOff = !!p && Number(p.quantity) !== Number(l.quantity);
              const recvOff = !!gr && (!g || Number(g.quantity_received) < Number(l.quantity));
              const priceOff = !!p && Number(p.unit_price) !== Number(l.unit_price);
              return (
                <tr key={i} className="border-b border-line">
                  <td className="py-2 pl-4 pr-2 sm:pl-0">
                    {l.description}
                    {!p && po && <span className="ml-1.5 text-xs font-medium text-bad">not on {t.poShort.toLowerCase()}</span>}
                  </td>
                  <Num v={Number(l.quantity)} />
                  <Num v={p ? Number(p.quantity) : "—"} off={qtyOff} />
                  <Num v={g ? Number(g.quantity_received) : gr ? 0 : "—"} off={recvOff} />
                  <Num v={money(l.unit_price, cur)} off={priceOff} />
                  <Num v={p ? money(p.unit_price, cur) : "—"} />
                  <Num v={money(l.total, cur)} className="pr-4 sm:pr-0" />
                </tr>
              );
            })}
          </tbody>
          <tfoot>
            <tr><td colSpan={6} className="pt-2 text-ink-2">Net</td><Num v={money(inv.subtotal, cur)} className="pr-4 pt-2 sm:pr-0" /></tr>
            <tr><td colSpan={6} className="text-ink-2">VAT</td><Num v={money(inv.tax_amount, cur)} off={taxFlag} className="pr-4 sm:pr-0" /></tr>
            <tr className="border-t border-ink font-semibold">
              <td colSpan={6} className="py-1.5">Total</td><Num v={money(inv.total_amount, cur)} className="pr-4 sm:pr-0" />
            </tr>
          </tfoot>
        </table>
      </div>
      <p className="mt-1.5 text-xs text-muted">Shaded figures differ from the invoice line. Lines are matched by description.</p>
    </section>
  );
}

function Num({ v, off, className = "" }: { v: ReactNode; off?: boolean; className?: string }) {
  return (
    <td className={`money whitespace-nowrap px-2 py-2 text-right ${off ? "bg-bad-bg font-semibold text-bad" : ""} ${className}`}>
      {off && <span className="sr-only">differs: </span>}{v}
    </td>
  );
}

// ------------------------------------------------------------------------ history and audit

function History({ d }: { d: ResultDetail }) {
  const r = d.result;
  const c = r.classification;
  return (
    <section aria-label="Decision history">
      <h2 className="section-title">History</h2>
      <ol className="relative space-y-3 border-l border-baseline pl-4">
        <li>
          <Dot />
          <p><span className="font-medium">Agent</span>{" "}
            {c.proposed_action ? `proposed: ${PROPOSAL_LABELS[c.proposed_action].toLowerCase()} (shadow mode)`
              : c.action === "escalate" ? "brought it to a person" : c.action === "auto_approve" ? "approved it automatically"
                : "rejected it automatically"}
            {" "}as {codeLabel(c.code).toLowerCase()}</p>
          <p className="text-xs text-muted">{new Date(r.processed_at).toLocaleString("en-GB")} · {r.mode} mode</p>
        </li>
        {d.history.map((h, i) => <HistoryItem key={i} h={h} />)}
        {d.history.length === 0 && c.action === "escalate" && (
          <li className="text-ink-2"><Dot hollow />No decision yet.</li>
        )}
      </ol>
    </section>
  );
}

function Dot({ hollow }: { hollow?: boolean }) {
  return <span aria-hidden className={`absolute -left-[4.5px] mt-[7px] size-2 rounded-full border border-ink
    ${hollow ? "bg-page" : "bg-ink"}`} />;
}

function HistoryItem({ h }: { h: Review }) {
  return (
    <li>
      <Dot />
      <p>
        <span className="font-medium">{h.analyst}</span>
        <span className="text-ink-2"> ({h.role === "approver" ? "approver" : "analyst"})</span>{" "}
        {DECISION_DONE[h.decision].toLowerCase()}
        {h.is_override && <span className="ml-1.5 text-xs font-medium text-wait">override</span>}
      </p>
      {h.note && <p className="mt-0.5 border-l-2 border-baseline pl-2 text-ink-2">“{h.note}”</p>}
      {h.reason && <p className="text-xs text-ink-2">Reason: {REASON_LABELS[h.reason]}</p>}
      {h.new_code !== h.original_code && <p className="text-xs text-ink-2">
        Re-categorised {codeLabel(h.original_code)} → {codeLabel(h.new_code)}</p>}
      <p className="text-xs text-muted">{new Date(h.created_at).toLocaleString("en-GB")}</p>
    </li>
  );
}

function AuditRecord({ r }: { r: InvoiceResult }) {
  const c = r.classification;
  return (
    <details className="border-t border-line pt-3 text-sm">
      <summary className="cursor-pointer text-ink-2 hover:text-ink">Audit record: how this was processed</summary>
      <dl className="mt-3 grid gap-x-6 gap-y-2 sm:grid-cols-2">
        <Fact label="Processed" value={new Date(r.processed_at).toLocaleString("en-GB")} />
        <Fact label="Mode" value={r.mode} />
        <Fact label="How the invoice was read" value={`${r.extraction.method}${r.extraction.issues.length
          ? ` · ${r.extraction.issues.join("; ")}` : ""}`} />
        <Fact label="PO match" value={r.match ? `${r.match.method}${r.match.method === "fuzzy"
          ? ` (score ${r.match.score.toFixed(2)})` : ""}` : "not attempted"} />
        <Fact label="Category" value={`${codeLabel(c.code)} · rule score ${pct(c.confidence)} (not a probability)`} />
        <Fact label="Processing time" value={`${r.latency_ms} ms`} />
        <Fact label="Rationale" value={c.rationale} />
      </dl>
      {r.llm_calls.length > 0 ? (
        <table className="mt-4 w-full text-xs">
          <thead className="text-left text-ink-2"><tr><th className="py-1 font-medium">AI model call</th>
            <th className="font-medium">Model</th><th className="text-right font-medium">Tokens in/out</th>
            <th className="pl-3 font-medium">Result</th></tr></thead>
          <tbody>
            {r.llm_calls.map((call, i) => (
              <tr key={i} className="border-t border-line">
                <td className="py-1">{call.step}</td><td className="ref">{call.model}</td>
                <td className="money text-right">{call.input_tokens}/{call.output_tokens}</td>
                <td className="pl-3 text-ink-2">{call.error ? `rules used instead (${call.error})`
                  : call.cached ? "replayed from recording" : "answered"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p className="mt-3 text-xs text-muted">No AI model was called for this invoice: rules only.</p>}
    </details>
  );
}

function Fact({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-ink-2">{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

// ------------------------------------------------------------------------ evidence: the documents themselves

type Doc = "source" | "po" | "gr";

function Evidence({ batchId, d, domain }: { batchId: string; d: ResultDetail; domain?: string }) {
  const r = d.result;
  const po = r.match?.matched_po ?? null;
  const gr = r.validation?.goods_receipt ?? null;
  const t = terms(domain);
  const [tab, setTab] = useState<Doc>("source");
  const tabs: [Doc, string, boolean][] = [["source", "Invoice", true], ["po", t.poShort, !!po], ["gr", t.gr, !!gr]];
  return (
    <section aria-label="Evidence">
      <h2 className="section-title">Documents</h2>
      <div role="tablist" className="mb-3 flex gap-4 border-b border-line text-sm">
        {tabs.map(([k, label, ok]) => (
          <button key={k} role="tab" aria-selected={tab === k} disabled={!ok} onClick={() => setTab(k)}
            title={ok ? undefined : "None on file"}
            className={`-mb-px border-b-2 pb-1.5 ${tab === k ? "border-ink font-medium" : "border-transparent text-ink-2"}
              disabled:text-muted disabled:line-through`}>
            {label}
          </button>
        ))}
      </div>
      {tab === "source" ? <SourceDoc batchId={batchId} d={d} />
        : tab === "po" && po ? <PODoc po={po} cur={r.extraction.invoice?.currency} domain={domain} />
          : gr ? <GRDoc gr={gr} /> : null}
    </section>
  );
}

/** Values the checks flagged, as they might be written in a document. */
function flaggedTerms(d: ResultDetail): string[] {
  const out = new Set<string>();
  const failedLabels = d.checks.filter((c) => c.outcome === "failed").map((c) => c.label);
  for (const x of d.result.validation?.discrepancies ?? []) {
    const v = x.invoice_value;
    if (!v) continue;
    if (/^-?\d+(\.\d+)?$/.test(v)) {
      const n = Number(v);
      out.add(n.toFixed(2));
      out.add(n.toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
    } else if (v.length > 2) out.add(v);
  }
  for (const l of d.result.extraction.invoice?.line_items ?? []) {
    if (failedLabels.some((f) => f.includes(l.description))) out.add(l.description);
  }
  return [...out].filter((s) => s.length > 1).sort((a, b) => b.length - a.length);
}

function SourceDoc({ batchId, d }: { batchId: string; d: ResultDetail }) {
  const src = useAsync(() => api.source(batchId, d.result.doc_id), [batchId, d.result.doc_id]);
  const marks = useMemo(() => flaggedTerms(d), [d]);
  if (src.error) return <p className="text-sm text-ink-2">The source isn't available: {src.error}</p>;
  if (!src.data) return <Loading />;
  const json = src.data.type.includes("json");
  let text = src.data.text;
  if (json) {
    try { text = JSON.stringify(JSON.parse(text), null, 2); } catch { /* show as sent */ }
  }
  const re = marks.length
    ? new RegExp(`(${marks.map((m) => m.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "g") : null;
  const parts = re ? text.split(re) : [text];
  const found = parts.length > 1;
  return (
    <div>
      <p className="mb-2 text-xs text-ink-2">
        {json ? "Submitted as structured data." : "Submitted as a document; the AI model read the fields from it."}
        {found && <> <mark className="bg-bad-bg px-0.5 text-bad">Highlights</mark> mark the flagged values, found by
          matching their text, not by reading positions on the page.</>}
      </p>
      <pre className="max-h-[70vh] overflow-auto whitespace-pre-wrap rounded-[3px] border border-line bg-raised p-3
        font-mono text-[12px] leading-relaxed">
        {parts.map((p, i) => i % 2 === 1 ? <mark key={i} className="bg-bad-bg font-semibold text-bad">{p}</mark> : p)}
      </pre>
    </div>
  );
}

function PODoc({ po, cur = "GBP", domain }: { po: PurchaseOrder; cur?: string; domain?: string }) {
  const t = terms(domain);
  return (
    <div className="space-y-3 text-sm">
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
        <Fact label={t.po} value={<span className="ref">{po.po_number}</span>} />
        <Fact label="Status" value={po.status} />
        <Fact label="Supplier" value={`${po.supplier_name} (${po.supplier_id})`} />
        <Fact label="Ordered" value={date(po.order_date)} />
        <Fact label="Approver" value={po.approver} />
        <Fact label={t.costCentre} value={po.cost_centre} />
      </dl>
      <MiniTable head={["Line", "Qty", "Price"]}
        rows={po.line_items.map((l) => [l.description, Number(l.quantity), money(l.unit_price, cur)])} />
      <p className="text-right font-medium">Authorised, net: <span className="money">{money(po.total_amount, cur)}</span></p>
    </div>
  );
}

function GRDoc({ gr }: { gr: GoodsReceipt }) {
  return (
    <div className="space-y-3 text-sm">
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
        <Fact label="Record" value={<span className="ref">{gr.gr_number}</span>} />
        <Fact label="Recorded" value={`${date(gr.receipt_date)} by ${gr.receiver}`} />
      </dl>
      {gr.notes && <p className="border-l-2 border-wait pl-2">Notes: “{gr.notes}”</p>}
      <MiniTable head={["Line", "Quantity"]} rows={gr.line_items.map((l) => [l.description, Number(l.quantity_received)])} />
    </div>
  );
}

function MiniTable({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <table className="w-full text-sm">
      <thead className="text-xs text-ink-2"><tr className="border-b border-ink">{head.map((h, i) => (
        <th key={h} className={`py-1 font-medium ${i ? "text-right" : "text-left"}`}>{h}</th>))}</tr></thead>
      <tbody>{rows.map((row, i) => (
        <tr key={i} className="border-b border-line">{row.map((c, j) => (
          <td key={j} className={`money py-1.5 ${j ? "text-right" : ""}`}>{c}</td>))}</tr>))}</tbody>
    </table>
  );
}

// ------------------------------------------------------------------------ the decision

/** A drafted message for the supplier, filled from the checks. It is never sent from here. */
function supplierMessage(d: ResultDetail, domain?: string): string | null {
  const inv = d.result.extraction.invoice;
  if (!inv || d.difference === null || Number(d.difference) <= 0) return null;
  const cur = inv.currency;
  const po = d.result.match?.matched_po?.po_number;
  return `Hello ${inv.supplier_name},\n\nThank you for invoice ${inv.invoice_number} dated ${date(inv.invoice_date)} for `
    + `${money(inv.total_amount, cur)}. It is ${localise(d.reason, domain).replace(/^./, (s) => s.toLowerCase())}`
    + `${po ? ` (${po})` : ""}. Please send a credit note for ${money(d.difference, cur)} plus VAT, quoting `
    + `${inv.invoice_number}, and we will pay the rest on its due date.\n`;
}

function DecisionBar({ d, batchId, domain, onDecided }: {
  d: ResultDetail; batchId: string; domain?: string; onDecided: (d: Decision) => void;
}) {
  const r = d.result;
  const c = r.classification;
  const inv = r.extraction.invoice;
  const me = useIdentity();
  const draftKey = `${batchId}.${r.doc_id}`;
  const [initial] = useState(() => loadDraft(draftKey));
  const [staged, setStaged] = useState<Decision | null>(initial?.decision ?? null);
  const [note, setNote] = useState(initial?.note ?? "");
  const [newCode, setNewCode] = useState<Code | "">(c.code ?? "");
  const [reason, setReason] = useState<OverrideReason | "">("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [more, setMore] = useState(false);
  const [reopen, setReopen] = useState(false);
  const noteRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => saveDraft(draftKey, { decision: staged, note }), [draftKey, staged, note]);

  const last = d.history.at(-1);
  const sender = [...d.history].reverse().find((h) => h.decision === "send_to_approver")?.analyst;
  const approveBlock = d.needs_approver && me.role !== "approver"
    ? `Approving needs the approver role: ${localise(d.needs_approver, domain)}.`
    : me.role === "approver" && sender && sender.trim().toLowerCase() === me.name.trim().toLowerCase()
      ? "You sent this to the approver, so someone else must approve it." : null;
  const codeChanged = c.code !== null && newCode !== "" && newCode !== c.code;
  const reverses = staged !== null && ((c.action === "auto_approve" && staged !== "approve")
    || (c.action === "auto_reject" && staged !== "reject"));
  const isOverride = codeChanged || reverses;
  // D-28: approving an invoice with an exception also needs a note saying why it is acceptable.
  const exception = c.code !== null && c.code !== "clean" && c.code !== "E01";
  const needsNote = staged !== null && (NEEDS_NOTE.includes(staged) || (staged === "approve" && exception));
  const missing = !staged ? "Choose a decision"
    : staged === "approve" && approveBlock ? approveBlock
      : !me.name.trim() ? "Enter your name"
        : needsNote && note.trim().length < 3 ? "Add a note saying why"
          : isOverride && !reason ? "Choose why you are overriding the agent"
            : reason === "other" && !note.trim() ? "Explain the override in the note" : null;

  const stage = (x: Decision) => {
    setStaged(x);
    setError(undefined);
    setMore(false);
    setTimeout(() => noteRef.current?.focus(), 0);
  };

  const submit = async () => {
    if (!staged || missing || busy) return;
    setBusy(true);
    setError(undefined);
    try {
      await api.review(batchId, r.doc_id, {
        decision: staged, new_code: newCode || null, reason: isOverride ? reason || null : null,
        note: note.trim() || undefined, analyst: me.name.trim(), role: me.role,
      });
      saveDraft(draftKey, null);
      const done = staged;
      setStaged(null);
      setNote("");
      setReopen(false);
      onDecided(done);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const submitRef = useRef(submit);
  submitRef.current = submit;
  const auto = c.action === "auto_approve" || c.action === "auto_reject";
  // Closed by a person, or settled by the agent and not yet touched: no live buttons until asked for.
  const decided = !reopen && (last ? last.decision === "approve" || last.decision === "reject" : auto);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName);
      if (e.key === "Escape" && staged) { setStaged(null); el.blur?.(); return; }
      if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && staged) { e.preventDefault(); void submitRef.current(); return; }
      if (typing || e.metaKey || e.ctrlKey || e.altKey || decided || e.repeat) return;
      const hit = ORDER.find((x) => KEYS[x].toLowerCase() === e.key.toLowerCase());
      if (hit) { e.preventDefault(); stage(hit); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [staged, decided]);

  const actions = [d.recommended, ...ORDER.filter((x) => x !== d.recommended)];
  const msg = staged === "request_credit_note" ? supplierMessage(d, domain) : null;
  const shell = "fixed inset-x-0 bottom-0 z-20 border-t border-ink bg-page/95 backdrop-blur lg:sticky lg:bottom-0";

  if (decided) {
    return (
      <div className={shell}>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-7">
          {last ? (
            <p className="flex-1"><span className="font-semibold">{DECISION_DONE[last.decision]}</span> by {last.analyst}
              {last.role === "approver" ? " (approver)" : ""} · {new Date(last.created_at).toLocaleString("en-GB")}</p>
          ) : (
            <p className="flex-1"><span className="font-semibold">
              {c.action === "auto_approve" ? "Approved automatically" : "Rejected automatically"}</span>
              <span className="text-ink-2"> by the agent, within the rules it is allowed to act on. Nothing to do unless
                the evidence looks wrong.</span></p>
          )}
          <Button variant="secondary" onClick={() => setReopen(true)}>{last ? "Change decision" : "Reverse or change"}</Button>
        </div>
      </div>
    );
  }

  return (
    <div className={shell} role="region" aria-label="Decision">
      {staged && (
        <div className="space-y-3 border-b border-line px-4 py-4 sm:px-7">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="text-base font-semibold">{DECISION_LABELS[staged]}
              <span className="ml-2 text-sm font-normal text-ink-2">{DECISION_HELP[staged]}</span></p>
            {staged === "approve" && inv && (
              <p className="font-medium">Releases <span className="money">{money(inv.total_amount, inv.currency)}</span>
                {" "}to {inv.supplier_name} for payment.</p>
            )}
          </div>
          {msg && (
            <div className="rounded-[3px] border border-line bg-raised p-3">
              <div className="mb-1 flex items-center justify-between gap-2">
                <span className="eyebrow">Draft to supplier · not sent</span>
                <button className="link text-xs" onClick={() => void navigator.clipboard?.writeText(msg)}>Copy</button>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-sm text-ink-2">{msg}</pre>
              <Source kind="rules" />
            </div>
          )}
          <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_240px]">
            <label className="block">
              <span className="mb-1 block text-xs font-medium text-ink-2">Note{needsNote ? " (required)" : ""}</span>
              <textarea ref={noteRef} rows={2} className={inputClass} value={note} placeholder={NOTE_HINT[staged]}
                onChange={(e) => setNote(e.target.value)} />
            </label>
            <div className="space-y-2">
              {!me.name.trim() && (
                <label className="block">
                  <span className="mb-1 block text-xs font-medium text-ink-2">Your name</span>
                  <input className={inputClass} value={me.name} onChange={(e) => me.setName(e.target.value)} />
                </label>
              )}
              <details open={codeChanged || isOverride} className="text-sm">
                <summary className="cursor-pointer text-xs text-ink-2">Agent got the category wrong?</summary>
                <select aria-label="Exception type" className={`${inputClass} mt-1`} value={newCode}
                  onChange={(e) => setNewCode(e.target.value as Code | "")}>
                  {c.code === null && <option value="">Not classified</option>}
                  {(Object.keys(CODE_LABELS) as Code[]).map((x) => (
                    <option key={x} value={x}>{CODE_LABELS[x]}{x === c.code ? " (agent)" : ""}</option>))}
                </select>
              </details>
              {isOverride && (
                <select aria-label="Override reason" className={inputClass} value={reason}
                  onChange={(e) => setReason(e.target.value as OverrideReason)}>
                  <option value="" disabled>Why override the agent?</option>
                  {(Object.keys(REASON_LABELS) as OverrideReason[]).map((x) => (
                    <option key={x} value={x}>{REASON_LABELS[x]}</option>))}
                </select>
              )}
            </div>
          </div>
          {error && <ErrorNote message={error} />}
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={() => void submit()} disabled={!!missing || busy}>
              {busy ? "Saving…" : `Confirm: ${DECISION_LABELS[staged].toLowerCase()}`} <Kbd>⌘↵</Kbd>
            </Button>
            <Button variant="ghost" onClick={() => setStaged(null)}>Cancel <Kbd>Esc</Kbd></Button>
            {missing && <span className="text-sm text-ink-2">{missing}.</span>}
          </div>
        </div>
      )}
      {!staged && (
        <div className="px-4 py-3 sm:px-7">
          <div className="flex flex-wrap items-center gap-2">
            {actions.map((x, i) => {
              const blocked = x === "approve" && !!approveBlock;
              return (
                <span key={x} className={i === 0 ? "w-full sm:w-auto" : more ? "contents" : "hidden sm:contents"}>
                  <Button variant={i === 0 ? "primary" : "secondary"} onClick={() => stage(x)}
                    disabled={blocked} title={blocked ? approveBlock! : DECISION_HELP[x]}
                    className={i === 0 ? "w-full sm:w-auto" : ""}>
                    {DECISION_LABELS[x]} <Kbd>{KEYS[x]}</Kbd>
                  </Button>
                </span>
              );
            })}
            <button className="link text-sm text-ink-2 sm:hidden" onClick={() => setMore(!more)}>
              {more ? "Fewer actions" : "Other actions"}
            </button>
          </div>
          {approveBlock && <p className={`mt-1.5 text-xs text-ink-2 ${more ? "" : "hidden sm:block"}`}>{approveBlock}</p>}
          {(c.action === "auto_approve" || c.action === "auto_reject") && !last && (
            <p className="mt-1.5 text-xs text-ink-2">The agent {c.action === "auto_approve" ? "approved" : "rejected"} this
              on its own. A different decision reverses it and is recorded as an override.</p>
          )}
        </div>
      )}
    </div>
  );
}
