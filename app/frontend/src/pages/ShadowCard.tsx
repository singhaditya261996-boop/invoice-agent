import type { ReactNode } from "react";

import { api, type Action, type AgreementRow, type Code, type ShadowCase } from "../api";
import { Stat } from "../components/charts";
import { Card, CodeBadge, ErrorNote, Loading } from "../components/ui";
import { CODE_LABELS, DECISION_LABELS, gbp, pct, PROPOSAL_LABELS } from "../format";
import { href, useAsync } from "../hooks";

/** D-17: the agent proposes, analysts decide, and this compares the two before any autonomy is on. */
export function ShadowCard({ batchId, refreshKey }: { batchId: string; refreshKey: number }) {
  const { data: s, error } = useAsync(() => api.shadow(batchId), [batchId, refreshKey]);
  if (error) return <ErrorNote message={error} />;
  if (!s) return <Card title="Shadow mode: the agent's proposals against your decisions"><Loading /></Card>;

  const proposedApprovals = s.by_action.find((r) => r.key === "auto_approve");
  return (
    <Card title="Shadow mode: the agent's proposals against your decisions">
      <p className="mb-5 max-w-3xl text-sm text-ink-2">
        Nothing in this batch was approved or rejected automatically. The agent recorded what it would have done, and
        every invoice came to an analyst. This is the evidence to look at before switching any autonomy on.
      </p>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Proposals reviewed" value={`${s.reviewed} of ${s.with_proposal}`}
          sub={s.without_proposal ? `${s.without_proposal} unreadable, so no proposal` : "every invoice had a proposal"} />
        <Stat label="Agreement" value={s.agreement_rate === null ? "—" : pct(s.agreement_rate)}
          sub={`${s.agreed} of ${s.reviewed} reviewed`} />
        <Stat label="Would have paid wrongly" value={s.would_have_paid.length}
          sub={s.would_have_paid.length ? `${gbp(s.would_have_paid_total)} an analyst stopped or held`
            : `of ${proposedApprovals?.reviewed ?? 0} proposed approvals reviewed`}
          target={{ ok: s.would_have_paid.length === 0, text: s.would_have_paid.length === 0
            ? "None so far" : "The agent would have paid these" }} />
        <Stat label="Would have rejected wrongly" value={s.would_have_rejected.length}
          sub="proposed rejections an analyst approved"
          target={{ ok: s.would_have_rejected.length === 0, text: s.would_have_rejected.length === 0
            ? "None so far" : "Supplier would have been refused" }} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <AgreementTable title="By proposal" heading="Proposal" rows={s.by_action}
          label={(k) => PROPOSAL_LABELS[k as Action]} />
        <AgreementTable title="By exception type" heading="Exception type" rows={s.by_category}
          label={(k) => <><CodeBadge code={k as Code} /> <span className="ml-1 text-ink-2">{CODE_LABELS[k as Code]}</span></>} />
      </div>

      <Cases batchId={batchId} title="What the agent would have paid that an analyst did not" cases={s.would_have_paid}
        empty="No proposed approval has been rejected or held." />
      <Cases batchId={batchId} title="What the agent would have rejected that an analyst approved"
        cases={s.would_have_rejected} empty="No proposed rejection has been approved." />

      <p className="mt-5 text-xs text-muted">
        An analyst agrees when they keep the agent's classification and carry out its proposal; a proposed escalation is
        carried out by any decision. A hold on a would-be approval counts against the agent until it is resolved.
        Disagreeing with a proposal is not an override unless the classification changes (D-17).
      </p>
    </Card>
  );
}

function AgreementTable({ title, heading, rows, label }: {
  title: string; heading: string; rows: AgreementRow[]; label: (key: string) => ReactNode;
}) {
  return (
    <div>
      <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">{title}</h3>
      <table className="w-full text-sm">
        <thead className="text-left text-xs text-muted">
          <tr>
            <th className="pb-2 font-medium">{heading}</th>
            <th className="pb-2 pl-3 text-right font-medium">Proposed</th>
            <th className="pb-2 pl-3 text-right font-medium">Reviewed</th>
            <th className="pb-2 pl-3 text-right font-medium">Agreed</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key} className="border-t border-line">
              <td className="py-2">{label(r.key)}</td>
              <td className="tabular py-2 text-right text-ink-2">{r.proposed}</td>
              <td className="tabular py-2 text-right text-ink-2">{r.reviewed}</td>
              <td className="tabular py-2 text-right font-medium">
                {r.agreement_rate === null ? <span className="text-muted">—</span> : pct(r.agreement_rate)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Cases({ batchId, title, cases, empty }: { batchId: string; title: string; cases: ShadowCase[]; empty: string }) {
  return (
    <div className="mt-6">
      <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">{title}</h3>
      {cases.length === 0 ? <p className="text-sm text-muted">{empty}</p> : (
        <ul className="space-y-2">
          {cases.map((c) => (
            <li key={c.doc_id} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 rounded-lg border border-line
              bg-raised px-3 py-2 text-sm">
              <a href={href("batches", batchId, "invoices", c.doc_id)} className="font-medium hover:underline">
                {c.invoice_number ?? c.doc_id}</a>
              <span className="text-ink-2">{c.supplier_name ?? "—"}</span>
              <span className="tabular">{gbp(c.total_amount)}</span>
              <CodeBadge code={c.code} />
              <span className="text-ink-2">agent {pct(c.confidence)} sure · analyst chose {DECISION_LABELS[c.decision]}</span>
              {c.note && <span className="w-full text-ink-2">“{c.note}” — {c.analyst}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
