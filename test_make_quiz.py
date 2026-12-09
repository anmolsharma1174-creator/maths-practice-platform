import copy
import json
from collections import Counter

import pytest

import make_quiz
from make_quiz import shuffle_options, add_ids, make_file_name, letter_warnings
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
