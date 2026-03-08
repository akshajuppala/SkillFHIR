#!/usr/bin/env python3
"""
Analyze paired A/B results from run_skills_ab_experiments.py.

Outputs:
- summary CSV per run
- pooled paired outcomes CSV
- markdown report with accuracy deltas, win/loss, CI, and McNemar exact p-value
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def mcnemar_exact_pvalue(b: int, c: int) -> float:
    """
    Exact two-sided McNemar test p-value from discordant pairs.
    b: with correct, without wrong
    c: with wrong, without correct
    """
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    prob = 0.0
    for i in range(0, k + 1):
        prob += math.comb(n, i) * (0.5 ** n)
    p = min(1.0, 2 * prob)
    return p


def bootstrap_ci_delta(with_vals: np.ndarray, without_vals: np.ndarray, iters=5000, seed=42):
    """Bootstrap CI for mean(with - without) on paired binary correctness."""
    rng = np.random.default_rng(seed)
    n = len(with_vals)
    if n == 0:
        return 0.0, 0.0, 0.0
    deltas = np.empty(iters, dtype=float)
    idx = np.arange(n)
    for i in range(iters):
        sample_idx = rng.choice(idx, size=n, replace=True)
        deltas[i] = np.mean(with_vals[sample_idx] - without_vals[sample_idx])
    point = float(np.mean(with_vals - without_vals))
    lo, hi = np.percentile(deltas, [2.5, 97.5]).tolist()
    return point, float(lo), float(hi)


def compute_pair_metrics(with_rows, without_rows):
    with_map = {r["question_id"]: r for r in with_rows}
    without_map = {r["question_id"]: r for r in without_rows}
    common_ids = sorted(set(with_map).intersection(set(without_map)))

    pair_rows = []
    for qid in common_ids:
        wr = with_map[qid]
        nr = without_map[qid]
        w = int(wr.get("answer_correctness", 0))
        n = int(nr.get("answer_correctness", 0))
        pair_rows.append({
            "question_id": qid,
            "question": wr.get("question", ""),
            "with_correct": w,
            "without_correct": n,
            "with_answer": wr.get("agent_answer", ""),
            "without_answer": nr.get("agent_answer", ""),
            "true_answer": wr.get("true_answer_extracted", wr.get("true_answer", "")),
        })

    df = pd.DataFrame(pair_rows)
    if df.empty:
        return df, {
            "n": 0,
            "with_accuracy": 0.0,
            "without_accuracy": 0.0,
            "delta_accuracy": 0.0,
            "with_only_correct": 0,
            "without_only_correct": 0,
            "both_correct": 0,
            "both_wrong": 0,
            "mcnemar_pvalue": 1.0,
            "delta_ci_low": 0.0,
            "delta_ci_high": 0.0,
        }

    b = int(((df["with_correct"] == 1) & (df["without_correct"] == 0)).sum())
    c = int(((df["with_correct"] == 0) & (df["without_correct"] == 1)).sum())
    both_correct = int(((df["with_correct"] == 1) & (df["without_correct"] == 1)).sum())
    both_wrong = int(((df["with_correct"] == 0) & (df["without_correct"] == 0)).sum())

    with_vals = df["with_correct"].to_numpy(dtype=float)
    without_vals = df["without_correct"].to_numpy(dtype=float)
    point, ci_low, ci_high = bootstrap_ci_delta(with_vals, without_vals)

    metrics = {
        "n": int(len(df)),
        "with_accuracy": float(with_vals.mean()),
        "without_accuracy": float(without_vals.mean()),
        "delta_accuracy": float(point),
        "with_only_correct": b,
        "without_only_correct": c,
        "both_correct": both_correct,
        "both_wrong": both_wrong,
        "mcnemar_pvalue": float(mcnemar_exact_pvalue(b, c)),
        "delta_ci_low": ci_low,
        "delta_ci_high": ci_high,
    }
    return df, metrics


def dataframe_to_markdown_table(df: pd.DataFrame) -> str:
    """Render a simple markdown table without external dependencies."""
    if df.empty:
        return "_No rows_"
    headers = [str(c) for c in df.columns]
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for _, row in df.iterrows():
        vals = [str(row[c]).replace("\n", " ") for c in df.columns]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Analyze A/B runs for skills vs no-skills.")
    parser.add_argument(
        "--manifest",
        type=str,
        default="output/ab_experiments/manifest.csv",
        help="Path to manifest.csv produced by run_skills_ab_experiments.py",
    )
    parser.add_argument(
        "--analysis_dir",
        type=str,
        default=None,
        help="Output analysis directory. Defaults to <manifest_dir>/analysis",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    manifest_df = pd.read_csv(manifest_path)
    if manifest_df.empty:
        raise ValueError("Manifest is empty. Run experiments first.")

    analysis_dir = Path(args.analysis_dir).resolve() if args.analysis_dir else manifest_path.parent / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)

    per_run_summary = []
    all_pair_rows = []

    for _, row in manifest_df.iterrows():
        run_id = str(row["run_id"])
        with_eval = Path(str(row["with_eval"]))
        without_eval = Path(str(row["without_eval"]))
        with_rows = load_json(with_eval)
        without_rows = load_json(without_eval)

        pair_df, metrics = compute_pair_metrics(with_rows, without_rows)
        pair_df.insert(0, "run_id", run_id)
        all_pair_rows.append(pair_df)

        per_run_summary.append({
            "run_id": run_id,
            "n": metrics["n"],
            "with_accuracy": metrics["with_accuracy"],
            "without_accuracy": metrics["without_accuracy"],
            "delta_accuracy": metrics["delta_accuracy"],
            "delta_ci_low": metrics["delta_ci_low"],
            "delta_ci_high": metrics["delta_ci_high"],
            "with_only_correct": metrics["with_only_correct"],
            "without_only_correct": metrics["without_only_correct"],
            "both_correct": metrics["both_correct"],
            "both_wrong": metrics["both_wrong"],
            "mcnemar_pvalue": metrics["mcnemar_pvalue"],
            "with_eval": str(with_eval),
            "without_eval": str(without_eval),
        })

    per_run_df = pd.DataFrame(per_run_summary)
    per_run_df.to_csv(analysis_dir / "per_run_summary.csv", index=False)

    pooled_pairs_df = pd.concat(all_pair_rows, ignore_index=True) if all_pair_rows else pd.DataFrame()
    pooled_pairs_df.to_csv(analysis_dir / "paired_question_outcomes.csv", index=False)

    # Aggregate across all paired rows from all runs
    if pooled_pairs_df.empty:
        raise ValueError("No paired question outcomes found.")

    pooled_with = pooled_pairs_df["with_correct"].to_numpy(dtype=float)
    pooled_without = pooled_pairs_df["without_correct"].to_numpy(dtype=float)
    pooled_point, pooled_lo, pooled_hi = bootstrap_ci_delta(pooled_with, pooled_without)
    pooled_b = int(((pooled_pairs_df["with_correct"] == 1) & (pooled_pairs_df["without_correct"] == 0)).sum())
    pooled_c = int(((pooled_pairs_df["with_correct"] == 0) & (pooled_pairs_df["without_correct"] == 1)).sum())
    pooled_bc = int(((pooled_pairs_df["with_correct"] == 1) & (pooled_pairs_df["without_correct"] == 1)).sum())
    pooled_bw = int(((pooled_pairs_df["with_correct"] == 0) & (pooled_pairs_df["without_correct"] == 0)).sum())
    pooled_p = mcnemar_exact_pvalue(pooled_b, pooled_c)

    pooled_summary = {
        "n_pairs_total": int(len(pooled_pairs_df)),
        "with_accuracy": float(pooled_with.mean()),
        "without_accuracy": float(pooled_without.mean()),
        "delta_accuracy": float(pooled_point),
        "delta_ci_low": float(pooled_lo),
        "delta_ci_high": float(pooled_hi),
        "with_only_correct": pooled_b,
        "without_only_correct": pooled_c,
        "both_correct": pooled_bc,
        "both_wrong": pooled_bw,
        "mcnemar_pvalue": float(pooled_p),
    }
    with (analysis_dir / "pooled_summary.json").open("w", encoding="utf-8") as f:
        json.dump(pooled_summary, f, indent=2)

    # Largest disagreements for qualitative review
    wins_df = pooled_pairs_df[
        (pooled_pairs_df["with_correct"] == 1) & (pooled_pairs_df["without_correct"] == 0)
    ].copy()
    losses_df = pooled_pairs_df[
        (pooled_pairs_df["with_correct"] == 0) & (pooled_pairs_df["without_correct"] == 1)
    ].copy()
    wins_df.to_csv(analysis_dir / "with_skills_wins.csv", index=False)
    losses_df.to_csv(analysis_dir / "with_skills_losses.csv", index=False)

    # Hackathon-friendly markdown report
    report_path = analysis_dir / "report.md"
    with report_path.open("w", encoding="utf-8") as f:
        f.write("# SKILLS A/B Experiment Report\n\n")
        f.write("## Experimental Setup\n")
        f.write(f"- Manifest: `{manifest_path}`\n")
        f.write(f"- Number of paired runs: **{len(per_run_df)}**\n")
        f.write(f"- Total paired question outcomes: **{pooled_summary['n_pairs_total']}**\n\n")

        f.write("## Pooled Results\n")
        f.write(f"- With skills accuracy: **{pooled_summary['with_accuracy']:.4f}**\n")
        f.write(f"- Without skills accuracy: **{pooled_summary['without_accuracy']:.4f}**\n")
        f.write(f"- Delta (with - without): **{pooled_summary['delta_accuracy']:+.4f}**\n")
        f.write(
            f"- 95% bootstrap CI for delta: "
            f"**[{pooled_summary['delta_ci_low']:+.4f}, {pooled_summary['delta_ci_high']:+.4f}]**\n"
        )
        f.write(
            f"- Paired wins/losses: with-only-correct={pooled_summary['with_only_correct']}, "
            f"without-only-correct={pooled_summary['without_only_correct']}, "
            f"both-correct={pooled_summary['both_correct']}, "
            f"both-wrong={pooled_summary['both_wrong']}\n"
        )
        f.write(f"- McNemar exact p-value: **{pooled_summary['mcnemar_pvalue']:.6f}**\n\n")

        f.write("## Per-Run Results\n")
        f.write(dataframe_to_markdown_table(per_run_df))
        f.write("\n\n")

        f.write("## Files for Presentation\n")
        f.write(f"- `per_run_summary.csv`\n")
        f.write(f"- `paired_question_outcomes.csv`\n")
        f.write(f"- `with_skills_wins.csv`\n")
        f.write(f"- `with_skills_losses.csv`\n")
        f.write(f"- `pooled_summary.json`\n")

    print(f"Analysis complete. Outputs saved in: {analysis_dir}")
    print(f"Main report: {report_path}")


if __name__ == "__main__":
    main()
