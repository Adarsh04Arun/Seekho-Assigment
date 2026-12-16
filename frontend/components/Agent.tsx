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
        <h2>How the AI agent works</h2>
        <p>The agent does what a tutor sitting next to you would: look at the work, offer some help, listen, and try again. Plain code orchestrates that loop. It brings in an AI model for one small job at a time, and checks what comes back.</p>
        <figure className="diagram">
          <div tabIndex={0} role="region" aria-label="Agent diagram, scrolls sideways on small screens">
            <img src="/agent.svg" width={1520} height={1306} alt="The student's working goes through a photo reader to a router. The router sends it to an exact checker or an AI checker. The diagnosis updates the skill estimates, a rule-based policy picks the help, the AI words it and the guardrails check it. The student's reply is read. If the line isn't fixed, the help changes. If it is, the rest is checked and a new question is set. Another mistake starts the loop again." />
          </div>
        </figure>
      </section>

      <section id="turn">
        <h2>How one turn runs</h2>
        <ol className="steps">
          <li><strong>Route.</strong> If the work is one-variable algebra, SymPy can check it exactly. Everything else goes to the AI checker.</li>
          <li><strong>Diagnose.</strong> Out comes one wrong line, a likely cause, and how sure the agent is. Below 55%, it asks before it explains.</li>
          <li><strong>Remember.</strong> The diagnosis goes into the session as evidence, and the skill estimates are worked out again.</li>
          <li><strong>Decide.</strong> Rules look at how sure it is, what has been tried and which skills seem weak, then pick the next kind of help.</li>
          <li><strong>Act.</strong> The AI is told what kind of help to give and which line to talk about, with a few teaching notes. It writes one message, and the guardrails check it.</li>
          <li><strong>Listen.</strong> The student&apos;s reply decides what&apos;s next: different help, the rest of their working, or a new question without hints.</li>
        </ol>
        <p>The agent&apos;s whole memory is in the session, which travels with each request. Every decision is saved there with its reason, so you can always look back and see why it did something.</p>
      </section>

      <section id="calls">
        <h2>What the AI is trusted with</h2>
        <div className="table" tabIndex={0} role="region" aria-label="AI calls and how each is checked">
          <table>
            <thead><tr><th scope="col">Job</th><th scope="col">Model on Groq</th><th scope="col">What it does</th><th scope="col">What checks it</th></tr></thead>
            <tbody>{CALLS.map(([job, ...rest]) => <tr key={job}><th scope="row">{job}</th>{rest.map((cell) => <td key={cell}>{cell}</td>)}</tr>)}</tbody>
          </table>
        </div>
        <p>When the 120b model hits its limit, the 20b model takes over checking and reading replies. It&apos;s weaker, so it can&apos;t call a line wrong unless the calculation agrees. Hints switch to the built-in ones.</p>
      </section>

      <section id="guardrails">
        <h2>The guardrails</h2>
        <p>Even a well-instructed AI slips up. In testing, one hint simply stopped halfway through a sentence. So plain code checks what the AI writes before a student sees it, and blocks any hint that does one of these:</p>
        <dl className="rules">{RULES.map(([name, what]) => <div key={name}><dt>{name}</dt><dd>{what}</dd></div>)}</dl>
        <p>The student gets a built-in hint instead, and can see why under “See the details”. If a hint can&apos;t be checked at all, it&apos;s blocked too. Full working and diagnoses go through the rules on safety, kindness and readability.</p>
        <p><strong>The limit:</strong> these rules look for patterns. A wrong explanation, or a hint that gives too much away in unusual words, can still get through.</p>
      </section>

      <section id="why-code">
        <h2>Why I didn&apos;t let the AI run things</h2>
        <p>An AI that plans its own steps would be more flexible. But here I&apos;d rather have something predictable. The same evidence always leads to the same kind of help, I can test every choice, and a bad AI answer is easier to catch. The price is that every new way of teaching has to be written by hand.</p>
      </section>
    </>
  );
}
