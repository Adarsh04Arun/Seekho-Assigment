export type Skills = Record<string, number>;

export type Step = { step_number: number; expression: string; explanation?: string | null };

export type Problem = {
  question_text: string;
  question_expression: string;
  student_steps: Step[];
  extraction_confidence: number;
  needs_student_confirmation: boolean;
  ambiguities: string[];
};

export type Message = {
  role: "tutor" | "student";
  text: string;
  source: "template" | "llm" | "student" | "simulated";
  action: string | null;
  area_model: { multiplier: string; terms: string[] } | null;
  sources: { title: string; place: string }[];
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

export async function extract(question: File, attempt: File) {
  const form = new FormData();
  form.append("question", await shrink(question), "question.jpg");
  form.append("attempt", await shrink(attempt), "attempt.jpg");
  return call<Problem>("extract", { method: "POST", body: form });
}

/** Phone photos are far larger than needed. Redrawing also drops location data. */
async function shrink(file: File): Promise<Blob> {
  const image = await createImageBitmap(file).catch(() => {
    throw new Error(`${file.name} can't be opened as an image. Use a JPEG or PNG photo.`);
  });
  const scale = Math.min(1, 1800 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")!.drawImage(image, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("That photo can't be prepared."))), "image/jpeg", 0.88),
  );
}

export const maths = (text: string) =>
  text.replace(/\^2/g, "²").replace(/\^3/g, "³").replace(/\*/g, "×").replace(/-(?=\s|\d|[a-z(])/g, "−");

export const words = (id: string) => id.replaceAll("_", " ");
export const message = (error: unknown) => (error instanceof Error ? error.message : "Something went wrong. Try again.");
