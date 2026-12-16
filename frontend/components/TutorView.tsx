"use client";

import { useEffect, useState } from "react";
import { OwnWork } from "./OwnWork";
import { Ready } from "./Ready";
import type { Session } from "@/lib/api";

const SAVED = "maths-tutor-session-1";

export function TutorView() {
  const [session, setSession] = useState<Session>();

  // Kept for this tab only, so opening another page or refreshing doesn't lose the work.
  useEffect(() => {
    try { const saved = sessionStorage.getItem(SAVED); if (saved) setSession(JSON.parse(saved)); } catch { /* start fresh */ }
  }, []);
  function keep(next?: Session) {
    setSession(next);
    try { next ? sessionStorage.setItem(SAVED, JSON.stringify(next)) : sessionStorage.removeItem(SAVED); } catch { /* storage is off */ }
  }

  return <Ready>{(setup) => <OwnWork setup={setup} session={session} setSession={keep} />}</Ready>;
}
