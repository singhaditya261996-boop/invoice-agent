import { createContext, useContext, useState, type ReactNode } from "react";

import type { Decision, Role } from "./api";

/** Who is making decisions in this browser. A demo stand-in for sign-in: the server still enforces what
 *  each role may do (D-21), so switching role here cannot let an analyst approve above the PO unnoticed;
 *  the decision is recorded under the role and name chosen. */
interface Identity {
  name: string;
  role: Role;
  setName: (v: string) => void;
  setRole: (v: Role) => void;
}

const Ctx = createContext<Identity | null>(null);

function read(key: string, fallback: string): string {
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* storage unavailable: keep it for this page view */
  }
}

export function IdentityProvider({ children }: { children: ReactNode }) {
  const [name, setNameState] = useState(() => read("invoice-agent.analyst", ""));
  const [role, setRoleState] = useState<Role>(() => (read("invoice-agent.role", "analyst") as Role));
  const setName = (v: string) => { setNameState(v); write("invoice-agent.analyst", v); };
  const setRole = (v: Role) => { setRoleState(v); write("invoice-agent.role", v); };
  return <Ctx.Provider value={{ name, role, setName, setRole }}>{children}</Ctx.Provider>;
}

export function useIdentity(): Identity {
  const value = useContext(Ctx);
  if (!value) throw new Error("useIdentity outside IdentityProvider");
  return value;
}

/** An unsaved decision, kept per invoice for the browser session so a refresh or a detour does not lose it. */
export interface Draft {
  decision: Decision | null;
  note: string;
}

export function loadDraft(key: string): Draft | null {
  try {
    const raw = sessionStorage.getItem(`invoice-agent.draft.${key}`);
    return raw ? (JSON.parse(raw) as Draft) : null;
  } catch {
    return null;
  }
}

export function saveDraft(key: string, draft: Draft | null) {
  try {
    if (!draft || (!draft.decision && !draft.note.trim())) sessionStorage.removeItem(`invoice-agent.draft.${key}`);
    else sessionStorage.setItem(`invoice-agent.draft.${key}`, JSON.stringify(draft));
  } catch {
    /* storage unavailable */
  }
}
