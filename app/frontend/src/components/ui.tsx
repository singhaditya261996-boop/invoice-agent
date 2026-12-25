import { useEffect, type ReactNode } from "react";

import type { Action, Band, Code } from "../api";
import { ACTION_LABELS, BAND_LABELS, codeLabel } from "../format";

export function Card({ title, action, children, className = "" }: {
  title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <section className={`rounded-[3px] border border-line bg-raised ${className}`}>
      {(title || action) && (
        <header className="flex items-center justify-between gap-3 border-b border-line px-5 py-2.5">
          <h2 className="eyebrow !text-ink-2">{title}</h2>
          {action}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

export function Button({ children, variant = "primary", className = "", ...props }:
  React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" }) {
  const styles = {
    primary: "border border-ink bg-ink text-white hover:bg-[#33312d]",
    secondary: "border border-baseline bg-raised text-ink hover:border-ink",
    ghost: "border border-transparent text-ink-2 hover:bg-wash hover:text-ink",
  }[variant];
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-[3px] px-3.5 py-[7px]
        text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-45 ${styles} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1.5 block font-medium">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

export const inputBase =
  "rounded-[3px] border border-baseline bg-raised px-3 py-2 text-sm text-ink focus:border-ink";
export const inputClass = `w-full ${inputBase}`;

export function Segmented<T extends string>({ value, options, onChange, label }: {
  value: T; options: { value: T; label: string }[]; onChange: (v: T) => void; label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex rounded-[3px] border border-baseline bg-wash p-0.5">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={`rounded-[2px] px-3 py-1.5 text-sm transition ${value === o.value
            ? "bg-raised font-medium text-ink shadow-sm" : "text-ink-2 hover:text-ink"}`}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

const BAND_STYLE: Record<Band, { color: string; icon: string }> = {
  green: { color: "bg-good", icon: "●" },
  amber: { color: "bg-warning", icon: "▲" },
  red: { color: "bg-critical", icon: "■" },
};

/** The agent's certainty band. Deliberately no percentage: the score comes from rules and has not been
 *  calibrated against outcomes, so showing "97%" would read as a probability it is not. */
export function ConfidenceBadge({ band, size = "sm" }: { confidence?: number; band: Band; size?: "sm" | "lg" }) {
  const s = BAND_STYLE[band];
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap font-medium ${size === "lg" ? "text-sm" : "text-xs"}`}
      title="How sure the rules are about the category. A rule-based score, not a probability."
    >
      <span aria-hidden className={`inline-block size-2 ${band === "green" ? "rounded-full" : band === "red" ? "" : "rotate-45"} ${s.color}`} />
      {BAND_LABELS[band]} certainty
    </span>
  );
}

const ACTION_ICON: Record<Action, string> = { auto_approve: "✓", auto_reject: "✕", escalate: "⚑" };

export function ActionBadge({ action }: { action: Action }) {
  const tone = action === "escalate" ? "border-ink text-ink" : "border-baseline text-ink-2";
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-[2px] border px-1.5 py-px text-xs font-medium ${tone}`}>
      <span aria-hidden>{ACTION_ICON[action]}</span>
      {ACTION_LABELS[action]}
    </span>
  );
}

export function CodeBadge({ code, withLabel = false }: { code: Code | null; withLabel?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-xs" title={codeLabel(code)}>
      <span className="rounded-[2px] border border-baseline bg-raised px-1 py-px font-mono">
        {code === "clean" ? "OK" : code ?? "—"}
      </span>
      {withLabel && <span className="text-ink-2">{codeLabel(code)}</span>}
    </span>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return (
    <div role="alert" className="rounded-[3px] border border-bad/40 bg-bad-bg px-4 py-3 text-sm">
      <span className="font-medium text-bad">Something went wrong. </span>
      {message}
    </div>
  );
}

export function Loading({ label = "Loading…" }: { label?: string }) {
  return <p className="py-10 text-center text-sm text-muted">{label}</p>;
}

export function Drawer({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-40 flex justify-end" role="dialog" aria-modal aria-label={title}>
      <button aria-label="Close" className="absolute inset-0 bg-black/25" onClick={onClose} />
      <div className="relative flex h-full w-full max-w-2xl flex-col border-l border-ink bg-page shadow-2xl">
        <header className="flex items-center justify-between border-b border-line px-5 py-3">
          <h2 className="font-semibold">{title}</h2>
          <Button variant="ghost" onClick={onClose} aria-label="Close panel">✕</Button>
        </header>
        <div className="flex-1 overflow-auto p-5">{children}</div>
      </div>
    </div>
  );
}

/** Where a piece of content came from. Shown wherever extracted, calculated, AI-written and human content meet. */
export type Provenance = "extracted" | "document" | "calculated" | "rules" | "ai" | "human";

const PROVENANCE: Record<Provenance, { label: string; title: string; cls: string }> = {
  extracted: { label: "Read from invoice", title: "Taken from the invoice as submitted, or as the AI model read it",
    cls: "text-muted" },
  document: { label: "From record", title: "From the purchase order or goods receipt on file", cls: "text-muted" },
  calculated: { label: "Calculated", title: "Worked out by deterministic code from the documents", cls: "text-muted" },
  rules: { label: "Written from checks", title: "Template text filled from the checks. No AI model involved",
    cls: "text-muted" },
  ai: { label: "AI-written", title: "Written by the AI model from the checked facts. Any figure not in those facts is "
    + "discarded before it is shown", cls: "bg-ai-bg text-ai px-1" },
  human: { label: "Human", title: "Entered by a person", cls: "text-muted" },
};

export function Source({ kind, className = "" }: { kind: Provenance; className?: string }) {
  const p = PROVENANCE[kind];
  return (
    <span title={p.title} className={`inline-block whitespace-nowrap rounded-[2px] text-[11px] font-medium
      ${p.cls} ${className}`}>{p.label}</span>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="hidden min-[1400px]:inline">{children}</kbd>;
}
