import { BLOCKED, maths, words, type Session } from "@/lib/api";

const percent = (n: number) => `${Math.round(n * 100)}%`;

const MOVE: Record<string, string> = {
  small_hint: "Gave a small hint",
  socratic_question: "Asked a question",
  visual_explanation: "Suggested a picture",
  analogous_example: "Used a similar example",
  prerequisite_review: "Went back to an earlier skill",
  independent_practice: "Left the next step to the student",
  human_support: "Suggested asking a teacher",
  worked_solution: "Showed the full working",
};
const move = (action: string, mine: boolean) =>
  mine && action === "independent_practice" ? "Left the next step to you" : MOVE[action] ?? words(action);

/** Why the tutor did what it did. The three main points stay visible and the rest opens on request. */
export function Reasoning({ session, skills, mine = false }: { session: Session; skills: Record<string, string>; mine?: boolean }) {
  const { diagnosis: d, state, action } = session;
  const last = session.changes.at(-1);
  const moved = Object.keys(skills).filter(
    (s) => d.affected_skills.includes(s) || Math.abs(state.mastery[s] - state.prior[s]) > 0.01);
  // The AI describes a mistake freely, and that can include the right step.
  const hidden = session.mode === "general" && d.rule !== "none";
  const transfer = session.transfer_results.at(-1);
  const blocked = session.messages.findLast((m) => m.role === "tutor")?.blocked;

  return (
    <div className="reasoning">
      <div>
        <h3>{mine ? "Why you got this help" : "What the tutor did, and why"}</h3>
        <p><strong>{move(action.action, mine)}.</strong> {action.reason}</p>
      </div>

      <div>
        <h3>Likely cause</h3>
        <p>
          <strong>{hidden ? "A step to look at again" : d.title}.</strong>
          {d.rule !== "none" && <> {percent(d.confidence)} confident{d.requires_clarification && ", so it asks first"}.</>}
        </p>
      </div>

      {moved.length > 0 && (
        <div>
          <h3>{mine ? "Your skills so far" : "What the student seems to know"}</h3>
          <dl className="skills">
            {moved.map((s) => {
              const before = last?.before[s] ?? state.prior[s];
              const [was, now] = [percent(before), percent(state.mastery[s])];
              return (
                <div key={s}>
                  <dt>{skills[s]}<span>{was === now ? now : `${was} to ${now}`}</span></dt>
                  <dd aria-hidden><span className="bar"><i style={{ width: now }} /><b style={{ left: was }} /></span></dd>
                </div>
              );
            })}
          </dl>
          <p className="small">A rough estimate from a few replies, not a score. The red mark shows the estimate before the last reply.</p>
        </div>
      )}

      <details>
        <summary>See the details</summary>
        <div className="more">
          <div>
            <h3>How it was checked</h3>
            <p>
              {session.mode === "algebra"
                ? "Each line was checked exactly, using fixed rules of algebra."
                : "AI read the working, and the numbers were recalculated separately where possible. It can be wrong, so ask your teacher if you disagree."}
            </p>
            {blocked && <p>The AI&apos;s last hint was replaced with a built-in one because {BLOCKED[blocked]}.</p>}
          </div>
          <div>
            <h3>Evidence{d.first_suspected_step ? ` for line ${d.first_suspected_step}` : ""}</h3>
            <ul>{d.evidence.map((e) => <li key={e}>{maths(e)}</li>)}</ul>
            {d.alternatives.length > 0 && <p>It could also be: {d.alternatives.join("; ")}.</p>}
          </div>
          {hidden && d.explanation && (
            <details>
              <summary>Show the suspected mistake (this can give the step away)</summary>
              <p>{maths(d.explanation)}</p>
            </details>
          )}
          <div>
            <h3>Progress</h3>
            <dl className="shown">
              <div><dt>Hints used</dt><dd>{state.hint_count}</dd></div>
              <div><dt>Explained the idea in words</dt><dd>{session.explained_concept ? "Yes" : "Not yet"}</dd></div>
              <div><dt>Corrected the first question</dt><dd>{d.rule === "none" ? "No correction needed" : session.original_corrected ? "Yes" : "Not yet"}</dd></div>
              <div><dt>Solved a new question without a hint</dt><dd>{transfer === undefined ? "Not tried" : transfer ? "Yes" : "No"}</dd></div>
            </dl>
          </div>
          <div>
            <h3>Every step so far</h3>
            <ol className="history">
              {state.intervention_history.map((h, i) => (
                <li key={i}><strong>{move(h.action, mine)}.</strong> {h.reason}{h.outcome && <span className="small"><br />Reply: {maths(h.outcome)}</span>}</li>
              ))}
            </ol>
          </div>
        </div>
      </details>
    </div>
  );
}
