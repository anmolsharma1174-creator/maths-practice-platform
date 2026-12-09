import json

from quiz import mark_answer, option_text, score, load_checked_quiz
from questions import EXAMPLES_FILE


def load_samples():
    with open(EXAMPLES_FILE, encoding="utf-8") as f:
        return json.load(f)["mock_test"]


def write_quiz(path, checked=True, questions=None):
    quiz = {"topic": "Percentages", "year_level": 8, "difficulty": "basic",
            "checked": checked, "mock_test": load_samples() if questions is None else questions}
    path.write_text(json.dumps(quiz))
    return path


def test_mark_answer():
    question = {"correct_option": "B"}
    assert mark_answer(question, "B") is True
    assert mark_answer(question, "A") is False


def test_option_text():
    question = {"options": ["1", "2", "3", "4"]}
    assert option_text(question, "C") == "3"


def test_score_counts_correct_answers():
    results = [{"correct": True}, {"correct": False}, {"correct": True}]
    assert score(results) == 2
    assert score([]) == 0


def test_checked_quiz_loads(tmp_path):
    quiz = load_checked_quiz(write_quiz(tmp_path / "quiz.json"))
    assert quiz is not None and len(quiz["mock_test"]) == 5


def test_unchecked_quiz_is_refused(tmp_path):
    assert load_checked_quiz(write_quiz(tmp_path / "quiz.json", checked=False)) is None


def test_missing_file_is_refused(tmp_path):
    assert load_checked_quiz(tmp_path / "missing.json") is None


def test_broken_json_is_refused(tmp_path):
    path = tmp_path / "quiz.json"
    path.write_text('{"checked": true,')
    assert load_checked_quiz(path) is None


def test_empty_quiz_is_refused(tmp_path):
    assert load_checked_quiz(write_quiz(tmp_path / "quiz.json", questions=[])) is None


def test_hand_edit_that_breaks_a_question_is_refused(tmp_path):
    questions = load_samples()
    questions[2]["correct_option"] = "E"
    assert load_checked_quiz(write_quiz(tmp_path / "quiz.json", questions=questions)) is None
