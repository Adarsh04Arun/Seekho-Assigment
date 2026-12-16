"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { getSetup, message, type Setup } from "@/lib/api";

/** Loads what the page needs from the server, and explains a slow start or an error. */
export function Ready({ children }: { children: (setup: Setup) => ReactNode }) {
  const [setup, setSetup] = useState<Setup>();
  const [error, setError] = useState("");
  const load = useCallback(() => {
    setError("");
    getSetup().then(setSetup, (e) => setError(message(e)));
  }, []);
  useEffect(load, [load]);

  if (error) return <p className="notice" role="alert">{error} <button className="plain" onClick={load}>Try again</button></p>;
  if (!setup) return <p className="notice" role="status">Starting the tutor. If it has been asleep, this can take a minute.</p>;
  return <>{children(setup)}</>;
}
