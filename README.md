# Maths Tutor

When you get a maths question wrong, the correct answer doesn't help much. You want to know where you went wrong, and why.

Maths Tutor is a working prototype that does that for Class 10 maths. A student shows it their own working, and it finds the first line that doesn't follow, works out a likely cause, and gives a hint so they can fix it themselves. If the hint doesn't click, it tries another way.

The site has five pages:

- **Home:** a short "spot the mistake" challenge, and a common mistake from each chapter.
- **Tutor:** type a question and working, or use photos.
- **Example:** two simulated students make the same mistake and get different help.
- **Design:** one mistake followed through the tutor, and how the AI agent is orchestrated.
- **Docs:** where the idea came from, how it works, technical details, what went wrong along the way, and limits.

## The approach

The obvious way to build this is to send the photo to an AI model and ask it to explain the mistake. I didn't do that, for four reasons:

- **It tends to give too much away.** Once a student has read the full solution, there's little left for them to work out.
- **It can be wrong and still sound sure.** A student who is already confused has no way to tell.
- **It guesses the cause.** On my 24 algebra cases, one AI prompt found the wrong line almost every time (23 of 24), but got the type of mistake right in only 12.
- **It doesn't check that anything was learned.** "Oh, I get it" is easy to say.

So I split the job up. Code checks what can be checked exactly. AI does what code can't: read handwriting, judge the other chapters and word the hints. Fixed rules decide what help to give, and change it when it isn't working. The student isn't done until they solve a new question with no hints.

## Assumptions I made

The brief left a few things open, so here's how I read them:

- **"Class 10 maths" means all 14 CBSE chapters.** Anything beyond that, like calculus, is refused with a reason.
- **The photo is handwritten, and the AI can misread it.** So the student checks the text before anything is marked.
- **"Reach the correct solution" means the student gets there.** The tutor gives hints first. It shows the full working only if they run out, or if the student asks after two.
- **"Gets it" means solving a new question without hints.** Fixing the first one with help isn't enough.
- **A confused student needs a different explanation, not the same one again.** So each new hint takes another route.
- **The two demo students are simulated.** I had no real students to test with, so their replies are scripted.

## Two students, one mistake

Both students write `2x + 3 = 14` after `2(x + 3) = 14`. You can step through them on the **Example** page. The students are simulated and their replies are scripted, but the tutor works out each response as it goes.

**Student A gets it quickly**

| The student says | What the tutor does |
| --- | --- |
| `2x + 3 = 14` | Asks which terms the 2 multiplies |
| "Oh, the 2 has to multiply both the x and the 3." | Doesn't explain further. Asks them to rewrite the line |
| `2x + 6 = 14` | Sets a new question, `3(x + 4) = 27`, with no hints |
| `3x + 12 = 27`, `3x = 15`, `x = 5` | Done. The idea carried over |

**Student B stays confused**

| The student says | What the tutor does |
| --- | --- |
| `2x + 3 = 14` | Asks the same first question |
| "Just the x, because it is next to the 2." | The question didn't work, so it switches to a picture: the bracket as a rectangle in two parts |
| "I still get 2x + 3 = 14" | Multiplication looks weak too, so it steps back to plain numbers: `3 × (10 + 2)` |
| "3 times 12 is 36, and 30 + 6 is 36. So 2x + 6 = 14" | The line is fixed, but that isn't proof. Sets the same new question, with no hints |
| `3x + 4 = 27` | The mistake is back, so it tries again with a shopping example |

Student B is still learning when the example ends, and the tutor doesn't pretend otherwise. In a real session, once the hints run out it shows the full working and sets a similar question. If it can't prepare working it trusts, it suggests showing the page to a teacher.

## Why this market

- **Size:** [24.7 lakh students](https://www.deccanherald.com/education/cbse-class-10-result-declared-girls-continue-to-outperform-boys-with-9499-pass-rate-3969121) took the CBSE Class 10 exams in 2026.
- **Need:** the average Class 9 maths score was [37% in PARAKH 2024](https://news.careers360.com/parakh-rashtriya-sarvekshan-result-2024-state-govt-schools-sc-st-far-behind-class-3-6-9-maths-science-language-evs-exam-survey), the lowest of four subjects.
- **Spending:** [27% of school students](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2160863) take private coaching.
- **Access:** almost 90% of rural 14 to 16 year olds have [a smartphone at home](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/feb/doc202524496701.pdf).

Getting a solution is easy now, and AI tutors that guide you are becoming common too. I wanted to get one smaller thing right: the moment just after a wrong answer. Which line failed, why, and can the student now do one alone? The Docs page has the story behind the idea and a short look at what students can already use.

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

On 24 algebra cases, this got the type of mistake right in 23. The same AI model with a single prompt got 12. [Read the results with their limits](#test-cases-and-results).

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

## Test cases and results

I wrote 48 cases: 24 for algebra and 24 across all 14 chapters. This is a sample:

| Case | Question | Student's working | What should happen | Result |
| --- | --- | --- | --- | --- |
| C01 | `2(x+3)=14` | `x+3=7`, `x=4` | Accept a different but valid method | Pass |
| C05 | `2(x+3)=14` | `2x=11` | Find the bracket mistake behind a skipped line | Pass |
| C07 | `2x+6=14` | `2x=20`, `x=10` | Spot the sign mistake in line 1, not line 2 | Pass |
| C12 | `5x+3=2x+9` | `7x=12` | Two mistakes at once, so don't claim a cause | Pass |
| C20 | `2(x+3)=14` | `2x ? 3 ~ 14` | Admit it can't read the line | Pass |
| **C24** | `3(x+5)=30` | `3x+8=30` | See that 3 and 5 were added, not multiplied | **Fail:** calls it a calculation slip |
| G08 | 10th term of 2, 7, 12, ... | Uses n instead of n − 1 | Find the wrong line | Pass |
| G16 | Tangent to a circle | Adds the squares instead of subtracting | Find the wrong line | Pass |
| G23 | Exactly one head from two coins | Counts 3 outcomes, not 4 | Find the wrong line | Pass |

Every case is listed in [algebra results](docs/evaluation-results.md) and [chapter results](docs/chapter-results.md).

Run the tests with `uv run --no-project pytest` in `backend`. At the last run, 270 passed and one known problem, C24 above, failed as expected.

**All chapters.** On 24 cases, run once with the main model, the tutor found the first wrong line in 15 of 15 and accepted 9 of 9 correct solutions. It named the chapter in 22 of 24. I've changed the AI instructions since then, so this needs running again.

**Algebra, compared with one AI prompt.** The same model got the question and working in a single prompt.

| 24 cases | Maths Tutor | AI alone |
| --- | --- | --- |
| First wrong line | 24 of 24 | 23 of 24 |
| Type of mistake | 23 of 24 | 12 of 24 |
| Cause claimed without support | 0 of 5 | 2 of 5 |

Don't read too much into these. The rules, the cases and the expected answers all came from this project, which favours the tutor. Finding the wrong line was close to a tie, and some types of mistake are a matter of judgement. The questions are short and tidy, and real homework isn't. None of this measures whether the tutor teaches well.

To repeat these, run `evaluate_chapters.py`, or `evaluate.py --static`, with a key. Without `--static`, the results file loses its AI column.

## Where it still fails

- Outside one-variable algebra, the AI can pass a wrong line or reject a good one. I trust it least on proofs and geometry, where there is little to recalculate.
- Figures are read only as a description in words. Drawn graphs and constructions can't be checked.
- Handwriting has only been tried on a few photos. Numbers that are struck through, and the last lines of a long answer, are still misread or missed at times. The page points out what looks doubtful, but the student has to compare every line with the photo.
- `3(x + 5)` to `3x + 8` is called a calculation slip, though the student may have added instead of multiplying (case C24).
- Two mistakes in one line usually get no named cause.
- I picked the skill model's values by hand, so treat the estimates as a rough guide and not a score.
- The guardrails match patterns. They catch equations, wrong sums and common phrases, not every strong hint or wrong explanation.
- No teacher has reviewed the notes, and no real students have used the tutor.
- Each chapter has two practice questions.
- Groq's free plan covers roughly 35 to 50 chapter checks or replies a day, shared by all visitors.
- The photo model, `qwen/qwen3.8-27b`, is a preview and could be withdrawn. Set `GROQ_VISION_MODEL` to change it.

## What I'd do next

1. Try photo reading on many people's handwriting, with their permission.
2. Ask teachers to label real student work that I haven't seen.
3. Use that data to replace the numbers I picked by hand.
4. Find out which kinds of help work for real students, with consent and proper care for children's data.

## Ideas it builds on

- [Modelling errors as faulty procedures](https://doi.org/10.1207/s15516709cog0202_4), used to find the cause of a mistake
- [Skill models where a line needs several skills](https://doi.org/10.1177/01466210122032064), used for the estimates
- [Evidence for tutoring at the level of steps](https://doi.org/10.1080/00461520.2011.611369)
- [Evidence that AI without safeguards can harm learning](https://doi.org/10.1073/pnas.2422633122)

## Data and privacy

The server stores nothing. The session stays in the browser tab and is gone when the tab closes. Photos, questions and replies can go to Groq, so leave names and faces out of photos.

The expected answer travels with the session. The page never shows it, but a determined student could dig it out with browser developer tools.
