# Adaptive maths tutor

A prototype for the Seekho take-home assignment. A student gives a question from any Class 10 maths chapter and their attempt. The tutor checks each line, finds the first one that doesn't follow, suggests a likely cause, and helps without giving the answer. If a hint doesn't work, it changes its approach.

The site has three pages: the tutor, an example with two students, and docs with the design, research and results.

The example shows two simulated students who make the same mistake, `2(x + 3) = 14` to `2x + 3 = 14`. They get the same first question and then different help, because their replies and skill estimates differ.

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

Open http://localhost:3000. Both demos and one-variable algebra work without an API key. For every other chapter, photo reading and hints worded by the model, set `GROQ_API_KEY` in the backend's environment first. `backend/.env.example` lists the settings. To load them from a file, copy it to `backend/.env` and add `--env-file .env` after `uv run`.

Tests: `uv run --no-project pytest` in `backend`. Evaluation: `uv run --no-project python evaluate.py`.

## Deploy it

**Backend on Render.** Choose New, then Blueprint, and pick this repository. `render.yaml` sets up the service. Enter `GROQ_API_KEY` when asked, or leave it empty. Copy the service's address.

**Frontend on Vercel.** Import the repository, set Root Directory to `frontend`, and add `BACKEND_URL` with the Render address. Vercel picks up Bun from `bun.lock`. `BACKEND_URL` is read during the build, so redeploy after changing it.

Render's free service sleeps when idle, so the first visit can take about a minute. Open the site shortly before a demo.

## Problem and assumptions

An ordinary AI maths solver gives the right answer. That doesn't tell a student which idea they are missing, and a fluent explanation can be wrong. This prototype assumes that:

- The first line that doesn't follow is the most useful place to start.
- One wrong line is evidence of a misconception, not proof.
- After a line is fixed, the tutor checks the lines below it before moving on. Lines that only carried the old mistake forward need updating, but are not counted as new mistakes. The two scripted demos skip this step.
- When the hints run out, or the student asks after two of them, the tutor shows the full working and then sets a similar question. SymPy writes it for one-variable algebra. For other chapters only the main model may, and the numbers are recalculated first. If that fails, the tutor says so.
- The smaller model is used when the main one is at its limit. It can't call a line wrong unless the calculator agrees. The tutor says it isn't sure and asks the student to explain.
- Questions beyond Class 10, such as `sin x + cos x = 3/4`, are refused with a reason. `scope.py` catches clear cases without AI, and the main model can refuse others.
- Correcting a question with help is not the same as learning it, so a new question without hints comes next.

## How it works

There are two ways of checking, and the page says which one was used.

| | Algebra in one variable | Every other chapter |
| --- | --- | --- |
| Who judges the lines | A parser and SymPy, exactly | A Groq model, line by line |
| Second check | Not needed | `mathematics/numeric.py` recalculates the numbers and solves pairs of linear equations itself |
| Confidence | Depends on how well a known mistake explains the line | High only if both checks agree. If they conflict, the tutor asks first |
| Needs an API key | No | Yes |

Code for the second way is in `general.py`. If the calculation shows a line is false, that counts even when the model missed it. Proofs have nothing to recalculate, so confidence in those stays at 60%.

| Stage | What it does | Code in `backend/app` |
| --- | --- | --- |
| Read | A Groq vision model copies the photos into lines. The student always reviews them before checking. | `extraction/` |
| Verify | A strict parser and SymPy compare each line with the one before. | `mathematics/` |
| Diagnose | Known mistakes ("buggy rules") are applied to the last correct line. A match with the student's line is evidence. | `mathematics/transformations.py`, `diagnosis/misconception.py` |
| Estimate | A DINA-style model updates six skill estimates. | `diagnosis/cognitive_model.py` |
| Choose | Fixed rules pick the next strategy. | `tutoring/policy.py` |
| Look up | Keyword search (BM25) finds teaching notes that fit the mistake. The model uses them to word the hint. | `knowledge.py` |
| Teach | A built-in message, or one worded by a Groq text model. | `tutoring/tutor.py` |
| Read reply | Maths is verified. Words are judged by the text model, or by simple word rules without a key. | `tutoring/replies.py` |

The language model never picks the strategy, and in one-variable algebra it never decides whether maths is right. Its messages are checked before they are shown. If one contains the answer or the corrected line, or a question that states the idea it should draw out, a built-in message replaces it.

The server stores nothing. The browser holds the session and sends it with each reply, so restarts on free hosting lose no data. It lasts until the tab is closed, so a refresh keeps it.

### Teaching notes (RAG)

Every instruction sent to the AI is in its own file in [`backend/app/prompts`](backend/app/prompts). The fallback hints that need no AI are in `backend/data`: `misconceptions.json` for algebra mistakes and `chapter_hints.json` for each of the 14 chapters.

`backend/data/notes.json` and `chapter_notes.json` hold 51 short original notes on common mistakes and how to teach them, covering all 14 chapters. When the model words a hint, it gets the one or two notes that best fit, and the page shows which ones it says it used. The worked maths in the notes is checked by the tests. The notes have not been reviewed by a teacher.

You can also add a private textbook index from NCERT Class 10 PDFs you have downloaded:

```sh
cd backend
uv run --no-project --with pymupdf python build_index.py ../ncert-10
```

This indexes all 14 chapters and leaves out passages where fractions did not extract correctly. NCERT does not allow its books to be republished, so git ignores the PDFs and the index, and the deployed app uses only the original notes.

There is no vector database. The tutor already knows the mistake and the skill, so keyword search is precise enough and needs no extra hosting.

### Changes from the plan

`docs/implementation-plan.md` suggested Streamlit. This uses Next.js and FastAPI instead. Session state lives in the browser rather than SQLite. The plan covered a small algebra topic, and this covers all 14 chapters. Groq replaces Gemini, with separate models for photos, checking, and wording algebra hints. `human_support` was added for when every strategy has been tried.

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

### All chapters

On 24 cases across the 14 chapters, run once with `openai/gpt-oss-120b`, the tutor found the first wrong line in 15 of 15 and accepted 9 of 9 correct solutions. [All results](docs/chapter-results.md) are listed case by case.

These are short, clean questions written by the author of the app, with one clear mistake each. Real work is messier, so expect lower accuracy. To repeat it, run `evaluate_chapters.py` with a key.

### Algebra

On 24 hand-written cases, compared with a static LLM that gets the same question and working in one prompt:

| System | First wrong line | Error category | Cause claimed without support |
| --- | --- | --- | --- |
| This tutor's rules | 24 of 24 | 23 of 24 | 0 of 5 |
| Static LLM (`openai/gpt-oss-120b`) | 23 of 24 | 12 of 24 | 2 of 5 |

[All results](docs/evaluation-results.md) are listed case by case.

Read these with care. The same author wrote the rules, the cases and the labels, which favours the rules. Finding the wrong line was close to a tie. Many of the LLM's category misses are between neighbouring labels, such as procedural and conceptual, where teachers might also disagree. It was one run with one short prompt. Tutoring quality was not compared.

Running `evaluate.py` without `--static` rewrites the results file without the LLM column.

## Limitations

- Outside one-variable algebra, the AI can wrongly accept or reject a line. Proofs and geometry are the least certain, because there is little to recalculate.
- Figures are read only as a description in words. A drawn construction or graph can't be checked.
- The answer key for chapter questions travels with the session, so a student could find it in the browser's developer tools. The page doesn't show it.
- Each chapter has only two practice questions.
- The smaller model once wrote a hint with false maths in testing. Chapter hints now come only from the main model, or from built-in messages when it is at its limit. The smaller model can still check lines and judge replies then, which is less reliable.
- Photo reading has been tried on one person's real handwriting, in two photos. Sideways photos were badly misread, so the page has buttons to turn and crop. Upright photos still had an occasional wrong character, and a misread line can look like a student's mistake, so every line should be compared with the photo.
- Messages worded by the model were checked by eye on a few examples. Early ones gave the idea away, so the prompt was tightened and a check was added, but some may still hint too strongly.
- `3(x + 5)` to `3x + 8` is called a calculation slip, though the student may have added instead of multiplying (case C24).
- Two mistakes in one line are usually reported as "not recognised".
- Confidence, slip, guess and starting values are chosen by hand. The model has no notion of learning over time, so after several errors one correct answer barely moves it.
- Without a key, replies in words are matched against short phrase lists and are easily misread.
- The check for revealed answers catches equations and common phrasings, not every possible hint.
- The vision model, `qwen/qwen3.8-27b`, is a Groq preview model and could be withdrawn at short notice. Set `GROQ_VISION_MODEL` to change it.
- Groq's free plan allows 10 requests a minute and 100 a day for each model. In chapter work, a new question can use two requests to the main model, and a reply up to three, so the free plan covers roughly 35 to 50 a day. Past the limit, photos fail with a message and hints fall back to the built-in ones.
- The teaching notes have a modest effect. In ten pairs of live hints, with and without notes, the wording was often similar. Some questions aimed more closely at the idea, and no measurement was made. The source shown under a hint is what the model reports using.
- The call limit is shared by all visitors. A public launch would need limits per user.

## Next

1. Test photo reading on real handwriting, with permission.
2. Have teachers label student work that the rules' author hasn't seen.
3. Fit slip and guess values to that data.
4. Compare strategies with real students, under proper consent and child-data safeguards.
