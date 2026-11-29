"""Action System 001: execute WAIT, LOOK, and MOVE with survival accounting.

LOOK is intentionally an observation placeholder until Perception 001 exists.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

from .runtime import WorldRuntime, WorldRuntimeError


@dataclass
class ActionEvent:
    tick_before: int
    tick_after: int
    action: str
    parameters: dict[str, Any]
    success: bool
    failure_reason: str | None
    energy_before: float
    energy_after: float
    hunger_before: float
    hunger_after: float
    energy_cost: float
    position_before: tuple[int, int]
    position_after: tuple[int, int]
    terminal: bool
    terminal_reason: str | None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["position_before"] = list(self.position_before)
        data["position_after"] = list(self.position_after)
        return data


class ActionSystemError(ValueError):
    """Raised for unsupported actions or invalid executor requests."""


class ActionExecutor:
    """Executes supported actions and records deterministic per-action events."""

    SUPPORTED = {"WAIT", "LOOK", "MOVE"}

    def __init__(self, runtime: WorldRuntime):
        self.runtime = runtime
        self.consecutive_look_actions = 0
        self.energy_zero_ticks = 0
        self.hunger_max_ticks = 0
        self.events: list[ActionEvent] = []

    def execute(self, action: str, *, dx: int | None = None, dy: int | None = None) -> ActionEvent:
        if self.runtime.terminal or not self.runtime.agent.alive:
            raise ActionSystemError("Cannot execute actions after the episode has ended.")
        if not isinstance(action, str):
            raise ActionSystemError("Action name must be a string.")
        action_name = action.strip().upper()
        if action_name not in self.SUPPORTED:
            raise ActionSystemError(f"Unsupported action: {action_name}")

        rt = self.runtime
        agent = rt.agent
        before_tick = rt.tick
        before_energy = agent.energy
        before_hunger = agent.hunger
        before_pos = (agent.x, agent.y)
        cost = 0.0
        success = True
        failure_reason: str | None = None
        parameters: dict[str, Any] = {}

        if action_name == "MOVE":
            parameters = {"dx": dx, "dy": dy}
            valid_direction = (
                isinstance(dx, int) and not isinstance(dx, bool)
                and isinstance(dy, int) and not isinstance(dy, bool)
            )
            if not valid_direction or not rt.can_move(dx, dy):
                success = False
                failure_reason = "invalid_direction_or_blocked"
                self.consecutive_look_actions = 0
            else:
                cost = float(rt.config["agent"]["movement_energy_cost_diagonal" if dx and dy else "movement_energy_cost_straight"])
                agent.x += dx
                agent.y += dy
                agent.energy = max(0.0, agent.energy - cost)
                self.consecutive_look_actions = 0

        elif action_name == "LOOK":
            self.consecutive_look_actions += 1
            free_count = int(rt.config["agent"]["look_free_consecutive_actions"])
            every_fifth_cost = float(rt.config["agent"]["look_energy_cost_each_fifth_consecutive"])
            if self.consecutive_look_actions > free_count and self.consecutive_look_actions % (free_count + 1) == 0:
                cost = every_fifth_cost
                agent.energy = max(0.0, agent.energy - cost)
            # No observation is returned until Perception 001 is implemented.

        elif action_name == "WAIT":
            self.consecutive_look_actions = 0

        # Every recognized action, including failed movement, advances exactly one tick.
        rt.advance_clock(1)
        survival = rt.config["survival"]
        precision = int(survival["internal_precision_decimal_places"])
        agent.hunger = min(
            float(survival["maximum_hunger"]),
            agent.hunger + float(survival["hunger_increase_per_tick"]),
        )
        agent.energy = round(agent.energy, precision)
        agent.hunger = round(agent.hunger, precision)

        if agent.energy <= 0:
            self.energy_zero_ticks += 1
        else:
            self.energy_zero_ticks = 0
        if agent.hunger >= float(survival["maximum_hunger"]):
            self.hunger_max_ticks += 1
        else:
            self.hunger_max_ticks = 0

        death_reasons: list[str] = []
        if self.energy_zero_ticks >= int(survival["energy_death_grace_ticks"]):
            death_reasons.append("energy_depleted")
        if self.hunger_max_ticks >= int(survival["hunger_death_grace_ticks"]):
            death_reasons.append("hunger_maximum")
        if death_reasons:
            agent.alive = False
            agent.death_reason = "+".join(death_reasons)
            rt.terminal = True
            rt.terminal_reason = "death:" + agent.death_reason

        event = ActionEvent(
            tick_before=before_tick,
            tick_after=rt.tick,
            action=action_name,
            parameters=parameters,
            success=success,
            failure_reason=failure_reason,
            energy_before=before_energy,
            energy_after=agent.energy,
            hunger_before=before_hunger,
            hunger_after=agent.hunger,
            energy_cost=cost,
            position_before=before_pos,
            position_after=(agent.x, agent.y),
            terminal=rt.terminal,
            terminal_reason=rt.terminal_reason,
        )
        self.events.append(event)
        return event

    def event_log(self) -> list[dict[str, Any]]:
        return [event.to_dict() for event in self.events]
