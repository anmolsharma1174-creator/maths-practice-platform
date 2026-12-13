"""The front page: Student and Tutor logins (Streamlit's test runner, no browser).

No test here finishes a quiz with answers, so nothing is saved to scores.json,
and the app makes no AI calls.
"""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent / "app.py")


def open_app(passcode="test-passcode"):
    # Always set the passcode here: the test runner would otherwise read your real
    # .streamlit/secrets.toml. An empty passcode counts as "not set".
    at = AppTest.from_file(APP, default_timeout=30)
    at.secrets["dashboard_passcode"] = passcode
    return at.run()


def button(at, label):
    return next(b for b in at.button if b.label == label)


def test_front_page_has_student_and_tutor_tabs():
    at = open_app()
    assert at.session_state.screen == "login"
    assert [tab.label for tab in at.tabs] == ["Student", "Tutor"]


def test_student_needs_a_valid_code():
    at = open_app()
    at.text_input[0].input("hello").run()
    assert button(at, "Continue").disabled
    assert "S followed by two digits" in at.warning[0].value

    at.text_input[0].input("s07").run()          # lower case is fine
    button(at, "Continue").click().run()
    assert at.session_state.screen == "start"
    assert at.session_state.student_code == "S07"


def test_student_can_switch_back_to_the_front_page():
    at = open_app()
    at.text_input[0].input("S07").run()
    button(at, "Continue").click().run()
    button(at, "Not S07? Switch").click().run()
    assert at.session_state.screen == "login"
    assert at.session_state.student_code == ""


def test_start_another_quiz_keeps_the_student_signed_in():
    at = open_app()
    at.text_input[0].input("S07").run()
    button(at, "Continue").click().run()
    button(at, "Start").click().run()
    button(at, "End quiz early").click().run()    # no answers, so nothing is saved
    button(at, "Start another quiz").click().run()
    assert at.session_state.screen == "start"
    assert at.session_state.student_code == "S07"


def test_wrong_tutor_passcode_is_refused():
    at = open_app()
    at.text_input[1].input("guess").run()
    button(at, "Log in").click().run()
    assert at.session_state.screen == "login"
    assert at.error[0].value == "That passcode isn't right."


def test_right_tutor_passcode_opens_the_dashboard_and_log_out_closes_it():
    at = open_app()
    at.text_input[1].input("test-passcode").run()
    button(at, "Log in").click().run()
    assert not at.exception
    assert at.session_state.screen == "dashboard"
    assert at.title[0].value == "Tutor dashboard"

    button(at, "Log out").click().run()
    assert at.session_state.screen == "login"


def test_no_passcode_set_means_no_tutor_login():
    at = open_app(passcode="")
    assert "No tutor passcode set" in at.info[0].value
    assert not any(b.label == "Log in" for b in at.button)
