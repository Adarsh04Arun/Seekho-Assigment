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
        <h1 className="title">How I built Maths Tutor</h1>

        <Section id="overview">
          <p>When you get a maths question wrong, the correct answer doesn&apos;t help much. You want to know where you went wrong, and why.</p>
          <p>Most AI solvers skip that part. They hand over a neat solution, which may not even be right, and the student still doesn&apos;t know what they misunderstood. So I built a tutor for Class 10 that starts from the student&apos;s own working. It&apos;s a working prototype, not a finished product.</p>
          <p>I made three bets early on, and the rest of the design follows from them:</p>
          <ul>
            <li>Start at the first line that doesn&apos;t follow. Everything after it may just be carrying the same mistake.</li>
            <li>One wrong line is a clue, not proof. It might be a real misunderstanding, or it might be a slip.</li>
            <li>Fixing a question with help isn&apos;t the same as learning it, so the student always gets a new one to try alone.</li>
          </ul>
        </Section>

        <Section id="market">
          <p>A lot of students find Class 10 maths hard, many families already pay for help, and most teenagers have a smartphone at home. These are the numbers I found:</p>
          <ul className="facts">
            {FACTS.map(([figure, text, source, url]) => (
              <li key={figure}><strong>{figure}</strong><p>{text}</p><a className="small" href={url} target="_blank" rel="noreferrer">{source}</a></li>
            ))}
          </ul>
          <h3>Who it&apos;s for</h3>
          <p>Picture a Class 10 student practising at home. They&apos;ve tried a question, got it wrong, and there&apos;s nobody around to ask which step failed. That&apos;s who this is for.</p>
          <h3>What students can use today</h3>
          <Table head={["Product", "What it offers", "Where Maths Tutor focuses"]} rows={RIVALS.map(([name, url, offers, focus]) => [
            <a key={name} href={url} target="_blank" rel="noreferrer">{name}</a>, offers, focus,
          ])} />
          <p className="small">I took this from each company&apos;s own pages and press coverage in December 2026. I haven&apos;t tested the products side by side, and some may do more than I&apos;ve listed.</p>
          <h3>The opening</h3>
          <p>Getting a solution is easy now, and AI tutors that guide you are becoming common too. What I wanted to get right is smaller: the moment just after a wrong answer. Which line failed? Why? And can the student now do one alone?</p>
          <h3>What I don&apos;t know yet</h3>
          <ul>
            <li>Will students bother to type or photograph their working, and not just the question?</li>
            <li>Does finding their mistake bring them back more than a full solution would?</li>
            <li>Who would pay for it: families, schools, or a learning app that adds it as a feature?</li>
          </ul>
        </Section>

        <Section id="how">
          <p>The <Link href="/design">Design page</Link> walks through one real example. Here&apos;s the short version:</p>
          <ol className="steps">
            <li><strong>Read</strong> An AI model copies each photo into text. It reads the working without seeing the question, so it can&apos;t quietly fix the student&apos;s mistake to match. It still misreads at times, so the student looks over every line first.</li>
            <li><strong>Check</strong> Each line is compared with the ones before it, to find the first that doesn&apos;t follow.</li>
            <li><strong>Diagnose</strong> The tutor looks for a likely cause and says how sure it is. If it isn&apos;t sure, it asks.</li>
            <li><strong>Estimate</strong> Skill estimates go up or down with each piece of evidence.</li>
            <li><strong>Choose</strong> Fixed rules pick the type of help. I kept this choice away from the AI.</li>
            <li><strong>Teach</strong> AI words the hint using short teaching notes, or a built-in hint is used. Guardrails check every AI hint first.</li>
            <li><strong>Repeat</strong> The reply is read, the estimates change, and the rest of the working is checked.</li>
          </ol>
        </Section>

        <Section id="checking">
          <p>Simple algebra can be checked exactly, so I don&apos;t use AI for it. Everything else needs an AI&apos;s judgement, with code checking the numbers behind it. The tutor says which one it used.</p>
          <Table head={["", "Algebra in one variable", "Every other chapter"]} rows={[
            ["Who judges each line", "Exact rules and SymPy", "An AI model"],
            ["Second check", "Not needed", "Code recalculates the numbers and solves pairs of linear equations"],
            ["Confidence", "Depends on how well a known mistake explains the line", "Highest when both checks agree"],
            ["Needs an AI key", "No", "Yes"],
          ]} />
          <p>If the main AI model reaches its limit, a smaller one takes over. I don&apos;t trust that one as much, so it can&apos;t call a line wrong unless the calculation agrees. Otherwise the tutor says it isn&apos;t sure and asks the student to explain.</p>
          <p>If a question is beyond Class 10, like calculus or logarithms, the tutor says so and doesn&apos;t try.</p>
        </Section>

        <Section id="teaching">
          <p>A teacher should be able to read these rules and argue with them, so they&apos;re short:</p>
          <Table head={["What happened", "What the tutor does"]} rows={[
            ["A slip in a calculation", "Gives a small hint"],
            ["First sign of a wrong idea", "Asks a question"],
            ["The hint didn't work", "Suggests a picture, then an example with other numbers"],
            ["An earlier skill looks weak", "Goes back to that skill sooner"],
            ["The line is fixed", "Checks the lines below it"],
            ["Hints run out, or the student asks after two", "Shows the full working, then sets a similar question"],
          ]} />
          <p>If the tutor can&apos;t prepare working it trusts, it says so and doesn&apos;t show a guess.</p>
          <h3>Teaching notes</h3>
          <p>The tutor has 51 short notes on common mistakes and how to teach them, covering all 14 chapters. It searches them by keyword and gives the AI the ones that fit when it words a hint. No teacher has reviewed them yet, and one should.</p>
        </Section>

        <Section id="skills">
          <p>The tutor keeps a running guess, from 0 to 100%, of how well the student knows each skill. A wrong line pulls down the skills it needed, and a correct one pushes them up. Getting it right after a hint counts for less, because the hint did some of the work.</p>
          <p>I picked the starting values by hand, so treat these numbers as a rough guide and not a score.</p>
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
          <p>I didn&apos;t use a database or an agent framework, because this didn&apos;t need either. The loop that runs the tutor is ordinary Python, and you can see it in the <Link href="/design#agent">agent diagram</Link>.</p>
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
          <p>Everything the tutor knows sits in one JSON object. The browser sends it with each reply and gets an updated one back. Here&apos;s a shortened one for the first example student:</p>
          <pre tabIndex={0}><code>{SESSION}</code></pre>
          <p><strong>The trade-off:</strong> I have no database to run or secure, and the service can restart without anyone losing their place. The catch is that progress can&apos;t move to another device, and a student could edit their own session.</p>
        </Section>

        <Section id="algorithms">
          <h3>Comparing two lines of algebra</h3>
          <p>A small parser turns each line into a polynomial. Two equations match if they have the same solutions, so a student can use any valid method and not just the textbook one. Lines can be up to 120 characters and degree 6.</p>
          <h3>Finding the cause</h3>
          <p>The tutor makes the mistake itself. Each common error is written as a rule that gets the maths wrong on purpose. If running one on the last correct line gives what the student wrote, that&apos;s probably what happened.</p>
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
          <p>This is a small version of the DINA model. The code lists every combination of skills a student might have, then uses Bayes&apos; rule to score how well each one fits what they wrote:</p>
          <pre tabIndex={0}><code>{`P(correct line) = 0.9   if every needed skill is known (10% slips)
                  0.2   if one is missing (lucky guess)
                  0.4   if one is missing, after a hint

score(combination) = prior × product of P(evidence) ^ confidence
mastery(skill)     = share of the score where the skill is known`}</code></pre>
          <p><strong>For example:</strong> when the first example student multiplies only part of a bracket, the distributive property drops from 60% to 31% and multiplication from 85% to 74%. The tutor was less sure of the first one to begin with, so it takes more of the blame.</p>
          <h3>Finding teaching notes</h3>
          <p>BM25, a standard way to rank text by keywords, searches the notes in memory. With only 51 of them, a vector database would be overkill.</p>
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
          <p>I ran 24 questions across the 14 chapters, once, with the main AI model:</p>
          <Table head={["Measure", "Result"]} rows={[
            ["First wrong line found", "15 of 15"], ["Correct solutions accepted", "9 of 9"], ["Chapter identified", "22 of 24"],
          ]} />
          <p>I&apos;ve changed the AI instructions since then, so this needs running again.</p>
          <h3>Algebra, compared with one AI prompt</h3>
          <Table head={["Measure, 24 cases", "This tutor", "AI alone"]} rows={[
            ["First wrong line", "24 of 24", "23 of 24"],
            ["Type of mistake", "23 of 24", "12 of 24"],
            ["Cause claimed without support", "0 of 5", "2 of 5"],
          ]} />
          <p>Don&apos;t read too much into these. The rules, the questions and the expected answers all came from this project, which favours the tutor. The questions are also short and tidy, and real homework isn&apos;t. And none of this measures whether the tutor teaches well.</p>
        </Section>

        <Section id="limits">
          <ul>
            <li>Outside one-variable algebra, the AI can pass a wrong line or reject a good one. Proofs and geometry are where I trust it least.</li>
            <li>It can&apos;t really see a figure, only a description of it in words. So it can&apos;t check a drawn graph or construction.</li>
            <li>Photo reading has only been tried on a few handwritten photos. Sideways photos, numbers that are struck through and the last lines of a long answer can be misread or missed.</li>
            <li>Each chapter has two practice questions.</li>
            <li>The guardrails match patterns. They catch equations, wrong sums and common phrases, not every strong hint or wrong explanation.</li>
            <li>On the free AI plan, everyone shares roughly 35 to 50 chapter checks or replies a day.</li>
            <li>No real students have used it yet. That&apos;s the biggest gap.</li>
          </ul>
        </Section>

        <Section id="privacy">
          <ul>
            <li>The server stores nothing. The current session stays in the browser tab and is cleared when the tab closes.</li>
            <li>Photos, questions and replies can go to Groq to be read and checked, so leave names and faces out of photos.</li>
            <li>The expected answer travels with the session. The page never shows it, but a determined student could dig it out with browser developer tools.</li>
          </ul>
        </Section>

        <Section id="next">
          <ol className="steps">
            <li>Try photo reading on many people&apos;s handwriting, with their permission.</li>
            <li>Ask teachers to label real student work that I haven&apos;t seen.</li>
            <li>Use that data to replace the numbers I picked by hand.</li>
            <li>Find out which kinds of help work for real students, with consent and proper care for children&apos;s data.</li>
          </ol>
        </Section>
      </article>
    </main>
  );
}
