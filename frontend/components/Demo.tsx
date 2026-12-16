"use client";

import { useState } from "react";
import { message, respond, type Setup } from "@/lib/api";
import { Notebook } from "./Notebook";
import { Reasoning } from "./Reasoning";

export function Demo({ setup }: { setup: Setup }) {
  const first = setup.scenarios.map((s) => s.session);
  const [sessions, setSessions] = useState(first);
  const [turn, setTurn] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const turns = Math.max(...setup.scenarios.map((s) => s.replies.length));

  async function next() {
    setBusy(true);
    setError("");
    try {
      setSessions(await Promise.all(setup.scenarios.map((s, i) =>
        turn < s.replies.length ? respond(sessions[i], s.replies[turn]) : sessions[i])));
      setTurn(turn + 1);
    } catch (e) {
      setError(message(e));
    }
    setBusy(false);
  }

  return (
    <>
      <p className="lead">Two students make the same mistake, but they don&apos;t need the same help. Step through their replies and watch the tutor adjust.</p>
      <p className="small">The students aren&apos;t real and their replies are scripted. The tutor&apos;s decisions are its own.</p>
      <div className="controls">
        <button className="primary" onClick={next} disabled={busy || turn >= turns}>
          {turn >= turns ? "All replies shown" : "Show next replies"}
        </button>
        <button className="plain" onClick={() => { setSessions(first); setTurn(0); setError(""); }} disabled={busy || turn === 0}>
          Start over
        </button>
        <p className="small">Reply {turn} of {turns}</p>
      </div>
      {error && <p className="notice" role="alert">{error}</p>}
      <div className="pair">
        {setup.scenarios.map((s, i) => (
          <section key={s.id} aria-label={s.name}>
            <h2>{s.name}</h2>
            <p className="summary">{s.summary}</p>
            <Notebook session={sessions[i]} />
            <Reasoning session={sessions[i]} skills={setup.skills} />
          </section>
        ))}
      </div>
    </>
  );
}
