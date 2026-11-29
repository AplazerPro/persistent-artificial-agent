"""Deterministic random spawn selection for Experiment 001."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib, random
from typing import Any
from .terrain import TerrainWorld
from .water import WaterWorld
from .resources import ResourceWorld
class SpawnGenerationError(ValueError):
    """Raised when spawn inputs cannot produce a valid spawn point."""
@dataclass(frozen=True)
class SpawnPoint:
    seed: int
    x: int
    y: int
    width: int
    height: int
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
def _subseed(seed: int) -> int:
    raw=f"experiment-001:spawn:{seed}:selection".encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],"big")
def generate_spawn(terrain: TerrainWorld, water: WaterWorld, resources: ResourceWorld, seed: int | None = None) -> SpawnPoint:
    """Select uniformly from all map tiles; no terrain/resource/water optimization."""
    actual_seed=terrain.seed if seed is None else seed
    if not isinstance(actual_seed,int) or isinstance(actual_seed,bool):
        raise SpawnGenerationError("Spawn seed must be an integer.")
    if not isinstance(terrain,TerrainWorld) or not isinstance(water,WaterWorld) or not isinstance(resources,ResourceWorld):
        raise SpawnGenerationError("Generated terrain, water, and resources are required.")
    dimensions=(terrain.width,terrain.height)
    if (water.width,water.height)!=dimensions or (resources.width,resources.height)!=dimensions:
        raise SpawnGenerationError("Terrain, water, and resource dimensions must match.")
    if terrain.seed!=actual_seed or water.seed!=actual_seed or resources.seed!=actual_seed:
        raise SpawnGenerationError("Terrain, water, resources, and spawn must use the same seed.")
    if terrain.width<=0 or terrain.height<=0:
        raise SpawnGenerationError("Map dimensions must be positive.")
    rng=random.Random(_subseed(actual_seed))
    return SpawnPoint(actual_seed,rng.randrange(terrain.width),rng.randrange(terrain.height),terrain.width,terrain.height)
