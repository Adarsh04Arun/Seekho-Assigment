"use client";

import { useCallback, useEffect, useState } from "react";
import { Demo } from "@/components/Demo";
import { OwnWork } from "@/components/OwnWork";
import { getSetup, message, type Setup } from "@/lib/api";

export default function Page() {
  const [setup, setSetup] = useState<Setup>();
  const [error, setError] = useState("");
  const [view, setView] = useState<"demo" | "own">("demo");

  const load = useCallback(() => {
    setError("");
    getSetup().then(setSetup, (e) => setError(message(e)));
  }, []);
  useEffect(load, [load]);

  return (
    <main>
      <header className="top">
        <h1>Two students, one mistake, two ways to help</h1>
        <p>
          This Class 10 maths tutor checks each line of working, works out which idea might be missing, and changes its
          approach when a hint doesn&apos;t work.
        </p>
        <nav aria-label="Choose a view">
          <button aria-pressed={view === "demo"} onClick={() => setView("demo")}>Compare two students</button>
          <button aria-pressed={view === "own"} onClick={() => setView("own")}>Check your own working</button>
        </nav>
      </header>
      {error ? (
        <p className="notice" role="alert">{error} <button className="plain" onClick={load}>Try again</button></p>
      ) : !setup ? (
        <p className="notice" role="status">Opening the notebooks. If the server has been asleep, this can take a minute.</p>
      ) : (
        <>
          <div hidden={view !== "demo"}><Demo setup={setup} /></div>
          <div hidden={view !== "own"}><OwnWork setup={setup} /></div>
        </>
      )}
    </main>
  );
}
