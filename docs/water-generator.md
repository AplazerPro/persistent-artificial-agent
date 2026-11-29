# Water Generator 001

## Scope

This milestone adds a water-feature layer on top of the existing terrain layer.
It does not rewrite terrain classifications, elevation, or moisture. Water
features are separate objects with tile coordinates and source capacities.

## Feature types

| Feature | Initial frequency | Capacity |
|---|---|---:|
| Lake | Common, not guaranteed | 100 units |
| Pond | Common, not guaranteed | 50 units |
| River | Uncommon, not guaranteed | Unlimited |
| Small source | Rare, not guaranteed | 10 units |

Lakes and ponds are compact connected clusters. Rivers are narrow connected
paths that generally move downhill. Small sources occupy one tile. Features
cannot overlap one another.

## Wetland distinction

The terrain class formerly labelled `water` is now labelled `wetland` to
avoid confusing muddy, saturated ground with an actual water body. Wetland
terrain does not automatically provide water. The design is to make water
accessible from only a small proportion of wetland tiles. Those access points
and their limited quantities are not implemented yet and must be measured and
balanced as a later feature.

## Method and limitations

Placement uses a deterministic water-specific random stream derived from the
world seed. The same seed and generator version reproduce the same features.
The water stream is independent of terrain generation.

This first version uses elevation and moisture as geographical influences. It
is a stylized heuristic generator, not a physical hydrology simulation: it
does not calculate watersheds, drainage basins, erosion, or realistic flow.
A river may stop when its local path cannot continue plausibly. No feature is
guaranteed near spawn or even in every world.

## Data model

Each feature has a stable ID within the generated world, a kind, a connected
list of tile coordinates, and a capacity. Rivers use a null capacity to mean
unlimited. The tile lookup layer maps each occupied coordinate to its feature
ID. Collection and drinking actions are not implemented in this milestone.

## Validation

Unit tests cover deterministic output, separation from terrain, bounds, no
feature overlap, connected feature geometry, capacities, disabled generation,
and independent water seeds. The multi-seed audit is launched with
`python audit_water_generation.py --count 100`; it produces JSON and CSV
diagnostics under `reports/`.
