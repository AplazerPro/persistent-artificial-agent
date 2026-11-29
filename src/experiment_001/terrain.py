"""Deterministic terrain generation for Experiment 001.

This module creates only the terrain layer. Water features, resources, spawn
selection, and agent state belong to separate systems.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import math
import random
from typing import Any


TERRAIN_TYPES = ("grassland", "forest", "rocky", "wetland", "other")


class TerrainGenerationError(ValueError):
    """Raised when terrain settings cannot produce a valid map."""


@dataclass(frozen=True)
class TerrainWorld:
    seed: int
    width: int
    height: int
    elevation_scale: int
    moisture_scale: int
    terrain: list[list[str]]
    elevation: list[list[float]]
    moisture: list[list[float]]

    def terrain_counts(self) -> dict[str, int]:
        counts = {name: 0 for name in TERRAIN_TYPES}
        for row in self.terrain:
            for tile in row:
                counts[tile] = counts.get(tile, 0) + 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable snapshot of the generated terrain."""
        return asdict(self)


def _subseed(seed: int, label: str) -> int:
    raw = f"experiment-001:{seed}:{label}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def _smoothstep(value: float) -> float:
    return value * value * (3.0 - 2.0 * value)


def _value_noise(width: int, height: int, scale: int, rng: random.Random) -> list[list[float]]:
    """Bilinearly interpolate a seeded lattice into a smooth [0, 1] field."""
    lattice_width = math.ceil((width - 1) / scale) + 1
    lattice_height = math.ceil((height - 1) / scale) + 1
    lattice = [
        [rng.random() for _ in range(lattice_width)]
        for _ in range(lattice_height)
    ]

    result: list[list[float]] = []
    for y in range(height):
        gy = y / scale
        y0 = min(int(gy), lattice_height - 1)
        y1 = min(y0 + 1, lattice_height - 1)
        fy = _smoothstep(gy - y0)
        row: list[float] = []
        for x in range(width):
            gx = x / scale
            x0 = min(int(gx), lattice_width - 1)
            x1 = min(x0 + 1, lattice_width - 1)
            fx = _smoothstep(gx - x0)
            top = lattice[y0][x0] * (1.0 - fx) + lattice[y0][x1] * fx
            bottom = lattice[y1][x0] * (1.0 - fx) + lattice[y1][x1] * fx
            row.append(top * (1.0 - fy) + bottom * fy)
        result.append(row)
    return result


def _build_field(
    width: int,
    height: int,
    scale: int,
    seed: int,
    label: str,
    local_irregularity: bool,
) -> list[list[float]]:
    base = _value_noise(width, height, scale, random.Random(_subseed(seed, label)))
    if not local_irregularity:
        return base

    detail = _value_noise(
        width,
        height,
        1,
        random.Random(_subseed(seed, f"{label}:local-detail")),
    )
    return [
        [min(1.0, max(0.0, base[y][x] * 0.86 + detail[y][x] * 0.14))
         for x in range(width)]
        for y in range(height)
    ]


def _classify(elevation: float, moisture: float) -> str:
    """Classify a tile using broad physical tendencies, not fixed quotas."""
    if elevation < 0.28 and moisture > 0.50:
        return "wetland"
    if elevation > 0.68 and moisture < 0.48:
        return "rocky"
    if moisture > 0.62 and elevation > 0.22:
        return "forest"
    if moisture < 0.30:
        return "other"
    return "grassland"


def generate_terrain(config: dict[str, Any], seed: int) -> TerrainWorld:
    """Generate a reproducible terrain map from an experiment config and seed."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TerrainGenerationError("Seed must be an integer.")

    environment = config.get("environment", {})
    settings = environment.get("terrain", {})
    if not settings.get("enabled", False):
        raise TerrainGenerationError(
            "Terrain generation is disabled; no fallback terrain is defined yet."
        )

    width = environment.get("width")
    height = environment.get("height")
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise TerrainGenerationError("Map width must be a positive integer.")
    if not isinstance(height, int) or isinstance(height, bool) or height < 1:
        raise TerrainGenerationError("Map height must be a positive integer.")

    try:
        elevation_min = int(settings["elevation_scale_min_tiles"])
        elevation_max = int(settings["elevation_scale_max_tiles"])
        moisture_min = int(settings["moisture_scale_min_tiles"])
        moisture_max = int(settings["moisture_scale_max_tiles"])
    except (KeyError, TypeError, ValueError) as exc:
        raise TerrainGenerationError(f"Invalid terrain scale settings: {exc}") from exc

    if not (1 <= elevation_min <= elevation_max and 1 <= moisture_min <= moisture_max):
        raise TerrainGenerationError("Terrain scale ranges must be positive and ordered.")

    scale_rng = random.Random(_subseed(seed, "scale-selection"))
    elevation_scale = scale_rng.randint(elevation_min, elevation_max)
    moisture_scale = scale_rng.randint(moisture_min, moisture_max)
    irregularity = bool(settings.get("local_irregularity", True))

    elevation = _build_field(
        width, height, elevation_scale, seed, "elevation", irregularity
    )
    moisture = _build_field(
        width, height, moisture_scale, seed, "moisture", irregularity
    )
    terrain = [
        [_classify(elevation[y][x], moisture[y][x]) for x in range(width)]
        for y in range(height)
    ]

    allowed_types = settings.get("types", list(TERRAIN_TYPES))
    if not isinstance(allowed_types, list) or set(allowed_types) != set(TERRAIN_TYPES):
        raise TerrainGenerationError(
            f"Terrain types must contain exactly: {', '.join(TERRAIN_TYPES)}."
        )

    return TerrainWorld(
        seed=seed,
        width=width,
        height=height,
        elevation_scale=elevation_scale,
        moisture_scale=moisture_scale,
        terrain=terrain,
        elevation=elevation,
        moisture=moisture,
    )
