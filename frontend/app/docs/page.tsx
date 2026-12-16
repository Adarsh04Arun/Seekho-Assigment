import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Docs | Maths Tutor",
  description: "How the tutor works, the research behind it, test results and known limits.",
};

const SECTIONS = [
  ["overview", "Overview"], ["how", "How it works"], ["checking", "Checking the maths"], ["teaching", "Choosing the help"],
  ["skills", "Estimating skills"], ["research", "Research"], ["decisions", "Design decisions"], ["results", "Test results"],
  ["limits", "Known limits"], ["privacy", "Data and privacy"], ["run", "Run and deploy"], ["next", "What's next"],
] as const;

function Section({ id, children }: { id: (typeof SECTIONS)[number][0]; children: ReactNode }) {
  return <section id={id}><h2>{SECTIONS.find(([key]) => key === id)![1]}</h2>{children}</section>;
}

function Table({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <div className="table" tabIndex={0} role="region" aria-label={head.join(", ")}>
      <table>
        <thead><tr>{head.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
        <tbody>{rows.map((row, i) => <tr key={i}>{row.map((cell, j) => j ? <td key={j}>{cell}</td> : <th key={j} scope="row">{cell}</th>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

const PAPERS = [
  {
    title: "Diagnostic Models for Procedural Bugs in Basic Mathematical Skills", by: "Brown and Burton, 1978, Cognitive Science",
    doi: "10.1207/s15516709cog0202_4",
    idea: "Models a student's errors as faulty versions of a correct procedure.",
    use: "The algebra checker applies known mistakes to the last correct line and looks for a match with what the student wrote.",
  },
  {
    title: "Cognitive Assessment Models with Few Assumptions", by: "Junker and Sijtsma, 2001, Applied Psychological Measurement",
    doi: "10.1177/01466210122032064",
    idea: "Studies models where a right answer needs every skill involved, apart from slips and lucky guesses. It is often cited for the DINA model.",
    use: "Skill estimates follow this idea, because one line of maths often needs several skills.",
  },
  {
    title: "Knowledge Tracing: Modeling the Acquisition of Procedural Knowledge", by: "Corbett and Anderson, 1995, User Modeling and User-Adapted Interaction",
    doi: "10.1007/BF01099821",
    idea: "Tracks how likely it is that a student has learned a skill as they practise.",
    use: "Considered but not used. It suits one skill at a time.",
  },
  {
    title: "Deep Knowledge Tracing", by: "Piech and others, 2015, NeurIPS", url: "https://papers.neurips.cc/paper/2015/hash/bac9162b47c56fc8a4d2a519803d51b3-Abstract.html",
    idea: "Predicts a student's future answers with a recurrent neural network.",
    use: "Considered but not used. It needs a large amount of student data, and this project has none.",
  },
  {
    title: "The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems", by: "VanLehn, 2011, Educational Psychologist",
    doi: "10.1080/00461520.2011.611369",
    idea: "A review that found tutors working at the level of steps were nearly as effective as human tutors.",
    use: "The tutor responds to each line of working, not only to the final answer.",
  },
  {
    title: "Generative AI Without Guardrails Can Harm Learning", by: "Bastani and others, 2025, PNAS",
    doi: "10.1073/pnas.2422633122",
    idea: "In a trial with high school maths students, open access to a chatbot improved practice but hurt later performance without it. A version with safeguards largely avoided that harm.",
    use: "Hints come before answers, hints are checked for leaks, and a new question follows any help.",
  },
];

export default function Docs() {
  return (
    <main className="docs">
      <aside>
        <nav aria-label="On this page">{SECTIONS.map(([id, label]) => <a key={id} href={`#${id}`}>{label}</a>)}</nav>
      </aside>
      <article>
        <h1 className="title">How Maths Tutor was built</h1>

        <Section id="overview">
          <p>Maths Tutor is a working prototype for Class 10 students, built as a take-home assignment for Seekho.</p>
          <p>An ordinary AI solver gives the right answer. That doesn&apos;t show a student which idea they are missing, and a fluent explanation can still be wrong. This tutor starts from the student&apos;s own working instead.</p>
          <p>It rests on three assumptions:</p>
          <ul>
            <li>The first line that doesn&apos;t follow is the most useful place to start.</li>
            <li>One wrong line is evidence of a misunderstanding, not proof of one.</li>
            <li>Fixing a question with help is not the same as learning it, so a new question comes next.</li>
          </ul>
        </Section>

        <Section id="how">
          <ol className="steps">
            <li><strong>Read</strong> An AI vision model copies the photos into text. The student reviews every line before it is checked.</li>
            <li><strong>Check</strong> Each line is compared with the ones before it, to find the first that doesn&apos;t follow.</li>
            <li><strong>Diagnose</strong> The tutor looks for a likely cause and gives its confidence. If it isn&apos;t sure, it asks.</li>
            <li><strong>Estimate</strong> Skill estimates go up or down with each piece of evidence.</li>
            <li><strong>Choose</strong> Fixed rules pick the type of help. The AI never makes this choice.</li>
            <li><strong>Teach</strong> AI words the hint using short teaching notes, or a built-in hint is used. AI hints are checked for leaked answers first.</li>
            <li><strong>Repeat</strong> The reply is read, the estimates change, and the rest of the working is checked.</li>
          </ol>
          <h3>Built with</h3>
          <p>Next.js and TypeScript for the site, FastAPI and Python for the tutor, SymPy for exact algebra, and models hosted by Groq for reading photos, checking and wording.</p>
        </Section>

        <Section id="checking">
          <p>There are two ways of checking. The tutor says which one it used.</p>
          <Table head={["", "Algebra in one variable", "Every other chapter"]} rows={[
            ["Who judges each line", "Exact rules and SymPy", "An AI model"],
            ["Second check", "Not needed", "Code recalculates the numbers and solves pairs of linear equations"],
            ["Confidence", "Depends on how well a known mistake explains the line", "Highest when both checks agree"],
            ["Needs an AI key", "No", "Yes"],
          ]} />
          <p>If the main AI model reaches its limit, a smaller one takes over. It can&apos;t call a line wrong unless the calculation agrees. The tutor says it isn&apos;t sure and asks the student to explain.</p>
          <p>Questions beyond Class 10, such as calculus or logarithms, are refused with a reason.</p>
        </Section>

        <Section id="teaching">
          <p>The rules are simple enough to read and change:</p>
          <Table head={["What happened", "What the tutor does"]} rows={[
            ["A slip in a calculation", "Gives a small hint"],
            ["First sign of a wrong idea", "Asks a question"],
            ["The hint didn't work", "Suggests a picture, then an example with other numbers"],
            ["An earlier skill looks weak", "Goes back to that skill sooner"],
            ["The line is fixed", "Checks the lines below it"],
            ["Hints run out, or the student asks after two", "Shows the full working, then sets a similar question"],
          ]} />
          <p>If the working can&apos;t be prepared reliably, the tutor says so and doesn&apos;t show it.</p>
          <h3>Teaching notes</h3>
          <p>51 short original notes describe common mistakes and how to teach them, across all 14 chapters. Keyword search finds the ones that fit, and the AI uses them to word a hint. A teacher has not reviewed them yet.</p>
        </Section>

        <Section id="skills">
          <p>Each skill has an estimate from 0 to 100%. A correct line is expected only if the student has every skill it needs, apart from slips and lucky guesses. Wrong lines lower the linked skills, and correct ones raise them. A correct line after a hint counts for less.</p>
          <p>The starting values, slip rate and guess rate were chosen by hand. Treat the numbers as rough guides, not scores.</p>
        </Section>

        <Section id="research">
          <p>These papers are where the main ideas come from. They support the approach in general. They don&apos;t show that this tutor improves learning, which has not been tested.</p>
          <ul className="papers">
            {PAPERS.map((p) => (
              <li key={p.title}>
                <a href={p.url ?? `https://doi.org/${p.doi}`} target="_blank" rel="noreferrer">{p.title}</a>
                <span className="small">{p.by}</span>
                <p>{p.idea}</p>
                <p><strong>Here:</strong> {p.use}</p>
              </li>
            ))}
          </ul>
        </Section>

        <Section id="decisions">
          <Table head={["Option", "Decision", "Why"]} rows={[
            ["AI model alone", "Not used", "Its checking can't be inspected or relied on"],
            ["DINA-style skill model", "Used", "Handles lines that need several skills, and fits in a small table"],
            ["Bayesian knowledge tracing", "Not used", "Suits one skill at a time"],
            ["Deep knowledge tracing", "Not used", "Needs large amounts of student data"],
            ["Learning which hint works best", "Not yet", "Needs real results to learn from, so fixed rules come first"],
            ["Vector database", "Not used", "The tutor already knows the mistake, so keyword search is enough"],
          ]} />
        </Section>

        <Section id="results">
          <h3>All chapters</h3>
          <p>On 24 questions across the 14 chapters, run once with the main AI model:</p>
          <Table head={["Measure", "Result"]} rows={[
            ["First wrong line found", "15 of 15"], ["Correct solutions accepted", "9 of 9"], ["Chapter identified", "22 of 24"],
          ]} />
          <p>This run was made before later changes to the AI instructions, and needs repeating.</p>
          <h3>Algebra, compared with one AI prompt</h3>
          <Table head={["Measure, 24 cases", "This tutor", "AI alone"]} rows={[
            ["First wrong line", "24 of 24", "23 of 24"],
            ["Type of mistake", "23 of 24", "12 of 24"],
            ["Cause claimed without support", "0 of 5", "2 of 5"],
          ]} />
          <p>Read these with care. The same person wrote the rules, questions and labels, which favours the tutor. The questions are short and clean, so expect lower accuracy on real work. Teaching quality was not measured.</p>
        </Section>

        <Section id="limits">
          <ul>
            <li>Outside one-variable algebra, the AI can wrongly accept or reject a line. Proofs and geometry are the least certain.</li>
            <li>Figures are read only as a description in words. Drawn graphs and constructions can&apos;t be checked.</li>
            <li>Handwriting has been tried with one person&apos;s writing. Sideways photos are misread, and single characters can be wrong even when upright.</li>
            <li>Each chapter has two practice questions.</li>
            <li>The check for leaked answers catches equations and common phrases, not every strong hint.</li>
            <li>The free AI plan covers roughly 35 to 50 chapter checks or replies a day, shared by everyone.</li>
            <li>No real students have used it yet.</li>
          </ul>
        </Section>

        <Section id="privacy">
          <ul>
            <li>The server stores nothing. The current session stays in the browser tab and is cleared when the tab closes.</li>
            <li>Photos, questions and replies can be sent to Groq to be read and checked. Leave names and faces out of photos.</li>
            <li>The expected answer travels with the session, so a student could find it with browser developer tools. The page never shows it.</li>
          </ul>
        </Section>

        <Section id="run">
          <p>You need uv and Bun. Start the tutor service:</p>
          <pre tabIndex={0}><code>{`cd backend
uv venv --python 3.12
uv pip install -r requirements-dev.txt
uv run --no-project uvicorn app.main:app --port 8000`}</code></pre>
          <p>Then start the site, and open http://localhost:3000:</p>
          <pre tabIndex={0}><code>{`cd frontend
bun install
bun run dev`}</code></pre>
          <p>The example and one-variable algebra work without an AI key. For the other chapters and photos, set <code>GROQ_API_KEY</code> for the service.</p>
          <h3>Deploy</h3>
          <p><strong>Service, on Render:</strong> create a Blueprint from the repository and enter <code>GROQ_API_KEY</code>.</p>
          <p><strong>Site, on Vercel:</strong> set the root directory to <code>frontend</code> and <code>BACKEND_URL</code> to the Render address.</p>
          <h3>Test</h3>
          <pre tabIndex={0}><code>{`cd backend
uv run --no-project pytest
uv run --no-project python evaluate.py`}</code></pre>
        </Section>

        <Section id="next">
          <ol className="steps">
            <li>Test photo reading on handwriting from many people, with permission.</li>
            <li>Ask teachers to label student work that the author hasn&apos;t seen.</li>
            <li>Set the skill model&apos;s values from that data.</li>
            <li>Compare types of help with real students, with consent and safeguards for children&apos;s data.</li>
          </ol>
        </Section>
      </article>
    </main>
  );
}
