# Experiment 001 — Profiling baseline

## Purpose

Measure the current simulator before changing its implementation or moving it to cloud compute. The profiler separates an uninstrumented timing pass from an instrumented diagnostic pass so that profiling overhead is not mistaken for normal runtime.

## Run locally

From the repository root:

```powershell
python profile_simulation.py --episodes 3 --max-actions 2000
```

For a slightly larger sample:

```powershell
python profile_simulation.py --episodes 5 --max-actions 5000 --run-id profiling_002
```

The run creates one compact JSON report under `reports/profiling/`. It does not enable per-tick traces and does not write episode JSON/CSV/master reports. The report includes host information, uninstrumented actions/second, Q-table and state-action counts, and an instrumented cProfile/tracemalloc diagnostic.

## Interpretation

- Compare actions/second only between uninstrumented timing passes.
- The instrumented pass is diagnostic; cProfile and tracemalloc slow execution and add memory overhead.
- Q-table and action-state pair counts help identify growth in persistent learning structures.
- This is a short benchmark, not a formal performance claim. Repeat it on the same host and configuration.
- Run the same command on the cloud candidate for a fair first comparison. Use the same commit, profile, seeds, episode count, and action cap.

## Current code paths worth investigating

The current episode loop constructs a state representation and available-action list at each decision. It also appends decision records and action events, then clears those lists when detailed traces are disabled. This may create avoidable per-tick allocation work. The profiler should establish whether these paths are material before they are changed.

The runner also retains Q-values and state-action visit counts across episodes. Their growth is intentional learning state, but their memory footprint must be measured separately from optional logs.

## Scientific integrity

This profiling tool does not change the environment, reward, state representation, learning parameters, or agent policy. It does not count as an experimental condition and should not be used to compare learning outcomes.
