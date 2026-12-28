# Maths Practice Platform

An AI-assisted maths practice tool for NSW high-school students (Years 7–12), built while tutoring. Claude writes multiple-choice questions; code checks them, a tutor reviews them, and students sit them in a web app with step-by-step hints and worked solutions. A tutor dashboard shows how each student is going and which mistakes to reteach.

**Status:** Stages 1, 2 and 4 are working: tutor chatbot, quiz generator, student web app and tutor dashboard. A pilot with my own tutoring students ran 9–18 December 2026, using 25 tutor-reviewed quizzes (all four difficulty levels for each of Years 7–12). 88 automated tests.

## Screenshots

*All student codes and results shown here are made up.*

**Practice mode:** each hint reveals one more step of the worked solution

<img src="screenshots/practice-hint.png" alt="A practice question about a taxi fare, with the first hint showing" width="600">

**Results:** the mistake behind the wrong answer, then every solution method

<img src="screenshots/results.png" alt="Results page showing 4 out of 5, with the wrong answer explained and two worked solutions" width="600">

**Tutor dashboard:** progress per student, accuracy by topic and difficulty, and what to reteach

<img src="screenshots/dashboard.png" alt="Tutor dashboard with student progress, accuracy charts and the questions answered wrong most often" width="800">

**Front page:** one login page for students and the tutor

<img src="screenshots/front-page.png" alt="Front page with Student and Tutor tabs and a student code box" width="600">

## What it does

**For students: web app** (`app.py`)
- One front page with a **Student** tab (student code) and a **Tutor** tab (passcode)
- Choose a reviewed quiz and a mode: **Practice** (feedback after each question, hints) or **Exam** (score and solutions at the end)
- **Hints as steps:** each hint reveals one more step of the worked solution, so students try to finish the question themselves
- **Explains wrong answers:** shows the likely mistake behind the option chosen, then every solution method
- Saves each result by student code, including partial results if a quiz is ended early

**For the tutor: dashboard** (`dashboard.py`, `progress.py`)
- Behind a passcode on the same front page
- Per student: quizzes taken, % correct, hints per question, quizzes ended early, last activity
- % correct by topic and by difficulty
- **What to reteach:** the questions answered wrong most often, the wrong answer chosen most and the mistake that leads to it
- Leaves out the tutor's own test runs

**Quiz generator** (`questions.py`, `make_quiz.py`)
- Generates multiple-choice questions on any topic, year level and difficulty, or **from the tutor's own notes** (`--notes`), so questions follow the methods taught in class
- **Validates every question** in code: all fields present, exactly four different options, a real correct letter, allowed difficulty and question type, a reason for every wrong option, and worked solutions as ordered steps
- **Retries automatically** (up to 3 attempts), showing Claude its own broken reply and exactly what was wrong
- **Shuffles the options** so correct answers are spread evenly over A–D
- **Review warnings** flag explanations that name an option by letter or position ("the second option"), which break after shuffling, and worked solutions whose last step never states the answer
- **Tutor review before students see anything:** quizzes are saved with `"checked": false` and only appear in the app once the tutor sets `"checked": true`

**Tutor chatbot** (`chatbot.py`)
- A terminal chat with an AI maths tutor that remembers the conversation (`/save`, `/clear`, `/history`, `/quit`)
- Handles a missing or wrong API key, no internet, rate limits and Ctrl+C without crashing

## How it works

```
Claude writes questions (JSON, one worked example in the prompt, optional <notes>)
        │
        ▼
validate_questions: valid JSON? every field? 4 different options? allowed values?
        │
   broken? ──► retry: show Claude its reply and the problems (max 3 attempts)
        │
        ▼
shuffle options → print a review with warnings → save to quizzes/ with "checked": false
        │
        ▼
tutor reviews and fixes the maths → sets "checked": true
        │
        ▼
student sits the quiz in the web app → result saved by student code
        │
        ▼
tutor dashboard: progress per student, accuracy by topic, mistakes to reteach
```

Each question stores its topic, year level, difficulty, four options, the correct letter, a numeric answer (for checking with code in Stage 3), the mistake behind each wrong option, and one or more solution methods as ordered steps.

## Question quality

I hand-checked all 125 questions in the pilot quizzes and recorded each one in `notes/quality_check.csv`. `python summarise_quality.py` summarises the results:

| Checked | Wrong answer | Explanation problem |
|---|---|---|
| 125 | 0 (0%) | 13 (10.4%) |

Problems were concentrated in harder quizzes (10 of 60 advanced/challenging questions vs 3 of 65 basic/moderate). The most common was a wrong option whose stated "mistake" doesn't actually lead to it. All 13 were fixed. A later automated pass found 14 worked solutions that stopped one step before the answer; they were fixed and the review now warns about them.

## How to run it

Requires Python 3.11+ and an Anthropic API key (only for generating questions and the chatbot; the web app and dashboard make no AI calls).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # never commit your key
```

For the tutor dashboard, set a passcode in `.streamlit/secrets.toml` (kept out of git):

```toml
dashboard_passcode = "choose-your-own"
```

| Command | What it does |
|---|---|
| `streamlit run app.py` | Web app: Student and Tutor logins, quizzes, dashboard |
| `python make_quiz.py` | Generate a quiz, print it for review, save it to `quizzes/` |
| `python make_quiz.py --notes notes/<file>.md` | Generate a quiz based on a notes file |
| `python make_quiz.py --reshuffle quizzes/<file>.json` | Re-order a saved quiz's options |
| `python quiz.py --file quizzes/<file>.json` | Sit a checked quiz in the terminal (backup to the app) |
| `python quiz.py --sample` | Practice quiz from the 5 sample questions (no API call) |
| `python chatbot.py` | Chat with the AI tutor |
| `python summarise_quality.py` | Question-quality summary |
| `pytest -q` | Run the tests (no API key needed, no API calls) |

## Privacy

The pilot students are minors, so:
- Students are identified only by a code (e.g. `S01`), never a name
- Nothing about a student is ever sent to the AI. Prompts contain only the topic, year level, difficulty, number of questions and, optionally, the tutor's own notes, and a notes file that mentions a student code is refused
- Results (`scores.json`), chat history and the dashboard passcode are excluded from git
- The dashboard needs a passcode, reads results only, and makes no AI calls
- Parents give consent before a student takes part

## What I learned

- **Valid structure isn't correct maths.** In early testing, a generated subtraction question (705 − 368) had the right answer but a worked solution whose steps contradicted it. Code checks catch broken structure; they can't catch a wrong step. That is why a tutor reviews every quiz, and why Stage 3 adds checking answers with code.
- **Wrong answers were rare; weak explanations weren't.** My hand-check found no wrong answers in 125 questions, but 10% had a problem in the reasoning around the answer. Human review and automated checks caught different things, so the project uses both.
- **Fixing a bias can add a new one.** The model put the right answer first, so I shuffled options in code. But my shuffle always gave the fifth question's answer to A, so A was right 40% of the time instead of 20%. My tests used 8 questions (which divide evenly by 4), so they missed it. Now there's a test with 5 questions.
- **Reasoning models think inside the token budget.** After switching to a model that reasons before answering, some replies came back empty: the thinking used the whole `max_tokens`. The fix was to budget room for thinking separately and stream the response.
- **Testing without the API:** the generator takes the reply function as a parameter, so tests swap in a fake that returns scripted (including broken) replies. The web app is tested with Streamlit's test runner. No key, no cost.

## What's next

- **Stage 3:** check numeric answers with code (SymPy) and measure the wrong-answer rate before and after
- **Stage 5:** pilot report: usage, score changes and feedback
- **Stage 6:** adaptive difficulty from each student's history

## Files

| File | Purpose |
|---|---|
| `app.py` | Web app: front page with Student and Tutor logins, quiz screens, results |
| `dashboard.py`, `progress.py` | Tutor dashboard page, and the summaries behind it |
| `questions.py` | Prompt, generation, validation, retries and notes files |
| `make_quiz.py` | Make, shuffle, review and save quizzes |
| `quiz.py` | Run a quiz in the terminal |
| `scores.py` | Save and load results |
| `summarise_quality.py`, `notes/quality_check.csv` | Question-quality check and summary |
| `chatbot.py`, `history.py`, `llm.py` | Tutor chatbot; `llm.py` is the shared Claude API call |
| `examples/sample_questions.json` | Five hand-written questions, one per question type |
| `quizzes/` | Tutor-checked quizzes |
| `test_*.py` | pytest tests |
