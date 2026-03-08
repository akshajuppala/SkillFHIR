# /// script
# dependencies = [
#   "litellm>=1.75.8",
# ]
# ///

import ast
import json
import os
import re
from pathlib import Path
from typing import Any

import litellm


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _first_existing(paths: list[Path]) -> Path | None:
    for p in paths:
        if p.exists() and p.is_file() and p.stat().st_size > 0:
            return p
    return None


def _read_agent_output() -> str:
    candidates = [
        Path("/logs/agent/answer.txt"),
        Path("/logs/agent/oracle.txt"),
        Path("/logs/agent/gemini-cli.txt"),
        Path("/logs/agent/codex.txt"),
        Path("/logs/agent/claude-code.txt"),
        Path("/logs/agent/output.txt"),
    ]
    hit = _first_existing(candidates)
    if hit:
        return hit.read_text(encoding="utf-8", errors="ignore").strip()

    logs_dir = Path("/logs/agent")
    if logs_dir.exists():
        txt_files = sorted(logs_dir.rglob("*.txt"))
        chunks: list[str] = []
        for file_path in txt_files[:10]:
            text = file_path.read_text(encoding="utf-8", errors="ignore").strip()
            if text:
                chunks.append(text)
        if chunks:
            return "\n\n".join(chunks)

    return ""


def _parse_true_answer(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""

    try:
        value = ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return s

    if isinstance(value, list) and value:
        first = value[0]
        if isinstance(first, list) and first:
            return str(first[0]).strip()
        return str(first).strip()

    return str(value).strip()


def _normalize_text(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s


def _try_numeric(s: str) -> float | None:
    try:
        return float(str(s).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _exact_match_score(true_answer: str, agent_answer: str) -> float:
    t = _normalize_text(true_answer)
    a = _normalize_text(agent_answer)

    if not t:
        return 0.0
    if t in a:
        return 1.0

    t_num = _try_numeric(t)
    if t_num is not None:
        nums = [float(m) for m in re.findall(r"[-+]?\d*\.?\d+", a)]
        for n in nums:
            if abs(n - t_num) < 1e-6:
                return 1.0

    yes_tokens = {"1", "true", "yes"}
    no_tokens = {"0", "false", "no"}
    if t in yes_tokens and any(tok in a for tok in ("yes", "true", "1")):
        return 1.0
    if t in no_tokens and any(tok in a for tok in ("no", "false", "0")):
        return 1.0

    return 0.0


def _llm_match_score(question: str, true_answer: str, agent_answer: str, model: str) -> float:
    prompt = f"""
You are grading whether a model answer is semantically correct.

Question: {question}
Ground truth answer: {true_answer}
Model answer: {agent_answer}

Return only 1 if correct, or 0 if incorrect.
Be lenient to wording differences. Focus on semantic equivalence.
""".strip()

    response = litellm.completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    content = response.choices[0].message.content.strip()
    token = content.strip().split()[0] if content else "0"
    return 1.0 if token == "1" else 0.0


def main() -> None:
    qd = _read_json(Path("/tests/question_data.json"))
    question = str(qd.get("question", "")).strip()
    true_raw = str(qd.get("true_answer", "")).strip()
    true_answer = _parse_true_answer(true_raw)
    agent_answer = _read_agent_output()

    mode = os.getenv("EVAL_MODE", "llm").strip().lower()
    model = os.getenv("EVAL_MODEL", "anthropic/claude-sonnet-4-20250514").strip()

    if not agent_answer:
        score = 0.0
        reason = "empty agent output"
    elif mode == "exact":
        score = _exact_match_score(true_answer, agent_answer)
        reason = "exact"
    else:
        score = _llm_match_score(question, true_answer, agent_answer, model)
        reason = f"llm:{model}"

    verifier_dir = Path("/logs/verifier")
    verifier_dir.mkdir(parents=True, exist_ok=True)

    (verifier_dir / "reward.txt").write_text(f"{score:.1f}\n", encoding="utf-8")
    (verifier_dir / "reward.json").write_text(
        json.dumps(
            {
                "reward": score,
                "mode": mode,
                "reason": reason,
                "question_id": qd.get("question_id"),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"mode={mode} score={score:.1f} reason={reason}")


if __name__ == "__main__":
    main()
