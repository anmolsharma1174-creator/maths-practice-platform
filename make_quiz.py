import json
import re
from datetime import datetime
from pathlib import Path

import anthropic

from questions import generate_checked_questions, DIFFICULTIES, OPTION_LETTERS
from quiz import ask_text, ask_number, ask_choice, YEAR_LEVELS, MAX_QUESTIONS

QUIZZES_FOLDER = Path(__file__).resolve().parent / "quizzes"


def make_file_name(topic, year_level, difficulty):
    # "Pythagoras Theorem", 8, "basic" -> "pythagoras_theorem_y8_basic.json"
    slug = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")
    base = f"{slug}_y{year_level}_{difficulty}"
    path = QUIZZES_FOLDER / f"{base}.json"
    number = 2
    while path.exists():                     # never overwrite a quiz you've already checked
        path = QUIZZES_FOLDER / f"{base}_{number}.json"
        number += 1
    return path


def add_ids(questions):
    # The spec's decision: ids are added by code after validation, not by the AI
    for number, question in enumerate(questions, start=1):
        question["id"] = f"q-{number:03d}"   # 1 -> "q-001"
    return questions


def print_for_review(questions):
    # Everything you need to check each question, in one readable block
    for question in questions:
        print()
        print(f"[{question['id']}] {question['question']}")
        for position, option in enumerate(question["options"]):
            marker = "✓" if OPTION_LETTERS[position] == question["correct_option"] else " "
            reason = question["wrong_option_reasons"][position]
            print(f"  {marker} {OPTION_LETTERS[position]}) {option}" + (f"   ← {reason}" if reason else ""))
        for method_number, method in enumerate(question["solutions"], start=1):
            print(f"  Method {method_number}:")
            for step_number, step in enumerate(method, start=1):
                print(f"    {step_number}. {step}")


def main():
    print("Make a quiz for students. You'll check it before anyone sits it.\n")
    topic = ask_text("Topic: ")
    year_level = ask_number(f"Year level ({YEAR_LEVELS[0]}–{YEAR_LEVELS[1]}): ", *YEAR_LEVELS)
    difficulty = ask_choice(f"Difficulty ({', '.join(DIFFICULTIES)}): ", DIFFICULTIES)
    n = ask_number(f"How many questions (1–{MAX_QUESTIONS}): ", 1, MAX_QUESTIONS)

    print("\nWriting the questions...")
    try:
        questions = generate_checked_questions(topic, year_level, difficulty, n)
    except ValueError as error:
        print(f"Couldn't get good questions: {error}")
        return
    except anthropic.APIError:
        print("Couldn't reach the API. Check the internet and your API key.")
        return

    questions = add_ids(questions)
    quiz = {
        "topic": topic,
        "year_level": year_level,
        "difficulty": difficulty,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "checked": False,          # set to true by hand once you've checked every question
        "mock_test": questions,
    }

    QUIZZES_FOLDER.mkdir(exist_ok=True)
    path = make_file_name(topic, year_level, difficulty)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(quiz, f, indent=2, ensure_ascii=False)

    print_for_review(questions)
    print(f"\nSaved to {path.relative_to(Path(__file__).resolve().parent)}")
    print("Next: check every question. Fix or delete any that are wrong, then change")
    print('"checked": false to "checked": true at the top of the file.')


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")