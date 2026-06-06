# Methodology

This document describes the evaluation logic used in **ros2-slam-evaluation-toolkit v0.1**.

## Why structured metrics matter in multi-robot SLAM

Multi-robot SLAM and cooperative mapping experiments produce rich temporal behavior: robots explore different regions, revisit areas, and contribute to a shared map at different rates. A single final map image compresses all of that into one snapshot.

Structured metrics help answer practical research questions such as:

- How quickly did the team reach useful coverage?
- Did one robot dominate exploration?
- Was coverage growth steady or unstable over time?
- Can two parameter sets be compared without subjective map inspection?

This toolkit does not replace full benchmark pipelines. It provides a lightweight, CSV-first layer for early experiment comparison.

## Why final map screenshots are not enough

Final map screenshots are valuable for qualitative review, but they have clear limits:

- They hide **when** coverage was achieved.
- They do not quantify **exploration efficiency**.
- They make **cross-run comparison** subjective.
- They do not summarize **per-robot contribution** in a repeatable way.
- They cannot be easily aggregated across many trials.

A CSV log with timestamps and coverage values makes experiment comparison more reproducible and easier to archive in thesis appendices or lab notebooks.

## Input model

The v0.1 toolkit expects a CSV file with at least:

```text
time_sec, global_coverage
```

Optional per-robot columns follow the pattern:

```text
robot1_coverage, robot2_coverage, robot3_coverage, ...
```

An optional `map_stability` column may be included if your experiment pipeline already computes a stability signal. v0.1 reports its mean value but does not reinterpret it as a formal map-quality metric.

Coverage values are expected as percentages in `[0, 100]`.

## Metric definitions

### Final global coverage

The last value of `global_coverage` at the final timestamp.

### Coverage AUC score

Normalized area under the global coverage-time curve:

```text
AUC score = area_under_curve(global_coverage, time) / (duration * 100)
```

When coverage is expressed as a percentage, this yields a value in `[0, 1]`.

### Mean coverage gain per second

```text
mean_coverage_gain_per_sec = final_global_coverage / final_time_sec
```

This is a simple exploration-rate summary. It does not account for initial offset or non-linear growth phases.

### Time to coverage target

For each target such as 50%, 70%, or 80%, the toolkit reports the first timestamp where `global_coverage` reaches that value. If the target is never reached, the result is `null`.

### Per-robot final coverage

The final value of each detected `robot*_coverage` column.

### Contribution distribution

Each robot's final coverage is divided by the sum of all robot final coverages:

```text
contribution_i = robot_i_final_coverage / sum(robot_final_coverages)
```

This describes the **relative reporting profile** of each robot. It should not be interpreted as exact non-overlapping spatial ownership.

### Effective team size score

The contribution distribution is converted to normalized entropy:

```text
H = -sum(p_i * log(p_i))
effective_team_size_score = H / log(n)
```

where `n` is the number of robots and `p_i` are the contribution probabilities.

A score near 1 suggests a more even contribution profile. A score near 0 suggests concentration in one or few robots.

This is **not** a definitive team-balance metric. It is a compact summary of contribution spread.

### Coverage stability proxy

A simple heuristic based on negative drops in the global coverage series:

```text
stability_proxy = 1 - (sum(|negative_deltas|) / sum(|all_deltas|))
```

If coverage is monotonic, the score is 1.0. Repeated downward steps reduce the score.

**Limitation:** this proxy only inspects the logged coverage time series. It does not measure loop-closure consistency, map drift, or ground-truth alignment.

## CSV-first evaluation vs full benchmark evaluation

| Aspect | CSV-first v0.1 toolkit | Full benchmark evaluation |
|---|---|---|
| Input | Exported experiment CSV | Bags, trajectories, ground truth |
| Setup effort | Low | High |
| Metrics | Coverage and contribution proxies | ATE/RPE, map fidelity, timing, resource use |
| Best use | Early experiment comparison | Rigorous method comparison |
| Claim strength | Practical helper | Stronger scientific benchmarking |

This repository is intentionally positioned on the left side of that table.

## Limitations

- v0.1 does not compute trajectory error metrics such as ATE or RPE.
- v0.1 does not parse ROS 2 bags directly.
- Per-robot contribution is a proxy, not exact disjoint coverage ownership.
- `coverage_stability_proxy` is a lightweight heuristic, not a formal map-consistency test.
- `map_stability`, if provided, is passed through as an input signal rather than validated here.
- Heterogeneous robot teams may require domain-specific interpretation of contribution metrics.

## Future extensions

- ROS 2 bag support and automated metric extraction
- Trajectory metrics such as ATE/RPE
- Map merge quality indicators
- Batch experiment comparison across multiple runs
- Public dataset examples for reproducible demos

See [roadmap.md](roadmap.md) for the planned release sequence.
