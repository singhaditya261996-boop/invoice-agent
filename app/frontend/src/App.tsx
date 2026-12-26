import { useEffect, useState } from "react";

import { api, STATIC_DEMO, type Role } from "./api";
import { Drawer, ErrorNote, Loading } from "./components/ui";
import { CODE_LABELS, gbp, pct } from "./format";
import { href, useAsync, useRoute } from "./hooks";
import { IdentityProvider, useIdentity } from "./identity";
import { BatchPage, type BatchTab } from "./pages/BatchPage";
import { BatchesPage } from "./pages/BatchesPage";
import { BillbackPage } from "./pages/BillbackPage";

export default function App() {
  return <IdentityProvider><Shell /></IdentityProvider>;
}

function Shell() {
  const route = useRoute();
  const [showRules, setShowRules] = useState(false);

  let page;
  if (STATIC_DEMO && route.length === 0) {
    page = <OpenDemoBatch />;
  } else if (route[0] === "billback") {
    page = <BillbackPage selected={route[1]} />;
  } else if (route[0] === "batches" && route[1]) {
    const docId = route[2] === "invoices" ? route[3] : undefined;
    const tab: BatchTab = route[2] === "dashboard" ? "dashboard" : route[2] === "policy" ? "policy" : "queue";
    page = <BatchPage batchId={route[1]} tab={tab} docId={docId} />;
  } else {
    page = <div className="flex-1 overflow-auto"><BatchesPage /></div>;
  }

  return (
    <div className="flex min-h-screen flex-col lg:h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:bg-raised focus:p-2">
        Skip to content</a>
      <header className="flex items-center justify-between gap-4 border-b border-ink bg-page px-4 py-2 sm:px-6">
        <div className="flex items-baseline gap-3 sm:gap-5">
          <a href={STATIC_DEMO ? undefined : href()} className="flex items-baseline gap-2.5">
            <span className="text-[15px] font-semibold tracking-tight">InvoiceAgent</span>
            <span className="hidden text-xs text-ink-2 lg:inline">Invoice exception desk</span>
          </a>
          <Scenarios billback={route[0] === "billback"} />
        </div>
        <div className="flex items-center gap-3 sm:gap-4">
          {STATIC_DEMO && (
            <span className="hidden text-xs text-ink-2 xl:inline">Hosted demo: recorded batch, decisions stay in this browser</span>
          )}
          <WhoAmI />
          <button onClick={() => setShowRules(true)} className="link whitespace-nowrap text-sm text-ink-2">
            <span className="sm:hidden">Rules</span><span className="hidden sm:inline">How it decides</span></button>
        </div>
      </header>
      <main id="main" className="flex min-h-0 flex-1 flex-col">{page}</main>
      {showRules && <RulesDrawer onClose={() => setShowRules(false)} />}
    </div>
  );
}

/** The two things this app shows: AP invoice exceptions, and the separate billback scenario (brief 005).
 *  The hosted demo opens straight into the AP batch, so without this the billback audit could not be found. */
function Scenarios({ billback }: { billback: boolean }) {
  const { data: c } = useAsync(api.config, []);
  if (!c?.billback_demo_enabled) return null;
  const tab = (active: boolean) => `border-b-2 pb-0.5 text-sm ${active ? "border-ink font-medium text-ink"
    : "border-transparent text-ink-2 hover:text-ink"}`;
  return (
    <nav aria-label="Scenarios" className="flex gap-3 whitespace-nowrap sm:gap-4">
      <a href={href()} aria-current={!billback ? "page" : undefined} className={tab(!billback)}>
        AP<span className="hidden sm:inline"> invoices</span></a>
      <a href={href("billback")} aria-current={billback ? "page" : undefined} className={tab(billback)}>
        Billback<span className="hidden sm:inline"> audit (rentals)</span></a>
    </nav>
  );
}

/** Stand-in for sign-in: the name and role recorded against each decision. The server enforces what each role may do. */
function WhoAmI() {
  const me = useIdentity();
  return (
    <div className="flex items-center gap-2 text-sm">
      <label className="hidden items-center gap-1.5 md:flex">
        <span className="text-xs text-ink-2">Name</span>
        <input value={me.name} onChange={(e) => me.setName(e.target.value)} placeholder="Your name"
          className="w-28 border-b border-baseline bg-transparent px-1 py-0.5 focus:border-ink" />
      </label>
      <label className="flex items-center gap-1.5">
        <span className="sr-only md:not-sr-only md:text-xs md:text-ink-2">Role</span>
        <select value={me.role} onChange={(e) => me.setRole(e.target.value as Role)}
          title="Approvers may approve invoices above the PO or above the analyst limit"
          className="rounded-[2px] border border-baseline bg-raised px-1.5 py-0.5 text-sm">
          <option value="analyst">AP analyst</option>
          <option value="approver">Approver</option>
        </select>
      </label>
    </div>
  );
}

/** The hosted demo has exactly one batch, so skip the batch-setup screen and open its queue. */
function OpenDemoBatch() {
  const { data, error } = useAsync(api.batches, []);
  useEffect(() => {
    if (data?.[0]) window.location.replace(href("batches", data[0].id));
  }, [data]);
  return error ? <ErrorNote message={error} /> : <Loading label="Opening the demo batch…" />;
}

function RulesDrawer({ onClose }: { onClose: () => void }) {
  const { data: c, error } = useAsync(api.config, []);
  return (
    <Drawer title="How the agent decides" onClose={onClose}>
      {error && <ErrorNote message={error} />}
      {!c ? <Loading /> : (
        <div className="space-y-6 leading-relaxed">
          <section>
            <h3 className="section-title">Five steps for every invoice</h3>
            <ol className="list-decimal space-y-1 pl-5 text-ink-2">
              <li><b className="text-ink">Read</b> the fields. Structured data is used as sent; documents are read by the AI
                model, and a misread is caught by the arithmetic checks.</li>
              <li><b className="text-ink">Match</b> to a purchase order: on the PO number, or by supplier, amount and lines.</li>
              <li><b className="text-ink">Check</b> against the PO and goods receipt: amounts, quantities, prices, VAT at
                {" "}{pct(Number(c.vat_rate))}, supplier, PO status, duplicates, delivery notes. Plain code, no AI.</li>
              <li><b className="text-ink">Categorise</b> into one exception type. Where several fit, the AI model may choose
                among the ones the checks found, never invent one.</li>
              <li><b className="text-ink">Decide or escalate.</b> Rules, applied after the model, decide what it may do alone.</li>
            </ol>
          </section>
          <section>
            <h3 className="section-title">What it may do on its own</h3>
            <ul className="space-y-1.5 text-ink-2">
              <li>Approve clean invoices and {c.auto_resolvable.filter((x) => x !== "E04").map((x) => CODE_LABELS[x].toLowerCase())
                .join(", ")} when every check passes.</li>
              <li>Reject exact duplicates.</li>
              <li>Everything else comes to a person, with the evidence. Amount tolerance: {pct(Number(c.tolerance.pct))} or
                {" "}£{c.tolerance.absolute_gbp}, {c.tolerance.rule}.</li>
            </ul>
          </section>
          <section>
            <h3 className="section-title">What people may do</h3>
            <ul className="space-y-1.5 text-ink-2">
              <li>Analysts can approve, hold, reject, request a credit note or send to an approver. Holding, rejecting and
                requesting a credit note need a note.</li>
              <li>Approving an invoice above its PO, or above {c.analyst_approval_limit ? gbp(c.analyst_approval_limit) : "the limit"},
                needs an approver, and not the person who sent it to them.</li>
              <li>Every decision is kept, in order, and exported with the audit trail.</li>
            </ul>
          </section>
          <section>
            <h3 className="section-title">About the certainty bands</h3>
            <p className="text-ink-2">High, medium and low come from a rule-based score. It has not been calibrated against
              real outcomes, so it is shown as a band, not a percentage.</p>
          </section>
          <p className="text-xs text-ink-2">AI model: <span className="ref">{c.llm_model}</span>
            {c.llm_replayed ? " (recorded responses replayed; no live calls)" : ""}. Server mode: {c.default_mode}.</p>
        </div>
      )}
    </Drawer>
  );
}
