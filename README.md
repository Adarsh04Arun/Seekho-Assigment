# Maths Tutor

When you get a maths question wrong, the correct answer doesn't help much. You want to know where you went wrong, and why.

Maths Tutor is a working prototype that does that for Class 10 maths. A student shows it their own working, and it finds the first line that doesn't follow, works out a likely cause, and gives a hint so they can fix it themselves. If the hint doesn't click, it tries another way.

The site has five pages:

- **Home:** a short "spot the mistake" challenge, and a common mistake from each chapter.
- **Tutor:** type a question and working, or use photos.
- **Example:** two simulated students make the same mistake and get different help.
- **Design:** one mistake followed through the tutor, and how the AI agent is orchestrated.
- **Docs:** market research, how it works, technical details, results and limits.

## Why this market

- **Size:** [24.7 lakh students](https://www.deccanherald.com/education/cbse-class-10-result-declared-girls-continue-to-outperform-boys-with-9499-pass-rate-3969121) took the CBSE Class 10 exams in 2026.
- **Need:** the average Class 9 maths score was [37% in PARAKH 2024](https://news.careers360.com/parakh-rashtriya-sarvekshan-result-2024-state-govt-schools-sc-st-far-behind-class-3-6-9-maths-science-language-evs-exam-survey), the lowest of four subjects.
- **Spending:** [27% of school students](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2160863) take private coaching.
- **Access:** almost 90% of rural 14 to 16 year olds have [a smartphone at home](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/feb/doc202524496701.pdf).

Getting a solution is easy now, and AI tutors that guide you are becoming common too. I wanted to get one smaller thing right: the moment just after a wrong answer. Which line failed, why, and can the student now do one alone? The Docs page compares it with Photomath, ChatGPT study mode, Gemini Guided Learning, Khanmigo and PhysicsWallah.

## What makes it different

Many AI maths tools write a solution for you. This one starts from yours, and only uses AI where plain code can't do the job better.

| Design | What it does | Why it helps |
| --- | --- | --- |
| **Starts from the student's line** | Finds the first line that doesn't follow, and recognises later lines that only carry the mistake forward | The student fixes one real mistake, not a page of red marks |
| **Two checks on the maths** | Exact algebra for one-variable questions. Elsewhere, an AI model judges each line and code recalculates the numbers | A fluent but wrong AI answer can be caught. Confidence is high only when both agree |
| **Looks for the cause** | In algebra, applies known mistakes to the last correct line and compares the result with what the student wrote. In other chapters, the AI suggests the cause | Help is aimed at the missing idea, not only the wrong number |
| **Says when it isn't sure** | Shows its confidence, and asks a question when that is low | A guess isn't presented as a fact |
| **Fixed rules choose the help** | Moves between a question, a picture, an example with other numbers, and an earlier skill | Every choice has a reason the student or teacher can read |
| **Tracks several skills** | Updates an estimate for each skill a line needs | Two students with the same mistake can get different help |
| **Guards the answer** | Guardrails check each AI hint before it is shown, including for the answer | The student still does the thinking |
| **Asks for proof of learning** | Sets a new question without hints after a fix | Getting there with help isn't counted as learning |

On 24 algebra cases, this got the type of mistake right in 23. The same AI model with a single prompt got 12. [Read the results with their limits](#results).

## How it works

1. **Read.** A vision model copies the photos into text. The student can turn and crop the photos, and reviews every line before it is checked.
2. **Check.** Each line is compared with the ones before it.
3. **Diagnose.** The tutor finds a likely cause and sets its confidence.
4. **Estimate.** The skill estimates change with each piece of evidence.
5. **Choose.** Rules pick the type of help.
6. **Teach.** A model words the hint using short teaching notes, or a built-in hint is used.
7. **Repeat.** The tutor reads the reply, then checks the rest of the working.

After two hints the student can ask for the full working, and they get it anyway if the hints run out. Then they try a similar question. If the tutor can't prepare working it trusts, it says so.

If a question is beyond Class 10, like calculus, the tutor says so and doesn't try.

### The AI agent

![The agent loop: check the work, estimate skills, choose the help, word it, read the reply and repeat](frontend/public/agent.svg)

Plain code in `session.py` runs the loop. It brings in an AI model for one small job at a time: reading photos, judging lines, wording hints and reading replies. Code checks what comes back, and the AI never picks the next step.

**Guardrails** (`backend/app/tutoring/guardrails.py`) check AI text before a student sees it. A hint is blocked if it gives the answer away, explains too early, has a wrong calculation, praises a mistake, is unkind, asks for personal details, goes off topic or can't be read. A built-in hint is shown instead, and the reason is recorded. The rules look for patterns, so some things will still get through.

To edit the diagram, open [`agent.excalidraw`](docs/agent.excalidraw) at [excalidraw.com](https://excalidraw.com), then export it as `frontend/public/agent.svg`.

### The two ways of checking

| | Algebra in one variable | Every other chapter |
| --- | --- | --- |
| Who judges each line | A strict parser and SymPy | `openai/gpt-oss-120b` on Groq |
| Second check | Not needed | `numeric.py` recalculates numbers and solves pairs of linear equations |
| Confidence | Depends on how well a known mistake explains the line | 85% when both agree, 75% from the calculation alone, 60% from the AI alone, 40% if they conflict |
| Needs an API key | No | Yes |

Below 55%, the tutor asks before it explains. I chose these values by hand.

When the main model hits its limit, `openai/gpt-oss-20b` takes over checking and reading replies. It's weaker, so it can't call a line wrong unless the calculation agrees.

### Teaching notes

The tutor has 51 original notes on common mistakes, covering all 14 chapters. Keyword search (BM25) finds the one or two that fit, and the model uses them to word the hint.

You can also add a private index from NCERT Class 10 PDFs you have downloaded:

```sh
cd backend
uv run --no-project --with pymupdf python build_index.py ../ncert-10
```

NCERT doesn't allow its books to be republished, so git ignores the PDFs and the index. The deployed app uses only the original notes.

## Run it

You need [uv](https://docs.astral.sh/uv/) and [Bun](https://bun.sh).

```sh
cd backend
uv venv --python 3.12
uv pip install -r requirements-dev.txt
uv run --no-project uvicorn app.main:app --port 8000
```

In a second terminal:

```sh
cd frontend
bun install
bun run dev
```

Open http://localhost:3000.

The example and one-variable algebra work without an API key. For photos and every other chapter, copy `backend/.env.example` to `backend/.env`, add your `GROQ_API_KEY`, and start the backend with the file:

```sh
uv run --no-project --env-file .env uvicorn app.main:app --port 8000
```

## Deploy it

**Backend on Render.** Choose New, then Blueprint, and pick this repository. `render.yaml` sets up the service. Enter `GROQ_API_KEY` when asked, then copy the service's address.

**Frontend on Vercel.** Import the repository, set Root Directory to `frontend`, and add `BACKEND_URL` with the Render address. It is read during the build, so redeploy after changing it.

Render's free service sleeps when idle, so the first visit can take about a minute.

## Where things are

| Path | What it holds |
| --- | --- |
| `frontend/app` | The five pages |
| `frontend/components` | The working, hints, photos and reasoning panel |
| `backend/app/session.py` | The steps of a tutoring session |
| `backend/app/mathematics` | The parser, exact checker, known mistakes and calculator |
| `backend/app/general.py` | AI checking for every chapter |
| `backend/app/diagnosis` | Causes of mistakes and skill estimates |
| `backend/app/tutoring` | Choosing help, wording hints, reading replies and full working |
| `backend/app/prompts` | Every instruction sent to the AI, one file each |
| `backend/data` | Skills, teaching notes, built-in hints, practice questions and test cases |

The site uses Next.js, React and TypeScript. The backend uses FastAPI, Python and SymPy.

## Results

Run the tests with `uv run --no-project pytest` in `backend`. At the last run, 242 passed and one known problem, C24 below, failed as expected.

**All chapters.** On 24 cases, run once with the main model, the tutor found the first wrong line in 15 of 15 and accepted 9 of 9 correct solutions. It named the chapter in 22 of 24. I've changed the AI instructions since then, so this needs running again. [Case by case](docs/chapter-results.md).

**Algebra, compared with one AI prompt.** The same model got the question and working in a single prompt.

| 24 cases | Maths Tutor | AI alone |
| --- | --- | --- |
| First wrong line | 24 of 24 | 23 of 24 |
| Type of mistake | 23 of 24 | 12 of 24 |
| Cause claimed without support | 0 of 5 | 2 of 5 |

[Case by case](docs/evaluation-results.md).

Don't read too much into these. The rules, the cases and the expected answers all came from this project, which favours the tutor. Finding the wrong line was close to a tie, and some types of mistake are a matter of judgement. The questions are short and tidy, and real homework isn't. None of this measures whether the tutor teaches well.

To repeat these, run `evaluate_chapters.py`, or `evaluate.py --static`, with a key. Without `--static`, the results file loses its AI column.

## Limits

- Outside one-variable algebra, the AI can pass a wrong line or reject a good one. I trust it least on proofs and geometry, where there is little to recalculate.
- Figures are read only as a description in words. Drawn graphs and constructions can't be checked.
- Handwriting has been tried with one person's writing, in two photos. Single characters can be misread, so compare every line with the photo.
- `3(x + 5)` to `3x + 8` is called a calculation slip, though the student may have added instead of multiplying (case C24).
- Two mistakes in one line usually get no named cause.
- I picked the skill model's values by hand, so treat the estimates as a rough guide and not a score.
- The guardrails match patterns. They catch equations, wrong sums and common phrases, not every strong hint or wrong explanation.
- No teacher has reviewed the notes, and no real students have used the tutor.
- Each chapter has two practice questions.
- Groq's free plan covers roughly 35 to 50 chapter checks or replies a day, shared by all visitors.
- The photo model, `qwen/qwen3.8-27b`, is a preview and could be withdrawn. Set `GROQ_VISION_MODEL` to change it.

## Ideas it builds on

- [Modelling errors as faulty procedures](https://doi.org/10.1207/s15516709cog0202_4), used to find the cause of a mistake
- [Skill models where a line needs several skills](https://doi.org/10.1177/01466210122032064), used for the estimates
- [Evidence for tutoring at the level of steps](https://doi.org/10.1080/00461520.2011.611369)
- [Evidence that AI without safeguards can harm learning](https://doi.org/10.1073/pnas.2422633122)

## Data and privacy

The server stores nothing. The session stays in the browser tab and is gone when the tab closes. Photos, questions and replies can go to Groq, so leave names and faces out of photos.

The expected answer travels with the session. The page never shows it, but a determined student could dig it out with browser developer tools.

## Next

1. Try photo reading on many people's handwriting, with their permission.
2. Ask teachers to label real student work that I haven't seen.
3. Use that data to replace the numbers I picked by hand.
4. Find out which kinds of help work for real students, with consent and proper care for children's data.
