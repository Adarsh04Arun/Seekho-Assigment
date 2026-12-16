"use client";

import { useState, type FormEvent } from "react";
import { diagnose, extract, message, respond, type Session, type Setup } from "@/lib/api";
import { Notebook } from "./Notebook";
import { Photo } from "./Photo";
import { Reasoning } from "./Reasoning";

const SAMPLE = {
  question: "Find the 10th term of the AP 2, 7, 12, ...",
  working: "a = 2, d = 5\na_10 = 2 + 10 × 5\n= 52",
};

type Props = { setup: Setup; session?: Session; setSession: (session?: Session) => void };

export function OwnWork({ setup, session, setSession }: Props) {
  const [question, setQuestion] = useState("");
  const [working, setWorking] = useState("");
  const [photos, setPhotos] = useState<{ question?: Blob; attempt?: Blob }>({});
  const [usePhotos, setUsePhotos] = useState(false);
  const [sideways, setSideways] = useState(false);
  const [unsure, setUnsure] = useState<string[]>();
  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  async function run(label: string, task: () => Promise<void>) {
    setBusy(label);
    setError("");
    try { await task(); } catch (e) { setError(message(e)); }
    setBusy("");
  }

  const readPhotos = () => run("read", async () => {
    const found = await extract(photos.question!, photos.attempt!);
    setQuestion(found.question_expression || found.question_text);
    setWorking(found.student_steps.map((s) => s.expression).join("\n"));
    setUnsure(found.ambiguities);
    setSideways(found.photos_upright === false);
  });

  const check = (e: FormEvent) => {
    e.preventDefault();
    const steps = working.split("\n").map((l) => l.trim()).filter(Boolean);
    run("check", async () => setSession(await diagnose({
      question_text: question.trim(), question_expression: question.trim(),
      student_steps: steps.map((expression, i) => ({ step_number: i + 1, expression })),
      // Pressing the button confirms the lines, whether typed or read from a photo.
      extraction_confidence: 1, needs_student_confirmation: false, ambiguities: [],
    })));
  };

  const send = (e: FormEvent) => {
    e.preventDefault();
    run("send", async () => { setSession(await respond(session!, reply.trim())); setReply(""); });
  };

  const alert = error && <p className="notice" role="alert">{error}</p>;

  if (session) {
    const open = session.phase === "tutoring" || session.phase === "transfer";
    return (
      <div className="own">
        <div>
          <Notebook session={session} />
          {open ? (
            <form className="reply" onSubmit={send}>
              <label htmlFor="reply">Your reply</label>
              <textarea id="reply" rows={3} maxLength={600} required value={reply} onChange={(e) => setReply(e.target.value)}
                placeholder="Write the next line, or say what you think in words" />
              <button className="primary" disabled={!!busy || !reply.trim()}>{busy ? "Reading your reply" : "Send reply"}</button>
            </form>
          ) : <p className="notice">{session.phase === "complete" ? "You have finished this one." : "Take this page to your teacher."}</p>}
          {alert}
          <button className="plain" onClick={() => { setSession(undefined); setReply(""); setError(""); }}>Check another question</button>
        </div>
        <Reasoning session={session} skills={setup.skills} mine />
      </div>
    );
  }

  return (
    <>
      <div className="intro">
        <h2 className="title">Check your working</h2>
        {setup.photo_reading && (
          <p className="options">
            <button type="button" className="secondary" aria-expanded={usePhotos} onClick={() => setUsePhotos(!usePhotos)}>
              {usePhotos ? "Hide photos" : "Use photos"}
            </button>
            <button type="button" className="plain" onClick={() => { setQuestion(SAMPLE.question); setWorking(SAMPLE.working); setUnsure(undefined); }}>
              Fill in an example
            </button>
          </p>
        )}
      </div>
    <form className={usePhotos ? "entry with-photos" : "entry"} onSubmit={check}>
      {setup.photo_reading && (
        <div className="photos" hidden={!usePhotos}>
          <p className="small">The photos go to Groq, an AI service, to be read. Leave names and faces out of the picture.</p>
          <Photo label="Photo of the question" onChange={(question) => setPhotos((p) => ({ ...p, question }))} />
          <Photo label="Photo of your working" onChange={(attempt) => setPhotos((p) => ({ ...p, attempt }))} />
          <button type="button" className="secondary" onClick={readPhotos} disabled={!!busy || !photos.question || !photos.attempt}>
            {busy === "read" ? "Reading photos" : "Read photos"}
          </button>
        </div>
      )}
      <div className="fields">
      {unsure && (
        <div className="notice" role="status">
          {sideways && <p><strong>A photo looks sideways, so this reading is probably wrong.</strong> Turn it upright and read it again.</p>}
          Compare every line with your photo and fix anything that was misread.
          {unsure.length > 0 && <ul>{unsure.map((u) => <li key={u}>{u}</li>)}</ul>}
        </div>
      )}
      <label>Question
        <textarea className="maths" rows={3} value={question} onChange={(e) => setQuestion(e.target.value)} required maxLength={1400}
          placeholder="Find the 10th term of the AP 2, 7, 12, ..." spellCheck={false} />
      </label>
      <label>Your working, one line at a time
        <textarea className="maths" rows={6} value={working} onChange={(e) => setWorking(e.target.value)} required maxLength={1500}
          placeholder={"a = 2, d = 5\na_10 = 2 + 10 × 5\n= 52"} spellCheck={false} />
      </label>
      <p className="small">
        {setup.photo_reading
          ? "Works with every chapter of Class 10 maths. If the question has a figure, describe it in words: the points, lengths and angles."
          : "This server has no AI key, so it checks only equations and expressions in one variable."}{" "}
        Write x² as x^2 and √3 as √3 or sqrt(3).
      </p>
      {alert}
      <button className="primary" disabled={!!busy}>{busy === "check" ? "Checking each line" : "Check working"}</button>
      </div>
    </form>
    </>
  );
}
