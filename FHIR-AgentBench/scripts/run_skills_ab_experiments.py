#!/usr/bin/env python3
"""
Run paired A/B experiments for answer generation with and without SKILLS.md.

For each run:
1) Generate answers without skills
2) Generate answers with skills
3) Evaluate both outputs with evaluation_metrics.py
4) Append run metadata to a manifest
"""

import argparse
import csv
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd, cwd):
    print(f"\n[CMD] {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def load_eval_accuracy(eval_json_path: Path) -> float:
    with eval_json_path.open("r", encoding="utf-8") as f:
        rows = json.load(f)
    if not rows:
        return 0.0
    return sum(int(r.get("answer_correctness", 0)) for r in rows) / len(rows)


def append_manifest_csv(manifest_csv: Path, record: dict):
    manifest_csv.parent.mkdir(parents=True, exist_ok=True)
    write_header = not manifest_csv.exists()
    fieldnames = list(record.keys())
    with manifest_csv.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow(record)


def append_manifest_jsonl(manifest_jsonl: Path, record: dict):
    manifest_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with manifest_jsonl.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Run repeated paired A/B (with-skills vs without-skills) experiments."
    )
    parser.add_argument("--model", type=str, default="anthropic/claude-sonnet-4-20250514")
    parser.add_argument("--eval_model", type=str, default="anthropic/claude-sonnet-4-20250514")
    parser.add_argument("--input", type=str, default="final_dataset/questions_answers_sql_fhir.csv")
    parser.add_argument("--skills_file", type=str, default="SKILLS.md")
    parser.add_argument("--num_runs", type=int, default=3)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--random", action="store_true", help="Sample randomly (fixed seed in generator)")
    parser.add_argument("--include_empty", action="store_true")
    parser.add_argument("--save_interval", type=int, default=10)
    parser.add_argument(
        "--max_items_per_type",
        type=int,
        default=20,
        help="Max resources per type included in generation prompt",
    )
    parser.add_argument("--eval_num_processes", type=int, default=-1)
    parser.add_argument("--base_url", type=str, default=None)
    parser.add_argument("--output_root", type=str, default="output/ab_experiments")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    output_root = (repo_root / args.output_root).resolve()
    with_dir = output_root / "with_skills"
    without_dir = output_root / "without_skills"
    eval_dir = output_root / "eval"
    with_dir.mkdir(parents=True, exist_ok=True)
    without_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    started_at = dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    manifest_csv = output_root / "manifest.csv"
    manifest_jsonl = output_root / "manifest.jsonl"

    print("=" * 80)
    print("SKILLS A/B EXPERIMENT RUNNER")
    print("=" * 80)
    print(f"Output root: {output_root}")
    print(f"Runs: {args.num_runs} | Limit: {args.limit} | Random sampling: {args.random}")
    print(f"Model: {args.model} | Eval model: {args.eval_model}")
    print("=" * 80)

    py = sys.executable

    for run_idx in range(1, args.num_runs + 1):
        run_id = f"{started_at}_run{run_idx:02d}"
        model_safe = args.model.replace("/", "_")
        no_file = without_dir / f"{run_id}_without_skills_{model_safe}_results.json"
        yes_file = with_dir / f"{run_id}_with_skills_{model_safe}_results.json"

        # 1) Generate WITHOUT skills
        gen_no_cmd = [
            py, "run_answer_generation.py",
            "--model", args.model,
            "--input", args.input,
            "--output", str(no_file),
            "--limit", str(args.limit),
            "--save_interval", str(args.save_interval),
            "--max_items_per_type", str(args.max_items_per_type),
        ]
        if args.random:
            gen_no_cmd.append("--random")
        if args.include_empty:
            gen_no_cmd.append("--include_empty")
        if args.base_url:
            gen_no_cmd.extend(["--base_url", args.base_url])
        run_cmd(gen_no_cmd, cwd=str(repo_root))

        # 2) Generate WITH skills
        gen_yes_cmd = [
            py, "run_answer_generation.py",
            "--model", args.model,
            "--input", args.input,
            "--output", str(yes_file),
            "--limit", str(args.limit),
            "--save_interval", str(args.save_interval),
            "--max_items_per_type", str(args.max_items_per_type),
            "--use_skills",
            "--skills_file", args.skills_file,
        ]
        if args.random:
            gen_yes_cmd.append("--random")
        if args.include_empty:
            gen_yes_cmd.append("--include_empty")
        if args.base_url:
            gen_yes_cmd.extend(["--base_url", args.base_url])
        run_cmd(gen_yes_cmd, cwd=str(repo_root))

        # 3) Evaluate both
        eval_no_cmd = [
            py, "evaluation_metrics.py",
            "--input", str(no_file),
            "--output_dir", str(eval_dir),
            "--model", args.eval_model,
            "--num_processes", str(args.eval_num_processes),
            "--force",
        ]
        run_cmd(eval_no_cmd, cwd=str(repo_root))

        eval_yes_cmd = [
            py, "evaluation_metrics.py",
            "--input", str(yes_file),
            "--output_dir", str(eval_dir),
            "--model", args.eval_model,
            "--num_processes", str(args.eval_num_processes),
            "--force",
        ]
        run_cmd(eval_yes_cmd, cwd=str(repo_root))

        no_eval_file = eval_dir / f"{no_file.stem}_eval.json"
        yes_eval_file = eval_dir / f"{yes_file.stem}_eval.json"
        no_acc = load_eval_accuracy(no_eval_file)
        yes_acc = load_eval_accuracy(yes_eval_file)

        record = {
            "run_id": run_id,
            "timestamp": dt.datetime.now().isoformat(),
            "model": args.model,
            "eval_model": args.eval_model,
            "input": args.input,
            "skills_file": args.skills_file,
            "limit": args.limit,
            "random": args.random,
            "include_empty": args.include_empty,
            "without_output": str(no_file),
            "with_output": str(yes_file),
            "without_eval": str(no_eval_file),
            "with_eval": str(yes_eval_file),
            "without_accuracy": round(no_acc, 6),
            "with_accuracy": round(yes_acc, 6),
            "delta_accuracy": round(yes_acc - no_acc, 6),
        }
        append_manifest_csv(manifest_csv, record)
        append_manifest_jsonl(manifest_jsonl, record)

        print("-" * 80)
        print(f"Run {run_idx}/{args.num_runs} complete: {run_id}")
        print(f"  without_skills accuracy: {no_acc:.4f}")
        print(f"  with_skills accuracy:    {yes_acc:.4f}")
        print(f"  delta (with - without):  {yes_acc - no_acc:+.4f}")
        print("-" * 80)

    print("\nAll runs completed.")
    print(f"Manifest CSV:   {manifest_csv}")
    print(f"Manifest JSONL: {manifest_jsonl}")


if __name__ == "__main__":
    main()
