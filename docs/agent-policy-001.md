# Agent Policy 001

- State representation uses coarse energy/hunger bins, inventory quantities, and the last observed local tile layout encoded relative to its observation origin and current position offset.
- The policy does not access hidden terrain/resource/water arrays when creating candidate actions.
- Before the first LOOK, candidate actions are LOOK, WAIT, and REST.
- After LOOK, candidate actions include the eight MOVE directions (including potentially blocked attempts), harvest targets and water targets from visible tiles, and USE options from carried items.
- The policy uses epsilon-greedy selection with a fixed exploration rate (default 0.10) and seeded RNG for reproducibility; ties are randomized.
- Q-learning updates use the configured learning rate and discount factor. Terminal reward is supplied by the caller; default is zero until the experiment runner computes reward.
- LOOK remains an explicit action. Observation cache does not refresh automatically after movement or other actions.
- Controller reset clears observation cache but retains Q-table.
