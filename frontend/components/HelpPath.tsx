"use client";

import { useState } from "react";

const STEPS = {
  hint: ["Small hint", "A nudge to recheck one line"],
  ask: ["Question", "Brings out what the student thinks"],
  picture: ["Picture", "Shows the same idea another way"],
  example: ["Similar example", "The idea with other numbers"],
  earlier: ["Earlier skill", "Rebuilds what this step depends on"],
  working: ["Full working", "Then a similar question to try alone"],
} as const;

/** Mirrors the order in backend/app/tutoring/policy.py. Change both together. */
export function HelpPath() {
  const [slip, setSlip] = useState(false);
  const [weak, setWeak] = useState(false);
  const path: (keyof typeof STEPS)[] = [
    slip ? "hint" : "ask", "picture", ...(weak ? ["earlier", "example"] as const : ["example", "earlier"] as const), "working"];

  return (
    <div className="path">
      <div className="path-controls">
        <fieldset>
          <legend>The mistake looks like</legend>
          <label><input type="radio" name="mistake" checked={!slip} onChange={() => setSlip(false)} /> a wrong idea</label>
          <label><input type="radio" name="mistake" checked={slip} onChange={() => setSlip(true)} /> a calculation slip</label>
        </fieldset>
        <fieldset>
          <legend>The earlier skill looks</legend>
          <label><input type="radio" name="skill" checked={!weak} onChange={() => setWeak(false)} /> secure</label>
          <label><input type="radio" name="skill" checked={weak} onChange={() => setWeak(true)} /> weak, under 40%</label>
        </fieldset>
      </div>
      <ol aria-live="polite">
        {path.map((id) => <li key={id}><strong>{STEPS[id][0]}</strong><span>{STEPS[id][1]}</span></li>)}
      </ol>
    </div>
  );
}
