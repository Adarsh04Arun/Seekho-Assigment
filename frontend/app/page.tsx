import Link from "next/link";
import { Chapters } from "@/components/Chapters";
import { SlideIn } from "@/components/SlideIn";
import { SpotIt } from "@/components/SpotIt";

export default function Page() {
  return (
    <>
      <section className="hero">
        <div className="pitch">
          <h1>Find the step that went wrong</h1>
          <p>Show Maths Tutor your working. It finds the first line that slipped, then helps you fix it yourself.</p>
          <p className="pitch-links"><Link className="cta" href="/tutor">Check your working</Link><Link className="cta quiet" href="/example">See an example</Link></p>
        </div>
        <SpotIt />
      </section>
      <main className="landing">
        <SlideIn />
        <section>
          <h2 data-in="left">The tutor does this with your own work</h2>
          <ol className="how">
            <li data-in="up"><strong>Add your working</strong>Type it out or take a photo. You get to check the text before anything is marked.</li>
            <li data-in="up"><strong>See where it went wrong</strong>The tutor looks for the first line that doesn&apos;t follow, and tells you how sure it is about it.</li>
            <li data-in="up"><strong>Fix it yourself</strong>You get a hint, not the answer. If it doesn&apos;t click, the tutor tries another way.</li>
          </ol>
        </section>
        <section>
          <h2 data-in="left">Every chapter of Class 10 maths</h2>
          <p data-in="left">Pick a chapter and see a mistake that&apos;s easy to make in it.</p>
          <Chapters />
        </section>
        <section className="closing" data-in="up">
          <h2>Stuck on one right now?</h2>
          <p>Bring the question and whatever you&apos;ve tried so far. Even one line is enough.</p>
          <p className="closing-links"><Link className="cta" href="/tutor">Check your working</Link><Link href="/example">See two students get different help</Link></p>
          <p className="small">This is a prototype, so it will get things wrong sometimes, mostly in proofs and geometry. <Link href="/docs#limits">Read its limits</Link>.</p>
        </section>
      </main>
    </>
  );
}
