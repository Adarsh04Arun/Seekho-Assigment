import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Docs | Maths Tutor",
  description: "Who the tutor is for, how it works, technical details, test results and known limits.",
};

const SECTIONS = [
  ["story", "Where the idea came from"], ["overview", "What I built"], ["market", "Market research"], ["how", "How it works"], ["checking", "Checking the maths"], ["teaching", "Choosing the help"],
  ["skills", "Estimating skills"],
  ["stack", "Tech stack"], ["code", "Code structure"], ["api", "API"], ["session", "Session data"], ["algorithms", "Algorithms"],
  ["models", "AI models and settings"], ["security", "Security"],
  ["results", "Test results"],
  ["challenges", "What went wrong along the way"], ["limits", "Where it still fails"], ["privacy", "Data and privacy"], ["next", "What's next"],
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
  ["24.7 lakh", "students sat the CBSE Class 10 exams in 2026", "Deccan Herald", "https://www.deccanherald.com/education/cbse-class-10-result-declared-girls-continue-to-outperform-boys-with-9499-pass-rate-3969121"],
  ["37%", "was the average Class 9 maths score in a national survey", "PARAKH 2024, via Careers360", "https://news.careers360.com/parakh-rashtriya-sarvekshan-result-2024-state-govt-schools-sc-st-far-behind-class-3-6-9-maths-science-language-evs-exam-survey"],
  ["27%", "of school students take private coaching", "Government survey, 2025", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2160863"],
  ["Almost 90%", "of rural 14 to 16 year olds have a smartphone at home", "ASER 2024", "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/feb/doc202524496701.pdf"],
] as const;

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

        <Section id="story">
          <p>When I was preparing for JEE in 2021-22, I used Doubtnut and Brainly. If I got stuck on a question, that&apos;s where I went. On Doubtnut you send a photo and get a video solution. On Brainly, there&apos;s a good chance someone has already answered it.</p>
          <p>I still like both ideas, and starting from a photo comes straight from them. But they answer the question. They don&apos;t look at what you tried. You can watch a perfect solution, nod along, and still not know which of your own lines went wrong.</p>
          <p>That&apos;s the part I wanted to build. Not another place to get the answer, but something that looks at your attempt and says: it was fine up to here, now look at this line again.</p>
        </Section>

        <Section id="overview">
          <p>It&apos;s a tutor for Class 10 maths that starts from the student&apos;s own working. It finds the first line that goes wrong, gives a hint, and changes its approach if the hint doesn&apos;t help. It&apos;s a working prototype, not a finished product.</p>
          <p>I made three bets early on, and the rest of the design follows from them:</p>
          <ul>
            <li>Start at the first line that doesn&apos;t follow. Everything after it may just be carrying the same mistake.</li>
            <li>One wrong line is a clue, not proof. It might be a real misunderstanding, or it might be a slip.</li>
            <li>Fixing a question with help isn&apos;t the same as learning it, so the student always gets a new one to try alone.</li>
          </ul>
        </Section>

        <Section id="market">
          <p>Lots of students find maths hard, plenty of families already pay for help, and most teenagers have a phone at home.</p>
          <ul className="facts">
            {FACTS.map(([figure, text, source, url]) => (
              <li key={figure}><strong>{figure}</strong><p>{text}</p><a className="small" href={url} target="_blank" rel="noreferrer">{source}</a></li>
            ))}
          </ul>
          <p>There are good tools already. <a href="https://support.google.com/photomath/answer/14328660?hl=en" target="_blank" rel="noreferrer">Photomath</a> shows you the steps. <a href="https://openai.com/index/chatgpt-study-mode/" target="_blank" rel="noreferrer">ChatGPT</a>, <a href="https://blog.google/outreach-initiatives/education/guided-learning/" target="_blank" rel="noreferrer">Gemini</a> and <a href="https://khanmigo.ai/pricing" target="_blank" rel="noreferrer">Khanmigo</a> can guide you through a problem, and <a href="https://www.businesstoday.in/technology/story/why-physicswallah-believes-it-can-beat-openai-google-in-indias-ai-tutor-race-534212-2026-06-01" target="_blank" rel="noreferrer">PhysicsWallah</a> has an AI that evaluates answer sheets. I went for something narrower: one wrong line, why it happened, and whether you can do the next one alone.</p>
          <p>What I don&apos;t know yet is whether students will bother to photograph their working and not just the question. Everything here depends on that.</p>
          <p className="small">Based on public pages and press coverage from December 2026. I haven&apos;t tested these products side by side.</p>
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

        <Section id="challenges">
          <p>Most of these only showed up when I stopped using neat test questions and tried real photos and real confusion.</p>
          <h3>The photo reader kept fixing the mistake</h3>
          <p>This one worried me the most. A student had copied x/2 as x, and that was the whole mistake. But the AI could see the question too, so in some runs it quietly wrote x/2 and the mistake disappeared. Now it reads the working without ever seeing the question.</p>
          <h3>Then it started making lines up</h3>
          <p>One photo was cut off at the bottom, and the AI simply finished the solution by itself. In another run it invented a value for h. I turned its randomness down to zero and told it to stop where the page stops. Both photos then came out right, though I&apos;ve only repeated that twice each.</p>
          <h3>The hints gave everything away</h3>
          <p>Ask an AI for a hint and it loves to explain. Early on it just told the student the rule, and there was nothing left to think about. Now each type of hint has its own limits, and code checks every one before it&apos;s shown.</p>
          <h3>It told a student they were wrong when they weren&apos;t</h3>
          <p>In a trigonometry solution, it questioned a step that was perfectly valid. The main AI had hit its daily limit, a weaker one had taken over, and nothing was double-checking it. Now the weaker one can&apos;t call a line wrong unless the calculation agrees. Otherwise the tutor says it isn&apos;t sure.</p>
          <h3>A stuck student hit a dead end</h3>
          <p>I was so careful about not giving the answer that a student who was properly lost just got told to ask a teacher. That&apos;s not much of a tutor. Now the full working appears once the hints run out, followed by a similar question to try.</p>
          <h3>The AI got the maths wrong too</h3>
          <p>One hint repeated the exact mistake the student had made. That&apos;s why code recalculates what it can, and why the smaller model no longer writes hints for most chapters.</p>
          <h3>I kept running out of AI</h3>
          <p>The free plan has daily limits, and my own testing used them up more than once. I split the work across three models and wrote built-in hints, so the tutor still has something to say when the AI is unavailable.</p>
          <h3>And once, it caught me</h3>
          <p>I gave it one of my own solutions, about the height of a cloud and its reflection in a lake. It looked finished. The tutor stopped at the first line: I&apos;d measured to the cloud&apos;s own height and forgotten that the reflection is below the lake while I&apos;m standing above it. It was right.</p>
        </Section>

        <Section id="limits">
          <p>Quite a few places. Here&apos;s where I&apos;d be careful with it:</p>
          <h3>Messy handwriting</h3>
          <p>Crossed-out numbers, sideways photos and the last lines of a long answer still get misread or missed. The page warns about what looks doubtful, but it doesn&apos;t catch everything. If the text is wrong, the tutor can end up questioning a line the student got right. I&apos;ve only tried a handful of photos.</p>
          <h3>Proofs and geometry</h3>
          <p>A calculation can be checked. &quot;These triangles are similar because...&quot; can&apos;t, at least not by my code. So there it leans on the AI, and the AI can pass a bad line or reject a good one.</p>
          <h3>Anything drawn</h3>
          <p>It can&apos;t really see a figure, only a description of it in words. If the mistake is in the drawing itself, the tutor won&apos;t find it there. At best it notices when the equation comes out wrong.</p>
          <h3>The real reason behind a mistake</h3>
          <p>If someone writes 3(x + 5) as 3x + 8, did they slip, or did they add instead of multiply? My tutor calls it a slip. I think it&apos;s the second one. I left that test failing on purpose, because tuning the rules to pass one case would only make my results look better than they are.</p>
          <h3>Hints that say too much</h3>
          <p>The guardrails catch equations, wrong sums and common phrases. They don&apos;t catch every hint that gives the idea away in clever wording. The AI kept asking things like &quot;just the cloud&apos;s height, or the observer&apos;s height too?&quot;, which is pretty much the answer. I block that kind now, but I&apos;m sure it can find another way.</p>
          <h3>Busy days</h3>
          <p>On the free AI plan, everyone shares roughly 35 to 50 checks or replies a day, and about 40 photo uploads. After that it gets less sure of itself, or asks you to type or come back later. Simple algebra keeps working, because it doesn&apos;t need AI.</p>
          <h3>Real students</h3>
          <p>None have used it yet, and no teacher has reviewed the notes or hints. So I can say it finds mistakes in my test questions. I can&apos;t say it helps anyone learn. That&apos;s the biggest gap, and it&apos;s what I&apos;d work on next.</p>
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
