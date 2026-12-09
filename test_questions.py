import json

import pytest

from questions import (check_question, validate_questions, generate_checked_questions,
                       EXAMPLES_FILE, MAX_ATTEMPTS)


def load_samples():
    with open(EXAMPLES_FILE, encoding="utf-8") as f:
        return json.load(f)["mock_test"]


@pytest.fixture
def good():
    return load_samples()[0]     # a calculation question with correct_option "A"


def test_every_sample_question_passes():
    for question in load_samples():
        assert check_question(question) == [], question["id"]


@pytest.mark.parametrize("change, expected", [
    ({"options": ["$12", "$8", "$15"]}, "exactly 4"),
    ({"options": ["$12", "$12", "$15", "$68"]}, "all be different"),
    ({"correct_option": "E"}, "must be A, B, C or D"),
    ({"difficulty": "very hard"}, "is not allowed"),
    ({"question_type": "essay"}, "is not allowed"),
    ({"year_level": True}, "year_level must be a number"),
    ({"answer_value": "12"}, "answer_value must be a number"),
    ({"wrong_option_reasons": [None, "Found 10%", "", "Subtracted"]}, "needs a reason"),
    ({"wrong_option_reasons": ["oops", "a", "b", "c"]}, "null at the correct option"),
    ({"solutions": []}, "non-empty list of methods"),
    ({"solutions": [["Step one", ""]]}, "non-empty text"),
])
def test_broken_question_is_reported(good, change, expected):
    problems = check_question({**good, **change})
    assert any(expected in problem for problem in problems), problems


def test_missing_field_is_reported(good):
    question = {k: v for k, v in good.items() if k != "options"}
    assert check_question(question) == ["missing fields: options"]


def test_not_a_dict():
    assert check_question(["not", "a", "question"]) == ["question is not a JSON object"]


def test_statement_question_needs_null_answer():
    statement = next(q for q in load_samples() if q["question_type"] == "statement")
    problems = check_question({**statement, "answer_value": 3})
    assert any("null for statement" in problem for problem in problems)


def test_reply_that_is_not_json():
    assert validate_questions("this is not JSON") == ([], ["reply is not valid JSON"])


def test_reply_without_mock_test_list():
    good_questions, problems = validate_questions('{"questions": []}')
    assert good_questions == []
    assert "mock_test" in problems[0]


def test_keeps_good_questions_and_reports_bad_ones(good):
    reply = json.dumps({"mock_test": [good, {**good, "correct_option": "E"}]})
    good_questions, problems = validate_questions(reply)
    assert good_questions == [good]
    assert len(problems) == 1 and problems[0].startswith("Question 2:")


def test_retry_after_a_broken_reply():
    good_reply = json.dumps({"mock_test": load_samples()[:3]})
    scripted = ["this is not JSON", good_reply]

    def fake_reply(messages, system_prompt, max_tokens):
        return scripted.pop(0)

    questions = generate_checked_questions("Percentages", 8, "basic", 3, reply_fn=fake_reply)
    assert len(questions) == 3
    assert scripted == []          # exactly two replies were used


def test_extra_questions_are_cut_off():
    reply = json.dumps({"mock_test": load_samples()})     # 5 questions
    questions = generate_checked_questions("Percentages", 8, "basic", 2,
                                           reply_fn=lambda *args, **kwargs: reply)
    assert len(questions) == 2


def test_gives_up_after_max_attempts():
    message_counts = []

    def fake_reply(messages, system_prompt, max_tokens):
        message_counts.append(len(messages))
        return "this is not JSON"

    with pytest.raises(ValueError):
        generate_checked_questions("Percentages", 8, "basic", 3, reply_fn=fake_reply)

    # Each retry shows Claude its broken reply and the feedback: 1, 3, 5 messages
    assert message_counts == [1 + 2 * attempt for attempt in range(MAX_ATTEMPTS)]
