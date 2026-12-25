import { useEffect, useMemo, useState } from "react";

import { api, STATIC_DEMO, type Action, type Band, type Code, type Decision, type ResultRow } from "../api";
import { BarChart, Stat, StackedBar } from "../components/charts";
import { Button, Card, Drawer, ErrorNote, Field, inputClass, Loading, Segmented } from "../components/ui";
import {
  ACTION_LABELS, BAND_LABELS, CODE_LABELS, DECISION_DONE, dueLabel, gbp, MODE_LABELS, money, pct, REASON_LABELS, type Status,
} from "../format";
import { href, useAsync } from "../hooks";
import { Progress } from "./BatchesPage";
import { FeedbackCard } from "./FeedbackCard";
import { Investigation, localise, StatusChip } from "./InvoicePage";
import { PolicyPanel } from "./PolicyPanel";
import { ShadowCard } from "./ShadowCard";

export type BatchTab = "queue" | "dashboard" | "policy";

export function BatchPage({ batchId, tab, docId }: { batchId: string; tab: BatchTab; docId?: string }) {
  const batch = useAsync(() => api.batch(batchId), [batchId], (b) => b.status !== "complete");
  const [scoring, setScoring] = useState(false);
  const b = batch.data;

  if (batch.error) return <div className="p-6"><ErrorNote message={batch.error} /></div>;
  if (!b) return <Loading />;
  const complete = b.status === "complete";

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className={`border-b border-line px-4 sm:px-6 ${docId ? "hidden lg:block" : ""}`}>
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 pt-3">
          <div className="flex min-w-0 flex-wrap items-baseline gap-x-3 gap-y-1">
            {!STATIC_DEMO && <a href={href()} className="link text-sm text-ink-2">Batches</a>}
            {!STATIC_DEMO && <span aria-hidden className="text-muted">/</span>}
            <h1 className="truncate text-base font-semibold">{b.name}</h1>
            <span className="text-xs text-ink-2">{MODE_LABELS[b.mode].label} mode</span>
            {b.shadow_mode && (
              <span className="rounded-[2px] border border-wait/40 bg-wait-bg px-1.5 text-xs font-medium text-wait"
                title="The agent proposes; people decide. Nothing is approved or rejected automatically.">
                Shadow mode: nothing decided automatically</span>
            )}
            {!complete && <Progress done={b.processed} total={b.total} complete={complete} />}
            {b.failed > 0 && <span className="text-xs text-bad">{b.failed} could not be processed</span>}
          </div>
          <div className="hidden flex-wrap gap-2 text-sm sm:flex">
            {!STATIC_DEMO && (
              <Button variant="ghost" disabled={!complete} onClick={() => setScoring(true)}
                title={complete ? "Run one more invoice through the agent" : "Available once the batch has finished"}>
                Add an invoice
              </Button>
            )}
            <a href={api.decisionsUrl(batchId)} download className="link self-center text-ink-2">Decisions CSV</a>
            <a href={api.auditUrl(batchId)} download className="link self-center text-ink-2">Audit trail CSV</a>
          </div>
        </div>
        <nav className="mt-2 flex gap-5" aria-label="Batch views">
          {([["queue", "Queue"], ["dashboard", "Analytics"], ["policy", "Policy sandbox"]] as const).map(([k, label]) => (
            <a key={k} href={k === "queue" ? href("batches", batchId) : href("batches", batchId, k)}
              aria-current={tab === k ? "page" : undefined}
              className={`-mb-px border-b-2 pb-2 text-sm ${tab === k ? "border-ink font-medium text-ink"
                : "border-transparent text-ink-2 hover:text-ink"}`}>
              {label}
            </a>
          ))}
        </nav>
      </div>

      {tab === "queue" ? <Workbench batchId={batchId} docId={docId} domain={b.domain} refreshKey={b.processed}
        onChanged={batch.reload} />
        : (
          <div className="flex-1 overflow-auto px-4 py-6 sm:px-6">
            <div className="mx-auto max-w-6xl">
              {tab === "policy" ? <PolicyPanel batchId={batchId} />
                : <DashboardView batchId={batchId} refreshKey={b.processed + b.pending_review} shadow={b.shadow_mode} />}
            </div>
          </div>
        )}
      {scoring && <ScoreDrawer batchId={batchId} onClose={() => setScoring(false)} />}
    </div>
  );
}

// ------------------------------------------------------------------------ workbench: queue beside the investigation

type Tab = "to_decide" | "waiting" | "with_approver" | "done" | "auto" | "all";
const TABS: [Tab, string][] = [
  ["to_decide", "To decide"], ["waiting", "Waiting"], ["with_approver", "With approver"], ["done", "Done"],
  ["auto", "Automatic"], ["all", "All"],
];
const inTab = (tab: Tab, s: Status) =>
  tab === "all" || s === tab || (tab === "auto" && (s === "auto_approved" || s === "auto_rejected"));

function useDesktop(): boolean {
  const q = "(min-width: 1024px)";
  const [on, setOn] = useState(() => window.matchMedia(q).matches);
  useEffect(() => {
    const m = window.matchMedia(q);
    const f = () => setOn(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, []);
  return on;
}

function Workbench({ batchId, docId, domain, refreshKey, onChanged }: {
  batchId: string; docId?: string; domain?: string; refreshKey: number; onChanged: () => void;
}) {
  const [tick, setTick] = useState(0);
  const rows = useAsync(() => api.results(batchId, { sort: "due", limit: 1000 }), [batchId, refreshKey, tick]);
  const tabKey = `invoice-agent.tab.${batchId}`;
  const [tab, setTabState] = useState<Tab>(() => (sessionStorage.getItem(tabKey) as Tab) || "to_decide");
  const setTab = (x: Tab) => { setTabState(x); sessionStorage.setItem(tabKey, x); };
  const [flash, setFlash] = useState<string>();
  const [help, setHelp] = useState(false);
  const desktop = useDesktop();

  const all = rows.data ?? [];
  const list = useMemo(() => all.filter((r) => inTab(tab, r.status)), [all, tab]);
  const counts = useMemo(() => Object.fromEntries(TABS.map(([k]) => [k, all.filter((r) => inTab(k, r.status)).length])),
    [all]);
  const at = list.findIndex((r) => r.doc_id === docId);
  const open = (id: string, replace = false) => {
    const target = href("batches", batchId, "invoices", id);
    if (replace) window.location.replace(target); else window.location.hash = target;
  };

  // On a wide screen there is always an invoice open: the first one in the queue.
  useEffect(() => {
    if (desktop && !docId && list[0]) open(list[0].doc_id, true);
  }, [desktop, docId, list[0]?.doc_id]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === "?") setHelp((h) => !h);
      if (e.key === "Escape") setHelp(false);
      if ((e.key === "j" || e.key === "k") && list.length) {
        const next = list[Math.min(list.length - 1, Math.max(0, (at < 0 ? -1 : at) + (e.key === "j" ? 1 : -1)))];
        if (next) open(next.doc_id);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [list, at]);

  useEffect(() => {
    if (!flash) return;
    const t = setTimeout(() => setFlash(undefined), 5000);
    return () => clearTimeout(t);
  }, [flash]);

  const decided = (row: ResultRow | undefined) => (d: Decision) => {
    const next = at >= 0 ? (list[at + 1] ?? list[at - 1]) : undefined;
    setFlash(`${DECISION_DONE[d]}: ${row?.invoice_number ?? docId}${next ? `. Now showing ${next.invoice_number ?? next.doc_id}.` : "."}`);
    setTick((x) => x + 1);
    onChanged();
    if (next && next.doc_id !== docId) open(next.doc_id);
  };

  const showList = desktop || !docId;
  const current = all.find((r) => r.doc_id === docId);

  return (
    <div className="grid min-h-0 flex-1 lg:grid-cols-[300px_minmax(0,1fr)]">
      {showList && (
        <aside aria-label="Queue" className="flex min-h-0 flex-col border-line lg:border-r">
          <div role="tablist" aria-label="Queue status" className="flex flex-wrap gap-x-1 gap-y-1 border-b border-line p-2">
            {TABS.map(([k, label]) => (
              <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
                className={`rounded-[2px] px-2 py-1 text-[13px] ${tab === k ? "bg-ink text-white" : "text-ink-2 hover:bg-wash"}`}>
                {label} <span className={`money ${tab === k ? "text-white/80" : "text-muted"}`}>{counts[k] ?? 0}</span>
              </button>
            ))}
          </div>
          {rows.error && <div className="p-3"><ErrorNote message={rows.error} /></div>}
          {!rows.data ? <Loading /> : list.length === 0 ? (
            <p className="p-6 text-center text-ink-2">{tab === "to_decide" ? "Nothing left to decide." : "Nothing here."}</p>
          ) : (
            <ol className="min-h-0 flex-1 overflow-auto">
              {list.map((r) => <QueueRow key={r.doc_id} r={r} active={r.doc_id === docId} domain={domain}
                showStatus={tab === "all" || tab === "auto"} link={href("batches", batchId, "invoices", r.doc_id)} />)}
            </ol>
          )}
          <p className="hidden border-t border-line px-3 py-2 text-xs text-muted lg:block">
            Sorted by due date. <kbd>J</kbd> <kbd>K</kbd> to move, <kbd>?</kbd> for shortcuts.</p>
        </aside>
      )}
      {docId ? (
        <section className="min-h-0 overflow-auto" aria-label="Invoice">
          <Investigation key={docId} batchId={batchId} docId={docId} domain={domain}
            onDecided={decided(current)} backHref={href("batches", batchId)} />
        </section>
      ) : desktop && rows.data && list.length === 0 ? (
        <div className="grid place-items-center p-10 text-center text-ink-2">
          <div><p className="text-lg font-medium text-ink">Queue clear.</p>
            <p>Pick another tab to see what is waiting or done.</p></div>
        </div>
      ) : null}
      <p aria-live="polite" className={`pointer-events-none fixed bottom-24 left-1/2 z-30 -translate-x-1/2 rounded-[3px]
        bg-ink px-3 py-2 text-sm text-white shadow-lg transition lg:bottom-6 ${flash ? "opacity-100" : "opacity-0"}`}>
        {flash}
      </p>
      {help && <Shortcuts onClose={() => setHelp(false)} />}
    </div>
  );
}

function QueueRow({ r, active, domain, showStatus, link }: {
  r: ResultRow; active: boolean; domain?: string; showStatus: boolean; link: string;
}) {
  const due = dueLabel(r.due_date);
  const hasMoney = r.difference !== null && Number(r.difference) !== 0;
  return (
    <li>
      <a href={link} aria-current={active ? "true" : undefined}
        className={`block border-b border-l-[3px] border-b-line px-3 py-2.5 ${active ? "border-l-ink bg-select"
          : "border-l-transparent hover:bg-wash"}`}>
        <div className="flex items-baseline justify-between gap-3">
          <span className="truncate font-medium">{r.supplier_name ?? "Unreadable invoice"}</span>
          <span className="money shrink-0">{money(r.total_amount, r.currency)}</span>
        </div>
        <div className="flex items-baseline justify-between gap-3 text-[13px]">
          <span className={`truncate ${hasMoney ? "text-bad" : "text-ink-2"}`}>{localise(r.reason, domain)}</span>
          <span className={`shrink-0 text-xs ${due.late ? "font-medium text-bad" : "text-muted"}`}>{due.text}</span>
        </div>
        <div className="mt-0.5 flex items-center gap-2 text-xs text-muted">
          <span className="ref">{r.invoice_number?.trim() || r.doc_id}</span>
          {showStatus && <StatusChip status={r.status} />}
        </div>
      </a>
    </li>
  );
}

function Shortcuts({ onClose }: { onClose: () => void }) {
  const rows: [string, string][] = [
    ["J / K", "Next / previous invoice"], ["A", "Approve"], ["C", "Request credit note"], ["S", "Send to approver"],
    ["H", "Hold"], ["R", "Reject"], ["⌘ Enter", "Confirm the decision"], ["Esc", "Cancel"], ["?", "Show or hide this"],
  ];
  return (
    <Drawer title="Keyboard shortcuts" onClose={onClose}>
      <table className="w-full text-sm">
        <tbody>{rows.map(([k, v]) => (
          <tr key={k} className="border-b border-line"><td className="w-28 py-2"><kbd>{k}</kbd></td><td>{v}</td></tr>))}
        </tbody>
      </table>
      <p className="mt-4 text-sm text-ink-2">A decision is only recorded when you confirm it. Notes in progress are kept if
        you move away and come back.</p>
    </Drawer>
  );
}

// ------------------------------------------------------------------------ dashboard (US-04)

const ACTION_COLORS: Record<Action, string> = {
  auto_approve: "var(--color-series-1)",
  auto_reject: "var(--color-series-2)",
  escalate: "var(--color-series-3)",
};
const BAND_COLORS: Record<Band, { color: string; icon: string }> = {
  green: { color: "var(--color-good)", icon: "●" },
  amber: { color: "var(--color-warning)", icon: "▲" },
  red: { color: "var(--color-critical)", icon: "■" },
};

function DashboardView({ batchId, refreshKey, shadow }: { batchId: string; refreshKey: number; shadow: boolean }) {
  const { data: d, error } = useAsync(() => api.dashboard(batchId), [batchId, refreshKey]);
  if (error) return <ErrorNote message={error} />;
  if (!d) return <Loading />;
  if (d.invoices === 0) return <p className="py-10 text-center text-sm text-muted">No invoices processed yet.</p>;

  const exceptionRows = (Object.keys(CODE_LABELS) as Code[]).filter((c) => c !== "clean")
    .map((c) => ({ key: c, label: CODE_LABELS[c], value: d.by_code[c] ?? 0 }));
  const unclassified = d.by_code.unclassified ?? 0;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Stat label="Invoices processed" value={d.invoices.toLocaleString()}
          sub={`${d.exceptions} exceptions (${pct(d.exceptions / d.invoices)})`} />
        <Stat label="Decided without a human" value={pct(d.straight_through_rate)}
          sub="auto-approved or auto-rejected" />
        <Stat label="Exceptions auto-resolved" value={pct(d.auto_resolution_rate)}
          sub={shadow ? "none: shadow mode decides nothing" : `${d.auto_resolved_exceptions} of ${d.exceptions}`} />
        <Stat label="Waiting for review" value={d.pending_review} sub={`${d.reviewed} reviewed so far`} />
        <Stat label="Analyst overrides" value={d.reviewed ? pct(d.override_rate, 1) : "—"}
          sub={d.reviewed ? `${d.overrides} changed · ${d.reversed_autonomous_decisions} auto-decisions reversed`
            : "no decisions yet, so nothing to measure"}
          target={d.reviewed ? { ok: d.override_rate < 0.15, text: "Target under 15%" } : undefined} />
        {/* Replayed calls cost nothing, which says nothing about what live calls would cost. */}
        <Stat label="AI cost per invoice"
          value={d.llm.calls && d.llm.cached_calls === d.llm.calls ? "Not measured" : gbp(d.llm.cost_per_invoice_gbp)}
          sub={`${d.llm.calls.toLocaleString()} model calls${d.llm.cached_calls === d.llm.calls && d.llm.calls
            ? ", all replayed from recordings" : ""}${d.llm.failed_calls ? `, ${d.llm.failed_calls} used rules instead` : ""}`}
          target={d.llm.calls && d.llm.cached_calls < d.llm.calls
            ? { ok: d.llm.cost_per_invoice_gbp < 0.15, text: "Target under £0.15" } : undefined} />
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="Exceptions by type" className="lg:col-span-3">
          <BarChart rows={exceptionRows} total={d.exceptions} />
          {unclassified > 0 && (
            <p className="mt-3 text-sm text-ink-2">
              {unclassified} invoice{unclassified === 1 ? "" : "s"} could not be read reliably and went to manual entry.
            </p>
          )}
        </Card>
        <div className="space-y-6 lg:col-span-2">
          <Card title="What the agent did">
            <StackedBar label="Agent actions" segments={(Object.keys(ACTION_LABELS) as Action[]).map((a) => ({
              key: a, label: ACTION_LABELS[a], value: d.by_action[a] ?? 0, color: ACTION_COLORS[a],
            }))} />
          </Card>
          <Card title="Certainty bands (rule score, not a probability)">
            <StackedBar label="Confidence bands" segments={(["green", "amber", "red"] as Band[]).map((b) => ({
              key: b, label: BAND_LABELS[b], value: d.by_band[b] ?? 0, color: BAND_COLORS[b].color,
              icon: BAND_COLORS[b].icon,
            }))} />
          </Card>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="Suppliers with the most exceptions" className="lg:col-span-3">
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted">
              <tr><th className="pb-2 font-medium">Supplier</th><th className="pb-2 pl-3 text-right font-medium">Invoices</th>
                <th className="pb-2 pl-3 text-right font-medium">Exceptions</th><th className="hidden pb-2 pl-4 font-medium sm:table-cell">Types</th></tr>
            </thead>
            <tbody>
              {d.top_suppliers.map((s) => (
                <tr key={s.supplier} className="border-t border-line">
                  <td className="py-2">{s.supplier}</td>
                  <td className="tabular py-2 text-right text-ink-2">{s.invoices}</td>
                  <td className="tabular py-2 text-right font-medium">{s.exceptions}
                    <span className="ml-1 text-xs font-normal text-muted">({pct(s.exceptions / s.invoices)})</span></td>
                  <td className="hidden py-2 pl-4 sm:table-cell">
                    <div className="flex flex-wrap gap-1">
                      {Object.entries(s.codes).map(([c, n]) => (
                        <span key={c} className="text-xs text-ink-2" title={CODE_LABELS[c as Code]}>
                          <span className="font-mono">{c}</span>×{n}
                        </span>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <Card title="Why analysts overrode the agent" className="lg:col-span-2">
          {Object.keys(d.override_reasons).length === 0 ? (
            <p className="text-sm text-muted">No overrides yet. Reasons appear here as analysts correct the agent, showing
              where it needs to improve.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {Object.entries(d.override_reasons).sort((a, b) => b[1] - a[1]).map(([r, n]) => (
                <li key={r} className="flex justify-between gap-3">
                  <span className="text-ink-2">{REASON_LABELS[r as keyof typeof REASON_LABELS] ?? r}</span>
                  <span className="tabular font-medium">{n}</span>
                </li>
              ))}
            </ul>
          )}
          <div className="mt-5 border-t border-line pt-4 text-sm">
            <div className="mb-2 font-medium">Audit trail</div>
            <div className="flex flex-wrap gap-2">
              <a className="text-accent hover:underline" href={api.auditUrl(batchId)} download>All decisions (CSV)</a>
              <span className="text-muted">·</span>
              <a className="text-accent hover:underline" href={api.auditUrl(batchId, "auto_approve")} download>
                Auto-approved only</a>
            </div>
          </div>
        </Card>
      </div>
      {shadow && <ShadowCard batchId={batchId} refreshKey={refreshKey} />}
      <FeedbackCard batchId={batchId} />
      <p className="text-xs text-muted">
        {d.median_latency_ms === null
          ? "Processing time is not shown: this batch replayed recorded model responses, so it would not reflect real latency."
          : `Median processing time ${d.median_latency_ms.toLocaleString()} ms per invoice.`}
      </p>
    </div>
  );
}

// ------------------------------------------------------------------------ single invoice scoring (P0)

function ScoreDrawer({ batchId, onClose }: { batchId: string; onClose: () => void }) {
  const [kind, setKind] = useState<"file" | "text" | "json">("file");
  const [file, setFile] = useState<File>();
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  const submit = async () => {
    setBusy(true);
    setError(undefined);
    try {
      const res = kind === "file" ? await api.uploadDocument(batchId, file!)
        : kind === "text" ? await api.scoreInvoice(batchId, { document: text })
          : await api.scoreInvoice(batchId, { invoice: JSON.parse(text) });
      window.location.hash = href("batches", batchId, "invoices", res.result.doc_id);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  };

  return (
    <Drawer title="Score an invoice" onClose={onClose}>
      <p className="mb-5 text-sm text-ink-2">
        The invoice is matched against this batch's purchase orders and goods receipts, and checked for duplicates
        against every invoice already in the batch.
      </p>
      <div className="space-y-4">
        <Segmented label="Invoice as" value={kind} onChange={setKind} options={[
          { value: "file", label: "Upload document" }, { value: "text", label: "Paste text" },
          { value: "json", label: "Paste JSON" }]} />
        {kind === "file" ? (
          <Field label="Invoice document" hint="PDF or text, up to 10 MB. Needs an AI model (live or demo mode).">
            <input type="file" accept=".pdf,.txt,application/pdf,text/plain" className="text-sm"
              onChange={(e) => setFile(e.target.files?.[0])} />
          </Field>
        ) : (
          <Field label={kind === "text" ? "Invoice text" : "Invoice JSON"}
            hint={kind === "json" ? "Fields as in data/synthetic/invoices.json." : "Needs an AI model (live or demo mode)."}>
            <textarea className={`${inputClass} h-72 font-mono text-xs`} value={text} onChange={(e) => setText(e.target.value)} />
          </Field>
        )}
        {error && <ErrorNote message={error} />}
        <Button disabled={busy || (kind === "file" ? !file : !text.trim())} onClick={submit}>
          {busy ? "Scoring…" : "Score invoice"}
        </Button>
      </div>
    </Drawer>
  );
}
