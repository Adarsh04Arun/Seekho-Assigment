# Adaptive maths tutor

A prototype for the Seekho take-home assignment. A Class 10 student gives an algebra question and their attempt. The tutor checks each line, finds the first one that doesn't follow, suggests a likely cause, and helps without giving the answer. If a hint doesn't work, it changes its approach.

The main demo shows two simulated students who make the same mistake, `2(x + 3) = 14` to `2x + 3 = 14`. They get the same first question and then different help, because their replies and skill estimates differ.

## Run it

You need [uv](https://docs.astral.sh/uv/) and [Bun](https://bun.sh).

```sh
cd backend
uv venv --python 3.12
uv pip install -r requirements-dev.txt
uv run --no-project uvicorn app.main:app --port 8000
```

```sh
cd frontend
bun install
bun run dev
```

Open http://localhost:3000. Both demos and typed input work without an API key. To read photos and have the model word the hints, set `GROQ_API_KEY` in the backend's environment first. `backend/.env.example` lists the settings. To load them from a file, copy it to `backend/.env` and add `--env-file .env` after `uv run`.

Tests: `uv run --no-project pytest` in `backend`. Evaluation: `uv run --no-project python evaluate.py`.

## Deploy it

**Backend on Render.** Choose New, then Blueprint, and pick this repository. `render.yaml` sets up the service. Enter `GROQ_API_KEY` when asked, or leave it empty. Copy the service's address.

**Frontend on Vercel.** Import the repository, set Root Directory to `frontend`, and add `BACKEND_URL` with the Render address. Vercel picks up Bun from `bun.lock`. `BACKEND_URL` is read during the build, so redeploy after changing it.

Render's free service sleeps when idle, so the first visit can take about a minute. Open the site shortly before a demo.

## Problem and assumptions

An ordinary AI maths solver gives the right answer. That doesn't tell a student which idea they are missing, and a fluent explanation can be wrong. This prototype assumes that:

- The first line that doesn't follow is the most useful place to start.
- One wrong line is evidence of a misconception, not proof.
- Correcting a question with help is not the same as learning it, so a new question without hints comes next.

## How it works

| Stage | What it does | Code in `backend/app` |
| --- | --- | --- |
| Read | A Groq vision model copies the photos into lines. The student always reviews them before checking. | `extraction/` |
| Verify | A strict parser and SymPy compare each line with the one before. | `mathematics/` |
| Diagnose | Known mistakes ("buggy rules") are applied to the last correct line. A match with the student's line is evidence. | `mathematics/transformations.py`, `diagnosis/misconception.py` |
| Estimate | A DINA-style model updates six skill estimates. | `diagnosis/cognitive_model.py` |
| Choose | Fixed rules pick the next strategy. | `tutoring/policy.py` |
| Teach | A built-in message, or one worded by a Groq text model. | `tutoring/tutor.py` |
| Read reply | Maths is verified. Words are judged by the text model, or by simple word rules without a key. | `tutoring/replies.py` |

The language model never decides whether maths is right or which strategy to use. Its messages are checked before they are shown. If one contains the answer or the corrected line, a built-in message replaces it.

The server stores nothing. The browser holds the session and sends it with each reply, so restarts on free hosting lose no data. Refreshing the page clears it.

### Changes from the plan

`docs/implementation-plan.md` suggested Streamlit. This uses Next.js and FastAPI instead. Session state lives in the browser rather than SQLite. Groq replaces Gemini, with one model for photos and one for text. `human_support` was added for when every strategy has been tried.

## Why this approach

| Option | Why it was or wasn't used |
| --- | --- |
| LLM only | Quick to build, but its checking can't be inspected or relied on. |
| Bayesian knowledge tracing | Suits one skill at a time. One algebra step often needs several. |
| **Cognitive diagnosis (DINA)** | **Used.** It handles steps that need several skills and can be read as a small table. |
| Deep knowledge tracing | Needs large amounts of student data. |
| Reinforcement learning, bandits, POMDP | Need real outcomes to learn from. Fixed rules are a sensible start. |

## The two students

| Reply | Student A | Student B |
| --- | --- | --- |
| Start | Asked which terms the 2 multiplies | Asked the same question |
| 1 | Explains the idea, so is asked to rewrite the line | Repeats the misconception, so gets an area diagram |
| 2 | Corrects the line, so gets a new question | Repeats it again. The multiplication estimate is low, so reviews plain numbers |
| 3 | Solves the new question | Corrects the line, so gets a new question |
| 4 | | Makes the mistake again, so gets a shopping example. The skill is not marked as learned. |

The replies are scripted and the starting estimates are set by hand in `backend/data/demo_scenarios.json`. The tutor's decisions are computed live. The demos never call the language model, so they are repeatable.

## Results

On 24 hand-written cases, the rules found the first wrong line in 24 and the expected error category in 23. [All results](docs/evaluation-results.md) are listed case by case.

The same author wrote the rules and the cases, so this shows the rules behave as intended. It doesn't predict accuracy on real student work.

The plan also calls for comparing against a static LLM tutor. The script supports this for diagnosis (`evaluate.py --static`), but **it has not been run** because it needs an API key. Tutoring quality has not been compared.

## Limitations

- Only equations and expressions in one variable are supported. No word problems, geometry, simultaneous equations or division by a variable.
- Photo reading and model-worded messages are tested with stand-in responses, not yet with the live Groq service or real handwriting.
- `3(x + 5)` to `3x + 8` is called a calculation slip, though the student may have added instead of multiplying (case C24).
- Two mistakes in one line are usually reported as "not recognised".
- Confidence, slip, guess and starting values are chosen by hand. The model has no notion of learning over time, so after several errors one correct answer barely moves it.
- Without a key, replies in words are matched against short phrase lists and are easily misread.
- The check for revealed answers catches equations and common phrasings, not every possible hint.
- The vision model, `qwen/qwen3.8-27b`, is a Groq preview model and could be withdrawn at short notice. Set `GROQ_VISION_MODEL` to change it.
- Groq's free plan allows 10 requests a minute and 100 a day for each model. Each typed reply can use two. Past the limit, photos fail with a message and hints fall back to the built-in ones.
- The call limit is shared by all visitors. A public launch would need limits per user.

## Next

1. Run the static baseline, and test photo reading on real handwriting with permission.
2. Have teachers label student work that the rules' author hasn't seen.
3. Fit slip and guess values to that data.
4. Compare strategies with real students, under proper consent and child-data safeguards.
