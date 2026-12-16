import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { HelpPath } from "@/components/HelpPath";

export const metadata: Metadata = {
  title: "Design | Maths Tutor",
  description: "Follow one mistake through Maths Tutor and see what the AI does, what code decides, and why.",
};

const WHO = { ai: "AI", code: "Code", student: "Student" } as const;

function Stage({ name, who, text, children }: { name: string; who: (keyof typeof WHO)[]; text: string; children: ReactNode }) {
  return (
    <li>
      <div>
        <h3>{name}</h3>
        <p className="who">{who.map((w) => <span key={w} className={w}>{WHO[w]}</span>)}</p>
        <p>{text}</p>
      </div>
      <div className="exhibit">{children}</div>
    </li>
  );
}

function Skill({ name, before, after }: { name: string; before: number; after: number }) {
  return (
    <div className="move">
      <span>{name}</span><span>{before}% to {after}%</span>
      <i aria-hidden="true"><b style={{ width: `${after}%` }} /><em style={{ left: `${before}%` }} /></i>
    </div>
  );
}

const CHECKS = [
  ["The AI and the calculation agree", 85], ["Only the calculation finds it", 75],
  ["Only the AI finds it, with nothing to recalculate", 60], ["They disagree", 40],
] as const;

const CHOICES = [
  ["Start from the student's line", "Later lines that only carry the mistake forward aren't marked as new mistakes. The student has one thing to fix, not a page of red marks."],
  ["Show the doubt", "The tutor shows how confident it is, and asks when it isn't sure, so a guess isn't passed off as a fact."],
  ["Give every choice a reason", "Fixed rules pick the help, so a student or teacher can read why it was chosen."],
  ["Protect the thinking", "Each AI hint is checked for the answer before the student sees it. The check catches equations and common phrases, not every strong hint."],
  ["Ask for proof", "Fixing a line with help isn't counted as learning. A new question without hints comes next."],
  ["Keep nothing", "The session lives in the browser tab. There are no accounts and no database of students' mistakes."],
] as const;

export default function Design() {
  return (
    <main className="design">
      <header>
        <h1>One mistake, from first look to fixed</h1>
        <p>This is what happens when a student writes <span className="m">2x + 3 = 14</span>. The labels show who does each part: the AI, plain code, or the student.</p>
      </header>

      <ol className="trace">
        <Stage name="Read" who={["ai", "student"]} text="The AI copies a photo into text. The student corrects it before anything is marked.">
          <p className="m big">2(x + 3) = 14</p>
          <p className="m big">2x + 3 = 14</p>
        </Stage>
        <Stage name="Check" who={["code"]} text="Each line should have the same solution as the one before. This one doesn't.">
          <dl className="pairs">
            <div><dt className="m">2(x + 3) = 14</dt><dd className="m">x = 4</dd></div>
            <div><dt className="m"><mark>2x + 3 = 14</mark></dt><dd className="m">x = 5.5</dd></div>
          </dl>
        </Stage>
        <Stage name="Find the cause" who={["code"]} text="The tutor makes known mistakes on purpose, and looks for one that gives the student's line.">
          <dl className="pairs">
            <div><dt>Multiply only the last term</dt><dd className="m">x + 6 = 14</dd></div>
            <div><dt>Multiply only the first term</dt><dd className="m"><mark>2x + 3 = 14</mark></dd></div>
          </dl>
          <p>An exact match, so it is 85% confident.</p>
        </Stage>
        <Stage name="Update the skills" who={["code"]} text="One line is evidence about every skill it needs. The red mark shows the estimate before.">
          <Skill name="Multiplication and division facts" before={85} after={74} />
          <Skill name="Distributive property" before={60} after={31} />
        </Stage>
        <Stage name="Choose the help" who={["code"]} text="Rules pick the kind of help. The AI has no say in this.">
          <p><strong>Ask a question.</strong> It is the first sign of this error, so test the idea before explaining it.</p>
        </Stage>
        <Stage name="Word the hint" who={["ai", "code"]} text="The AI writes the message. Code checks it for the answer, or for giving the idea away.">
          <p className="say">Look at <span className="m">2(x + 3) = 14</span>. Which terms does the number outside the bracket multiply?</p>
        </Stage>
        <Stage name="Prove it" who={["student", "code"]} text="Once the line is fixed, the student solves a new question with no hints.">
          <p className="m big">3(x + 4) = 27</p>
        </Stage>
      </ol>
      <p className="aside">The numbers come from Student A in the <Link href="/example">example</Link>, where the replies are scripted and a built-in hint is used.</p>

      <section>
        <h2>When the AI has to judge the maths</h2>
        <p>Code can check one-variable algebra exactly. In other chapters the AI judges each line, so code recalculates whatever it can. How well the two agree sets the confidence.</p>
        <div className="scale">
          {CHECKS.map(([name, value]) => (
            <div key={name} className={value < 55 ? "low" : undefined}>
              <span>{name}</span><span>{value}%</span>
              <i aria-hidden="true"><b style={{ width: `${value}%` }} /></i>
            </div>
          ))}
          <p>Below 55%, marked by the dark line, the tutor says it isn&apos;t sure and asks the student to explain. These levels were chosen by hand.</p>
        </div>
      </section>

      <section>
        <h2>When a hint doesn&apos;t work</h2>
        <p>If one kind of help doesn&apos;t work, the next try takes a different route. Change the situation to see the order change.</p>
        <HelpPath />
        <p className="small">The student can also ask for the full working after two hints.</p>
      </section>

      <section>
        <h2>How the parts fit together</h2>
        <div className="system">
          <div><h3>Browser</h3><p>Shows the working and holds the whole session</p><p className="small">Next.js, TypeScript</p></div>
          <p className="link"><span>Working and replies</span><span>Checks, hint and reasons</span></p>
          <div className="core"><h3>Tutor service</h3><p>Checks the maths, finds the cause, estimates skills and picks the help</p><p className="small">FastAPI, Python, SymPy</p></div>
          <p className="link"><span>Photos, lines, notes</span><span>Text to be checked</span></p>
          <div><h3>AI models</h3><p>Read photos, judge lines outside algebra, read replies and word hints</p><p className="small">Hosted by Groq</p></div>
        </div>
        <p>The service keeps no data, so it can restart without losing anyone&apos;s work. If the AI is unavailable, one-variable algebra and the built-in hints still run.</p>
      </section>

      <section>
        <h2>The choices behind it</h2>
        <dl className="choices">{CHOICES.map(([name, why]) => <div key={name}><dt>{name}</dt><dd>{why}</dd></div>)}</dl>
        <p>On 24 algebra cases, this design named the type of mistake correctly in 23, against 12 for the same AI model given one prompt. <Link href="/docs#results">See the results and their limits</Link>.</p>
      </section>
    </main>
  );
}
