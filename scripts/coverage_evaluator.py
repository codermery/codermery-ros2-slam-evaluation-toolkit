"""CSV-first evaluation utility for multi-robot SLAM coverage experiments.

The script reads an experiment log, computes coverage-oriented metrics, and
exports a Markdown report, JSON summary, and coverage-over-time plot.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROBOT_COLUMN_PATTERN = re.compile(r"^robot\d+_coverage$")
REQUIRED_COLUMNS = {"time_sec", "global_coverage"}
DEFAULT_TARGETS = [50.0, 70.0, 80.0]


def load_metrics_csv(path: Path) -> pd.DataFrame:
    """Load and validate a metrics CSV file.

    Args:
        path: Path to the input CSV.

    Returns:
        Sorted DataFrame with required columns present.

    Raises:
        FileNotFoundError: If the input file does not exist.
        ValueError: If required columns are missing or the file is empty.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Input CSV not found: {path}\n"
            "Provide a valid path with --input / -i."
        )

    if path.stat().st_size == 0:
        raise ValueError(f"Input CSV is empty: {path}")

    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"Input CSV has no readable data: {path}") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"Could not parse CSV file: {path}\n{exc}") from exc

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}\n"
            f"Required: {sorted(REQUIRED_COLUMNS)}\n"
            f"Found: {sorted(df.columns)}"
        )

    if df.empty:
        raise ValueError("Input CSV contains no data rows.")

    df = df.sort_values("time_sec").reset_index(drop=True)
    return df


def detect_robot_columns(df: pd.DataFrame) -> list[str]:
    """Return robot coverage columns matching ``robot*_coverage``."""
    return sorted(col for col in df.columns if ROBOT_COLUMN_PATTERN.match(col))


def first_time_to_target(df: pd.DataFrame, target: float) -> float | None:
    """Return the first timestamp where global coverage reaches *target* percent."""
    reached = df[df["global_coverage"] >= target]
    if reached.empty:
        return None
    return float(reached.iloc[0]["time_sec"])


def normalized_coverage_auc(df: pd.DataFrame) -> float:
    """Compute normalized area under the global coverage-time curve.

    Returns a score in [0, 1] when coverage values are percentages in [0, 100].
    """
    time = df["time_sec"].to_numpy(dtype=float)
    coverage = df["global_coverage"].to_numpy(dtype=float)
    duration = time[-1] - time[0]
    if duration <= 0:
        return 0.0
    auc = float((np.trapezoid if hasattr(np, "trapezoid") else np.trapz)(coverage, time))
    return max(0.0, min(1.0, auc / (duration * 100.0)))


def mean_coverage_gain_per_sec(df: pd.DataFrame) -> float:
    """Compute final global coverage divided by final time."""
    final_time = float(df["time_sec"].iloc[-1])
    final_coverage = float(df["global_coverage"].iloc[-1])
    if final_time <= 0:
        return 0.0
    return final_coverage / final_time


def contribution_distribution(df: pd.DataFrame, robot_cols: list[str]) -> dict[str, float]:
    """Compute normalized final coverage distribution across robots."""
    if not robot_cols:
        return {}

    final_values = df.iloc[-1][robot_cols].astype(float)
    total = float(final_values.sum())
    if total <= 0:
        return {col: 0.0 for col in robot_cols}

    return {col: float(value / total) for col, value in final_values.items()}


def effective_team_size_score(distribution: dict[str, float]) -> float | None:
    """Compute normalized entropy of the contribution distribution.

    Returns a value in [0, 1], where 1 indicates an even contribution profile.
    """
    if not distribution:
        return None

    probs = np.array(list(distribution.values()), dtype=float)
    positive = probs[probs > 0]
    if positive.size == 0:
        return 0.0

    entropy = float(-np.sum(positive * np.log(positive)))
    max_entropy = float(np.log(len(probs)))
    if max_entropy <= 0:
        return 0.0

    return max(0.0, min(1.0, entropy / max_entropy))


def coverage_stability_proxy(df: pd.DataFrame) -> float:
    """Compute a simple stability proxy from negative global coverage drops.

    This is a lightweight heuristic only. It does not measure map consistency
    against ground truth or loop-closure quality.
    """
    coverage = df["global_coverage"].to_numpy(dtype=float)
    diffs = np.diff(coverage)

    total_motion = float(np.sum(np.abs(diffs)))
    negative_motion = float(np.sum(np.abs(diffs[diffs < 0])))

    if total_motion <= 0:
        return 1.0

    score = 1.0 - (negative_motion / total_motion)
    return max(0.0, min(1.0, score))


def compute_metrics(df: pd.DataFrame, targets: list[float]) -> dict[str, Any]:
    """Compute all v0.1 coverage and contribution metrics."""
    robot_cols = detect_robot_columns(df)
    time = df["time_sec"].to_numpy(dtype=float)
    coverage = df["global_coverage"].to_numpy(dtype=float)
    duration = float(time[-1] - time[0])

    final_coverage = float(coverage[-1])
    distribution = contribution_distribution(df, robot_cols)
    robot_final_coverage = {col: float(df.iloc[-1][col]) for col in robot_cols}

    time_to_targets = {
        f"time_to_{int(target)}": first_time_to_target(df, target)
        for target in targets
    }

    metrics: dict[str, Any] = {
        "duration_sec": duration,
        "final_global_coverage": final_coverage,
        "coverage_auc_score": normalized_coverage_auc(df),
        "mean_coverage_gain_per_sec": mean_coverage_gain_per_sec(df),
        **time_to_targets,
        "per_robot_final_coverage": robot_final_coverage,
        "contribution_distribution": distribution,
        "effective_team_size_score": effective_team_size_score(distribution),
        "coverage_stability_proxy": coverage_stability_proxy(df),
    }

    if "map_stability" in df.columns:
        metrics["mean_map_stability"] = float(df["map_stability"].mean())

    return metrics


def save_plot(df: pd.DataFrame, output_dir: Path) -> Path:
    """Save a coverage-over-time plot to the output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    robot_cols = detect_robot_columns(df)

    plt.figure(figsize=(10, 6))
    plt.plot(
        df["time_sec"],
        df["global_coverage"],
        linewidth=2.5,
        label="global_coverage",
    )

    for col in robot_cols:
        plt.plot(df["time_sec"], df[col], linestyle="--", label=col)

    plt.xlabel("Time (s)")
    plt.ylabel("Coverage (%)")
    plt.title("SLAM Coverage Over Time")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    plot_path = output_dir / "coverage_plot.png"
    plt.savefig(plot_path, dpi=160)
    plt.close()
    return plot_path


def format_optional_time(value: float | None) -> str:
    """Format a target-reach time for human-readable reports."""
    if value is None:
        return "not reached"
    return f"{value:.2f}s"


def save_report(metrics: dict[str, Any], output_dir: Path, targets: list[float]) -> Path:
    """Save a Markdown evaluation report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "report.md"

    lines = [
        "# ROS 2 SLAM Evaluation Report",
        "",
        "Generated by `coverage_evaluator.py` (v0.1).",
        "",
        "## Summary",
        "",
        f"- Duration: {metrics['duration_sec']:.2f}s",
        f"- Final global coverage: {metrics['final_global_coverage']:.2f}%",
        f"- Coverage AUC score: {metrics['coverage_auc_score']:.3f}",
        f"- Mean coverage gain: {metrics['mean_coverage_gain_per_sec']:.3f}%/s",
        f"- Coverage stability proxy: {metrics['coverage_stability_proxy']:.3f}",
        "",
        "## Time to Coverage Targets",
        "",
    ]

    for target in targets:
        key = f"time_to_{int(target)}"
        lines.append(
            f"- Time to {int(target)}% coverage: "
            f"{format_optional_time(metrics.get(key))}"
        )

    if metrics.get("per_robot_final_coverage"):
        lines.extend(["", "## Per-Robot Final Coverage", ""])
        for robot, value in metrics["per_robot_final_coverage"].items():
            lines.append(f"- {robot}: {value:.2f}%")

    if metrics.get("contribution_distribution"):
        lines.extend(["", "## Contribution Distribution", ""])
        for robot, value in metrics["contribution_distribution"].items():
            lines.append(f"- {robot}: {value:.3f}")

    if metrics.get("effective_team_size_score") is not None:
        lines.extend([
            "",
            "## Effective Team Size Score",
            "",
            f"- Score: {metrics['effective_team_size_score']:.3f}",
            "",
            "> Note: This score is derived from the entropy of the contribution "
            "distribution. It is a reporting proxy, not a definitive measure of "
            "non-overlapping area ownership or team balance.",
        ])

    if metrics.get("mean_map_stability") is not None:
        lines.extend([
            "",
            "## Map Stability Input",
            "",
            f"- Mean `map_stability` column value: {metrics['mean_map_stability']:.3f}",
        ])

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def save_json(metrics: dict[str, Any], output_dir: Path) -> Path:
    """Save computed metrics as JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "metrics.json"
    json_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return json_path


def print_summary(metrics: dict[str, Any], targets: list[float], output_paths: list[Path]) -> None:
    """Print a clean terminal summary."""
    print("ROS 2 SLAM Evaluation Toolkit")
    print("--------------------------------")
    print(f"Final global coverage: {metrics['final_global_coverage']:.2f}%")
    print(f"Coverage AUC score: {metrics['coverage_auc_score']:.3f}")
    print(f"Mean coverage gain: {metrics['mean_coverage_gain_per_sec']:.3f}%/s")

    for target in targets:
        key = f"time_to_{int(target)}"
        print(
            f"Time to {int(target)}% coverage: "
            f"{format_optional_time(metrics.get(key))}"
        )

    if metrics.get("effective_team_size_score") is not None:
        print(f"Effective team size score: {metrics['effective_team_size_score']:.3f}")

    print(f"Coverage stability proxy: {metrics['coverage_stability_proxy']:.3f}")
    print("\nGenerated outputs:")
    for path in output_paths:
        print(f"- {path}")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Evaluate multi-robot SLAM coverage metrics from CSV logs.",
    )
    parser.add_argument(
        "-i", "--input",
        required=True,
        type=Path,
        help="Path to metrics CSV file.",
    )
    parser.add_argument(
        "-o", "--output",
        default=Path("outputs"),
        type=Path,
        help="Directory for generated outputs (default: outputs).",
    )
    parser.add_argument(
        "--targets",
        default="50,70,80",
        help="Comma-separated coverage targets in percent (default: 50,70,80).",
    )
    return parser.parse_args()


def main() -> None:
    """Run the evaluator from the command line."""
    args = parse_args()

    try:
        targets = [float(item.strip()) for item in args.targets.split(",") if item.strip()]
        if not targets:
            raise ValueError("At least one coverage target is required.")

        df = load_metrics_csv(args.input)
        metrics = compute_metrics(df, targets)

        json_path = save_json(metrics, args.output)
        report_path = save_report(metrics, args.output, targets)
        plot_path = save_plot(df, args.output)

        print_summary(metrics, targets, [json_path, report_path, plot_path])
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
