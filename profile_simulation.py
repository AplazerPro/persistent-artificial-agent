"""Profile Experiment 001 runtime without generating per-tick trace files.

Example:
  python profile_simulation.py --episodes 3 --max-actions 2000
"""
from __future__ import annotations

import argparse
import cProfile
import json
import platform
import pstats
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from experiment_001.runner import ExperimentRunner  # noqa: E402


def run_batch(profile_id: str, seed_start: int, episodes: int, max_actions: int,
              *, instrument: bool = False) -> tuple[list[dict[str, Any]], float, dict[str, Any]]:
    runner = ExperimentRunner(profile_id, exploration_rate=0.1, learning_enabled=True)
    profiler = cProfile.Profile() if instrument else None
    if instrument:
        tracemalloc.start()
        profiler.enable()
    started = time.perf_counter()
    results = [
        runner.run_episode(seed_start + index, max_actions=max_actions, keep_trace=False)
        for index in range(episodes)
    ]
    elapsed = time.perf_counter() - started
    diagnostics: dict[str, Any] = {
        "episodes": len(results),
        "actions": sum(row.action_count for row in results),
        "completed": sum(row.terminal and row.terminal_reason == "time_limit" for row in results),
        "deaths": sum(row.terminal and str(row.terminal_reason).startswith("death") for row in results),
        "interrupted": sum(not row.terminal for row in results),
        "q_states": len(runner.controller.q_agent.q_values) if runner.controller else 0,
        "q_entries": sum(len(v) for v in runner.controller.q_agent.q_values.values()) if runner.controller else 0,
        "action_state_pairs": len(runner.controller.action_counts) if runner.controller else 0,
    }
    if instrument:
        profiler.disable()
        current_bytes, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        diagnostics["tracemalloc_current_bytes"] = current_bytes
        diagnostics["tracemalloc_peak_bytes"] = peak_bytes
        stats = pstats.Stats(profiler)
        stats.sort_stats("cumulative")
        from io import StringIO
        stream = StringIO()
        stats.stream = stream
        stats.print_stats(30)
        diagnostics["cprofile_top_30_cumulative"] = stream.getvalue()
    return [row.to_dict() for row in results], elapsed, diagnostics


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure Experiment 001 runtime and resource use.")
    parser.add_argument("--profile-id", default="baseline_001")
    parser.add_argument("--seed-start", type=int, default=1)
    parser.add_argument("--episodes", type=int, default=3, help="Uninstrumented timing episodes.")
    parser.add_argument("--max-actions", type=int, default=2000, help="Action cap per episode.")
    parser.add_argument("--diagnostic-episodes", type=int, default=1, help="Separate instrumented pass.")
    parser.add_argument("--output-dir", default="reports/profiling")
    parser.add_argument("--run-id", default="profiling_001")
    args = parser.parse_args()

    if args.episodes < 1 or args.diagnostic_episodes < 1 or args.max_actions < 1:
        parser.error("episodes, diagnostic-episodes, and max-actions must all be positive.")

    _, timing_seconds, timing = run_batch(
        args.profile_id, args.seed_start, args.episodes, args.max_actions
    )
    _, diagnostic_seconds, diagnostic = run_batch(
        args.profile_id, args.seed_start, args.diagnostic_episodes, args.max_actions,
        instrument=True,
    )
    total_actions = timing["actions"]
    report = {
        "schema_version": 1,
        "run_id": args.run_id,
        "configuration": {
            "profile_id": args.profile_id,
            "seed_start": args.seed_start,
            "timing_episodes": args.episodes,
            "diagnostic_episodes": args.diagnostic_episodes,
            "max_actions_per_episode": args.max_actions,
            "detailed_traces_enabled": False,
            "learning_enabled": True,
            "exploration_rate": 0.1,
        },
        "host": {
            "python": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor() or "not reported",
            "cpu_count": __import__("os").cpu_count(),
        },
        "timing_pass": {
            **timing,
            "wall_seconds": round(timing_seconds, 6),
            "actions_per_second": round(total_actions / timing_seconds, 3) if timing_seconds else None,
        },
        "instrumented_diagnostic_pass": {
            **diagnostic,
            "wall_seconds": round(diagnostic_seconds, 6),
            "note": "cProfile and tracemalloc add overhead; do not compare this duration directly with the uninstrumented timing pass.",
        },
    }
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    safe_id = "".join(c if c.isalnum() or c in "-_." else "_" for c in args.run_id)
    target = output / f"{safe_id}_profile.json"
    target.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Profile report: {target}")
    print(f"Timing pass: {timing['actions']} actions in {timing_seconds:.3f}s "
          f"({report['timing_pass']['actions_per_second']} actions/s)")
    print(f"Diagnostic peak traced memory: {diagnostic.get('tracemalloc_peak_bytes', 0)} bytes")
    print(f"Top cumulative-time functions are included in: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
