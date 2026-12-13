from scores import build_record, save_score, load_scores

QUESTIONS = [
    {"id": "q-001", "question": "Find 15% of $80.", "topic": "Percentages",
     "difficulty": "basic", "options": ["$12", "$8", "$15", "$68"], "correct_option": "A"},
    {"id": "q-002", "question": "Find 50% of $30.", "topic": "Percentages",
     "difficulty": "basic", "options": ["$60", "$3", "$15", "$50"], "correct_option": "C"},
]
RESULTS = [
    {"number": 1, "answer": "A", "correct": True, "hints_used": 0},
    {"number": 2, "answer": "B", "correct": False, "hints_used": 2},
]


def test_record_scores_the_quiz():
    record = build_record("S01", "Percentages", 8, "basic", QUESTIONS, RESULTS)
    assert record["score"] == 1
    assert record["total"] == 2
    assert record["questions_in_quiz"] == 2
    assert record["finished"] is True
    assert record["mode"] == "practice"
    assert record["questions"][1]["hints_used"] == 2


def test_record_keeps_the_chosen_option_as_text():
    record = build_record("S01", "Percentages", 8, "basic", QUESTIONS, RESULTS)
    assert [q["answer_text"] for q in record["questions"]] == ["$12", "$3"]   # answers A and B


def test_record_for_a_quiz_stopped_early():
    record = build_record("S01", "Percentages", 8, "basic", QUESTIONS, RESULTS[:1],
                          finished=False, mode="exam")
    assert record["total"] == 1
    assert record["questions_in_quiz"] == 2
    assert record["finished"] is False
    assert record["mode"] == "exam"
    assert len(record["questions"]) == 1


def test_record_identifies_student_only_by_code():
    record = build_record("S07", "Percentages", 8, "basic", QUESTIONS, RESULTS)
    assert record["student_code"] == "S07"
    assert "name" not in record and "student_name" not in record


def test_save_then_load(tmp_path):
    path = tmp_path / "scores.json"
    record = build_record("S01", "Percentages", 8, "basic", QUESTIONS, RESULTS)
    save_score(record, path)
    save_score(record, path)
    assert load_scores(path) == [record, record]


def test_missing_file_gives_no_scores(tmp_path):
    assert load_scores(tmp_path / "missing.json") == []


def test_damaged_file_gives_no_scores(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text("not json")
    assert load_scores(path) == []
