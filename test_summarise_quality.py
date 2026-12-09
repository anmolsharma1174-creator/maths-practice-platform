from summarise_quality import summarise, percent, load_checks


def row(difficulty="basic", year="7", answer="yes", explanation="yes", problem="none"):
    return {"difficulty": difficulty, "year_level": year, "answer_correct": answer,
            "explanation_ok": explanation, "problem_type": problem}


def test_percent():
    assert percent(2, 30) == 6.7
    assert percent(0, 0) == 0.0       # nothing checked yet: no crash


def test_counts_wrong_answers_and_explanations():
    rows = [row(), row(answer="no", explanation="no", problem="wrong_answer"),
            row(explanation="no", problem="wrong_reason"), row()]
    summary = summarise(rows)
    assert summary["total"] == 4
    assert summary["wrong_answers"] == 1 and summary["wrong_answer_rate"] == 25.0
    assert summary["bad_explanations"] == 2 and summary["bad_explanation_rate"] == 50.0


def test_groups_by_difficulty_year_and_problem():
    rows = [row("basic", "7"), row("advanced", "12", explanation="no", problem="wrong_reason"),
            row("advanced", "12", explanation="no", problem="wrong_reason"), row("advanced", "11")]
    summary = summarise(rows)
    assert summary["by_difficulty"] == {"basic": (0, 1), "advanced": (2, 3)}
    assert summary["by_year"] == {"7": (0, 1), "12": (2, 2), "11": (0, 1)}
    assert summary["by_problem_type"] == {"wrong_reason": 2}


def test_reads_a_csv(tmp_path):
    path = tmp_path / "checks.csv"
    path.write_text("difficulty,year_level,answer_correct,explanation_ok,problem_type\n"
                    "basic,7,yes,yes,none\n")
    assert load_checks(path) == [row()]
