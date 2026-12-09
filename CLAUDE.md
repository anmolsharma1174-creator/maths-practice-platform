# Maths Practice Platform: context for Claude Code

## Who I am and how I want to work
- I'm Anmol, a UTS student building this as a portfolio project (data / ML / AI roles) while tutoring maths.
- I'm still learning Python. **Ask before editing files or running commands that change things**, keep changes small, and **after each change explain what it does and why** in plain English, so I can explain it in interviews.
- Don't rewrite working code unless I ask. Prefer the existing style: plain functions, clear names, short comments, no classes.
- Mac, VS Code, Python 3.13, venv in `.venv/` (activate with `source .venv/bin/activate`).

## What the project is
An AI-assisted maths practice tool for NSW high-school students (Years 7–12). Claude writes multiple-choice questions; code validates them; I (the tutor) review them; students sit them.

- **Stage 1 (done):** `chatbot.py` + `history.py` + `llm.py`: terminal tutor chatbot with saved history.
- **Stage 2 (mostly done):** quiz generator and student app (below).
- **Next stages:** Stage 3: check numeric answers with code (SymPy) and measure the wrong-answer rate; Stage 4: tutor dashboard; Stage 5: pilot report; Stage 6: adaptive difficulty.

A pilot with my own tutoring students runs 9–18 December 2026.

## Files
| File | Purpose |
|---|---|
| `llm.py` | `get_reply(messages, system_prompt, max_tokens=500)`: the one place that calls the Claude API (`claude-haiku-5-5`). `max_tokens` is room for the answer; `THINKING_ROOM = 16000` is added on top because Haiku 5.5's thinking shares the budget. Streams the call |
| `questions.py` | Prompt (`build_prompt`), `check_question`, `validate_questions`, `generate_checked_questions` (retries up to `MAX_ATTEMPTS = 3`, takes `reply_fn=get_reply` so tests can pass a fake; `max_tokens = 700 * n + 500`) |
| `make_quiz.py` | Tutor tool: generate a quiz, shuffle options (correct answers spread over A–D), add ids `q-001…`, print a review, save to `quizzes/` with `"checked": false`. `--reshuffle <file>` re-orders an existing quiz. `--notes <file>` bases the questions on a `.txt`/`.md` notes file |
| `quiz.py` | Terminal quiz runner (backup to the app). `--sample`, `--file <quiz>`, or on-the-spot generation. Logic / input / output kept in separate functions |
| `app.py` | **Student app (Streamlit)**: `streamlit run app.py`. Start screen (student code, checked quizzes only, Practice or Exam mode), one question at a time, hints in Practice, results at the end. Uses `st.session_state`; no AI calls |
| `scores.py` | `load_scores`, `save_score`, `build_record(..., finished=True, mode="practice")` → appends to `scores.json` |
| `examples/sample_questions.json` | 5 hand-written questions, one per question type; the first is the one-shot example in the prompt |
| `quizzes/*.json` | Tutor-checked quizzes |
| `notes/quality_check.csv` | My hand-check of generated questions (Milestone 9): one row per question, with `answer_correct`, `explanation_ok`, `problem_type` (`none`, `wrong_reason`, `bad_distractor`, `ambiguous_answer`, `position_reference`, `unclear_step`, `formatting`) and notes |
| `summarise_quality.py` | Prints wrong-answer and explanation-problem rates from `quality_check.csv`, by difficulty, year and problem type |
| `test_*.py` | pytest tests (`pytest -q`, must pass with no API key) |

## Question format (do not change without asking)
A quiz is `{"topic", "year_level", "difficulty", "created_at", "checked", "mock_test": [...]}`, plus `"notes_file"` (file name only) when it was made from notes. Each question:
- `id` (added by code, e.g. `"q-001"`), `question_type`, `topic`, `year_level` (number), `difficulty`, `question`
- `options`: exactly 4 different strings, no letters
- `correct_option`: `"A"`–`"D"`
- `answer_value`: a number, or `null` for `statement` questions
- `wrong_option_reasons`: 4 items lined up with `options`; `null` at the correct option
- `solutions`: a list of methods; each method is a list of short steps (revealed one at a time as hints)

Allowed values: difficulty `basic | moderate | advanced | challenging`; question_type `calculation | equation | word_problem | geometry | statement`.

## Rules that must never be broken
- **Students are minors.** Identify them only by a code matching `^S\d{2}$` (e.g. `S01`), never by name.
- **Never send anything about a student to the AI.** Prompts may only contain topic, year level, difficulty, number of questions and, optionally, the tutor's own teaching notes (Milestone 5). Notes must not mention students: `load_notes` refuses any file containing a student code.
- **`scores.json`, `history.json`, `.env`, `.streamlit/secrets.toml` and `Admin/` stay out of git** (they're in `.gitignore`). Check `git status` before any commit.
- **The API key lives only in the `ANTHROPIC_API_KEY` environment variable.** Never put a key in code, files, output or commits.
- Students only sit quizzes with `"checked": true`; the app and `quiz.py --file` re-validate every question before use.
- Tests must not call the real API: pass a fake `reply_fn` instead.

## Status and what's next (as of 9 Dec 2026)
Done: Milestones 1–10 (pytest tests, 67 passing) of the Quiz Generator Spec, checked quizzes in advance, shuffling, the Streamlit student app with Practice/Exam modes, README, repo pushed to GitHub (`maths-practice-platform`). 24 checked quizzes in `quizzes/`: basic/moderate/advanced/challenging for each of Years 7–12 (one topic per year).

Milestone 9 result (all 125 questions hand-checked, 9 Dec): 0 wrong answers (0%), 13 explanation problems (10.4%), mostly in advanced/challenging (10 of 60 vs 3 of 65). Most common: wrong-option reasons that don't lead to the option. All 13 fixed.

Milestone 5: `python make_quiz.py --notes <file>`. `load_notes` refuses files that are missing, not `.txt`/`.md`, empty, over `MAX_NOTES_CHARS = 20000`, or contain a student code; notes go in `<notes>` tags and are treated as reference material, not instructions.

Still to do:
1. Small: a tutor-only view of `scores.json` (per student, per topic).

## Not this project
A separate project, the Sydney Rentals rebuild (`~/Sydney_rentals_rebuild`), is one I'm writing myself to learn. Don't write code for it; only explain concepts or errors if I ask.