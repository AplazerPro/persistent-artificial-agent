"""Deterministic water-feature generation on a layer separate from terrain.

This is deliberately stylized first-pass geography, not a physical watershed model.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import random
from typing import Any

from .terrain import TerrainWorld


class WaterGenerationError(ValueError):
    """Raised when water settings or terrain input are invalid."""


CAPACITIES = {
    "lake": 100,
    "pond": 50,
    "river": None,
    "small_source": 10,
    "wetland_water": 10,
}


@dataclass(frozen=True)
class WaterFeature:
    feature_id: str
    kind: str
    tiles: list[tuple[int, int]]
    capacity_units: int | None

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["tiles"] = [list(tile) for tile in self.tiles]
        return value


@dataclass(frozen=True)
class WaterWorld:
    seed: int
    width: int
    height: int
    features: list[WaterFeature]
    tile_features: list[list[str | None]]

    def feature_counts(self) -> dict[str, int]:
        counts = {kind: 0 for kind in CAPACITIES}
        for feature in self.features:
            counts[feature.kind] += 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "width": self.width,
            "height": self.height,
            "features": [feature.to_dict() for feature in self.features],
            "tile_features": self.tile_features,
        }


def _subseed(seed: int, label: str) -> int:
    raw = f"experiment-001:water:{seed}:{label}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def _neighbors(x: int, y: int, width: int, height: int) -> list[tuple[int, int]]:
    return [
        (nx, ny)
        for ny in range(max(0, y - 1), min(height, y + 2))
        for nx in range(max(0, x - 1), min(width, x + 2))
        if (nx, ny) != (x, y)
    ]


def _target_count(rng: random.Random, kind: str, area: int, frequency: str) -> int:
    """Select a small map-scaled count; frequency is configurable, never guaranteed."""
    scale = max(0.25, area / 400.0)
    base_probability = {"common": 0.70, "uncommon": 0.35, "rare": 0.15}.get(frequency)
    if base_probability is None:
        raise WaterGenerationError(f"Unsupported frequency for {kind}: {frequency}")
    attempts = 2 if kind == "pond" else 1
    probability = min(0.95, base_probability * scale)
    return sum(rng.random() < probability for _ in range(attempts))


def _grow_pool(
    terrain: TerrainWorld,
    rng: random.Random,
    occupied: set[tuple[int, int]],
    center: tuple[int, int],
    target: int,
) -> list[tuple[int, int]]:
    width, height = terrain.width, terrain.height
    chosen = [center]
    chosen_set = {center}
    while len(chosen) < target:
        frontier = {
            point
            for x, y in chosen
            for point in _neighbors(x, y, width, height)
            if point not in occupied and point not in chosen_set
        }
        if not frontier:
            break
        candidates = list(frontier)
        rng.shuffle(candidates)
        candidates.sort(
            key=lambda p: (
                terrain.elevation[p[1]][p[0]] * 0.65
                - terrain.moisture[p[1]][p[0]] * 0.35
                + rng.random() * 0.18
            )
        )
        point = candidates[0]
        chosen.append(point)
        chosen_set.add(point)
    return chosen


def _river_path(
    terrain: TerrainWorld,
    rng: random.Random,
    occupied: set[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Build an irregular path that descends or stays almost level.

    Small local rises of at most 0.02 are tolerated as terrain noise. Larger
    uphill steps are rejected, rather than allowing the old 0.12 rise.
    """
    width, height = terrain.width, terrain.height
    starts = [
        (x, y)
        for y in range(height)
        for x in range(width)
        if (x, y) not in occupied and terrain.elevation[y][x] >= 0.58
    ]
    if not starts:
        return []
    rng.shuffle(starts)
    start = starts[0]
    path = [start]
    seen = {start}
    current = start
    limit = max(5, min(18, (width + height) // 2))
    while len(path) < limit:
        options = [
            point for point in _neighbors(*current, width, height)
            if point not in occupied and point not in seen
        ]
        if not options:
            break

        current_elevation = terrain.elevation[current[1]][current[0]]
        admissible = [
            point for point in options
            if terrain.elevation[point[1]][point[0]] <= current_elevation + 0.02
        ]
        if not admissible:
            break

        # Prefer the lowest next tile. A small independent jitter prevents
        # identical-looking routes when several choices have similar height.
        admissible.sort(
            key=lambda p: (
                terrain.elevation[p[1]][p[0]] + rng.random() * 0.015
            )
        )
        nxt = admissible[0]
        path.append(nxt)
        seen.add(nxt)
        current = nxt
        if len(path) >= 5 and terrain.elevation[current[1]][current[0]] < 0.28:
            break
    return path if len(path) >= 5 else []


def generate_water(terrain: TerrainWorld, config: dict[str, Any], seed: int | None = None) -> WaterWorld:
    """Generate reproducible lakes, ponds, rivers and small water sources.

    Water overlays terrain but never changes terrain classification or its
    elevation/moisture fields. Wetland water is a distinct, sparse feature:
    wetland terrain alone does not imply accessible water.
    """
    actual_seed = terrain.seed if seed is None else seed
    if not isinstance(actual_seed, int) or isinstance(actual_seed, bool):
        raise WaterGenerationError("Water seed must be an integer.")
    if not isinstance(terrain, TerrainWorld):
        raise WaterGenerationError("A generated TerrainWorld is required.")

    settings = config.get("environment", {}).get("water_generation", {})
    width, height = terrain.width, terrain.height
    empty_layer = [[None for _ in range(width)] for _ in range(height)]
    if not settings.get("enabled", False):
        return WaterWorld(actual_seed, width, height, [], empty_layer)

    rng = random.Random(_subseed(actual_seed, "placement"))
    occupied: set[tuple[int, int]] = set()
    features: list[WaterFeature] = []

    def add(kind: str, tiles: list[tuple[int, int]]) -> None:
        if not tiles:
            return
        feature_id = f"{kind}_{sum(1 for f in features if f.kind == kind) + 1:03d}"
        features.append(WaterFeature(feature_id, kind, tiles, CAPACITIES[kind]))
        occupied.update(tiles)

    area = width * height
    for kind, key in (("lake", "lakes"), ("pond", "ponds")):
        kind_settings = settings.get(key, {})
        if not kind_settings.get("enabled", False):
            continue
        count = _target_count(
            random.Random(_subseed(actual_seed, key)),
            kind,
            area,
            kind_settings.get("frequency", "common"),
        )
        for _ in range(count):
            candidates = [
                (x, y) for y in range(height) for x in range(width)
                if (x, y) not in occupied
                and terrain.moisture[y][x] >= 0.40
                and terrain.elevation[y][x] <= (0.48 if kind == "lake" else 0.62)
            ]
            if not candidates:
                break
            candidates.sort(
                key=lambda p: terrain.elevation[p[1]][p[0]]
                - terrain.moisture[p[1]][p[0]] * 0.25
            )
            pool_rng = random.Random(_subseed(actual_seed, f"{key}:{len(features)}"))
            candidate_pool = candidates[:max(1, min(12, len(candidates)))]
            pool_rng.shuffle(candidate_pool)
            target = pool_rng.randint(8, 16) if kind == "lake" else pool_rng.randint(3, 7)
            minimum_size = 8 if kind == "lake" else 3
            for center in candidate_pool:
                tiles = _grow_pool(terrain, pool_rng, occupied, center, target)
                if len(tiles) >= minimum_size:
                    add(kind, tiles)
                    break

    river_settings = settings.get("rivers", {})
    if river_settings.get("enabled", False):
        count = _target_count(
            random.Random(_subseed(actual_seed, "rivers")),
            "river",
            area,
            river_settings.get("frequency", "uncommon"),
        )
        for index in range(count):
            path = _river_path(
                terrain,
                random.Random(_subseed(actual_seed, f"river:{index}")),
                occupied,
            )
            add("river", path)

    source_settings = settings.get("small_sources", {})
    if source_settings.get("enabled", False):
        count = _target_count(
            random.Random(_subseed(actual_seed, "small-sources")),
            "small_source",
            area,
            source_settings.get("frequency", "rare"),
        )
        candidates = [
            (x, y) for y in range(height) for x in range(width)
            if (x, y) not in occupied and terrain.moisture[y][x] >= 0.58
        ]
        rng.shuffle(candidates)
        for point in candidates[:count]:
            add("small_source", [point])

    wetland_settings = settings.get("wetland_water", {})
    if wetland_settings.get("enabled", False):
        probability = wetland_settings.get("tile_probability", 0.08)
        if (
            not isinstance(probability, (int, float))
            or isinstance(probability, bool)
            or not 0.0 <= probability <= 1.0
        ):
            raise WaterGenerationError(
                "Wetland-water tile_probability must be between 0 and 1."
            )
        wetland_rng = random.Random(_subseed(actual_seed, "wetland-water"))
        candidates = [
            (x, y) for y in range(height) for x in range(width)
            if (x, y) not in occupied
            and terrain.terrain[y][x] == "wetland"
            and terrain.moisture[y][x] > 0.50
            and terrain.elevation[y][x] < 0.28
        ]
        for point in candidates:
            if wetland_rng.random() < probability:
                add("wetland_water", [point])

    tile_features: list[list[str | None]] = [[None for _ in range(width)] for _ in range(height)]
    for feature in features:
        for x, y in feature.tiles:
            tile_features[y][x] = feature.feature_id

    return WaterWorld(actual_seed, width, height, features, tile_features)
