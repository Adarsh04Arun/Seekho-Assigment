"use client";

import { useState, type FormEvent } from "react";
import { diagnose, extract, message, respond, type Session, type Setup } from "@/lib/api";
import { Notebook } from "./Notebook";
import { Reasoning } from "./Reasoning";

export function OwnWork({ setup }: { setup: Setup }) {
  const [question, setQuestion] = useState("");
  const [working, setWorking] = useState("");
  const [photos, setPhotos] = useState<{ question?: File; attempt?: File }>({});
  const [unsure, setUnsure] = useState<string[]>();
  const [session, setSession] = useState<Session>();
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
    setQuestion(found.question_expression);
    setWorking(found.student_steps.map((s) => s.expression).join("\n"));
    setUnsure(found.ambiguities);
  });

  const check = (e: FormEvent) => {
    e.preventDefault();
    const steps = working.split("\n").map((l) => l.trim()).filter(Boolean);
    run("check", async () => setSession(await diagnose({
      question_text: "", question_expression: question.trim(),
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
        <Reasoning session={session} skills={setup.skills} />
      </div>
    );
  }

  return (
    <form className="entry" onSubmit={check}>
      {setup.photo_reading ? (
        <fieldset>
          <legend>Add photos</legend>
          <p>The photos go to Groq, an AI service, to be read. Leave names and faces out of the picture.</p>
          <label>Photo of the question<input type="file" accept="image/*" onChange={(e) => setPhotos({ ...photos, question: e.target.files?.[0] })} /></label>
          <label>Photo of your working<input type="file" accept="image/*" onChange={(e) => setPhotos({ ...photos, attempt: e.target.files?.[0] })} /></label>
          <button type="button" className="secondary" onClick={readPhotos} disabled={!!busy || !photos.question || !photos.attempt}>
            {busy === "read" ? "Reading photos" : "Read photos"}
          </button>
        </fieldset>
      ) : <p className="notice">Photo reading is not set up on this server. Type your working below.</p>}
      {unsure && (
        <div className="notice" role="status">
          Compare the lines below with your paper and fix anything that was misread.
          {unsure.length > 0 && <ul>{unsure.map((u) => <li key={u}>{u}</li>)}</ul>}
        </div>
      )}
      <label>Question
        <input className="hand" value={question} onChange={(e) => setQuestion(e.target.value)} required maxLength={120}
          placeholder="2(x + 3) = 14" autoComplete="off" spellCheck={false} />
      </label>
      <label>Your working, one line at a time
        <textarea className="hand" rows={6} value={working} onChange={(e) => setWorking(e.target.value)} required maxLength={1500}
          placeholder={"2x + 3 = 14\n2x = 11"} spellCheck={false} />
      </label>
      <p className="small">Works with equations and expressions in one variable. Write x² as x^2, and put “or” between two solutions.</p>
      {alert}
      <button className="primary" disabled={!!busy}>{busy === "check" ? "Checking" : "Check working"}</button>
    </form>
  );
}
