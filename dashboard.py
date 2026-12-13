"""Tutor dashboard. Usually reached from the Tutor tab of the student app
(streamlit run app.py), but it also runs on its own:
    streamlit run dashboard.py --server.port 8502

Needs a passcode in .streamlit/secrets.toml (kept out of git):
    dashboard_passcode = "choose-something"

Reads scores.json only: it never changes it, and makes no AI calls.
"""
import hmac

import pandas as pd
import streamlit as st

from progress import (real_records, student_summary, accuracy_by, hardest_questions,
                      load_quizzes, TEST_CODES)
from scores import load_scores

NO_PASSCODE_MESSAGE = ('No tutor passcode set. Add a line `dashboard_passcode = "..."` to '
                       "`.streamlit/secrets.toml`, then refresh this page.")


# ---------- Passcode ----------

def stored_passcode():
    try:
        return st.secrets.get("dashboard_passcode")
    except Exception:                       # no secrets.toml at all
        return None


def passcode_ok(typed):
    # Used by both this page and the Tutor tab in app.py
    expected = stored_passcode()
    # compare_digest takes the same time whether the first letter or the last is wrong
    return bool(expected) and hmac.compare_digest(typed, expected)


def unlocked():
    # Only used when this file runs on its own
    if st.session_state.get("unlocked"):
        return True
    if not stored_passcode():
        st.error(NO_PASSCODE_MESSAGE)
        return False
    typed = st.text_input("Tutor passcode", type="password")
    if typed:
        if passcode_ok(typed):
            st.session_state.unlocked = True
            st.rerun()
        st.error("That passcode isn't right.")
    return False


# ---------- Page ----------

def show_dashboard():
    st.title("Tutor dashboard")
    test_codes = ", ".join(sorted(TEST_CODES))
    st.caption(f"Results from scores.json on this computer. Test codes ({test_codes}) are left out.")

    records = real_records(load_scores())
    if not records:
        st.info("No pilot results yet. They'll appear here once a student finishes a quiz.")
        return

    # Filters, in one row above everything they change
    left, right = st.columns(2)
    codes = sorted({record["student_code"] for record in records})
    student = left.selectbox("Student", ["All students"] + codes)
    mode = right.radio("Mode", ["All", "Practice", "Exam"], horizontal=True)
    if student != "All students":
        records = [record for record in records if record["student_code"] == student]
    if mode != "All":
        records = [record for record in records if record["mode"] == mode.lower()]
    if not records:
        st.info("No quizzes match these filters.")
        return

    # Headline numbers
    answers = sum(len(record["questions"]) for record in records)
    correct = sum(record["score"] for record in records)
    tiles = st.columns(4)
    tiles[0].metric("Students", len({record["student_code"] for record in records}))
    tiles[1].metric("Quizzes taken", len(records))
    tiles[2].metric("Questions answered", answers)
    tiles[3].metric("% correct", f"{round(100 * correct / answers)}%")

    st.subheader("Students")
    st.dataframe(pd.DataFrame(student_summary(records)), hide_index=True)

    # One single-colour bar chart per breakdown, with the exact numbers underneath
    by_topic, by_difficulty = st.columns(2)
    for column, field, title in [(by_topic, "topic", "% correct by topic"),
                                 (by_difficulty, "difficulty", "% correct by difficulty")]:
        table = pd.DataFrame(accuracy_by(records, field))
        column.subheader(title)
        column.bar_chart(table, x=field, y="% correct", horizontal=True, sort=False,
                         x_label="", y_label="% correct")
        column.dataframe(table, hide_index=True)

    st.subheader("Questions answered wrong most often")
    st.caption("What to reteach: the wrong answer chosen most often, and the mistake that leads to it.")
    hardest = hardest_questions(records, load_quizzes())
    if hardest:
        st.dataframe(pd.DataFrame(hardest), hide_index=True)
    else:
        st.write("Every question has been answered correctly so far.")


# Streamlit runs a script as "__main__", so this only happens with
# `streamlit run dashboard.py`, not when app.py imports show_dashboard
if __name__ == "__main__":
    st.set_page_config(page_title="Tutor dashboard", page_icon="📊", layout="wide")
    if unlocked():
        show_dashboard()
