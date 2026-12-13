import json
from datetime import datetime
from pathlib import Path

# Kept next to this file, and listed in .gitignore: it holds pilot students' results
SCORES_FILE = Path(__file__).resolve().parent / "scores.json"


def load_scores(path=SCORES_FILE):
    # Same pattern as load_history: no file yet, or a broken file, means no scores yet
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []


def save_score(record, path=SCORES_FILE):
    # Load every past quiz, add this one to the end, save them all back
    scores = load_scores(path)
    scores.append(record)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=2, ensure_ascii=False)


def build_record(student_code, topic, year_level, difficulty, questions, results, finished=True,
                 mode="practice"):
    # One record per quiz. Only the student code identifies the student: never a name.
    question_records = []
    for question, result in zip(questions, results):
        question_records.append({
            "number": result["number"],
            "id": question.get("id"),
            "question": question["question"],
            "topic": question["topic"],
            "difficulty": question["difficulty"],
            "answer": result["answer"],
            # The chosen option as text too: letters can point elsewhere if a quiz's
            # options are ever reordered, the text can't ("ABCD".index("C") -> 2)
            "answer_text": question["options"]["ABCD".index(result["answer"])],
            "correct_option": question["correct_option"],
            "correct": result["correct"],
            "hints_used": result["hints_used"],
        })

    score = 0
    for result in results:
        if result["correct"]:
            score += 1

    return {
        "student_code": student_code,
        "taken_at": datetime.now().isoformat(timespec="seconds"),
        "topic": topic,
        "year_level": year_level,
        "difficulty": difficulty,
        "mode": mode,                             # "practice" (feedback each question) or "exam"
        "score": score,
        "total": len(results),                    # questions answered
        "questions_in_quiz": len(questions),      # questions asked
        "finished": finished,                     # False if the student stopped early
        "questions": question_records,
    }


if __name__ == "__main__":
    # Quick check in a throwaway file, so the real scores.json is never touched
    test_file = Path(__file__).resolve().parent / "test_scores.json"
    test_file.unlink(missing_ok=True)

    questions = [{"question": "Find 15% of $80.", "topic": "Percentages",
                  "difficulty": "basic", "options": ["$12", "$8", "$15", "$68"],
                  "correct_option": "A"}]
    results = [{"number": 1, "answer": "B", "correct": False, "hints_used": 1}]

    record = build_record("S01", "Percentages", 8, "basic", questions, results)
    save_score(record, test_file)
    save_score(record, test_file)
    print("Records in file:", len(load_scores(test_file)))   # expect 2

    test_file.unlink()                                        # tidy up