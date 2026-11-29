# Batch 2: Resource Regrowth and Rest 001

- Resource regeneration runs after each action advances the day counter.
- Renewable platforms use their configured recovery interval and yield-per-cycle; stock is capped at maximum.
- Non-renewable stone never regrows.
- Resource regeneration records platform, type, previous/current stock and elapsed recovery cycles in the action event.
- REST restores the configured 0.5 energy per action (capped) while still advancing one tick and increasing hunger normally.
- The action event records simulated day before/after and resource regrowth changes.
- Full-stock resources do not accumulate unused regeneration credit; their recovery timer resets to the current day.
- Water replenishment and advanced environment cycles are not included in this batch.
