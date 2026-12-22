# ROS 2 SLAM Evaluation Toolkit

A lightweight CSV-first toolkit for evaluating multi-robot SLAM experiments using coverage, exploration efficiency, and per-robot contribution metrics.

This repository contains evaluation scripts I use for multi-robot mapping and SLAM experiments. The goal is to make experiment comparison more structured than only visually inspecting the final map.

**This is an early v0.1 research utility, not an official benchmark standard.**

## Why this toolkit exists

Multi-robot SLAM experiments often end with a single screenshot of the merged map. That is useful, but it is hard to compare runs, detect regressions, or summarize exploration behavior across trials.

This toolkit provides a small, reproducible CSV-first workflow for:

- summarizing coverage growth over time,
- comparing exploration efficiency across runs,
- reporting per-robot contribution patterns,
- exporting plots and machine-readable summaries for thesis notes and lab reports.

## What problem it solves

| Challenge | v0.1 approach |
|---|---|
| Final maps alone hide temporal behavior | Coverage-over-time metrics and plots |
| Manual comparison is inconsistent | Repeatable CSV schema and scripted reports |
| Team contribution is hard to summarize | Contribution distribution and effective team size proxy |
| Experiment logs are scattered | JSON + Markdown export in one command |

## Features

- CSV-based input (no ROS 2 runtime required for v0.1)
- Automatic detection of `robot*_coverage` columns
- Coverage-over-time plot export
- Markdown and JSON report generation
- Terminal summary for quick inspection
- Lightweight Python dependencies (`pandas`, `numpy`, `matplotlib`)

## Metrics computed

| Metric | Description |
|---|---|
| `final_global_coverage` | Last value of `global_coverage` |
| `coverage_auc_score` | Normalized area under the coverage-time curve (0–1 for percent coverage) |
| `mean_coverage_gain_per_sec` | Final global coverage divided by final time |
| `time_to_50` / `time_to_70` / `time_to_80` | First timestamp where global coverage reaches the target (or `null`) |
| `per_robot_final_coverage` | Final value of each detected `robot*_coverage` column |
| `contribution_distribution` | Per-robot final coverage normalized by total robot coverage |
| `effective_team_size_score` | Normalized entropy of the contribution distribution (0–1) |
| `coverage_stability_proxy` | Simple proxy: 1 minus normalized negative coverage drops |

See [docs/methodology.md](docs/methodology.md) for definitions and limitations.

## Input CSV schema

**Required columns:**

```text
time_sec, global_coverage
```

**Optional columns:**

```text
robot1_coverage, robot2_coverage, robot3_coverage, robot4_coverage, ...
map_stability
```

Robot columns must match the pattern `robot*_coverage` (for example `robot1_coverage`).

**Example:**

```csv
time_sec,robot1_coverage,robot2_coverage,robot3_coverage,global_coverage,map_stability
0,0,0,0,0,1.00
10,12.4,9.8,11.2,18.7,0.98
20,22.1,19.5,21.0,33.4,0.96
30,31.8,27.2,29.6,45.9,0.94
45,41.0,54.2,48.1,58.3,0.91
60,49.3,75.0,67.8,65.9,0.88
```

## Quick start

```bash
git clone https://github.com/codermery/codermery-ros2-slam-evaluation-toolkit.git
cd codermery-ros2-slam-evaluation-toolkit
python -m venv .venv
```

**Windows:**

```powershell
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/coverage_evaluator.py --input examples/sample_metrics.csv --output outputs
```

**Linux / macOS:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
python scripts/coverage_evaluator.py --input examples/sample_metrics.csv --output outputs
```

Short flags are also supported:

```bash
python scripts/coverage_evaluator.py -i examples/sample_metrics.csv -o outputs
```

## Results at a glance (bundled example)

Running the toolkit on `examples/sample_metrics.csv` (three robots, synthetic coverage log):

| Metric | Value |
|---|---|
| Final global coverage | 65.90 % |
| Coverage AUC score | 0.411 |
| Mean coverage gain | 1.098 %/s |
| Time to 50 % coverage | 45.00 s |
| Time to 70 % / 80 % coverage | not reached |
| Effective team size score | 0.987 |

![Coverage over time for the bundled example](docs/figures/coverage_plot_example.png)
*Global and per-robot coverage over time produced by `coverage_evaluator.py` for the bundled example.*

## Example output

Terminal summary:

```text
ROS 2 SLAM Evaluation Toolkit
--------------------------------
Final global coverage: 65.90%
Coverage AUC score: 0.411
Mean coverage gain: 1.098%/s
Time to 50% coverage: 45.00s
Time to 70% coverage: not reached
Time to 80% coverage: not reached
Effective team size score: 0.987
Coverage stability proxy: 1.000

Generated outputs:
- outputs/metrics.json
- outputs/report.md
- outputs/coverage_plot.png
```

## Output files

| File | Description |
|---|---|
| `outputs/coverage_plot.png` | Global and per-robot coverage over time |
| `outputs/metrics.json` | Machine-readable metric summary |
| `outputs/report.md` | Human-readable Markdown report |

## Project structure

```text
codermery-ros2-slam-evaluation-toolkit/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── scripts/
│   └── coverage_evaluator.py
├── examples/
│   └── sample_metrics.csv
├── outputs/
│   └── .gitkeep
└── docs/
    ├── methodology.md
    └── roadmap.md
```

## Roadmap

See [docs/roadmap.md](docs/roadmap.md) for version plans.

- **v0.1** — CSV-based coverage evaluation, plots, contribution distribution, report export
- **v0.2** — Batch comparison, run aggregation, configurable thresholds
- **v0.3** — ROS 2 bag helpers, map metadata extraction, summary dashboard
- **Future** — ATE/RPE trajectory evaluation, LIO-SAM / FAST-LIO workflows, public dataset examples

## Disclaimer / positioning

This project is a **lightweight evaluation utility** for MSc thesis and research workflow use. It is:

- a practical helper for multi-robot SLAM / map-merging experiments,
- a reproducible CSV-first toolkit,
- an early v0.1 research utility.

It is **not**:

- a global SLAM benchmark standard,
- a replacement for trajectory error tools (ATE/RPE),
- a full ROS 2 bag analysis pipeline (planned for later versions).

Interpret contribution and stability metrics as **proxies**, not ground-truth spatial ownership measures.

## License

MIT License — see [LICENSE](LICENSE).
