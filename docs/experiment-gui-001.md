# Batch 7: Experiment GUI and World Preview

- Root launcher `python run_experiment.py` opens the experiment control GUI.
- GUI controls profile, starting seed, episode count, maximum actions, epsilon, run ID, report directory, and checkpoint path.
- Can load an existing checkpoint; automatically saves after each episode when a checkpoint path is set.
- Stop button finishes the current episode and then stops the run.
- Optional detailed traces are disabled by default to reduce memory use.
- World preview visualizes terrain, water, resources, and spawn; refresh uses current profile and seed.
- Settings editor can be opened from the runner GUI.
- Results tab lists each episode and reward/outcome; logs show reports generated.
- Runs sequentially on a background thread so the GUI remains responsive.
