import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { Agent } from "@/components/Agent";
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
  ["Start from the student's line", "If line 2 is wrong, line 5 probably is too. Marking them all would be discouraging, so the student gets one thing to fix."],
  ["Show the doubt", "The tutor is sometimes guessing, so it says how sure it is. When it isn't sure, it asks."],
  ["Give every choice a reason", "Fixed rules pick the help, so a student or teacher can see exactly why it was chosen."],
  ["Protect the thinking", "A hint that gives the answer away isn't a hint. Guardrails check each one from the AI, and swap in a built-in hint if it fails."],
  ["Ask for proof", "Getting there with help doesn't mean it stuck. So the student gets a new question, with no hints."],
  ["Keep nothing", "Nobody needs a permanent record of their mistakes. The session lives in the browser tab, with no accounts and no database."],
] as const;

export default function Design() {
  return (
    <main className="design">
      <header>
        <h1>One mistake, from first look to fixed</h1>
        <p>A student writes <span className="m">2x + 3 = 14</span>, and it&apos;s wrong. Here&apos;s everything that happens next, and who does it: the AI, plain code, or the student.</p>
        <nav className="jump" aria-label="On this page">
          <a href="#agent">Agent diagram</a><a href="#turn">How one turn runs</a><a href="#calls">What the AI does</a><a href="#guardrails">Guardrails</a><a href="#why-code">Why code runs it</a>
        </nav>
      </header>

      <ol className="trace">
        <Stage name="Read" who={["ai", "student"]} text="The AI copies the photo into text. It can misread, so the student fixes that before anything is marked.">
          <p className="m big">2(x + 3) = 14</p>
          <p className="m big">2x + 3 = 14</p>
        </Stage>
        <Stage name="Check" who={["code"]} text="Each line should have the same solution as the one before. This one doesn't.">
          <dl className="pairs">
            <div><dt className="m">2(x + 3) = 14</dt><dd className="m">x = 4</dd></div>
            <div><dt className="m"><mark>2x + 3 = 14</mark></dt><dd className="m">x = 5.5</dd></div>
          </dl>
        </Stage>
        <Stage name="Find the cause" who={["code"]} text="The tutor tries common mistakes itself, to see which one gives the student's line.">
          <dl className="pairs">
            <div><dt>Multiply only the last term</dt><dd className="m">x + 6 = 14</dd></div>
            <div><dt>Multiply only the first term</dt><dd className="m"><mark>2x + 3 = 14</mark></dd></div>
          </dl>
          <p>An exact match, so it is 85% confident.</p>
        </Stage>
        <Stage name="Update the skills" who={["code"]} text="A wrong line says something about every skill it needed. The red mark shows the estimate before.">
          <Skill name="Multiplication and division facts" before={85} after={74} />
          <Skill name="Distributive property" before={60} after={31} />
        </Stage>
        <Stage name="Choose the help" who={["code"]} text="Rules pick the kind of help. The AI has no say in this.">
          <p><strong>Ask a question.</strong> It&apos;s the first time this has come up, so see what the student thinks before explaining anything.</p>
        </Stage>
        <Stage name="Word the hint" who={["ai", "code"]} text="The AI writes the message. Code then makes sure it doesn't give the answer or the idea away.">
          <p className="say">Look at <span className="m">2(x + 3) = 14</span>. Which terms does the number outside the bracket multiply?</p>
        </Stage>
        <Stage name="Prove it" who={["student", "code"]} text="Once the line is fixed, the student solves a new question with no hints.">
          <p className="m big">3(x + 4) = 27</p>
        </Stage>
      </ol>
      <p className="aside">The numbers come from Student A in the <Link href="/example">example</Link>, where the replies are scripted and a built-in hint is used.</p>

      <section>
        <h2>When the AI has to judge the maths</h2>
        <p>Code can check one-variable algebra exactly. For other chapters I need the AI&apos;s judgement, and I don&apos;t want to take its word for it. So code redoes whatever sums it can, and the tutor is only confident when the two agree.</p>
        <div className="scale">
          {CHECKS.map(([name, value]) => (
            <div key={name} className={value < 55 ? "low" : undefined}>
              <span>{name}</span><span>{value}%</span>
              <i aria-hidden="true"><b style={{ width: `${value}%` }} /></i>
            </div>
          ))}
          <p>Below 55%, marked by the dark line, the tutor says it isn&apos;t sure and asks the student to explain. I chose these levels by hand.</p>
        </div>
      </section>

      <section>
        <h2>When a hint doesn&apos;t work</h2>
        <p>Saying the same thing again, only louder, doesn&apos;t help anyone. So the next try takes a different route. Change the situation below to see how.</p>
        <HelpPath />
        <p className="small">The student can also ask for the full working after two hints.</p>
      </section>

      <section>
        <h2>The choices behind it</h2>
        <dl className="choices">{CHOICES.map(([name, why]) => <div key={name}><dt>{name}</dt><dd>{why}</dd></div>)}</dl>
        <p>On 24 algebra cases, this got the type of mistake right in 23. The same AI model with a single prompt got 12. <Link href="/docs#results">See the results and their limits</Link>.</p>
      </section>

      <Agent />
    </main>
  );
}
