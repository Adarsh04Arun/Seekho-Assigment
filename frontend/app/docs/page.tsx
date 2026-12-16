import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Docs | Maths Tutor",
  description: "Who the tutor is for, how it works, test results and known limits.",
};

const SECTIONS = [
  ["overview", "Overview"], ["market", "Market research"], ["how", "How it works"], ["checking", "Checking the maths"], ["teaching", "Choosing the help"],
  ["skills", "Estimating skills"], ["results", "Test results"],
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

const FACTS = [
  ["24.7 lakh", "students took the CBSE Class 10 exams in 2026. State boards add more.", "Deccan Herald, 2026", "https://www.deccanherald.com/education/cbse-class-10-result-declared-girls-continue-to-outperform-boys-with-9499-pass-rate-3969121"],
  ["37%", "was the average maths score in Class 9, the lowest of four subjects in a national survey.", "PARAKH 2024, via Careers360", "https://news.careers360.com/parakh-rashtriya-sarvekshan-result-2024-state-govt-schools-sc-st-far-behind-class-3-6-9-maths-science-language-evs-exam-survey"],
  ["27%", "of school students take private coaching. Urban families spend an average of ₹3,988 per student a year on it.", "Government education survey, 2025", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2160863"],
  ["Almost 90%", "of rural 14 to 16 year olds have a smartphone at home. Of those who can use one, 57% had studied on it in the past week.", "ASER 2024", "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/feb/doc202524496701.pdf"],
] as const;

const RIVALS: [string, string, string, string][] = [
  ["Photomath", "https://support.google.com/photomath/answer/14328660?hl=en", "Scans a problem and shows how to solve it, step by step", "Starts from the student's attempt, not the problem"],
  ["ChatGPT study mode", "https://openai.com/index/chatgpt-study-mode/", "Guides a student through a problem. OpenAI says it can be inconsistent and make mistakes", "Recalculates the numbers in code, and picks the help by fixed rules"],
  ["Gemini Guided Learning", "https://blog.google/outreach-initiatives/education/guided-learning/", "Teaches any topic with questions, images, videos and quizzes", "Does one job: finding and fixing a mistake in Class 10 maths"],
  ["Khanmigo", "https://khanmigo.ai/pricing", "A tutor that doesn't give the answer, at $4 a month for learners", "Built around the Class 10 chapters"],
  ["PhysicsWallah AI Guru", "https://www.businesstoday.in/technology/story/why-physicswallah-believes-it-can-beat-openai-google-in-indias-ai-tutor-race-534212-2026-06-01", "Answers questions and evaluates answer sheets for a very large student base", "Follows one mistake until the student can solve a new question"],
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
          <p>Maths Tutor is a working prototype for Class 10 students.</p>
          <p>An ordinary AI solver gives the right answer. That doesn&apos;t show a student which idea they are missing, and a fluent explanation can still be wrong. This tutor starts from the student&apos;s own working instead.</p>
          <p>It rests on three assumptions:</p>
          <ul>
            <li>The first line that doesn&apos;t follow is the most useful place to start.</li>
            <li>One wrong line is evidence of a misunderstanding, not proof of one.</li>
            <li>Fixing a question with help is not the same as learning it, so a new question comes next.</li>
          </ul>
        </Section>

        <Section id="market">
          <p>Class 10 maths is a large market with a clear problem: many students struggle, families already pay for help, and most can reach a phone.</p>
          <ul className="facts">
            {FACTS.map(([figure, text, source, url]) => (
              <li key={figure}><strong>{figure}</strong><p>{text}</p><a className="small" href={url} target="_blank" rel="noreferrer">{source}</a></li>
            ))}
          </ul>
          <h3>Who it&apos;s for</h3>
          <p>A Class 10 student practising alone, who has tried a question, got it wrong, and has no one to ask which step failed.</p>
          <h3>What students can use today</h3>
          <Table head={["Product", "What it offers", "Where Maths Tutor focuses"]} rows={RIVALS.map(([name, url, offers, focus]) => [
            <a key={name} href={url} target="_blank" rel="noreferrer">{name}</a>, offers, focus,
          ])} />
          <p className="small">Based on each company&apos;s own descriptions and press coverage, checked in December 2026. The products were not tested side by side, and some may do more than is listed.</p>
          <h3>The opening</h3>
          <p>Getting a solution is easy now, and guided AI tutors are becoming common. The narrower job is the moment after a wrong answer: which line failed, why, and whether the student can now do it alone. Maths Tutor is built for that job.</p>
          <h3>Still to prove</h3>
          <ul>
            <li>Whether students will type or photograph their working, not only the question.</li>
            <li>Whether finding the mistake brings them back more than a full solution does.</li>
            <li>Who pays: families, schools, or a learning app that adds it as a feature.</li>
          </ul>
        </Section>

        <Section id="how">
          <p>The <Link href="/design">Design page</Link> follows one mistake through these steps and explains the choices behind them.</p>
          <ol className="steps">
            <li><strong>Read</strong> An AI vision model copies the photos into text. The student reviews every line before it is checked.</li>
            <li><strong>Check</strong> Each line is compared with the ones before it, to find the first that doesn&apos;t follow.</li>
            <li><strong>Diagnose</strong> The tutor looks for a likely cause and gives its confidence. If it isn&apos;t sure, it asks.</li>
            <li><strong>Estimate</strong> Skill estimates go up or down with each piece of evidence.</li>
            <li><strong>Choose</strong> Fixed rules pick the type of help. The AI never makes this choice.</li>
            <li><strong>Teach</strong> AI words the hint using short teaching notes, or a built-in hint is used. Guardrails check every AI hint first.</li>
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
            <li>The guardrails match patterns. They catch equations, wrong sums and common phrases, not every strong hint or wrong explanation.</li>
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
