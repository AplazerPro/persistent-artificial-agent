# World Runtime 001

## Scope
World Runtime 001 composes generated terrain, water, resources, and spawn into one in-memory runtime and initializes the agent. It deliberately does not yet implement agent action execution, hunger/energy changes, harvesting, resource stock updates, observations, or learning.

## Initial agent state
- Position: generated dry spawn point
- Energy: configured starting energy (baseline 100)
- Hunger: configured starting hunger (baseline 0)
- Inventory: empty
- Capacity: configured starting inventory slots (baseline 5)
- Alive: true

## Movement validity
- Coordinates outside the map are invalid.
- Water overlay tiles are blocked by baseline `water_passable=false`.
- All other terrain categories are walkable by default; `other` terrain uses the configuration's `other_terrain_passable` setting.
- Diagonal corner cutting is disabled by baseline configuration. A diagonal movement is valid only when the destination and both orthogonal side tiles are walkable.
- `can_move` only checks validity. It does not move the agent or spend energy.

## Clock
Runtime begins at tick 0, day 1. `advance_clock` can advance positive tick counts; it refuses invalid increments and exceeding the configured episode maximum. Day is derived from ticks, capped at maximum days. Reaching the maximum tick count sets terminal status with `time_limit`. No hunger, energy, action, or resource consequences are applied by clock advancement.

## Reproducibility and preview
World creation uses the selected config profile and seed. The config is copied into each runtime to avoid cross-runtime mutation. Generated layers and spawn are deterministic for a profile/seed pair.

Run:
```powershell
python run_runtime_preview.py --seed 17 --profile baseline_001
python run_runtime_preview.py --seed 17 --profile resource_density_half_001
```

Tests cover initial state, same-seed reproducibility, profile/seed recording, bounds, water blocking, movement validation without side effects, clock day transitions and terminal behavior, overflow prevention, and configuration isolation.
