# Spawn Generator 001

## Decision and rules
- Spawn is selected reproducibly using a separate random stream derived from the world seed.
- The candidate pool is every map tile without a water overlay. Water tiles are excluded because they are not valid initial standing locations.
- No terrain type, resource, food, water-distance, or survival-quality optimization is applied.
- Every map tile must be dimensionally consistent across terrain, water, and resources; all layers and the spawn share the same seed.
- No world is rejected for a difficult spawn. Distance measurements are audit diagnostics only.

## Implementation
Implemented in `src/experiment_001/spawn.py` as `generate_spawn`. SpawnPoint stores seed, coordinates, and map dimensions. Unit tests cover in-bounds/dry selection, determinism, seed mismatch, dimension mismatch, and seed variation.

## 100-seed audit
Profile: `resource_density_half_001`; seeds 1–100.

- CI: passed, including full unit test suite and world-generation audits.
- Spawn terrain counts: grassland 47, forest 27, other 13, rocky 8, wetland 5.
- Spawns on water: 0/100 (excluded by design).
- Nearest-food Chebyshev distance: mean 1.66 tiles; counts distance 0: 15, 1: 40, 2: 25, 3: 10, 4: 6, 5: 3, 7: 1.
- Nearest-resource distance: mean 0.87 tiles; counts distance 0: 31, 1: 52, 2: 16, 3: 1.
- Worlds with no food or resources: 0.

Interpretation: the system meets the approved random, unoptimized spawn principle. The audit indicates that the random starting point is usually near at least one resource and food, but the agent has not yet been tested for perception, access, harvesting, or survival. Tile distance alone does not establish accessibility or difficulty.

Status: draft PR #8, stacked on the resource-density calibration branch. Not merged.