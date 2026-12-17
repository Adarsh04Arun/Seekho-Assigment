# Prompts

These are the fixed instructions sent to the AI models. The code adds the question, the working and any notes.

| File | What it does | Used in |
| --- | --- | --- |
| `read_question.md` | Copies the question from its photo | `extraction/image_parser.py` |
| `read_working.md` | Copies the working, without seeing the question | `extraction/image_parser.py` |
| `check_working.md` | Checks each line, for any chapter | `general.py` |
| `judge_reply.md` | Judges a student's reply, for any chapter | `general.py` |
| `explain_solution.md` | Writes the full working for a stuck student | `general.py` |
| `write_hint.md` | Writes a hint | `tutoring/tutor.py` |
| `hint_strategies.json` | What each type of hint may and may not say | `tutoring/tutor.py` |
| `judge_algebra_reply.md` | Judges a reply in words when the exact algebra checker is used | `tutoring/replies.py` |
| `baseline_check.md` | A simple prompt to compare against, not used by the app | `evaluate.py` |

Restart the backend after changing a file. `{chapters}` in `check_working.md` is filled in by the code. The fields each
model must return are defined beside the code that reads them, because the two have to match.

Hints that don't use AI are in `data/misconceptions.json` and `data/chapter_hints.json`.
