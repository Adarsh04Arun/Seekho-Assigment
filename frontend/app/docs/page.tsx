import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Docs | Maths Tutor",
  description: "Who the tutor is for, how it works, technical details, test results and known limits.",
};

const SECTIONS = [
  ["overview", "Overview"], ["market", "Market research"], ["how", "How it works"], ["checking", "Checking the maths"], ["teaching", "Choosing the help"],
  ["skills", "Estimating skills"],
  ["stack", "Tech stack"], ["code", "Code structure"], ["api", "API"], ["session", "Session data"], ["algorithms", "Algorithms"],
  ["models", "AI models and settings"], ["security", "Security"],
  ["results", "Test results"],
  ["limits", "Known limits"], ["privacy", "Data and privacy"], ["next", "What's next"],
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

const code = (text: string) => <code>{text}</code>;

const TREE = `backend/app/
  main.py          API endpoints and error messages
  session.py       The orchestrator: runs every turn
  schemas.py       Data types and size limits
  general.py       AI checking for the other chapters
  scope.py         Refuses questions beyond Class 10
  llm.py           The only file that calls Groq
  knowledge.py     Searches the teaching notes
  prompts/         Every AI instruction, as text files
  extraction/      Photos to text
  mathematics/     Parser, line checker, number checker
  diagnosis/       Cause of a mistake, skill model
  tutoring/        Choice of help, hints, guardrails, replies
backend/data/      Notes, mistakes, practice questions, test cases
backend/tests/     Automated tests
frontend/app/      One folder per page
frontend/components/  Tutor, notebook, photo upload, reasoning`;

const SESSION = `{
  "mode": "algebra",          // "general" for other chapters
  "phase": "tutoring",        // then "transfer", then "complete"
  "current_question": "2(x + 3) = 14",
  "checks": [{ "expression": "2x + 3 = 14", "status": "invalid" }],
  "diagnosis": { "rule": "partial_distribution", "confidence": 0.85 },
  "state": {
    "mastery": { "S1": 0.74, "S2": 0.31 },
    "evidence": [...],
    "intervention_history": [...]
  },
  "action": { "action": "socratic_question", "target_skill": "S2" },
  "messages": [...]
}`;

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

        <Section id="stack">
          <Table head={["Part", "Built with", "What it does"]} rows={[
            ["Site", "Next.js 16, React 19, TypeScript, Bun", "Pages, photo upload and the tutor screen"],
            ["Tutor service", "Python 3.12, FastAPI, Pydantic", "Runs the tutor and checks every request"],
            ["Exact maths", "SymPy", "Compares the solutions of two lines"],
            ["AI", "Groq, called over HTTPS with httpx", "Reads photos, checks other chapters, words hints"],
            ["Tests", "pytest", "Maths, tutoring, API and guardrails"],
            ["Hosting", "Vercel for the site, Render for the service", "Deployed separately"],
          ]} />
          <p>There is no database and no agent framework. The loop that runs the tutor is ordinary Python, shown in the <Link href="/design#agent">agent diagram</Link>.</p>
        </Section>

        <Section id="code">
          <pre tabIndex={0}><code>{TREE}</code></pre>
        </Section>

        <Section id="api">
          <p>The browser calls <code>/api</code> on the site, and Next.js passes the request to the service.</p>
          <Table head={["Endpoint", "Takes", "Returns"]} rows={[
            [code("GET /api/health"), "Nothing", "Status, and whether photos can be read"],
            [code("GET /api/setup"), "Nothing", "Skill names and the example students"],
            [code("POST /api/extract"), "Photos of the question and the working", "Both as text, with unclear parts listed"],
            [code("POST /api/diagnose"), "The question and lines, once confirmed", "A new session with the first hint"],
            [code("POST /api/respond"), "The session and the student's reply", "The updated session"],
          ]} />
          <h3>Errors</h3>
          <Table head={["Code", "Meaning"]} rows={[
            ["409", "The working wasn't confirmed, or the session can't continue"],
            ["413, 415", "A photo is over 4 MB, or isn't a JPEG, PNG or WebP"],
            ["422", "The question is beyond Class 10 or can't be checked, or a field is the wrong size or type"],
            ["503", "The AI is unavailable or gave an unusable answer"],
          ]} />
        </Section>

        <Section id="session">
          <p>One JSON object holds everything the tutor knows. The browser sends it with each reply and gets a new one back. This is a shortened one for the first example student:</p>
          <pre tabIndex={0}><code>{SESSION}</code></pre>
          <p><strong>The trade-off:</strong> there is no database to run or secure, and the service can restart without losing anyone&apos;s place. But progress can&apos;t move to another device, and a student could edit their own session.</p>
        </Section>

        <Section id="algorithms">
          <h3>Comparing two lines of algebra</h3>
          <p>A custom parser turns each line into a polynomial. Two equations match if they have the same set of solutions, so any valid method is accepted, not only the textbook one. Lines are limited to 120 characters and degree 6.</p>
          <h3>Finding the cause</h3>
          <p>Each known mistake is a rule that makes the same error on purpose. If applying it to the last correct line gives what the student wrote, that is the likely cause.</p>
          <Table head={["Evidence", "Confidence"]} rows={[
            ["A known mistake gives the student's exact line", "85%"], ["A known mistake, then correct steps, leads to it", "60%"],
            ["Only one number or sign is off", "50% or 75%"],
            ["Each other mistake that also fits", "20 points less"], ["Nothing fits", "30%"],
          ]} />
          <p>Below 55%, the tutor asks the student to explain first.</p>
          <h3>Confidence in other chapters</h3>
          <Table head={["Who says the line is wrong", "Confidence"]} rows={[
            ["The AI and the calculation", "85%"], ["Only the calculation", "75%"], ["Only the AI, with nothing to recalculate", "60%"], ["They disagree", "40%"],
          ]} />
          <h3>The skill model</h3>
          <p>It is a small version of the DINA model. The code lists every combination of skills a student might have, and uses Bayes&apos; rule to score each one:</p>
          <pre tabIndex={0}><code>{`P(correct line) = 0.9   if every needed skill is known (10% slips)
                  0.2   if one is missing (lucky guess)
                  0.4   if one is missing, after a hint

score(combination) = prior × product of P(evidence) ^ confidence
mastery(skill)     = share of the score where the skill is known`}</code></pre>
          <p><strong>For example:</strong> when the first example student multiplies only part of a bracket, the distributive property drops from 60% to 31% and multiplication from 85% to 74%. The skill that was less certain takes more of the blame.</p>
          <h3>Finding teaching notes</h3>
          <p>BM25, a standard keyword ranking method, searches the 51 notes in memory. With so few notes, it needs no vector database.</p>
        </Section>

        <Section id="models">
          <Table head={["Model on Groq", "Job", "At its limit"]} rows={[
            ["gpt-oss-120b", "Other chapters: checks lines, judges replies, words hints, writes full working", "Checking and judging move to the 20b model. Hints become built-in ones"],
            ["gpt-oss-20b", "Algebra: words hints and judges replies written in words", "Moves to the 120b model"],
            ["qwen3.8-27b", "Reads photos", "The student can type instead"],
          ]} />
          <p>Every call must return JSON in a fixed shape. All AI hints then go through the <Link href="/design#guardrails">guardrails</Link>.</p>
          <h3>Settings</h3>
          <Table head={["Variable", "What it sets"]} rows={[
            [code("GROQ_API_KEY"), "Turns the AI on. Set on the service only"],
            [code("GROQ_MODEL"), "The model for other chapters"],
            [code("GROQ_WORDING_MODEL"), "The model for algebra hints and replies"],
            [code("GROQ_VISION_MODEL"), "The model for photos"],
            [code("LLM_CALLS_PER_MINUTE"), "A cap shared by all visitors. The default is 10"],
            [code("BACKEND_URL"), "The service's address. Set on the site before it is built"],
          ]} />
        </Section>

        <Section id="security">
          <ul>
            <li><strong>No student text is run as code.</strong> SymPy&apos;s own text reader can execute Python, so the custom parser reads the maths instead.</li>
            <li><strong>The AI key stays on the service.</strong> The browser never receives it.</li>
            <li><strong>Every field has a size limit.</strong> Photos are identified by their contents, not their file name.</li>
            <li><strong>Student text is marked as data in AI instructions.</strong> This lowers the risk of a student steering the AI, but can&apos;t rule it out.</li>
            <li><strong>Other websites can&apos;t read the API from a visitor&apos;s browser.</strong> Cross-site access is off.</li>
            <li><strong>Not done yet:</strong> there are no accounts and no limit per visitor, so one person could use up the shared AI limit.</li>
          </ul>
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
