# Episode Runner 001

- Executes the policy controller for one episode or a list of seeds.
- Q-table, update count, action-selection counts, and agent RNG state persist across episodes in one runner.
- Episode action/event traces are optional; default execution clears in-memory per-action records to limit memory.
- Collects action counts, success/failure totals, harvested items, water, consumed items, REST energy, and regeneration events.
- Technical max-action interruptions are not scored as deaths and return no terminal reward.
- Terminal-only reward uses the previously approved formula:
  D = ticks completed / maximum ticks; Q = (final energy fraction + 1 - final hunger fraction)/2.
  Death: death_base + death_survival_weight*D + death_quality_weight*Q.
  Completion: success_base + success_quality_weight*Q.
- Runner can save a checkpoint after each episode; resume checkpoint loading is supported.
- Full master reports, paired-trial orchestration, and comprehensive exports remain future work.
