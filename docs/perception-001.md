# Perception 001
- Default vision radius: 2 tiles using Chebyshev distance (square neighbourhood).
- Observation clips to map boundaries.
- Each visible tile reports coordinate, terrain category, water type, and resource types.
- Forest terrain and wood-tree platforms block sight; the opaque tile itself remains visible.
- Deterministic row-major result. No global map arrays or hidden tiles returned.
- Simple deterministic line-of-sight approximation, not physical lighting.
- Perception does not mutate world state, spend energy, or advance time.
- Dynamic resource stock is not exposed (stock simulation not yet implemented).
API: `PerceptionSystem(radius=2).observe(runtime)`
