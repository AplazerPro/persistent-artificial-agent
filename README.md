# Experiment 001 — Persistent Artificial Agent

A zero-budget, modular research simulation investigating how a model-free learning agent behaves over repeated interaction with a persistent environment.

**Research question:** Does persistent interaction with an environment, combined with retained experience and reinforcement learning, produce measurable changes in an agent's behaviour, learned action values, and ability to adapt?

## Implemented systems

- Deterministic, seed-reproducible terrain, water, resource, and spawn generation.
- 20×20 default world; 100 simulated days; 100 action ticks/day (10,000 ticks maximum).
- Local observation radius and line-of-sight; the agent does not receive the full map.
- Action system for LOOK, MOVE, WAIT, REST, HARVEST, PICK_UP, DROP, USE, and COLLECT_WATER.
- Slot-based inventory and mutable resource stock, with renewable-resource regrowth.
- Tabular Q-learning, seeded epsilon-greedy action selection, and randomized tie-breaking.
- Learning checkpoints for Q-values, action counts, and RNG state.
- Sequential episode runner, terminal reward, metrics, and JSON/CSV/text reports.
- Tkinter settings editor, experiment GUI, and generated-world preview.

## Baseline experiment

- **Learning:** model-free tabular Q-learning
- **World:** 20×20 grid
- **Objective:** survive 100 simulated days
- **Time:** 100 ticks per day; one action decision per tick
- **Inventory:** 5 slots by default; item stacks up to 99
- **Observation:** radius 2 by default, local tiles only, occlusion by forest/wood trees
- **Reward:** terminal-only; no ordinary per-action rewards

### Approved terminal reward

Let (D) be the fraction of the maximum episode ticks completed and (Q) be final condition quality:

[
Q=\frac{(E/100)+(1-H/100)}{2}
]

where (E) is final energy and (H) is final hunger.

- **Death:** (R=-100+90D+5Q)
- **Completion:** (R=80+20Q)

This reward prioritizes survival duration. Final energy/hunger provide a smaller quality adjustment. Technical interruptions are not treated as deaths or completions.

## Run the project (Windows)

Python 3.10+ recommended. Tkinter is included with most standard Windows Python installations.

From the repository root:

### Experiment GUI

```powershell
python run_experiment.py
```

The GUI supports:
- Configuration profile
- Starting seed and number of episodes
- Maximum actions per episode (0 = full episode)
- Exploration rate
- Report output directory and run ID
- Checkpoint load and automatic checkpoint saving
- Optional detailed action traces (disabled by default to reduce memory use)
- World preview, per-episode results, and run log

Runs are sequential. The stop control finishes the current episode and stops before starting another.

### Settings editor

```powershell
python run_settings.py
```

The baseline is protected. Use **Duplicate** or **Save as…** to create a custom profile. Settings are schema-driven and saved under `configs/profiles/`.

### World preview in terminal

```powershell
python run_world_preview.py --seed 23
```

### Runtime summary

```powershell
python run_runtime_preview.py --seed 23
```

## Tests and audits

PowerShell:

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m unittest discover -s tests -v
```

GitHub Actions runs the unit suite and 100-seed audits for water generation, original resource density, half-density calibration, and spawn generation. The latest consolidated branch passed 114 unit tests and all four audits.

**These are implementation tests, not research findings.** Full-scale 100-day episodes and comparative agent experiments have not yet been analyzed.

## Reports and checkpoints

The experiment runner can export:
- Episode JSON (optional traces included when trace capture is enabled)
- Aggregate JSON
- Episode CSV
- Human-readable master report

Checkpoint files preserve learning state and random-generator state. Reports and checkpoints are written to local folders; generated files should not be committed unless deliberately selected.

## Repository layout

```
configs/       Versioned experiment configurations
docs/          Research protocol and implementation documentation
src/           Simulation, actions, perception, learning, runner, reports, GUI
tests/         Automated tests
reports/       Local generated reports and checkpoints
data/          Local experiment data
```

## Experimental integrity

Preserve baseline runs. Change one major experimental variable at a time. Record profile, code version, random seed, episode outcome, and metrics. Distinguish agent underperformance from simulation, data, or measurement failures. Do not interpret implementation tests as evidence of agent learning.

## Safety boundary

The agent operates only through a restricted simulation interface. It does not have access to the host operating system, personal files, accounts, unrestricted internet, software installation, spending, or the ability to modify its own code or disable safeguards.

## License

License not yet selected.
