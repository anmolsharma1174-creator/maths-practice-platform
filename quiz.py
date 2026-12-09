import json
import os
import re
import sys

import anthropic

from questions import (generate_checked_questions, check_question, DIFFICULTIES,
                       OPTION_LETTERS, EXAMPLES_FILE)
from scores import build_record, save_score


STUDENT_CODE_PATTERN = r"^S\d{2}$"     # S plus two digits, e.g. S01
YEAR_LEVELS = (7, 12)                  # lowest and highest year level
MAX_QUESTIONS = 10


# ---------- Logic: decides things, never asks or prints (easy to test) ----------

def mark_answer(question, letter):
    return letter == question["correct_option"]


def option_text(question, letter):
    position = OPTION_LETTERS.index(letter)      # "B" -> 1
    return question["options"][position]


def score(results):
    correct = 0
    for result in results:
        if result["correct"]:
            correct += 1
    return correct


# ---------- Input: asks the student, and keeps asking until the answer is valid ----------

def ask_student_code():
    while True:
        code = input("Student code (e.g. S01): ").strip().upper()
        if re.search(STUDENT_CODE_PATTERN, code):
            return code
        print("Please enter S followed by two digits, e.g. S01.")


def ask_number(prompt, lowest, highest):
    while True:
        text = input(prompt).strip()
        try:
            number = int(text)
        except ValueError:
            print(f"Please enter a whole number from {lowest} to {highest}.")
            continue
        if lowest <= number <= highest:
            return number
        print(f"Please enter a whole number from {lowest} to {highest}.")


def ask_choice(prompt, choices):
    while True:
        answer = input(prompt).strip().lower()
        if answer in choices:
            return answer
        print(f"Please choose one of: {', '.join(choices)}.")


def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if text != "":
            return text
        print("Please type something.")


def ask_answer(question):
    # Returns (letter, hints_used). H reveals the next step of the first method as a hint.
    steps = question["solutions"][0]
    hints_used = 0
    while True:
        answer = input("Your answer (A–D, or H for a hint): ").strip().upper()
        if answer in OPTION_LETTERS:
            return answer, hints_used
        if answer == "H":
            if hints_used < len(steps):
                print(f"Hint: {steps[hints_used]}")
                hints_used += 1
            else:
                print("No more hints: you've seen every step.")
        else:
            print("Please type A, B, C or D (or H for a hint).")


# ---------- Output: prints things ----------

def show_question(number, total, question):
    print()
    print(f"Question {number} of {total}")
    print(question["question"])
    for position, option in enumerate(question["options"]):
        print(f"  {OPTION_LETTERS[position]}) {option}")


def show_feedback(question, letter):
    if mark_answer(question, letter):
        print("✓ Correct!")
        return

    correct = question["correct_option"]
    print(f"✗ Not quite. The answer is {correct}) {option_text(question, correct)}.")

    reason = question["wrong_option_reasons"][OPTION_LETTERS.index(letter)]
    if reason:
        print(f"  Your answer comes from: {reason}")

    print("  Worked solution:")
    for method_number, method in enumerate(question["solutions"], start=1):
        if len(question["solutions"]) > 1:
            print(f"  Method {method_number}:")
        for step_number, step in enumerate(method, start=1):
            print(f"    {step_number}. {step}")


def show_summary(results, finished):
    print()
    if not finished:
        print(f"Quiz stopped early. You answered {len(results)} question(s).")
    print(f"Score: {score(results)} / {len(results)}")
    missed = []
    for result in results:
        if not result["correct"]:
            missed.append(str(result["number"]))
    if missed:
        print(f"Missed: Question {', '.join(missed)}")
    elif finished:
        print("You got every question right!")
    else:
        print("Every question you answered was right!")


# ---------- Running the quiz ----------

def run_quiz(questions):
    # Returns (results, finished). If the student stops early (Ctrl+C, or the window's
    # input closes), the answers so far are kept and finished is False.
    results = []
    try:
        for number, question in enumerate(questions, start=1):
            show_question(number, len(questions), question)
            letter, hints_used = ask_answer(question)
            # Record the answer before the feedback, so stopping during feedback doesn't lose it
            results.append({
                "number": number,
                "topic": question["topic"],
                "difficulty": question["difficulty"],
                "answer": letter,
                "correct": mark_answer(question, letter),
                "hints_used": hints_used,
            })
            show_feedback(question, letter)
    except (KeyboardInterrupt, EOFError):
        return results, False
    return results, True


def load_sample_questions():
    with open(EXAMPLES_FILE, encoding="utf-8") as f:
        return json.load(f)["mock_test"]


def load_checked_quiz(path):
    # Returns the quiz, or None with a message if it can't be used
    try:
        with open(path, encoding="utf-8") as f:
            quiz = json.load(f)
    except FileNotFoundError:
        print(f"No quiz file at {path}.")
        return None
    except json.JSONDecodeError:
        print(f"{path} isn't valid JSON. A hand edit may have broken it (check commas and quotes).")
        return None

    if quiz.get("checked") is not True:
        print(f'{path} hasn\'t been checked yet. Check every question, then set "checked": true.')
        return None

    # Re-check every question, in case a hand edit broke one
    questions = quiz.get("mock_test", [])
    if len(questions) == 0:
        print(f"{path} has no questions.")
        return None
    for question in questions:
        problems = check_question(question)
        if problems:
            print(f"Question {question.get('id', '?')} has problems: {'; '.join(problems)}")
            return None
    return quiz


def file_argument():
    # "python quiz.py --file quizzes/x.json" -> "quizzes/x.json"
    if "--file" not in sys.argv:
        return None
    position = sys.argv.index("--file")
    if position + 1 >= len(sys.argv):
        return ""                               # --file given with no path after it
    return sys.argv[position + 1]


def main():
    # Check the quiz file before asking the student anything
    quiz_path = file_argument()
    if quiz_path == "":
        print("Give the quiz file after --file, e.g. python quiz.py --file quizzes/percentages_y8_basic.json")
        return
    quiz = None
    if quiz_path:
        quiz = load_checked_quiz(quiz_path)
        if quiz is None:
            return

    student_code = ask_student_code()       # never sent to the AI

    if quiz:
        # Pilot mode: a quiz you've generated and checked in advance
        questions = quiz["mock_test"]
        topic, year_level, difficulty = quiz["topic"], quiz["year_level"], quiz["difficulty"]
        print(f"\n{topic} (Year {year_level}, {difficulty}): {len(questions)} questions")
    elif "--sample" in sys.argv:
        # Practice mode: the 5 sample questions, no API call, no cost
        questions = load_sample_questions()
        topic, year_level, difficulty = "sample questions", None, "mixed"
    else:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("No API key found. Set ANTHROPIC_API_KEY, or run: python quiz.py --sample")
            return
        topic = ask_text("Topic: ")
        year_level = ask_number(f"Year level ({YEAR_LEVELS[0]}–{YEAR_LEVELS[1]}): ", *YEAR_LEVELS)
        difficulty = ask_choice(f"Difficulty ({', '.join(DIFFICULTIES)}): ", DIFFICULTIES)
        n = ask_number(f"How many questions (1–{MAX_QUESTIONS}): ", 1, MAX_QUESTIONS)

        print("\nWriting your questions...")
        try:
            questions = generate_checked_questions(topic, year_level, difficulty, n)
        except ValueError:
            print("Sorry, I couldn't write good questions this time. Please try again.")
            return
        except anthropic.APIError:
            print("Sorry, I couldn't reach the question writer. Check the internet and try again.")
            return

    results, finished = run_quiz(questions)

    if len(results) == 0:
        print("\nQuiz stopped before any questions were answered. Nothing was saved.")
        return

    show_summary(results, finished)

    record = build_record(student_code, topic, year_level, difficulty, questions, results, finished)
    save_score(record)
    print("Your results have been saved.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nQuiz stopped. See you next time!")