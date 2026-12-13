import json

from progress import (real_records, student_summary, accuracy_by, hardest_questions,
                      load_quizzes, chosen_text)

QUESTION = {"id": "q-001", "question": "Find 15% of $80.",
            "options": ["$12", "$8", "$15", "$68"], "correct_option": "A",
            "wrong_option_reasons": [None, "Found 10% instead of 15%",
                                     "Wrote the percentage as the answer", "Subtracted 15% from $80"]}


def answer(letter, text=None, difficulty="basic", topic="Percentages", hints=0, number=1):
    row = {"number": number, "id": f"q-00{number}", "question": "Find 15% of $80.",
           "topic": topic, "difficulty": difficulty, "answer": letter,
           "correct_option": "A", "correct": letter == "A", "hints_used": hints}
    if text:
        row["answer_text"] = text
    return row


def record(code, answers, mode="practice", finished=True, taken_at="2026-12-10T10:00:00"):
    return {"student_code": code, "taken_at": taken_at, "topic": "Percentages", "year_level": 8,
            "difficulty": "basic", "mode": mode, "score": sum(a["correct"] for a in answers),
            "total": len(answers), "questions_in_quiz": 5, "finished": finished,
            "questions": answers}


def test_test_codes_are_left_out():
    records = [record("S01", [answer("A")]), record("S99", [answer("B")])]
    assert [r["student_code"] for r in real_records(records)] == ["S01"]


def test_student_summary():
    records = [
        record("S02", [answer("A", hints=2), answer("B", number=2)], taken_at="2026-12-11T09:00:00"),
        record("S01", [answer("A")], finished=False),
        record("S02", [answer("A", hints=1)], taken_at="2026-12-12T15:30:00"),
    ]
    rows = student_summary(records)
    assert [row["student"] for row in rows] == ["S01", "S02"]          # sorted by code
    s02 = rows[1]
    assert s02["quizzes"] == 2 and s02["questions answered"] == 3
    assert s02["% correct"] == 66.7
    assert s02["hints per question"] == 1.0
    assert s02["last quiz"] == "2026-12-12"
    assert rows[0]["ended early"] == 1


def test_accuracy_by_difficulty_keeps_the_natural_order():
    records = [record("S01", [answer("A", difficulty="challenging"), answer("B", difficulty="basic"),
                              answer("A", difficulty="basic")])]
    rows = accuracy_by(records, "difficulty")
    assert [row["difficulty"] for row in rows] == ["basic", "challenging"]
    assert rows[0] == {"difficulty": "basic", "answered": 2, "correct": 1, "% correct": 50.0}


def test_hardest_questions_name_the_common_mistake():
    quizzes = {("Percentages", 8, "basic"): {"q-001": QUESTION}}
    records = [record("S01", [answer("B", "$8")]), record("S02", [answer("B", "$8")]),
               record("S03", [answer("C", "$15")]), record("S04", [answer("A", "$12")])]
    [row] = hardest_questions(records, quizzes)
    assert row["answered"] == 4 and row["% wrong"] == 75.0
    assert row["most common wrong answer"] == "$8 (2×)"
    assert row["likely mistake"] == "Found 10% instead of 15%"


def test_questions_never_answered_wrong_are_not_listed():
    quizzes = {("Percentages", 8, "basic"): {"q-001": QUESTION}}
    assert hardest_questions([record("S01", [answer("A", "$12")])], quizzes) == []


def test_old_records_without_answer_text():
    # The letter is trusted only while the quiz's correct letter hasn't moved
    old = answer("B")
    assert chosen_text(old, QUESTION) == "$8"
    moved = {**QUESTION, "correct_option": "C"}
    assert chosen_text(old, moved) is None


def test_load_quizzes(tmp_path):
    quiz = {"topic": "Percentages", "year_level": 8, "difficulty": "basic", "mock_test": [QUESTION]}
    (tmp_path / "percentages_y8_basic.json").write_text(json.dumps(quiz))
    (tmp_path / "broken.json").write_text("{not json")
    assert load_quizzes(tmp_path) == {("Percentages", 8, "basic"): {"q-001": QUESTION}}
