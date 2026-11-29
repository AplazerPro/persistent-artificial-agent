# Learning Persistence 001

- AgentController records state-action selection counts across episode resets.
- reset_episode clears only the observation cache and per-episode decision records; Q-values and action counts persist.
- save_checkpoint writes versioned JSON containing profile and learning settings, Q-values, update count, action counts, and random-generator state.
- Checkpoint writing uses a temporary file followed by replace, avoiding partially written target files.
- load_checkpoint validates version, active profile, learning rate, discount factor, and exploration rate before restoring.
- State keys are encoded recursively into JSON arrays and decoded back into tuples.
- Checkpoint persistence is local-file based; cloud sync and experiment runner are not included.
