# Terrain Generator 001

## Scope

The first generator produces only the terrain layer. It does not place water
features, resources, spawn points, or an agent. Those systems remain separate.

## Method

- The world is a rectangular grid with dimensions taken from the selected profile.
- Elevation and moisture are separate seeded, correlated value-noise fields.
- Each field selects a scale independently from its configured minimum and
  maximum. Scale selection is reproducible for a given world seed.
- A small local-detail component creates irregular borders while preserving
  larger connected geographical patterns.
- Terrain classification uses elevation and moisture tendencies. It does not
  enforce quotas or guarantee a particular count of any terrain type.
- The world seed is split into deterministic sub-seeds for scale selection,
  elevation, moisture, and local detail. Adding randomness to one subsystem
  therefore does not consume another subsystem's random stream.

## Terrain classes

| Class | General tendency |
|---|---|
| Wetland | Low elevation and high moisture; muddy or waterlogged ground |
| Rocky | High elevation and relatively low moisture |
| Forest | High moisture and non-low elevation |
| Other | Low moisture |
| Grassland | Remaining suitable open terrain |

Wetland terrain is **not itself a guaranteed usable water source**. Only a
small proportion of wetland tiles are intended to contain accessible water;
that sparse access layer and its collection mechanics are a later milestone.
Actual lakes, ponds, rivers, and small sources are represented separately by
the water-feature layer.

These are broad classification tendencies, not manually drawn regions or
biomes. The map can contain irregular transitions and unusual distributions.

## Reproducibility

The same configuration, integer seed, and generator code produce the same
terrain fields and classes. Generator code changes must be versioned because
they may change the output for an existing seed.

## Current limitations

- Classification thresholds are an initial implementation, not empirically
  calibrated ecological parameters.
- No wetland-water access points, resource placement, spawn selection, or
  accessibility analysis exists in this milestone.
- Disabling terrain currently raises a clear error because a fallback terrain
  rule has not yet been designed.
- No graphical map viewer is included yet; the preview script prints a compact
  text map for inspection.
