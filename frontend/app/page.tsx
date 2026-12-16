"use client";

import { useEffect, useState } from "react";
import { OwnWork } from "@/components/OwnWork";
import { Ready } from "@/components/Ready";
import type { Session } from "@/lib/api";

const SAVED = "maths-tutor-session-1";

export default function Page() {
  const [session, setSession] = useState<Session>();

  // Kept for this tab only, so opening the docs or refreshing doesn't lose the work.
  useEffect(() => {
    try { const saved = sessionStorage.getItem(SAVED); if (saved) setSession(JSON.parse(saved)); } catch { /* start fresh */ }
  }, []);
  function keep(next?: Session) {
    setSession(next);
    try { next ? sessionStorage.setItem(SAVED, JSON.stringify(next)) : sessionStorage.removeItem(SAVED); } catch { /* storage is off */ }
  }

  return (
    <>
      {!session && (
        <section className="hero">
          <div>
            <div>
              <h1>Find the step that went wrong</h1>
              <p>Get a hint for the exact line you&apos;re stuck on, and fix it yourself. For every chapter of Class 10 maths.</p>
              <a className="cta" href="#start">Check your working</a>
            </div>
            <figure className="maths" aria-label="Example: to find the 10th term of 2, 7, 12, a student writes a10 = 2 + 10 × 5. The tutor asks how many jumps there are from the 1st term to the 10th.">
              <p>2, 7, 12, … 10th term?</p>
              <p><mark>a₁₀ = 2 + 10 × 5</mark></p>
              <figcaption>How many jumps are there from the 1st term to the 10th?</figcaption>
            </figure>
          </div>
        </section>
      )}
      <main id="start">
        <Ready>{(setup) => <OwnWork setup={setup} session={session} setSession={keep} />}</Ready>
        {!session && (
          <ol className="how">
            <li><strong>Add your working</strong>Type it or take a photo. You check the text before anything is marked.</li>
            <li><strong>See where it went wrong</strong>The tutor checks every line and stops at the first one that doesn&apos;t follow.</li>
            <li><strong>Fix it yourself</strong>You get a hint first. If it doesn&apos;t help, the tutor explains it another way.</li>
          </ol>
        )}
      </main>
    </>
  );
}
