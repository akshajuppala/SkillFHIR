#!/usr/bin/env python3
import argparse
import csv
import json
import shutil
from pathlib import Path


def render_template(template: str, replacements: dict[str, str]) -> str:
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    return rendered


def safe_str(value) -> str:
    if value is None:
        return ""
    text = str(value)
    if text.strip().lower() == "nan":
        return ""
    return text


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def load_rows(input_csv: Path) -> list[dict[str, str]]:
    with input_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


def generate_task(task_root: Path, template_dir: Path, row: dict[str, str]) -> Path:
    question_id = safe_str(row.get("question_id"))
    if not question_id:
        raise ValueError("Row missing question_id")

    task_id = f"fhir-qa-{question_id}"
    task_dir = task_root / task_id

    if task_dir.exists():
        shutil.rmtree(task_dir)

    shutil.copytree(template_dir, task_dir)

    replacements = {
        "task_id": task_id,
        "question_id": question_id,
        "question": safe_str(row.get("question")),
        "patient_fhir_id": safe_str(row.get("patient_fhir_id")),
        "assumption": safe_str(row.get("assumption")) or "None",
        "true_answer": safe_str(row.get("true_answer")),
    }

    for rel_path in [
        Path("task.toml"),
        Path("instruction.md"),
        Path("solution/solve.sh"),
    ]:
        p = task_dir / rel_path
        text = p.read_text(encoding="utf-8")
        write_text(p, render_template(text, replacements))

    question_data = {
        "split": safe_str(row.get("split")),
        "question_id": question_id,
        "question": safe_str(row.get("question")),
        "true_answer": safe_str(row.get("true_answer")),
        "assumption": safe_str(row.get("assumption")),
        "patient_fhir_id": safe_str(row.get("patient_fhir_id")),
    }
    write_text(task_dir / "tests/question_data.json", json.dumps(question_data, indent=2) + "\n")

    (task_dir / "solution/solve.sh").chmod(0o755)
    (task_dir / "tests/test.sh").chmod(0o755)

    return task_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Harbor FHIR QA tasks from CSV")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("FHIR-AgentBench/final_dataset/questions_answers_sql_fhir.csv"),
        help="Input CSV containing question_id/question/true_answer",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("fhir-harbor-task/tasks"),
        help="Output directory for generated Harbor tasks",
    )
    parser.add_argument(
        "--template-dir",
        type=Path,
        default=Path("fhir-harbor-task/template"),
        help="Template directory",
    )
    parser.add_argument("--limit", type=int, default=None, help="Max tasks to generate")
    parser.add_argument("--question-id", type=str, default=None, help="Generate only this question_id")
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(f"Input CSV not found: {args.input}")
    if not args.template_dir.exists():
        raise FileNotFoundError(f"Template dir not found: {args.template_dir}")

    rows = load_rows(args.input)
    if args.question_id:
        rows = [r for r in rows if safe_str(r.get("question_id")) == args.question_id]
    if args.limit is not None:
        rows = rows[: args.limit]

    if not rows:
        raise ValueError("No rows selected for generation")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    generated = []
    for row in rows:
        generated.append(generate_task(args.output_dir, args.template_dir, row))

    print(f"Generated {len(generated)} task(s) in {args.output_dir}")
    print("First task:", generated[0])


if __name__ == "__main__":
    main()
