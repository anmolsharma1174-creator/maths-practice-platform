# Maths Practice Platform

An AI-assisted maths practice tool for NSW high-school students, built while tutoring. Claude writes multiple-choice questions; code checks them, a tutor reviews them, and students sit them in the terminal with step-by-step hints and worked solutions.

**Status:** Stage 1 (tutor chatbot) and Stage 2 (quiz generator) are working. A small pilot with my own tutoring students runs 9–18 December 2026.

## What it does

**Stage 1: tutor chatbot** (`chatbot.py`)
- A terminal chat with an AI maths tutor that remembers the conversation
- Saves and reloads history (`/save`, `/clear`, `/history`, `/quit`)
- Handles a missing or wrong API key, no internet, rate limits and Ctrl+C without crashing

**Stage 2: quiz generator** (`questions.py`, `make_quiz.py`, `quiz.py`, `scores.py`)
- Generates multiple-choice questions on any topic, year level (7–12) and difficulty
- **Validates every question** in code: all fields present, exactly four different options, a real correct letter, allowed difficulty and question type, a reason for every wrong option, and worked solutions as ordered steps
- **Retries automatically** (up to 3 attempts), showing Claude its own broken reply and exactly what was wrong
- **Tutor review before students see anything:** quizzes are generated in advance, printed in a review layout, and only run once the tutor marks them `"checked": true`
- **Shuffles the options** so correct answers are spread evenly over A–D (the model tends to put the right answer first)
- **Hints as steps:** students press `H` to reveal one step of the worked solution at a time, so they try to finish the question themselves
- **Explains wrong answers:** shows the likely mistake behind the option chosen, then every solution method
- Saves each student's results by **student code**, including partial results if a quiz is stopped early

## Demo

```
Question 3 of 3
A 2.5 m ladder leans against a vertical wall. The foot of the ladder is 0.7 m from the base of the wall. How high up the wall does the top of the ladder reach?
  A) 1.8 m
  B) 2.4 m
  C) about 2.6 m
  D) 5.76 m
Your answer (A–D, or H for a hint): H
Hint: Draw a right-angled triangle: the ladder is the hypotenuse, the wall is the vertical side, and the ground is the horizontal side.
Your answer (A–D, or H for a hint): A
✗ Not quite. The answer is B) 2.4 m.
  Your answer comes from: Subtracted the distances (2.5 − 0.7) instead of using Pythagoras' Theorem
  Worked solution:
  Method 1:
    1. Draw a right-angled triangle: the ladder is the hypotenuse, the wall is the vertical side, and the ground is the horizontal side.
    2. Let the height be h. Write the formula: 2.5² = h² + 0.7².
    3. Rearrange to find h²: h² = 2.5² − 0.7².
    4. Evaluate: h² = 6.25 − 0.49 = 5.76.
    5. Take the square root: h = √5.76 = 2.4, so the ladder reaches 2.4 m up the wall.
```

## How it works

```
Claude writes questions (JSON, with one worked example in the prompt)
        │
        ▼
validate_questions: valid JSON? every field? 4 different options? allowed values?
        │
   broken? ──► retry: show Claude its reply and the problems (max 3 attempts)
        │
        ▼
shuffle options → save to quizzes/ with "checked": false
        │
        ▼
tutor reviews and fixes the maths → sets "checked": true
        │
        ▼
student sits the quiz (hints, feedback, score) → result saved by student code
```

Each question stores its topic, year level, difficulty, four options, the correct letter, a numeric answer (for checking with code in Stage 3), the mistake behind each wrong option, and one or more solution methods as ordered steps.

## How to run it

Requires Python 3.11+ and an Anthropic API key.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # never commit your key
```

| Command | What it does |
|---|---|
| `python chatbot.py` | Chat with the AI tutor |
| `python quiz.py --sample` | Practice quiz from the 5 sample questions (no API call) |
| `python make_quiz.py` | Generate a quiz, print it for review, save it to `quizzes/` |
| `python make_quiz.py --reshuffle quizzes/<file>.json` | Re-order a saved quiz's options |
| `python quiz.py --file quizzes/<file>.json` | Sit a checked quiz |
| `python quiz.py` | Generate questions on the spot and sit them |
| `pytest -q` | Run the tests (no API key needed) |

## Privacy

The pilot students are minors, so:
- Students are identified only by a code (e.g. `S01`), never a name
- Nothing about a student is ever sent to the AI: prompts contain only the topic, year level, difficulty and number of questions
- `scores.json` (results) and chat history are excluded from git
- Parents give consent before a student takes part

## What I learned

- **Valid structure isn't correct maths.** In early testing, a generated subtraction question (705 − 368) had the right answer but a worked solution whose steps contradicted it. Code checks catch broken structure; they can't catch a wrong step. That is why a tutor reviews every quiz, and why Stage 3 adds checking answers with code.
- **Models have position bias.** In one 5-question quiz, the correct answer was A four times, so options are now shuffled in code.
- **Testing without the API:** the generator takes the reply function as a parameter, so tests swap in a fake that returns scripted (including broken) replies. No key, no cost.

## What's next

- **Stage 3:** check numeric answers with code (SymPy) and measure the wrong-answer rate before and after
- **Stage 4:** Streamlit web app for students and a tutor dashboard (accuracy by topic and student)
- **Stage 5:** pilot report: usage, score changes and feedback
- **Stage 6:** adaptive difficulty from each student's history

## Files

| File | Purpose |
|---|---|
| `chatbot.py`, `history.py`, `llm.py` | Stage 1 chatbot; `llm.py` is the shared Claude API call |
| `questions.py` | Prompt, generation, validation and retry |
| `make_quiz.py` | Make, shuffle and save quizzes for review |
| `quiz.py` | Run a quiz in the terminal |
| `scores.py` | Save and load results |
| `examples/sample_questions.json` | Five hand-written questions, one per question type |
| `quizzes/` | Tutor-checked quizzes |
| `test_*.py` | pytest tests |