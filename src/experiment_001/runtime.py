"""World Runtime 001: assemble generated layers and initial agent state.

This component is a data/runtime foundation. It does not yet implement actions,
survival updates, resource interactions, or agent observations.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import copy
from typing import Any
from .terrain import TerrainWorld, generate_terrain
from .water import WaterWorld, generate_water
from .resources import ResourceWorld, generate_resources
from .spawn import SpawnPoint, generate_spawn

class WorldRuntimeError(ValueError):
    """Raised when a runtime cannot be assembled or advanced safely."""

@dataclass
class AgentState:
    x: int
    y: int
    energy: float
    hunger: float
    inventory: list[Any] = field(default_factory=list)
    inventory_capacity: int = 5
    alive: bool = True
    death_reason: str | None = None

@dataclass
class WorldRuntime:
    seed: int
    profile_id: str
    config: dict[str, Any]
    terrain: TerrainWorld
    water: WaterWorld
    resources: ResourceWorld
    spawn: SpawnPoint
    agent: AgentState
    tick: int = 0
    day: int = 1
    terminal: bool = False
    terminal_reason: str | None = None

    @property
    def ticks_per_day(self) -> int:
        return int(self.config["environment"]["ticks_per_day"])

    @property
    def maximum_ticks(self) -> int:
        return int(self.config["environment"]["maximum_ticks_per_episode"])

    @property
    def maximum_days(self) -> int:
        return int(self.config["environment"]["maximum_days"])

    @property
    def width(self) -> int:
        return self.terrain.width

    @property
    def height(self) -> int:
        return self.terrain.height

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_walkable(self, x: int, y: int) -> bool:
        """Water overlays block movement; terrain follows baseline passability."""
        if not self.in_bounds(x, y):
            return False
        if self.water.tile_features[y][x] is not None:
            return bool(self.config["environment"]["terrain"].get("water_passable", False))
        terrain_kind = self.terrain.terrain[y][x]
        if terrain_kind == "other":
            return bool(self.config["environment"]["terrain"].get("other_terrain_passable", True))
        # No other terrain categories are blocked in the baseline.
        return True

    def can_move(self, dx: int, dy: int) -> bool:
        """Check movement validity only; does not move or spend energy."""
        if not isinstance(dx, int) or isinstance(dx, bool) or not isinstance(dy, int) or isinstance(dy, bool):
            return False
        if (dx, dy) == (0, 0) or abs(dx) > 1 or abs(dy) > 1:
            return False
        nx, ny = self.agent.x + dx, self.agent.y + dy
        if not self.is_walkable(nx, ny):
            return False
        if dx != 0 and dy != 0 and not self.config["agent"].get("diagonal_corner_cutting_allowed", False):
            return self.is_walkable(self.agent.x + dx, self.agent.y) and self.is_walkable(self.agent.x, self.agent.y + dy)
        return True

    def advance_clock(self, ticks: int = 1) -> None:
        """Advance time without simulating action or survival effects."""
        if self.terminal:
            raise WorldRuntimeError("Cannot advance a terminal episode.")
        if not isinstance(ticks, int) or isinstance(ticks, bool) or ticks < 1:
            raise WorldRuntimeError("ticks must be a positive integer.")
        if self.tick + ticks > self.maximum_ticks:
            raise WorldRuntimeError("Advance would exceed maximum episode ticks.")
        self.tick += ticks
        self.day = min(self.maximum_days, ((self.tick - 1) // self.ticks_per_day) + 1)
        if self.tick >= self.maximum_ticks:
            self.terminal = True
            self.terminal_reason = "time_limit"

    def to_summary(self) -> dict[str, Any]:
        return {
            "seed": self.seed, "profile_id": self.profile_id,
            "width": self.width, "height": self.height,
            "spawn": self.spawn.to_dict(),
            "agent": {
                "x": self.agent.x, "y": self.agent.y,
                "energy": self.agent.energy, "hunger": self.agent.hunger,
                "inventory_count": len(self.agent.inventory),
                "inventory_capacity": self.agent.inventory_capacity,
                "alive": self.agent.alive,
            },
            "tick": self.tick, "day": self.day,
            "terminal": self.terminal, "terminal_reason": self.terminal_reason,
        }

def create_world_runtime(profile_id: str = "baseline_001", seed: int = 1) -> WorldRuntime:
    """Generate all world layers and initialize the agent reproducibly."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise WorldRuntimeError("World seed must be an integer.")
    from .configuration import load_configuration
    config=copy.deepcopy(load_configuration(profile_id))
    terrain=generate_terrain(config,seed)
    water=generate_water(terrain,config)
    resources=generate_resources(terrain,config)
    spawn=generate_spawn(terrain,water,resources)
    survival=config["survival"]
    slots=config["agent"]["starting_inventory_slots"]
    agent=AgentState(spawn.x,spawn.y,float(survival["starting_energy"]),float(survival["starting_hunger"]),[],int(slots))
    return WorldRuntime(seed,profile_id,config,terrain,water,resources,spawn,agent)
