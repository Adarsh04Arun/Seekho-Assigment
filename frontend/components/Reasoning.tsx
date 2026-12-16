import { maths, words, type Session } from "@/lib/api";

const percent = (n: number) => `${Math.round(n * 100)}%`;

export function Reasoning({ session, skills }: { session: Session; skills: Record<string, string> }) {
  const { diagnosis: d, state, action } = session;
  const last = session.changes.at(-1);
  const moved = Object.keys(skills).filter(
    (s) => d.affected_skills.includes(s) || Math.abs(state.mastery[s] - state.prior[s]) > 0.01);
  // The AI describes a mistake freely, and that can include the right step.
  const hidden = session.mode === "general" && d.rule !== "none";
  const transfer = session.transfer_results.at(-1);

  return (
    <div className="reasoning">
      <h3>Why the tutor did this</h3>
      <p className="move"><strong>{words(action.action)}</strong> {action.reason}</p>

      <h4>How it was checked</h4>
      <p>
        {session.mode === "algebra"
          ? "Each line was checked exactly, using fixed rules of algebra."
          : "AI read the working, and the numbers were recalculated separately where possible. It can be wrong, so ask your teacher if you disagree."}
      </p>

      <h4>Likely cause</h4>
      <p>
        {hidden ? "A step to look at again" : d.title}
        {d.rule !== "none" && <> ({words(d.error_category)}{d.first_suspected_step ? `, line ${d.first_suspected_step}` : ""}). Confidence {percent(d.confidence)}{d.requires_clarification && ", so the tutor asks first"}.</>}
      </p>
      <ul>{d.evidence.map((e) => <li key={e}>{maths(e)}</li>)}</ul>
      {hidden && d.explanation && (
        <details>
          <summary>Show the suspected mistake (this can give the step away)</summary>
          <p>{maths(d.explanation)}</p>
        </details>
      )}
      {d.alternatives.length > 0 && <p>It could also be: {d.alternatives.join("; ")}.</p>}

      {moved.length > 0 && <>
        <h4>Estimated skills</h4>
        <dl className="skills">
          {moved.map((s) => {
            const before = last?.before[s] ?? state.prior[s];
            return (
              <div key={s}>
                <dt>{skills[s]}</dt>
                <dd>
                  <span className="bar" aria-hidden><i style={{ width: percent(state.mastery[s]) }} /><b style={{ left: percent(before) }} /></span>
                  {percent(before) === percent(state.mastery[s]) ? percent(before) : `${percent(before)} to ${percent(state.mastery[s])}`}
                </dd>
              </div>
            );
          })}
        </dl>
        <p className="small">{last && <>Last update: {maths(last.trigger)}. </>}These are rough estimates from a few replies, not a score.</p>
      </>}

      <h4>Shown so far</h4>
      <dl className="shown">
        <div><dt>Hints used</dt><dd>{state.hint_count}</dd></div>
        <div><dt>Explained the idea in words</dt><dd>{session.explained_concept ? "Yes" : "Not yet"}</dd></div>
        <div><dt>Corrected the first question</dt><dd>{d.rule === "none" ? "No correction needed" : session.original_corrected ? "Yes" : "Not yet"}</dd></div>
        <div><dt>Solved a new question without a hint</dt><dd>{transfer === undefined ? "Not tried" : transfer ? "Yes" : "No"}</dd></div>
      </dl>

      <details>
        <summary>Every step the tutor took</summary>
        <ol className="history">
          {state.intervention_history.map((h, i) => (
            <li key={i}><strong>{words(h.action)}</strong> {h.reason}{h.outcome && <><br />Reply: {maths(h.outcome)}</>}</li>
          ))}
        </ol>
      </details>
    </div>
  );
}
