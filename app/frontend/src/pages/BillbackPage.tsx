import { useEffect, useMemo, useState } from "react";

import { api, STATIC_DEMO, type BillbackItem, type BillbackView, type OwnerChargeView } from "../api";
import { Button, ErrorNote, Loading, Source, inputClass } from "../components/ui";
import { money } from "../format";
import { href, useAsync } from "../hooks";
import { useIdentity } from "../identity";

type Tab = "flagged" | "not_checked" | "clean" | "charges";

/** Billback audit for short-term rentals: a separate scenario with its own data model (brief 005). */
export function BillbackPage({ selected }: { selected?: string }) {
  const [tick, setTick] = useState(0);
  const view = useAsync(api.billback, [tick]);
  const [tab, setTab] = useState<Tab>("flagged");
  const v = view.data;
  const items = useMemo(() => (v?.items ?? []).filter((i) => tab !== "charges" && i.status === tab), [v, tab]);
  const current = v?.items.find((i) => i.id === selected) ?? (tab !== "charges" ? items[0] : undefined);

  useEffect(() => {
    if (current && !selected && window.matchMedia("(min-width: 1024px)").matches) {
      window.location.replace(href("billback", current.id));
    }
  }, [current?.id, selected]);

  if (view.error) return <div className="p-6"><ErrorNote message={view.error} /></div>;
  if (!v) return <Loading />;
  const counts: Record<Tab, number> = { flagged: v.summary.flagged, not_checked: v.summary.not_checked,
    clean: v.summary.clean, charges: v.owner_charges.length };

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="border-b border-line px-4 pt-3 sm:px-6">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
          <div className="flex flex-wrap items-baseline gap-x-3">
            <a href={href()} className="link text-sm text-ink-2">{STATIC_DEMO ? "AP invoices" : "Home"}</a>
            <span aria-hidden className="text-muted">/</span>
            <h1 className="text-base font-semibold">{v.name}</h1>
          </div>
          <a href={api.billbackAuditUrl()} download className="link text-sm text-ink-2">Decisions CSV</a>
        </div>
        <p className="mt-1 max-w-4xl text-sm text-ink-2">
          Each completed cleaning or maintenance task should reach the owner as a charge that matches the vendor's
          invoice, the agreed rate and the management agreement. This checks that chain before statements go out.
          Data shaped like a vacation-rental platform's public API; synthetic, not an integration.
        </p>
        <dl className="mt-3 flex flex-wrap gap-x-8 gap-y-1 pb-3 text-sm">
          <Stat label="Records checked" value={v.summary.records} />
          <Stat label="Flagged" value={v.summary.flagged} tone="bad" />
          <Stat label="Could not be fully checked" value={v.summary.not_checked} />
          <Stat label="Completed work never billed" value={money(v.summary.missed_billbacks_value)} tone="bad" />
          <Stat label="Resolved by a person" value={v.summary.resolved} />
        </dl>
      </div>

      <div className="grid min-h-0 flex-1 lg:grid-cols-[320px_minmax(0,1fr)]">
        <aside aria-label="Records" className={`flex min-h-0 flex-col border-line lg:border-r ${selected ? "hidden lg:flex" : ""}`}>
          <div role="tablist" className="flex flex-wrap gap-1 border-b border-line p-2">
            {([["flagged", "Flagged"], ["not_checked", "Not checked"], ["clean", "Clean"], ["charges", "Owner charges"]] as const)
              .map(([k, label]) => (
                <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
                  className={`rounded-[2px] px-2 py-1 text-[13px] ${tab === k ? "bg-ink text-white" : "text-ink-2 hover:bg-wash"}`}>
                  {label} <span className={tab === k ? "text-white/80" : "text-muted"}>{counts[k]}</span>
                </button>
              ))}
          </div>
          <ol className="min-h-0 flex-1 overflow-auto">
            {tab === "charges" ? v.owner_charges.map((c) => (
              <li key={c.chargeId}>
                <a href={href("billback", c.itemId)} className={`block border-b border-l-[3px] border-b-line px-3 py-2.5
                  ${c.itemId === current?.id ? "border-l-ink bg-select" : "border-l-transparent hover:bg-wash"}`}>
                  <div className="flex justify-between gap-2"><span className="truncate font-medium">{c.owner}</span>
                    <span className="money">{money(c.amount)}</span></div>
                  <div className="flex justify-between gap-2 text-[13px] text-ink-2"><span className="truncate">{c.listing}</span>
                    <ChargeState c={c} /></div>
                </a>
              </li>
            )) : items.map((i) => <Row key={i.id} i={i} active={i.id === current?.id} />)}
          </ol>
        </aside>
        <section className="min-h-0 overflow-auto" aria-label="Record">
          {current ? <Detail key={current.id} i={current} v={v} onDone={() => setTick((t) => t + 1)} />
            : <p className="p-10 text-center text-ink-2">Nothing in this list.</p>}
        </section>
      </div>
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: string | number; tone?: "bad" }) {
  return <div><dt className="text-xs text-ink-2">{label}</dt>
    <dd className={`money text-lg font-semibold ${tone === "bad" ? "text-bad" : ""}`}>{value}</dd></div>;
}

function ChargeState({ c }: { c: OwnerChargeView }) {
  const label = c.unresolved.length ? "Blocked by a flag" : c.state === "draft" ? "Draft" : c.state === "approve" ? "Approved" : "Edited";
  return <span className={`shrink-0 text-xs ${c.unresolved.length ? "text-bad" : "text-muted"}`}>{label}</span>;
}

function Row({ i, active }: { i: BillbackItem; active: boolean }) {
  const f = i.findings[0];
  return (
    <li>
      <a href={href("billback", i.id)} aria-current={active ? "true" : undefined}
        className={`block border-b border-l-[3px] border-b-line px-3 py-2.5 ${active ? "border-l-ink bg-select" : "border-l-transparent hover:bg-wash"}`}>
        <div className="flex items-baseline justify-between gap-3">
          <span className="truncate font-medium">{i.listing}</span>
          <span className="money shrink-0">{i.amount ? money(i.amount) : "no expense"}</span>
        </div>
        <div className="flex items-baseline justify-between gap-3 text-[13px]">
          <span className={`truncate ${f ? "text-bad" : "text-ink-2"}`}>
            {f ? f.title : i.not_checked[0] ? `Not checked: ${i.not_checked[0].reason}` : i.description}</span>
          {i.resolution && <span className="shrink-0 text-xs text-ok">Resolved</span>}
        </div>
        <div className="mt-0.5 text-xs text-muted"><span className="ref">{i.taskId ?? i.expenseId}</span> · {i.vendor}</div>
      </a>
    </li>
  );
}

function Detail({ i, v, onDone }: { i: BillbackItem; v: BillbackView; onDone: () => void }) {
  const charge = v.owner_charges.find((c) => c.itemId === i.id);
  const main = i.findings[0];
  return (
    <article className="space-y-7 px-4 py-5 sm:px-7">
      <a href={href("billback")} className="link text-sm text-ink-2 lg:hidden">← Records</a>
      <header>
        <div className="flex flex-wrap items-center gap-x-3"><span className="eyebrow">{i.kind === "task" ? "Task" : "Expense"}</span>
          <span className="ref text-ink-2">{i.kind === "task" ? i.taskId : `${i.expenseId} · task ${i.taskId ?? "none"}`}</span></div>
        <h2 className="mt-1 text-[22px] font-semibold tracking-tight">{i.description}, {i.listing}</h2>
        <p className="text-ink-2">{i.vendor}{i.amount && <> · expense <span className="money text-ink">{money(i.amount)}</span></>}</p>
      </header>

      <section aria-label="Verdict" className="border-l-[3px] pl-4"
        style={{ borderColor: main ? "var(--color-bad)" : i.not_checked.length ? "var(--color-wait)" : "var(--color-ok)" }}>
        <p className={`text-[21px] font-semibold leading-snug ${main ? "text-bad" : ""}`}>
          {main ? main.title : i.not_checked.length ? "Could not be fully checked" : "Everything checked agrees"}
          {i.at_stake && Number(i.at_stake) !== 0 && !(main?.title ?? "").includes(money(Math.abs(Number(i.at_stake))))
            && <span className="money"> ({money(i.at_stake, "GBP", true)})</span>}
        </p>
        {main && <p className="mt-1 text-ink-2">{main.detail} <Source kind="rules" className="ml-1" /></p>}
      </section>

      <div className="grid gap-7 md:grid-cols-2">
        <section aria-label="Checks">
          <h3 className="section-title">Checks</h3>
          {i.findings.length > 0 && <Group title="Found a problem" tone="text-bad" icon="✕" rows={i.findings.map((f) => [f.title, f.detail])} />}
          {i.not_checked.length > 0 && <Group title="Not checked" tone="text-wait" icon="–"
            rows={i.not_checked.map((s) => [s.label, `Could not run: ${s.reason}. Verify by hand.`])} />}
          {i.passed.length > 0 && <Group title="Passed" tone="text-ok" icon="✓" rows={i.passed.map((p) => [p, ""])} />}
        </section>
        {charge && <OwnerCharge c={charge} onDone={onDone} />}
      </div>

      <Resolve i={i} onDone={onDone} />
    </article>
  );
}

function Group({ title, tone, icon, rows }: { title: string; tone: string; icon: string; rows: string[][] }) {
  return (
    <div className="mb-4">
      <h4 className={`mb-1 text-xs font-semibold ${tone}`}>{title} · {rows.length}</h4>
      <ul className="space-y-1.5">{rows.map(([a, b], k) => (
        <li key={k} className="flex gap-2.5"><span aria-hidden className={`w-3 shrink-0 text-center font-semibold ${tone}`}>{icon}</span>
          <span>{a}{b && <span className="block text-xs text-muted">{b}</span>}</span></li>))}</ul>
    </div>
  );
}

/** Task 6: what the owner would read. Every figure comes from a record; nothing is sent from here. */
function OwnerCharge({ c, onDone }: { c: OwnerChargeView; onDone: () => void }) {
  const me = useIdentity();
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(c.text);
  const [error, setError] = useState<string>();
  const act = async (decision: "approve" | "edit") => {
    setError(undefined);
    try {
      await api.billbackExplanation(c.chargeId, { decision, text: decision === "edit" ? text : undefined,
        analyst: me.name.trim() || "Manager" });
      setEditing(false);
      onDone();
    } catch (e) { setError((e as Error).message); }
  };
  return (
    <section aria-label="Owner charge">
      <h3 className="section-title flex justify-between"><span>Explanation for the owner</span>
        <span className="normal-case tracking-normal">{c.owner} · <span className="money">{money(c.amount)}</span></span></h3>
      {editing ? (
        <textarea rows={5} className={inputClass} value={text} onChange={(e) => setText(e.target.value)} />
      ) : (
        <p className="rounded-[3px] border border-line bg-raised p-3">{c.text}</p>
      )}
      <p className="mt-1 text-xs text-muted">
        {c.state === "edit" ? <>Edited by {c.edited_by} <Source kind="human" /></> : <Source kind="rules" />}
        {" "}Figures: {Object.entries(c.figures).map(([f, from]) => `${f} from ${from}`).join("; ")}. Not sent anywhere.
      </p>
      {c.unresolved.length > 0 && <p className="mt-2 text-sm text-bad">Cannot be approved until the flag on this record is
        resolved: {c.unresolved.join("; ")}.</p>}
      {error && <div className="mt-2"><ErrorNote message={error} /></div>}
      <div className="mt-2 flex flex-wrap gap-2">
        {editing ? <>
          <Button onClick={() => void act("edit")}>Save edit</Button>
          <Button variant="ghost" onClick={() => { setEditing(false); setText(c.text); }}>Cancel</Button>
        </> : <>
          <Button variant="secondary" disabled={c.unresolved.length > 0 || c.state === "approve"} onClick={() => void act("approve")}>
            {c.state === "approve" ? "Approved" : "Approve for the statement"}</Button>
          <Button variant="ghost" onClick={() => setEditing(true)}>Edit</Button>
        </>}
      </div>
    </section>
  );
}

function Resolve({ i, onDone }: { i: BillbackItem; onDone: () => void }) {
  const me = useIdentity();
  const [decision, setDecision] = useState<"approve" | "correct" | null>(null);
  const [note, setNote] = useState("");
  const [amount, setAmount] = useState(i.findings.find((f) => f.expected)?.expected ?? "");
  const [error, setError] = useState<string>();
  const submit = async () => {
    setError(undefined);
    try {
      await api.billbackReview(i.id, { decision: decision!, note: note.trim() || undefined,
        corrected_amount: decision === "correct" && i.kind === "expense" ? String(amount) : undefined,
        analyst: me.name.trim() || "Manager", role: me.role });
      setDecision(null); setNote(""); onDone();
    } catch (e) { setError((e as Error).message); }
  };
  if (i.status === "clean") return null;
  return (
    <section aria-label="Resolve" className="border-t border-ink pt-4">
      <h3 className="section-title">Resolve</h3>
      {i.history.map((h, k) => (
        <p key={k} className="text-sm"><b>{h.analyst}</b> {h.decision === "approve" ? "accepted it as recorded" : "corrected it"}
          {h.corrected_amount && <> to <span className="money">{money(h.corrected_amount)}</span></>}: “{h.note}”
          <span className="text-xs text-muted"> {new Date(h.created_at).toLocaleString("en-GB")}</span></p>))}
      <div className="mt-2 flex flex-wrap gap-2">
        <Button variant={decision === "correct" ? "primary" : "secondary"} onClick={() => setDecision("correct")}>
          {i.kind === "task" ? "Raise the missing expense" : "Correct"}</Button>
        <Button variant={decision === "approve" ? "primary" : "secondary"} onClick={() => setDecision("approve")}>Accept as recorded</Button>
      </div>
      {decision && (
        <div className="mt-3 grid gap-3 md:grid-cols-[minmax(0,1fr)_180px]">
          <label className="block"><span className="mb-1 block text-xs font-medium text-ink-2">Note (required)</span>
            <textarea rows={2} className={inputClass} value={note} onChange={(e) => setNote(e.target.value)}
              placeholder={decision === "approve" ? "Why the difference is acceptable" : "What was wrong and what you changed"} /></label>
          {decision === "correct" && i.kind === "expense" && (
            <label className="block"><span className="mb-1 block text-xs font-medium text-ink-2">Corrected amount (£)</span>
              <input className={inputClass} inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} /></label>)}
          <div className="md:col-span-2 flex items-center gap-3">
            <Button onClick={() => void submit()} disabled={note.trim().length < 3}>Record decision</Button>
            <span className="text-xs text-ink-2">Recorded with your name and role. Nothing is changed in any other system.</span>
          </div>
        </div>
      )}
      {error && <div className="mt-2"><ErrorNote message={error} /></div>}
    </section>
  );
}
