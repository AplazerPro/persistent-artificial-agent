"""Deterministic resource placement on a layer separate from terrain and water.

Resource Generator 001 creates resource platforms and initial stock. It does not
implement harvesting, inventory, or agent interaction.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import random
from typing import Any

from .terrain import TerrainWorld


class ResourceGenerationError(ValueError):
    """Raised when resource settings or inputs are invalid."""


RESOURCE_TYPES = (
    "berry_bush",
    "mushroom_patch",
    "fruit_tree",
    "wood_tree",
    "stone_deposit",
    "seed_plant",
)

RESOURCE_DEFINITIONS: dict[str, dict[str, Any]] = {
    "berry_bush": {
        "base_probability": 0.05, "yield_per_cycle": 6, "initial_stock": 6,
        "max_stock": 15, "recovery_days": 10, "growth_days": 10,
        "renewable": True, "cluster": {"individual": 0.55, "small": 0.35, "large": 0.10},
        "terrain": {"grassland": 1.0, "forest": 1.25, "rocky": 0.6, "wetland": 1.1, "other": 0.7},
    },
    "mushroom_patch": {
        "base_probability": 0.04, "yield_per_cycle": 8, "initial_stock": 8,
        "max_stock": 8, "recovery_days": 3, "growth_days": 20,
        "renewable": True, "cluster": {"individual": 0.65, "small": 0.28, "large": 0.07},
        "terrain": {"grassland": 0.7, "forest": 1.6, "rocky": 0.6, "wetland": 1.25, "other": 0.6},
    },
    "fruit_tree": {
        "base_probability": 0.02, "yield_per_cycle": 3, "initial_stock": 3,
        "max_stock": 15, "recovery_days": 30, "growth_days": 20,
        "renewable": True, "cluster": {"individual": 0.75, "small": 0.21, "large": 0.04},
        "terrain": {"grassland": 1.1, "forest": 1.3, "rocky": 0.4, "wetland": 0.8, "other": 0.6},
    },
    "wood_tree": {
        "base_probability": 0.08, "yield_per_cycle": 7, "initial_stock": 7,
        "max_stock": 7, "recovery_days": 30, "growth_days": 0,
        "renewable": True, "cluster": {"individual": 0.40, "small": 0.40, "large": 0.20},
        "terrain": {"grassland": 1.0, "forest": 1.7, "rocky": 0.3, "wetland": 0.8, "other": 0.5},
    },
    "stone_deposit": {
        "base_probability": 0.04, "yield_per_cycle": 10, "initial_stock": 10,
        "max_stock": 10, "recovery_days": 0, "growth_days": 0,
        "renewable": False, "cluster": {"individual": 0.60, "small": 0.30, "large": 0.10},
        "terrain": {"grassland": 0.8, "forest": 0.8, "rocky": 1.7, "wetland": 0.6, "other": 1.1},
    },
    "seed_plant": {
        "base_probability": 0.03, "yield_per_cycle": 3, "initial_stock": 3,
        "max_stock": 3, "recovery_days": 50, "growth_days": 0,
        "renewable": True, "cluster": {"individual": 0.70, "small": 0.25, "large": 0.05},
        "terrain": {"grassland": 1.3, "forest": 0.8, "rocky": 0.5, "wetland": 1.1, "other": 0.8},
    },
}

CLUSTER_PLATFORM_RANGES = {
    "individual": (1, 1, 0),
    "small": (2, 3, 2),
    "large": (4, 6, 4),
}


@dataclass(frozen=True)
class ResourcePlatform:
    platform_id: str
    kind: str
    x: int
    y: int
    cluster_id: str
    cluster_type: str
    initial_stock: int
    max_stock: int
    yield_per_cycle: int
    recovery_days: int
    growth_days: int
    renewable: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ResourceWorld:
    seed: int
    width: int
    height: int
    platforms: list[ResourcePlatform]
    tile_platforms: list[list[list[str]]]

    def platform_counts(self) -> dict[str, int]:
        counts = {kind: 0 for kind in RESOURCE_TYPES}
        for platform in self.platforms:
            counts[platform.kind] += 1
        return counts

    def cluster_counts(self) -> dict[str, dict[str, int]]:
        result = {kind: {"individual": 0, "small": 0, "large": 0} for kind in RESOURCE_TYPES}
        seen: set[tuple[str, str]] = set()
        for platform in self.platforms:
            key = (platform.kind, platform.cluster_id)
            if key not in seen:
                result[platform.kind][platform.cluster_type] += 1
                seen.add(key)
        return result

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed, "width": self.width, "height": self.height,
            "platforms": [platform.to_dict() for platform in self.platforms],
            "tile_platforms": self.tile_platforms,
        }


def _subseed(seed: int, label: str) -> int:
    raw = f"experiment-001:resources:{seed}:{label}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def _neighbors(point: tuple[int, int], width: int, height: int, radius: int) -> list[tuple[int, int]]:
    x, y = point
    return [
        (nx, ny)
        for ny in range(max(0, y - radius), min(height, y + radius + 1))
        for nx in range(max(0, x - radius), min(width, x + radius + 1))
        if (nx, ny) != point
    ]


def _suitability(kind: str, terrain_type: str, strength: str) -> float:
    multipliers = RESOURCE_DEFINITIONS[kind]["terrain"]
    modifier = multipliers.get(terrain_type, 1.0)
    blend = {"weak": 0.25, "moderate": 0.5, "strong": 1.0}.get(strength)
    if blend is None:
        raise ResourceGenerationError(f"Unsupported terrain suitability strength: {strength}")
    return max(0.0, 1.0 + blend * (modifier - 1.0))


def _weighted_pick(rng: random.Random, candidates: list[tuple[int, int]], weights: list[float]) -> tuple[int, int]:
    total = sum(weights)
    if not candidates:
        raise ResourceGenerationError("Cannot select from an empty cluster candidate list.")
    if total <= 0:
        return rng.choice(candidates)
    threshold = rng.random() * total
    running = 0.0
    for candidate, weight in zip(candidates, weights):
        running += weight
        if running >= threshold:
            return candidate
    return candidates[-1]


def generate_resources(terrain: TerrainWorld, config: dict[str, Any], seed: int | None = None) -> ResourceWorld:
    """Create resource platforms using separate deterministic RNG streams per type."""
    if not isinstance(terrain, TerrainWorld):
        raise ResourceGenerationError("A generated TerrainWorld is required.")
    actual_seed = terrain.seed if seed is None else seed
    if not isinstance(actual_seed, int) or isinstance(actual_seed, bool):
        raise ResourceGenerationError("Resource seed must be an integer.")

    settings = config.get("environment", {}).get("resources", {})
    width, height = terrain.width, terrain.height
    strength = settings.get("terrain_suitability_strength", "moderate")
    probabilities = settings.get("base_placement_event_probabilities", {})
    cluster_probabilities = settings.get("cluster_probabilities", {})
    cluster_settings = settings.get("clusters", {})
    small_min = cluster_settings.get("small_min_platforms", 2)
    small_max = cluster_settings.get("small_max_platforms", 3)
    small_radius = cluster_settings.get("small_max_radius_tiles", 2)
    large_min = cluster_settings.get("large_min_platforms", 4)
    large_max = cluster_settings.get("large_max_platforms", 6)
    large_radius = cluster_settings.get("large_max_radius_tiles", 4)
    if not (1 <= small_min <= small_max and 1 <= large_min <= large_max):
        raise ResourceGenerationError("Cluster platform size ranges are invalid.")
    if not (1 <= small_radius <= 10 and 1 <= large_radius <= 20):
        raise ResourceGenerationError("Cluster radius settings are invalid.")

    platforms: list[ResourcePlatform] = []
    occupied_by_kind: dict[str, set[tuple[int, int]]] = {kind: set() for kind in RESOURCE_TYPES}
    cluster_counter: dict[str, int] = {kind: 0 for kind in RESOURCE_TYPES}
    platform_counter: dict[str, int] = {kind: 0 for kind in RESOURCE_TYPES}

    for kind in RESOURCE_TYPES:
        definition = RESOURCE_DEFINITIONS[kind]
        probability = probabilities.get(kind, definition["base_probability"])
        if (not isinstance(probability, (int, float)) or isinstance(probability, bool)
                or not 0 <= probability <= 1):
            raise ResourceGenerationError(f"Invalid base placement probability for {kind}: {probability}")
        cluster_mix = cluster_probabilities.get(kind, definition["cluster"])
        if set(cluster_mix) != {"individual", "small", "large"}:
            raise ResourceGenerationError(f"Cluster probabilities for {kind} must define individual/small/large.")
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0 for v in cluster_mix.values()):
            raise ResourceGenerationError(f"Cluster probabilities for {kind} must be non-negative numbers.")
        if abs(sum(cluster_mix.values()) - 1.0) > 1e-9:
            raise ResourceGenerationError(f"Cluster probabilities for {kind} must sum to 1.")

        rng = random.Random(_subseed(actual_seed, kind))
        placement_events = [
            (x, y) for y in range(height) for x in range(width)
            if rng.random() < min(1.0, probability * _suitability(kind, terrain.terrain[y][x], strength))
        ]
        rng.shuffle(placement_events)

        for center in placement_events:
            if center in occupied_by_kind[kind]:
                continue
            cluster_type = rng.choices(
                ["individual", "small", "large"],
                weights=[cluster_mix["individual"], cluster_mix["small"], cluster_mix["large"]],
                k=1,
            )[0]
            minimum, maximum, radius = CLUSTER_PLATFORM_RANGES[cluster_type]
            if cluster_type == "small":
                minimum, maximum, radius = small_min, small_max, small_radius
            elif cluster_type == "large":
                minimum, maximum, radius = large_min, large_max, large_radius
            target = rng.randint(minimum, maximum)
            cluster_counter[kind] += 1
            cluster_id = f"{kind}_cluster_{cluster_counter[kind]:03d}"

            candidates = [
                point for point in _neighbors(center, width, height, radius)
                if point not in occupied_by_kind[kind]
            ]
            # Weighted sampling without replacement balances terrain preference
            # with distance, allowing irregular gaps rather than dense shapes.
            chosen = [center]
            while len(chosen) < target and candidates:
                weights = []
                for x, y in candidates:
                    distance = max(abs(x - center[0]), abs(y - center[1]))
                    distance_weight = {1: 1.0, 2: 0.75, 3: 0.50, 4: 0.30}.get(distance, 0.15)
                    weights.append(_suitability(kind, terrain.terrain[y][x], strength) * distance_weight)
                point = _weighted_pick(rng, candidates, weights)
                chosen.append(point)
                candidates.remove(point)

            for x, y in chosen:
                platform_counter[kind] += 1
                platform_id = f"{kind}_{platform_counter[kind]:04d}"
                platforms.append(ResourcePlatform(
                    platform_id=platform_id, kind=kind, x=x, y=y,
                    cluster_id=cluster_id, cluster_type=cluster_type,
                    initial_stock=definition["initial_stock"],
                    max_stock=definition["max_stock"],
                    yield_per_cycle=definition["yield_per_cycle"],
                    recovery_days=definition["recovery_days"],
                    growth_days=definition["growth_days"],
                    renewable=definition["renewable"],
                ))
                occupied_by_kind[kind].add((x, y))

    tile_platforms: list[list[list[str]]] = [[[] for _ in range(width)] for _ in range(height)]
    for platform in platforms:
        tile_platforms[platform.y][platform.x].append(platform.platform_id)
    return ResourceWorld(actual_seed, width, height, platforms, tile_platforms)
