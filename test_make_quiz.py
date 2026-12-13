import copy
import json
from collections import Counter
from pathlib import Path

import pytest

import make_quiz
from make_quiz import shuffle_options, add_ids, make_file_name, letter_warnings, answer_warnings
from questions import EXAMPLES_FILE, OPTION_LETTERS


def load_samples():
    with open(EXAMPLES_FILE, encoding="utf-8") as f:
        return json.load(f)["mock_test"]


def correct_text(question):
    return question["options"][OPTION_LETTERS.index(question["correct_option"])]


def test_shuffle_keeps_the_right_answer():
    before = load_samples()
    after = shuffle_options(copy.deepcopy(before))
    for old, new in zip(before, after):
        assert correct_text(new) == correct_text(old)
        assert sorted(new["options"]) == sorted(old["options"])


def test_shuffle_keeps_each_option_with_its_reason():
    before = load_samples()
    after = shuffle_options(copy.deepcopy(before))
    for old, new in zip(before, after):
        old_pairs = dict(zip(old["options"], old["wrong_option_reasons"]))
        new_pairs = dict(zip(new["options"], new["wrong_option_reasons"]))
        assert new_pairs == old_pairs
        # The reason is still null exactly at the correct option
        assert new["wrong_option_reasons"][OPTION_LETTERS.index(new["correct_option"])] is None


def test_shuffle_spreads_answers_evenly():
    questions = load_samples() + load_samples()[:3]          # 8 questions
    letters = Counter(q["correct_option"] for q in shuffle_options(copy.deepcopy(questions)))
    assert letters == {"A": 2, "B": 2, "C": 2, "D": 2}


def test_add_ids():
    questions = add_ids([{}, {}, {}])
    assert [q["id"] for q in questions] == ["q-001", "q-002", "q-003"]


def test_file_name_never_overwrites(tmp_path, monkeypatch):
    monkeypatch.setattr(make_quiz, "QUIZZES_FOLDER", tmp_path)

    first = make_file_name("Pythagoras' Theorem", 8, "basic")
    assert first.name == "pythagoras_theorem_y8_basic.json"

    first.write_text("{}")
    second = make_file_name("Pythagoras' Theorem", 8, "basic")
    assert second.name == "pythagoras_theorem_y8_basic_2.json"


def test_letter_warnings_flag_option_letters():
    question = {"wrong_option_reasons": [None, "Chose option B by mistake", "Fine", "Fine"],
                "solutions": [["So the answer is C) 12."]]}
    assert len(letter_warnings(question)) == 2


@pytest.mark.parametrize("text", [
    "Test the first option: 5² + 6² = 61.",
    "So this relation is not a function, and the answer is the second set.",
    "The last choice is too big.",
])
def test_letter_warnings_flag_position_words(text):
    question = {"wrong_option_reasons": [None, "Fine", "Fine", "Fine"], "solutions": [[text]]}
    assert letter_warnings(question) == [text]


def test_no_warnings_for_ordinary_text():
    question = load_samples()[0]
    assert letter_warnings(question) == []


def test_extra_answer_is_not_always_a():
    # 5 questions: every letter once, one letter twice, and that letter varies
    doubled = set()
    for _ in range(200):
        letters = Counter(q["correct_option"] for q in shuffle_options(copy.deepcopy(load_samples())))
        assert sorted(letters.values()) == [1, 1, 1, 2]
        doubled.add(letters.most_common(1)[0][0])
    assert doubled == {"A", "B", "C", "D"}


def question_with_last_steps(*last_steps):
    return {"options": ["x = 6", "x = 13", "x = 26", "x = 12"], "correct_option": "A",
            "answer_value": 6, "solutions": [["Subtract 7.", step] for step in last_steps]}


def test_answer_warnings_flag_a_method_that_stops_short():
    question = question_with_last_steps("12 ÷ 2 = 6, so x = 6.", "Divide both sides by 2 to find x.")
    assert answer_warnings(question) == [2]


def test_answer_warnings_accept_the_number_or_the_option_text():
    assert answer_warnings(question_with_last_steps("So x = 6.", "The answer is 6.")) == []
    # 6 inside 2.6 or 16 doesn't count as stating the answer
    assert answer_warnings(question_with_last_steps("Multiply by 2.6 and 16.")) == [1]


def test_answer_warnings_handle_minus_signs_and_fractions():
    question = {"options": ["−11/8", "11/8", "−11/4", "11/4"], "correct_option": "A",
                "answer_value": -1.375, "solutions": [["8k = −11, so k = −11/8."]]}
    assert answer_warnings(question) == []


def test_answer_warnings_skip_statement_questions():
    question = {**question_with_last_steps("Divide by 2."), "answer_value": None}
    assert answer_warnings(question) == []


def test_every_quiz_states_its_answers():
    for path in (Path(__file__).resolve().parent / "quizzes").glob("*.json"):
        for question in json.load(open(path, encoding="utf-8"))["mock_test"]:
            assert answer_warnings(question) == [], f"{path.name} {question['id']}"
