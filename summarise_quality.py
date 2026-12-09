"""Summarise the tutor's hand-check of generated questions (Milestone 9).

Reads notes/quality_check.csv (one row per checked question) and prints how often
the answer or the explanation was wrong, broken down by difficulty, year level and
type of problem. Run: python summarise_quality.py
"""
import csv
from collections import Counter
from pathlib import Path

QUALITY_FILE = Path(__file__).resolve().parent / "notes" / "quality_check.csv"


# ---------- Logic: counts things, never prints (easy to test) ----------

def load_checks(path=QUALITY_FILE):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def percent(part, whole):
    # 2 of 30 -> 6.7. Avoids dividing by zero when nothing has been checked yet.
    if whole == 0:
        return 0.0
    return round(100 * part / whole, 1)


def summarise(rows):
    total = len(rows)
    wrong_answers = [row for row in rows if row["answer_correct"] != "yes"]
    bad_explanations = [row for row in rows if row["explanation_ok"] != "yes"]

    # For each group: (problems, checked), e.g. by_difficulty["advanced"] = (3, 30)
    def by(field):
        checked = Counter(row[field] for row in rows)
        problems = Counter(row[field] for row in rows if row["problem_type"] != "none")
        return {group: (problems[group], checked[group]) for group in checked}

    return {
        "total": total,
        "wrong_answers": len(wrong_answers),
        "wrong_answer_rate": percent(len(wrong_answers), total),
        "bad_explanations": len(bad_explanations),
        "bad_explanation_rate": percent(len(bad_explanations), total),
        "by_difficulty": by("difficulty"),
        "by_year": by("year_level"),
        "by_problem_type": Counter(row["problem_type"] for row in rows if row["problem_type"] != "none"),
    }


# ---------- Output ----------

def print_summary(summary):
    print(f"Questions checked:    {summary['total']}")
    print(f"Answer wrong:         {summary['wrong_answers']} ({summary['wrong_answer_rate']}%)")
    print(f"Explanation problem:  {summary['bad_explanations']} ({summary['bad_explanation_rate']}%)")

    print("\nQuestions with a problem, by difficulty:")
    for difficulty in ["basic", "moderate", "advanced", "challenging"]:
        if difficulty in summary["by_difficulty"]:
            problems, checked = summary["by_difficulty"][difficulty]
            print(f"  {difficulty:<12} {problems}/{checked}")

    print("\nBy year level:")
    for year in sorted(summary["by_year"], key=int):
        problems, checked = summary["by_year"][year]
        print(f"  Year {year:<3} {problems}/{checked}")

    print("\nBy type of problem:")
    for problem, count in summary["by_problem_type"].most_common():
        print(f"  {problem:<20} {count}")


if __name__ == "__main__":
    print_summary(summarise(load_checks()))
