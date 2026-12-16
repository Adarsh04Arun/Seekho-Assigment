const CALLS = [
  ["Photo reader", "qwen3.8-27b", "Copies the question and working into lines", "The student corrects the lines before they are checked"],
  ["AI checker", "gpt-oss-120b", "Judges each line outside one-variable algebra, and suggests the cause", "Code recalculates the numbers and sets the confidence. Guardrails check the wording"],
  ["Hint writer", "gpt-oss-20b for algebra, 120b elsewhere", "Words the help that the rules chose", "Guardrails, with a built-in hint as backup"],
  ["Reply reader", "gpt-oss-20b for algebra, 120b elsewhere", "Judges replies that code can't settle", "Code recalculates any maths, and any quote must match the reply"],
  ["Full working", "gpt-oss-120b", "Explains the solution once hints run out, outside algebra", "Guardrails and a recalculation. If either fails, it isn't shown"],
];

const RULES = [
  ["Gives the answer away", "The corrected line, part of it, or the final answer"],
  ["Explains too early", "A first hint that states the idea it should draw out. Algebra only"],
  ["Wrong calculation", "A sum in plain numbers that doesn't add up"],
  ["False praise", "“That's correct” while there is still a mistake"],
  ["Unkind words", "Words like “careless” or “lazy”"],
  ["Unsafe requests", "Links, or asking for a phone number, email or password"],
  ["Off topic", "Talking about itself or its instructions"],
  ["Unreadable", "Code, LaTeX, or a message that is empty, too long or cut off"],
];

/** The AI agent and its orchestration. Keep in step with backend/app/session.py and docs/agent.excalidraw. */
export function Agent() {
  return (
    <>
      <section id="agent">
        <h2>The AI agent and its orchestration</h2>
        <p>The agent is a loop: check the work, choose some help, listen to the reply, and go again. Plain code runs the loop. It calls an AI model for one narrow job at a time, and checks what comes back.</p>
        <figure className="diagram">
          <div tabIndex={0} role="region" aria-label="Agent diagram, scrolls sideways on small screens">
            <img src="/agent.svg" width={1520} height={1306} alt="The student's working goes through a photo reader to a router. The router sends it to an exact checker or an AI checker. The diagnosis updates the skill estimates, a rule-based policy picks the help, the AI words it and the guardrails check it. The student's reply is read. If the line isn't fixed, the help changes. If it is, the rest is checked and a new question is set. Another mistake starts the loop again." />
          </div>
        </figure>
      </section>

      <section id="turn">
        <h2>How one turn runs</h2>
        <ol className="steps">
          <li><strong>Route.</strong> If a strict parser can read the work as one-variable algebra, SymPy checks it exactly. Everything else goes to the AI checker.</li>
          <li><strong>Diagnose.</strong> The result is one wrong line, a likely cause and a confidence. Below 55%, the agent asks before it explains.</li>
          <li><strong>Remember.</strong> The diagnosis is added to the session as evidence, and the skill estimates are worked out again.</li>
          <li><strong>Decide.</strong> Rules look at the confidence, the help already tried and the skill estimates, then pick the next kind of help.</li>
          <li><strong>Act.</strong> The AI gets that choice, the line to discuss and matching teaching notes, and writes one message. The guardrails check it before it is sent.</li>
          <li><strong>Listen.</strong> The reply decides the branch: change the help, check the remaining lines, or set a new question without hints.</li>
        </ol>
        <p>The session holds the agent&apos;s whole memory, and travels with each request. Each decision is saved there with its reason, so it can be read back later.</p>
      </section>

      <section id="calls">
        <h2>What the AI is trusted with</h2>
        <div className="table" tabIndex={0} role="region" aria-label="AI calls and how each is checked">
          <table>
            <thead><tr><th scope="col">Job</th><th scope="col">Model on Groq</th><th scope="col">What it does</th><th scope="col">What checks it</th></tr></thead>
            <tbody>{CALLS.map(([job, ...rest]) => <tr key={job}><th scope="row">{job}</th>{rest.map((cell) => <td key={cell}>{cell}</td>)}</tr>)}</tbody>
          </table>
        </div>
        <p>If the 120b model reaches its limit, the 20b model takes over checking and reading replies, but it can&apos;t call a line wrong unless the calculation agrees. Hints fall back to built-in ones.</p>
      </section>

      <section id="guardrails">
        <h2>The guardrails</h2>
        <p>AI text has to pass through one layer of plain code before a student sees it. A hint is blocked if it breaks any of these rules:</p>
        <dl className="rules">{RULES.map(([name, what]) => <div key={name}><dt>{name}</dt><dd>{what}</dd></div>)}</dl>
        <p>A blocked hint is replaced by a built-in one, and the reason appears under “See the details” in the tutor. If a hint can&apos;t be checked, it is blocked too. Full working and the wording of a diagnosis go through the safety, kindness and readability rules.</p>
        <p><strong>The limit:</strong> these rules look for patterns. They won&apos;t catch every wrong explanation or every strong hint written in unusual words.</p>
      </section>

      <section id="why-code">
        <h2>Why code is in charge, not the AI</h2>
        <p>An AI that plans its own steps is more flexible. For this job, fixed steps are the better trade: the same evidence always leads to the same kind of help, each choice can be tested, and a bad AI answer is easier to catch. The cost is that any new teaching strategy has to be written by hand.</p>
      </section>
    </>
  );
}
