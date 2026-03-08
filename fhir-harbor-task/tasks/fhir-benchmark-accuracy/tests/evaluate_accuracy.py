# /// script
# dependencies = [
#   "litellm>=1.75.8",
# ]
# ///

import ast
import json
import os
from pathlib import Path

import litellm

litellm.suppress_debug_info = True
litellm.drop_params = True


def parse_true_answer(raw: str) -> str:
    value = (raw or "").strip()
    if not value:
        return ""
    try:
        parsed = ast.literal_eval(value)
    except Exception:
        return value

    if isinstance(parsed, list) and parsed:
        first = parsed[0]
        if isinstance(first, list) and first:
            return str(first[0]).strip()
        return str(first).strip()
    return str(parsed).strip()


def llm_correct(question: str, true_answer: str, model_answer: str, model: str) -> int:
    prompt = f"""
You are evaluating answer correctness for a clinical QA benchmark.

Question: {question}
True answer: {true_answer}
Model answer: {model_answer}

Rules:
- Return 1 if the model answer is semantically correct.
- Return 0 otherwise.
- Ignore wording/style differences.
- Ignore units when the numeric value matches.
- Return only a single token: 0 or 1.
""".strip()

    while True:
        resp = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        content = resp.choices[0].message.content.strip().strip("'").strip('"')
        if content in {"0", "1"}:
            return int(content)


def exact_correct(true_answer: str, model_answer: str) -> int:
    t = (true_answer or "").strip().lower()
    a = (model_answer or "").strip().lower()
    if not t or not a:
        return 0
    return 1 if t in a else 0


def main() -> None:
    answers_path = Path("/logs/agent/answers.json")
    reward_path = Path("/logs/verifier/reward.json")
    reward_txt_path = Path("/logs/verifier/reward.txt")
    eval_out_path = Path("/logs/verifier/eval_results.json")

    mode = os.getenv("EVAL_MODE", "llm").strip().lower()
    judge_model = os.getenv("JUDGE_MODEL", "anthropic/claude-sonnet-4-20250514").strip()

    if not answers_path.exists():
        result = {
            "reward": 0.0,
            "accuracy": 0.0,
            "correct_answers": 0,
            "total_questions": 0,
            "mode": mode,
            "error": "missing /logs/agent/answers.json",
        }
        reward_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        reward_txt_path.write_text("0.0\n", encoding="utf-8")
        print(result["error"])
        return

    rows = json.loads(answers_path.read_text(encoding="utf-8"))

    evaluated = []
    correct = 0
    total = 0

    for row in rows:
        question = str(row.get("question", ""))
        answer = str(row.get("agent_answer", "") or "")
        true = parse_true_answer(str(row.get("true_answer", "") or ""))
        error = row.get("error")

        if error:
            label = 0
        else:
            if mode == "exact":
                label = exact_correct(true, answer)
            else:
                label = llm_correct(question, true, answer, judge_model)

        total += 1
        correct += label
        row_out = dict(row)
        row_out["answer_correctness"] = label
        evaluated.append(row_out)

    accuracy = (correct / total) if total else 0.0

    eval_out_path.write_text(json.dumps(evaluated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    reward = {
        "reward": accuracy,
        "accuracy": accuracy,
        "correct_answers": correct,
        "total_questions": total,
        "mode": mode,
        "judge_model": judge_model if mode == "llm" else None,
        "answers_path": str(answers_path),
        "evaluation_path": str(eval_out_path),
    }
    reward_path.write_text(json.dumps(reward, indent=2) + "\n", encoding="utf-8")
    reward_txt_path.write_text(f"{accuracy:.6f}\n", encoding="utf-8")

    print(f"Evaluated {total} questions")
    print(f"Accuracy: {accuracy:.4f} ({correct}/{total})")


if __name__ == "__main__":
    main()
