"""Student quiz app. Run with:  streamlit run app.py

Students only sit quizzes you've generated and marked "checked": true in quizzes/.
No AI calls happen here, and only the student code identifies a student.
"""
import json
import re
from pathlib import Path

import streamlit as st

from dashboard import show_dashboard, passcode_ok, stored_passcode, NO_PASSCODE_MESSAGE
from questions import check_question, OPTION_LETTERS
from scores import build_record, save_score

st.set_page_config(page_title="Maths Practice", page_icon="➗", layout="centered")

QUIZZES_FOLDER = Path(__file__).resolve().parent / "quizzes"
STUDENT_CODE_PATTERN = r"^S\d{2}$"      # S plus two digits, e.g. S01

PRACTICE = "Practice"
EXAM = "Exam"
MODE_HELP = {
    PRACTICE: "See if each answer is right straight away, with hints and worked solutions.",
    EXAM: "Answer every question first, then see your score and the solutions at the end.",
}


# ---------- Loading quizzes (logic only) ----------

def list_checked_quizzes():
    # Returns {display name: quiz} for every quiz that's checked and still valid
    quizzes = {}
    for path in sorted(QUIZZES_FOLDER.glob("*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                quiz = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue
        questions = quiz.get("mock_test", [])
        if quiz.get("checked") is not True or len(questions) == 0:
            continue
        if any(check_question(question) for question in questions):
            continue                      # a hand edit broke a question: don't offer it
        name = f"{quiz['topic']} (Year {quiz['year_level']}, {quiz['difficulty']}, {len(questions)} questions)"
        quizzes[name] = quiz
    return quizzes


def md(text):
    # Streamlit reads $...$ as maths formatting, so "$60 ... $48" would garble: show $ as-is
    return str(text).replace("$", "\\$")


def option_label(position, option):
    return f"{OPTION_LETTERS[position]})  {md(option)}"


# ---------- Session state: what Streamlit remembers between clicks ----------

def reset():
    # login -> start -> question -> results (students), or login -> dashboard (tutor)
    st.session_state.screen = "login"
    st.session_state.quiz = None
    st.session_state.mode = PRACTICE
    st.session_state.student_code = ""
    st.session_state.index = 0            # which question we're on
    st.session_state.hints_used = 0       # hints shown for the current question
    st.session_state.submitted = False    # practice: has the current answer been checked?
    st.session_state.results = []
    st.session_state.finished = True
    st.session_state.saved = False


if "screen" not in st.session_state:
    reset()


def current_question():
    return st.session_state.quiz["mock_test"][st.session_state.index]


# ---------- Button actions ----------

def student_login(code):
    st.session_state.student_code = code
    st.session_state.screen = "start"


def another_quiz():
    # Back to choosing a quiz, still signed in as the same student
    code = st.session_state.student_code
    reset()
    student_login(code)


def start_quiz(code, quiz, mode):
    st.session_state.student_code = code
    st.session_state.quiz = quiz
    st.session_state.mode = mode
    st.session_state.screen = "question"


def show_hint():
    st.session_state.hints_used += 1


def record_answer(letter):
    question = current_question()
    st.session_state.results.append({
        "number": st.session_state.index + 1,
        "topic": question["topic"],
        "difficulty": question["difficulty"],
        "answer": letter,
        "correct": letter == question["correct_option"],
        "hints_used": st.session_state.hints_used,
    })


def submit_practice(letter):
    record_answer(letter)
    st.session_state.submitted = True


def next_question():
    st.session_state.index += 1
    st.session_state.hints_used = 0
    st.session_state.submitted = False
    if st.session_state.index >= len(st.session_state.quiz["mock_test"]):
        st.session_state.screen = "results"


def submit_exam(letter):
    record_answer(letter)
    next_question()


def end_early():
    st.session_state.finished = False
    st.session_state.screen = "results"


def save_once():
    # Streamlit reruns the page on every click, so guard against saving twice
    if st.session_state.saved or len(st.session_state.results) == 0:
        return
    quiz = st.session_state.quiz
    record = build_record(st.session_state.student_code, quiz["topic"], quiz["year_level"],
                          quiz["difficulty"], quiz["mock_test"], st.session_state.results,
                          st.session_state.finished, st.session_state.mode.lower())
    save_score(record)
    st.session_state.saved = True


# ---------- Screens ----------

def show_solution(question):
    for number, method in enumerate(question["solutions"], start=1):
        if len(question["solutions"]) > 1:
            st.markdown(f"**Method {number}**")
        st.markdown("\n".join(f"{step_number}. {md(step)}" for step_number, step in enumerate(method, start=1)))


def login_screen():
    # One front page: students enter their code, the tutor enters the passcode
    st.title("Maths Practice")
    student_tab, tutor_tab = st.tabs(["Student", "Tutor"])

    with student_tab:
        code = st.text_input("Your student code", placeholder="e.g. S01").strip().upper()
        code_ok = re.search(STUDENT_CODE_PATTERN, code) is not None
        if code and not code_ok:
            st.warning("Your code is S followed by two digits, e.g. S01.")
        st.button("Continue", type="primary", disabled=not code_ok,
                  on_click=student_login, args=(code,))

    with tutor_tab:
        if not stored_passcode():
            st.info(NO_PASSCODE_MESSAGE)
            return
        typed = st.text_input("Tutor passcode", type="password")
        if st.button("Log in"):
            if passcode_ok(typed):
                st.session_state.screen = "dashboard"
                st.rerun()
            st.error("That passcode isn't right.")


def start_screen():
    st.title("Maths Practice")
    code = st.session_state.student_code
    st.caption(f"Signed in as {code}")
    st.button(f"Not {code}? Switch", on_click=reset)
    quizzes = list_checked_quizzes()
    if not quizzes:
        st.info("No quizzes are ready yet. Ask your tutor to set one up.")
        return

    quiz_name = st.selectbox("Quiz", list(quizzes))
    mode = st.radio("Mode", [PRACTICE, EXAM], captions=[MODE_HELP[PRACTICE], MODE_HELP[EXAM]])
    st.button("Start", type="primary", on_click=start_quiz, args=(code, quizzes[quiz_name], mode))


def dashboard_screen():
    # Only reachable through the Tutor tab's passcode check
    st.set_page_config(page_title="Tutor dashboard", page_icon="📊", layout="wide")
    st.button("Log out", on_click=reset)
    show_dashboard()


def question_screen():
    quiz = st.session_state.quiz
    total = len(quiz["mock_test"])
    number = st.session_state.index + 1
    question = current_question()
    practice = st.session_state.mode == PRACTICE

    st.caption(f"{quiz['topic']} · {st.session_state.mode} · {st.session_state.student_code}")
    st.progress(st.session_state.index / total, text=f"Question {number} of {total}")
    st.subheader(md(question["question"]))

    labels = [option_label(position, option) for position, option in enumerate(question["options"])]
    choice = st.radio("Choose an answer", labels, index=None, key=f"choice_{number}",
                      disabled=st.session_state.submitted, label_visibility="collapsed")
    letter = OPTION_LETTERS[labels.index(choice)] if choice else None

    if practice:
        steps = question["solutions"][0]
        for step in steps[:st.session_state.hints_used]:
            st.info(f"Hint: {md(step)}")

        if not st.session_state.submitted:
            left, right = st.columns(2)
            left.button("Check answer", type="primary", disabled=letter is None,
                        on_click=submit_practice, args=(letter,), use_container_width=True)
            right.button("Hint", disabled=st.session_state.hints_used >= len(steps),
                         on_click=show_hint, use_container_width=True)
        else:
            result = st.session_state.results[-1]
            if result["correct"]:
                st.success("Correct!")
            else:
                correct = question["correct_option"]
                position = OPTION_LETTERS.index(correct)
                st.error(f"Not quite. The answer is {option_label(position, question['options'][position])}")
                reason = question["wrong_option_reasons"][OPTION_LETTERS.index(result["answer"])]
                if reason:
                    st.markdown(f"**Why that answer is tempting:** {md(reason)}")
                st.markdown("**Worked solution**")
                show_solution(question)
            st.button("Next question" if number < total else "See results", type="primary",
                      on_click=next_question)
    else:
        st.button("Next question" if number < total else "Finish exam", type="primary",
                  disabled=letter is None, on_click=submit_exam, args=(letter,))

    st.divider()
    st.button("End quiz early", on_click=end_early)


def results_screen():
    save_once()
    quiz = st.session_state.quiz
    results = st.session_state.results
    st.title("Results")

    if not results:
        st.info("You ended the quiz before answering any questions, so nothing was saved.")
    else:
        score = sum(1 for result in results if result["correct"])
        if not st.session_state.finished:
            st.warning(f"Quiz ended early: you answered {len(results)} of {len(quiz['mock_test'])} questions.")
        st.metric("Score", f"{score} / {len(results)}")

        for result in results:
            question = quiz["mock_test"][result["number"] - 1]
            mark = "✅" if result["correct"] else "❌"
            with st.expander(f"{mark}  Question {result['number']}: {md(question['question'])}",
                             expanded=not result["correct"] and st.session_state.mode == EXAM):
                position = OPTION_LETTERS.index(result["answer"])
                st.markdown(f"**Your answer:** {option_label(position, question['options'][position])}")
                if not result["correct"]:
                    correct = OPTION_LETTERS.index(question["correct_option"])
                    st.markdown(f"**Correct answer:** {option_label(correct, question['options'][correct])}")
                    reason = question["wrong_option_reasons"][position]
                    if reason:
                        st.markdown(f"**Why that answer is tempting:** {md(reason)}")
                st.markdown("**Worked solution**")
                show_solution(question)
        st.caption("Your results have been saved.")

    st.button("Start another quiz", type="primary", on_click=another_quiz)


def scroll_to_top():
    # Streamlit keeps the scroll position between pages, so a new question or the
    # results could open part-way down (hiding Questions 1-2 on the results page).
    # This invisible snippet jumps back to the top. The page and question number in
    # it make it re-run only when those change, not when an answer is checked.
    # Only fixed text goes in here (never anything typed by a student or written by
    # the AI), which is what st.iframe needs to be safe.
    where = f"{st.session_state.screen}-{st.session_state.index}"
    st.iframe(
        f"<script>/* {where} */"
        "window.parent.document.querySelectorAll('[data-testid=stMain], section')"
        ".forEach(e => e.scrollTo(0, 0));"
        "window.parent.scrollTo(0, 0);</script>",
        height="content",
    )


{"login": login_screen, "start": start_screen, "question": question_screen,
 "results": results_screen, "dashboard": dashboard_screen}[st.session_state.screen]()
scroll_to_top()