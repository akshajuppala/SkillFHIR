#!/usr/bin/env python3
"""
Build a cross-model leaderboard from multiple A/B experiment folders.

Expected per-model folder structure (created by run_skills_ab_experiments.py and
analyze_skills_ab_results.py):
  <exp_dir>/
    manifest.csv
    analysis/
      pooled_summary.json
      per_run_summary.csv
      report.md
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def safe_read_json(path: Path):
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def infer_model_name_from_manifest(manifest_df: pd.DataFrame) -> str:
    if "model" in manifest_df.columns and not manifest_df["model"].dropna().empty:
        return str(manifest_df["model"].dropna().iloc[0])
    return "unknown-model"


def build_row(exp_dir: Path):
    manifest_path = exp_dir / "manifest.csv"
    pooled_path = exp_dir / "analysis" / "pooled_summary.json"
    per_run_path = exp_dir / "analysis" / "per_run_summary.csv"

    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest: {manifest_path}")
    if not pooled_path.exists():
        raise FileNotFoundError(
            f"Missing pooled summary: {pooled_path}. Run analyze_skills_ab_results.py first."
        )

    manifest_df = pd.read_csv(manifest_path)
    pooled = safe_read_json(pooled_path)
    per_run_df = pd.read_csv(per_run_path) if per_run_path.exists() else pd.DataFrame()

    model_name = infer_model_name_from_manifest(manifest_df)
    run_count = int(len(manifest_df))
    run_delta_mean = float(manifest_df["delta_accuracy"].mean()) if "delta_accuracy" in manifest_df.columns else np.nan
    run_delta_std = float(manifest_df["delta_accuracy"].std(ddof=0)) if "delta_accuracy" in manifest_df.columns else np.nan

    row = {
        "experiment_dir": str(exp_dir),
        "model": model_name,
        "runs": run_count,
        "pairs_total": pooled.get("n_pairs_total", np.nan),
        "with_accuracy": pooled.get("with_accuracy", np.nan),
        "without_accuracy": pooled.get("without_accuracy", np.nan),
        "delta_accuracy": pooled.get("delta_accuracy", np.nan),
        "delta_ci_low": pooled.get("delta_ci_low", np.nan),
        "delta_ci_high": pooled.get("delta_ci_high", np.nan),
        "with_only_correct": pooled.get("with_only_correct", np.nan),
        "without_only_correct": pooled.get("without_only_correct", np.nan),
        "both_correct": pooled.get("both_correct", np.nan),
        "both_wrong": pooled.get("both_wrong", np.nan),
        "mcnemar_pvalue": pooled.get("mcnemar_pvalue", np.nan),
        "run_delta_mean": run_delta_mean,
        "run_delta_std": run_delta_std,
    }

    if not per_run_df.empty and "delta_accuracy" in per_run_df.columns:
        row["best_run_delta"] = float(per_run_df["delta_accuracy"].max())
        row["worst_run_delta"] = float(per_run_df["delta_accuracy"].min())
    else:
        row["best_run_delta"] = np.nan
        row["worst_run_delta"] = np.nan

    return row


def markdown_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_No data_"
    headers = list(df.columns)
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for _, r in df.iterrows():
        vals = [str(r[h]).replace("\n", " ") for h in headers]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Create cross-model leaderboard for skills A/B.")
    parser.add_argument(
        "--experiment_dirs",
        nargs="+",
        default=[
            "output/ab_experiments",
            "output/ab_experiments_openai",
            "output/ab_experiments_gemini",
        ],
        help="List of experiment directories containing manifest.csv and analysis/ outputs.",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="output/cross_model_report",
        help="Directory for combined leaderboard outputs.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    exp_dirs = [(repo_root / d).resolve() for d in args.experiment_dirs]
    out_dir = (repo_root / args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    missing = []
    for d in exp_dirs:
        if not d.exists():
            missing.append(str(d))
            continue
        try:
            rows.append(build_row(d))
        except Exception as e:
            print(f"Skipping {d}: {e}")

    if missing:
        print("Missing experiment directories:")
        for m in missing:
            print(f"  - {m}")

    if not rows:
        raise ValueError("No valid experiment directories found to aggregate.")

    leaderboard = pd.DataFrame(rows)
    leaderboard = leaderboard.sort_values(by=["delta_accuracy", "with_accuracy"], ascending=False).reset_index(drop=True)
    leaderboard["rank_by_delta"] = np.arange(1, len(leaderboard) + 1)

    # Presentation-friendly rounded view
    disp = leaderboard.copy()
    for c in [
        "with_accuracy", "without_accuracy", "delta_accuracy",
        "delta_ci_low", "delta_ci_high", "mcnemar_pvalue",
        "run_delta_mean", "run_delta_std", "best_run_delta", "worst_run_delta"
    ]:
        if c in disp.columns:
            disp[c] = disp[c].astype(float).round(4)

    leaderboard.to_csv(out_dir / "cross_model_leaderboard_raw.csv", index=False)
    disp.to_csv(out_dir / "cross_model_leaderboard.csv", index=False)

    # Build narrative summary
    top = disp.iloc[0]
    report_path = out_dir / "cross_model_report.md"
    with report_path.open("w", encoding="utf-8") as f:
        f.write("# Cross-Model Skills A/B Leaderboard\n\n")
        f.write("## Headline\n")
        f.write(
            f"- Best skills uplift by model: **{top['model']}** with "
            f"**delta_accuracy={top['delta_accuracy']:+.4f}** "
            f"(with={top['with_accuracy']:.4f}, without={top['without_accuracy']:.4f}).\n"
        )
        f.write("\n## Leaderboard\n")
        f.write(markdown_table(disp[
            [
                "rank_by_delta", "model", "runs", "pairs_total",
                "with_accuracy", "without_accuracy", "delta_accuracy",
                "delta_ci_low", "delta_ci_high", "mcnemar_pvalue",
                "with_only_correct", "without_only_correct"
            ]
        ]))
        f.write("\n\n## Notes\n")
        f.write("- `delta_accuracy` = with-skills accuracy - without-skills accuracy.\n")
        f.write("- Confidence interval is bootstrap over paired question outcomes.\n")
        f.write("- `mcnemar_pvalue` uses discordant pairs only.\n")
        f.write("- Lower p-values indicate stronger evidence of true difference.\n")

    print(f"Saved: {out_dir / 'cross_model_leaderboard.csv'}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()
