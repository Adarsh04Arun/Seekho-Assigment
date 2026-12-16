"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

type Ask = { text: string; right: string; wrong: string; rightFirst?: boolean };
type Puzzle = { chapter: string; question: string; lines: string[]; bad: number; fixed: string[]; ask: Ask; again: Ask; told: string };

// Written by hand, so the landing page works without the server or the AI.
const PUZZLES: Puzzle[] = [
  {
    chapter: "Progressions", question: "Find the 10th term of 2, 7, 12, …",
    lines: ["a = 2, d = 5", "a₁₀ = 2 + 10 × 5", "a₁₀ = 52"], bad: 1, fixed: ["a₁₀ = 2 + 9 × 5", "a₁₀ = 47"],
    ask: { text: "How many jumps are there from the 1st term to the 10th?", wrong: "10 jumps", right: "9 jumps" },
    again: { text: "Try a shorter one. How many jumps take you from 2 to 12 in 2, 7, 12?", right: "2 jumps", wrong: "3 jumps", rightFirst: true },
    told: "Count the gaps, not the terms. Three terms have 2 gaps, so ten terms have 9.",
  },
  {
    chapter: "Trigonometry", question: "A is acute and sin A = 3/5. Find cos A.",
    lines: ["sin²A + cos²A = 1", "cos²A = 1 − 3/5", "cos²A = 2/5", "cos A = √(2/5)"], bad: 1,
    fixed: ["cos²A = 1 − 9/25", "cos²A = 16/25", "cos A = 4/5"],
    ask: { text: "sin A is 3/5. What is sin²A?", right: "9/25", wrong: "3/5", rightFirst: true },
    again: { text: "sin²A means sin A × sin A. What is 3/5 × 3/5?", wrong: "9/5", right: "9/25" },
    told: "Multiply the tops and the bottoms: 3 × 3 = 9 and 5 × 5 = 25, so sin²A = 9/25.",
  },
  {
    chapter: "Quadratics", question: "Solve x² − 5x + 6 = 0.",
    lines: ["(x − 2)(x − 3) = 0", "x − 2 = 0 or x − 3 = 0", "x = −2 or x = −3"], bad: 2, fixed: ["x = 2 or x = 3"],
    ask: { text: "Put x = −2 into x − 2. What do you get?", wrong: "0", right: "−4" },
    again: { text: "Which number leaves 0 when you take away 2?", right: "2", wrong: "−2", rightFirst: true },
    told: "2 − 2 = 0, so x − 2 = 0 gives x = 2. In the same way, x − 3 = 0 gives x = 3.",
  },
  {
    chapter: "Probability", question: "Two coins are tossed. Find P(at least one head).",
    lines: ["Outcomes: HH, HT, TT", "2 of the 3 have a head", "P = 2/3"], bad: 0,
    fixed: ["Outcomes: HH, HT, TH, TT", "3 of the 4 have a head", "P = 3/4"],
    ask: { text: "Is tails then heads the same outcome as heads then tails?", wrong: "Yes, the same", right: "No, it's different" },
    again: { text: "Say one coin is red and one is blue. Is red heads, blue tails the same as red tails, blue heads?", right: "No", wrong: "Yes", rightFirst: true },
    told: "Each coin can land either way, so HT and TH are two separate outcomes.",
  },
];

export function SpotIt() {
  const [at, setAt] = useState(0);
  const [stage, setStage] = useState<"find" | "ask" | "again" | "done">("find");
  const [tried, setTried] = useState<number[]>([]);
  const [told, setTold] = useState(false);
  const said = useRef<HTMLDivElement>(null);
  const p = PUZZLES[at];

  // The button that was pressed is gone by now, so move focus to what replaced it.
  useEffect(() => { if (stage !== "find") said.current?.focus({ preventScroll: true }); }, [stage]);

  function open(next: number) { setAt(next); setStage("find"); setTried([]); setTold(false); }
  function pick(i: number) { if (i === p.bad) setStage("ask"); else if (!tried.includes(i)) setTried([...tried, i]); }
  function answer(right: boolean) {
    if (right) return setStage("done");
    if (stage === "ask") return setStage("again");
    setTold(true); setStage("done");
  }

  const done = stage === "done";
  const lines = done ? [...p.lines.slice(0, p.bad), ...p.fixed] : p.lines;
  const ask = stage === "again" ? p.again : p.ask;
  const last = tried.at(-1);
  const options = [[ask.right, true], [ask.wrong, false]] as [string, boolean][];
  if (!ask.rightFirst) options.reverse();

  return (
    <section className="stage" aria-label="Spot the mistake">
      <div className="spot">
      <div className="spot-tabs">
        {PUZZLES.map((q, i) => <button key={q.chapter} aria-pressed={i === at} onClick={() => open(i)}>{q.chapter}</button>)}
      </div>
      <div className="spot-work">
      <p className="spot-q">{p.question}</p>
      <ol key={`${at}-${done}`} className={done ? "fixed" : undefined}>
        {lines.map((line, i) => (
          <li key={i} className={stage !== "find" && i === p.bad ? "bad" : undefined}>
            {stage === "find"
              ? <button onClick={() => pick(i)} disabled={tried.includes(i)}><span className="m">{line}</span>{tried.includes(i) && <small>Not this one</small>}</button>
              : <p><span className="m">{line}</span></p>}
          </li>
        ))}
      </ol>
      </div>
      <div className="spot-say" ref={said} tabIndex={-1} aria-live="polite">
        {stage === "find" && (
          <>
            <p className="spot-lead">{last === undefined ? "One line goes wrong first. Tap it."
              : last < p.bad ? "That line is right. Look further down." : "That line only follows from an earlier mistake. Look further up."}</p>
            {last === undefined && <p>Guessing is fine. You&apos;ll get a hint either way.</p>}
          </>
        )}
        {(stage === "ask" || stage === "again") && (
          <>
            <p>{stage === "ask" ? "You found it. " : "Let's try it another way. "}{ask.text}</p>
            <div className="spot-options">
              {options.map(([label, right]) => <button key={stage + label} className="secondary" onClick={() => answer(right)}>{label}</button>)}
            </div>
          </>
        )}
        {done && (
          <>
            <p>{told ? p.told : "That's the idea. The line is fixed, and so is the answer."}</p>
            <div className="spot-options">
              <button className="primary" onClick={() => open((at + 1) % PUZZLES.length)}>Try another</button>
              <Link href="/tutor">Check your own working</Link>
            </div>
          </>
        )}
      </div>
      </div>
    </section>
  );
}
