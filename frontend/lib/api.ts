export type Skills = Record<string, number>;

export type Step = { step_number: number; expression: string; explanation?: string | null };

export type Problem = {
  question_text: string;
  question_expression: string;
  student_steps: Step[];
  extraction_confidence: number;
  needs_student_confirmation: boolean;
  ambiguities: string[];
  photos_upright?: boolean;
};

export type Message = {
  role: "tutor" | "student";
  text: string;
  source: "template" | "llm" | "student" | "simulated";
  action: string | null;
  area_model: { multiplier: string; terms: string[] } | null;
  sources: { title: string; place: string }[];
  blocked?: keyof typeof BLOCKED | null;
};

/** Why a guardrail replaced the AI's hint. Mirrors GuardrailRule in backend/app/schemas.py. */
export const BLOCKED = {
  length: "it was empty or too long",
  unfinished: "it stopped in the middle of a sentence",
  markup: "it contained code or symbols that wouldn't display",
  unsafe: "it had a link or asked for personal details",
  off_role: "it talked about itself instead of the maths",
  unkind: "it was unkind",
  answer: "it gave the answer away",
  idea: "it explained the idea before you had a chance to think",
  false_maths: "it had a wrong calculation",
  false_praise: "it praised work that still had a mistake",
  unchecked: "it couldn't be checked",
};

export type Session = {
  scenario_id: string | null;
  mode: "algebra" | "general";
  problem: Problem;
  current_question: string;
  phase: "tutoring" | "transfer" | "complete" | "handed_over";
  checks: { step_number: number; expression: string; status: "valid" | "invalid" | "follows" | "not_assessed" | "unread"; note: string }[];
  diagnosis: {
    first_suspected_step: number | null;
    rule: string;
    title: string;
    error_category: string;
    affected_skills: string[];
    explanation: string;
    evidence: string[];
    alternatives: string[];
    confidence: number;
    requires_clarification: boolean;
  };
  state: {
    prior: Skills;
    mastery: Skills;
    hint_count: number;
    intervention_history: { action: string; target_skill: string; reason: string; outcome: string | null }[];
  };
  action: { action: string; reason: string; target_skill: string };
  messages: Message[];
  changes: { turn: number; trigger: string; before: Skills; after: Skills }[];
  original_corrected: boolean;
  explained_concept: boolean;
  transfer_results: boolean[];
};

export type Scenario = { id: string; name: string; summary: string; replies: string[]; session: Session };
export type Setup = { photo_reading: boolean; skills: Record<string, string>; scenarios: Scenario[] };

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, init);
  } catch {
    throw new Error("Can't reach the tutor. Check your connection and try again.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(
      typeof body?.detail === "string" ? body.detail : "The tutor is not responding. Wait a moment and try again.",
    );
  }
  return response.json();
}

const post = <T,>(path: string, body: unknown) =>
  call<T>(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

export const getSetup = () => call<Setup>("setup");
export const diagnose = (problem: Problem) => post<Session>("diagnose", { problem });
export const respond = (session: Session, reply: string) => post<Session>("respond", { session, reply });

export async function extract(question: Blob, attempt: Blob) {
  const form = new FormData();
  form.append("question", question, "question.jpg");
  form.append("attempt", attempt, "attempt.jpg");
  return call<Problem>("extract", { method: "POST", body: form });
}

export const maths = (text: string) =>
  text.replace(/\^2/g, "²").replace(/\^3/g, "³").replace(/\*/g, "×").replace(/-(?=\s|\d|[a-z(])/g, "−");

export const words = (id: string) => id.replaceAll("_", " ");
export const message = (error: unknown) => (error instanceof Error ? error.message : "Something went wrong. Try again.");
