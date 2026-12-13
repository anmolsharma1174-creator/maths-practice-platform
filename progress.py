"""Tutor dashboard logic: turns scores.json records into summaries.

Plain functions, no Streamlit, so they can be tested. dashboard.py shows the results.
Reads only: nothing here writes to scores.json or calls the AI.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from summarise_quality import percent

QUIZZES_FOLDER = Path(__file__).resolve().parent / "quizzes"
TEST_CODES = {"S99"}                      # tutor test accounts: left out of every summary
DIFFICULTY_ORDER = ["basic", "moderate", "advanced", "challenging"]
LETTERS = "ABCD"


def real_records(records):
    # Pilot results only: drop the tutor's test runs
    return [record for record in records if record["student_code"] not in TEST_CODES]


def all_answers(records):
    # One row per answered question, carrying who answered it and in which quiz
    answers = []
    for record in records:
        for question in record["questions"]:
            answers.append({**question, "student_code": record["student_code"],
                            "mode": record["mode"], "year_level": record["year_level"],
                            "quiz_topic": record["topic"], "quiz_difficulty": record["difficulty"]})
    return answers


def student_summary(records):
    # One row per student code, sorted S01, S02, ...
    by_student = defaultdict(list)
    for record in records:
        by_student[record["student_code"]].append(record)

    rows = []
    for code in sorted(by_student):
        quizzes = by_student[code]
        answers = all_answers(quizzes)
        correct = sum(1 for answer in answers if answer["correct"])
        hints = sum(answer["hints_used"] for answer in answers)
        rows.append({
            "student": code,
            "quizzes": len(quizzes),
            "questions answered": len(answers),
            "% correct": percent(correct, len(answers)),
            "hints per question": round(hints / len(answers), 1) if answers else 0.0,
            "ended early": sum(1 for quiz in quizzes if not quiz["finished"]),
            "last quiz": max(quiz["taken_at"] for quiz in quizzes)[:10],    # date only
        })
    return rows


def accuracy_by(records, field):
    # % correct grouped by a field of each answer: "topic", "difficulty" or "year_level"
    answered, correct = Counter(), Counter()
    for answer in all_answers(records):
        answered[answer[field]] += 1
        correct[answer[field]] += answer["correct"]

    if field == "difficulty":
        groups = [d for d in DIFFICULTY_ORDER if d in answered]    # basic first, not A-Z
    else:
        groups = sorted(answered)
    return [{field: group, "answered": answered[group], "correct": correct[group],
             "% correct": percent(correct[group], answered[group])} for group in groups]


def load_quizzes(folder=QUIZZES_FOLDER):
    # {(topic, year_level, difficulty): {question id: question}}, to look up mistakes
    quizzes = {}
    for path in sorted(Path(folder).glob("*.json")):
        try:
            quiz = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        key = (quiz["topic"], quiz["year_level"], quiz["difficulty"])
        quizzes[key] = {question["id"]: question for question in quiz["mock_test"]}
    return quizzes


def chosen_text(answer, question):
    # The option the student picked, as text. New records store it. For older ones,
    # trust the letter only if the quiz's correct letter hasn't moved since (options
    # were reordered on 14 Dec); otherwise we can't be sure which option it was.
    if answer.get("answer_text"):
        return answer["answer_text"]
    if question and question["correct_option"] == answer["correct_option"]:
        return question["options"][LETTERS.index(answer["answer"])]
    return None


def hardest_questions(records, quizzes, limit=10):
    # Questions answered wrong most often, with the most common wrong answer and the
    # mistake behind it (from the quiz's wrong_option_reasons)
    groups = defaultdict(list)
    for answer in all_answers(records):
        key = (answer["quiz_topic"], answer["year_level"], answer["quiz_difficulty"], answer["id"])
        groups[key].append(answer)

    rows = []
    for (topic, year, difficulty, question_id), answers in groups.items():
        wrong = [answer for answer in answers if not answer["correct"]]
        if not wrong:
            continue
        question = quizzes.get((topic, year, difficulty), {}).get(question_id)
        wrong_texts = Counter(chosen_text(answer, question) for answer in wrong)
        common, times = wrong_texts.most_common(1)[0]

        mistake = ""
        if common and question and common in question["options"]:
            mistake = question["wrong_option_reasons"][question["options"].index(common)] or ""
        rows.append({
            "quiz": f"{topic} (Year {year}, {difficulty})",
            "question": f"{question_id}: {answers[0]['question']}",
            "answered": len(answers),
            "% wrong": percent(len(wrong), len(answers)),
            "most common wrong answer": f"{common} ({times}×)" if common else "unknown (options reordered)",
            "likely mistake": mistake,
        })
    rows.sort(key=lambda row: (-row["% wrong"], -row["answered"]))
    return rows[:limit]
