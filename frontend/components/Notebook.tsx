import { maths, type Message, type Session } from "@/lib/api";

const MARK = { valid: "✓", invalid: "✕", follows: "", not_assessed: "", unread: "?" };

function AreaModel({ model }: { model: NonNullable<Message["area_model"]> }) {
  return (
    <figure className="area maths">
      <table>
        <caption>Fill in each part</caption>
        <thead><tr><td />{model.terms.map((t, i) => <th key={i} scope="col">{maths(t)}</th>)}</tr></thead>
        <tbody><tr><th scope="row">{model.multiplier}</th>{model.terms.map((_, i) => <td key={i} className="cell" aria-label="blank" />)}</tr></tbody>
      </table>
    </figure>
  );
}

export function Notebook({ session }: { session: Session }) {
  return (
    <article>
      <div className="working">
        <p className={session.mode === "general" ? "maths question long" : "maths question"}>
          {maths(session.mode === "general" ? session.problem.question_text || session.problem.question_expression : session.problem.question_expression)}
        </p>
        <ol>
          {session.checks.map((c) => (
            <li key={c.step_number} className={c.status}>
              <span className="mark" aria-hidden>{MARK[c.status]}</span>
              <span className="maths line"><span>{maths(c.expression)}</span></span>
              {/* A tick says enough for most correct lines. */}
              <span className={c.status === "valid" && !c.note.startsWith("You") ? "sr" : "note"}>{c.note}</span>
            </li>
          ))}
        </ol>
      </div>
      <ol className="talk" aria-live="polite" aria-label="Conversation">
        {session.messages.map((m, i) => (
          <li key={i} className={m.role}>
            <span className="who">{m.role === "tutor" ? "Tutor" : m.source === "simulated" ? "Student (simulated)" : "You"}</span>
            <p>{maths(m.text)}</p>
            {m.area_model && <AreaModel model={m.area_model} />}
            {m.sources.length > 0 && (
              <p className="sources">Based on {m.sources.map((s) => `“${s.title}” (${s.place})`).join(" and ")}</p>
            )}
          </li>
        ))}
      </ol>
    </article>
  );
}
