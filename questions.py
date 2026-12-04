import json
from pathlib import Path
from llm import get_reply


SYSTEM_PROMPT = "You write maths quiz questions as JSON."

DIFFICULTIES = ["basic", "moderate", "advanced", "challenging"]

QUESTION_TYPES = ["calculation", "equation", "word_problem", "geometry", "statement"]

EXAMPLES_FILE = Path(__file__).resolve().parent / "examples" / "sample_questions.json"


def load_example():
    with open(EXAMPLES_FILE) as f:
        mock_questions = json.load(f)
    first_question = mock_questions["mock_test"] [0]
    return json.dumps(first_question, indent=2, ensure_ascii=False)


def build_prompt(topic, year_level, difficulty, n):
    difficulties = ", ".join(DIFFICULTIES)        # "basic, moderate, advanced, challenging"
    question_types = ", ".join(QUESTION_TYPES)    # "calculation, equation, word_problem, ..."
    example = load_example()                      # the first sample question, as JSON text

    prompt = f"""You are an expert NSW high-school maths teacher who writes high-quality multiple-choice questions with clear worked solutions. Where a question can be solved more than one way, show each method.

TASK
Write {n} multiple-choice questions on {topic} for Year {year_level} students at {difficulty} difficulty.

FORMAT
Reply with a JSON object with one key, "mock_test", whose value is an array of question objects.
Each question object has exactly these fields: question_type, topic, year_level, difficulty, question, options, correct_option, answer_value, wrong_option_reasons, solutions. Do not include an id field.
- options: an array of exactly four answer texts, without letters or labels.
- correct_option: the letter of the correct option: "A", "B", "C" or "D" (A is the first option).
- year_level: a number, not text.
- answer_value: the correct answer as a number (for example 12 or 0.75), or null for statement questions.
- wrong_option_reasons: an array of four items lined up with options: null for the correct option, and for each wrong option, the student mistake that leads to it.
- solutions: an array of methods. Each method is an array of short steps, in order. Early steps should guide the student without giving the answer away; only the last step states the answer.

ALLOWED VALUES (use only these, spelled exactly)
- difficulty: {difficulties}
- question_type: {question_types}
If a question fits two types, choose by how it is asked: a real-world story is word_problem.

EXAMPLE OF ONE QUESTION IN THE CORRECT FORMAT
{example}

QUALITY RULES
- Exactly one option is correct. Work out every answer carefully and check it before writing.
- Wrong options must come from real, common student mistakes, not random numbers.
- The four options must all be different.
- Use Australian spelling, NSW syllabus wording, dollars and metric units.
- Pitch the maths and the wording at Year {year_level}.

OUTPUT
Reply with only the JSON object: no introduction, no explanation, no code fences."""

    return prompt

def generate_questions(topic, year_level, difficulty, n):
    prompt = build_prompt(topic, year_level, difficulty, n)
    messages = [{"role": "user", "content": prompt}]
    reply = get_reply(messages, system_prompt=SYSTEM_PROMPT, max_tokens=4000)
    return reply

reply = generate_questions("Percentages", 8, "basic", 3)
print(reply)

data = json.loads(reply)
print(len(data["mock_test"]))