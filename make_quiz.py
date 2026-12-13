import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

import anthropic

from questions import generate_checked_questions, load_notes, DIFFICULTIES, OPTION_LETTERS
from quiz import ask_text, ask_number, ask_choice, YEAR_LEVELS, MAX_QUESTIONS

QUIZZES_FOLDER = Path(__file__).resolve().parent / "quizzes"

# Steps or reasons like "option B is true" or "the second option" stop making sense
# once the options move
LETTER_REFERENCE = (r"\b(?:option|answer|choice)s? [A-D]\b|\b[A-D]\) "
                    r"|\b(?:first|second|third|fourth|last) (?:option|answer|choice|set)s?\b")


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


def shuffle_options(questions):
    # The AI tends to put the right answer first. Spread the correct answers evenly
    # over A–D (e.g. 5 questions -> A, B, C, D and one extra), in a random order.
    # The extras go to randomly chosen letters; always using A made A the most
    # common answer in every 5-question quiz.
    letters = len(OPTION_LETTERS)
    full_rounds, extras = divmod(len(questions), letters)
    targets = list(range(letters)) * full_rounds + random.sample(range(letters), extras)
    random.shuffle(targets)

    for question, target in zip(questions, targets):
        correct_position = OPTION_LETTERS.index(question["correct_option"])

        # Keep each option with its reason, so they move together
        pairs = list(zip(question["options"], question["wrong_option_reasons"]))
        correct_pair = pairs.pop(correct_position)
        random.shuffle(pairs)                  # the three wrong options, in random order
        pairs.insert(target, correct_pair)     # the right answer goes in its target spot

        question["options"] = [option for option, reason in pairs]
        question["wrong_option_reasons"] = [reason for option, reason in pairs]
        question["correct_option"] = OPTION_LETTERS[target]
    return questions


def letter_warnings(question):
    # Text that names an option by letter, which may now point at the wrong option
    texts = [reason for reason in question["wrong_option_reasons"] if reason]
    for method in question["solutions"]:
        texts.extend(method)
    return [text for text in texts if re.search(LETTER_REFERENCE, text)]


def tidy(text):
    # "x = −1/5" and "x=-1/5" should match: real minus signs, no spaces or commas
    return text.replace("−", "-").replace(" ", "").replace(",", "")


def answer_warnings(question):
    # Method numbers whose last step never states the answer: it contains neither
    # the correct option's text nor answer_value. Statement questions have no
    # single answer to state, so they're skipped.
    if question["answer_value"] is None:
        return []
    correct = question["options"][OPTION_LETTERS.index(question["correct_option"])]
    missing = []
    for method_number, method in enumerate(question["solutions"], start=1):
        last = tidy(method[-1])
        numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", last)]
        if tidy(correct) not in last and question["answer_value"] not in numbers:
            missing.append(method_number)
    return missing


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
        for text in letter_warnings(question):
            print(f"  ⚠ Names an option by letter. Check it still matches after shuffling: \"{text}\"")
        for method_number in answer_warnings(question):
            last_step = question["solutions"][method_number - 1][-1]
            print(f"  ⚠ Method {method_number}'s last step doesn't state the answer: \"{last_step}\"")

    letters = "".join(question["correct_option"] for question in questions)
    print(f"\nCorrect answers in order: {letters}")


def save_quiz(quiz, path):
    QUIZZES_FOLDER.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(quiz, f, indent=2, ensure_ascii=False)


def print_next_steps(path):
    try:
        shown = path.resolve().relative_to(Path(__file__).resolve().parent)
    except ValueError:
        shown = path
    print(f"\nSaved to {shown}")
    print("Next: check every question. Fix or delete any that are wrong, then change")
    print('"checked": false to "checked": true at the top of the file.')


def reshuffle(path_text):
    # Re-order the options of a quiz you've already made: no API call, no new questions
    path = Path(path_text)
    try:
        with open(path, encoding="utf-8") as f:
            quiz = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        print(f"Couldn't read a quiz from {path}.")
        return

    quiz["mock_test"] = shuffle_options(quiz["mock_test"])
    quiz["checked"] = False        # only the order changed, but glance over it before students do
    save_quiz(quiz, path)
    print_for_review(quiz["mock_test"])
    print_next_steps(path)


def main():
    if "--reshuffle" in sys.argv:
        position = sys.argv.index("--reshuffle")
        if position + 1 >= len(sys.argv):
            print("Give the quiz file after --reshuffle, e.g. python make_quiz.py --reshuffle quizzes/x.json")
            return
        reshuffle(sys.argv[position + 1])
        return

    # Optional notes file: check it before asking anything, so a bad file fails straight away
    notes, notes_file = None, None
    if "--notes" in sys.argv:
        position = sys.argv.index("--notes")
        if position + 1 >= len(sys.argv):
            print("Give the notes file after --notes, e.g. python make_quiz.py --notes notes/fractions.md")
            return
        try:
            notes = load_notes(sys.argv[position + 1])
        except ValueError as error:
            print(f"Can't use those notes: {error}")
            return
        notes_file = Path(sys.argv[position + 1]).name      # file name only, no folders
        print(f"Using notes from {notes_file} ({len(notes):,} characters).")

    print("Make a quiz for students. You'll check it before anyone sits it.\n")
    topic = ask_text("Topic: ")
    year_level = ask_number(f"Year level ({YEAR_LEVELS[0]}–{YEAR_LEVELS[1]}): ", *YEAR_LEVELS)
    difficulty = ask_choice(f"Difficulty ({', '.join(DIFFICULTIES)}): ", DIFFICULTIES)
    n = ask_number(f"How many questions (1–{MAX_QUESTIONS}): ", 1, MAX_QUESTIONS)

    print("\nWriting the questions...")
    try:
        questions = generate_checked_questions(topic, year_level, difficulty, n, notes=notes)
    except ValueError as error:
        print(f"Couldn't get good questions: {error}")
        return
    except anthropic.APIError:
        print("Couldn't reach the API. Check the internet and your API key.")
        return

    questions = shuffle_options(questions)
    questions = add_ids(questions)
    quiz = {
        "topic": topic,
        "year_level": year_level,
        "difficulty": difficulty,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "checked": False,          # set to true by hand once you've checked every question
        "mock_test": questions,
    }
    if notes_file:
        quiz["notes_file"] = notes_file      # so you can trace questions back to the notes

    path = make_file_name(topic, year_level, difficulty)
    save_quiz(quiz, path)
    print_for_review(questions)
    print_next_steps(path)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")