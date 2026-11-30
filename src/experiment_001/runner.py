"""Episode Runner 001: terminal-only reward, bounded execution, and summaries."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from .runtime import create_world_runtime, WorldRuntime
from .actions import ActionExecutor
from .decision import AgentController
from .learning_audit import audit_learning_controller

@dataclass
class EpisodeResult:
    seed: int
    profile_id: str
    terminal: bool
    terminal_reason: str | None
    ticks: int
    days: int
    survival_fraction: float
    final_energy: float
    final_hunger: float
    quality_score: float
    terminal_reward: float | None
    action_count: int
    action_counts: dict[str,int]
    successful_actions: int
    failed_actions: int
    harvested_items: dict[str,int]
    collected_water: int
    consumed_items: dict[str,int]
    rest_energy_recovered: float
    regrowth_events: int
    trace: list[dict[str,Any]] | None = None
    def to_dict(self) -> dict[str,Any]:
        return asdict(self)

def terminal_reward(runtime: WorldRuntime) -> tuple[float,float,float]:
    """Approved terminal-only reward calculation: return reward, D, Q."""
    cfg=runtime.config["reward"]; survival=runtime.config["survival"]
    duration=max(0.0,min(1.0,runtime.tick/runtime.maximum_ticks))
    energy_ratio=max(0.0,min(1.0,runtime.agent.energy/float(survival["maximum_energy"])))
    hunger_ratio=max(0.0,min(1.0,runtime.agent.hunger/float(survival["maximum_hunger"])))
    quality=(energy_ratio+(1.0-hunger_ratio))/2.0
    if runtime.agent.alive and runtime.terminal_reason=="time_limit":
        reward=float(cfg["success_base"])+float(cfg["success_quality_weight"])*quality
    else:
        reward=float(cfg["death_base"])+float(cfg["death_survival_weight"])*duration+float(cfg["death_quality_weight"])*quality
    return reward,duration,quality

class ExperimentRunner:
    """Runs episodes sequentially while retaining Q-table/action-count memory."""
    def __init__(self, profile_id: str="baseline_001", *, exploration_rate: float=0.1,
                 checkpoint_path: str|Path|None=None, learning_enabled: bool=True):
        self.profile_id=profile_id
        self.exploration_rate=exploration_rate
        self.checkpoint_path=Path(checkpoint_path) if checkpoint_path is not None else None
        self.learning_enabled=bool(learning_enabled)
        self.controller:AgentController|None=None
        self.episodes_completed=0
        self.total_actions=0
        self._resume_path:Path|None=None
    def load_checkpoint(self,path: str|Path) -> None:
        if not self.learning_enabled:
            raise ValueError("Control condition cannot load a learning checkpoint.")
        self._resume_path=Path(path)
        self.controller=None
    def save_checkpoint(self,path: str|Path|None=None) -> None:
        target=Path(path) if path is not None else self.checkpoint_path
        if target is None or self.controller is None:
            raise ValueError("A checkpoint path and active learning controller are required.")
        self.controller.save_checkpoint(target)
    def run_episode(self,seed: int, *, max_actions: int|None=None, keep_trace: bool=False) -> EpisodeResult:
        runtime=create_world_runtime(self.profile_id,seed)
        executor=ActionExecutor(runtime)
        agent_seed=seed+0xA17
        controller=AgentController(executor,seed=agent_seed,exploration_rate=self.exploration_rate,learning_enabled=self.learning_enabled)
        if self.controller is not None:
            if self.learning_enabled:
                controller.q_agent.q_values=self.controller.q_agent.q_values
                controller.q_agent.update_count=self.controller.q_agent.update_count
            controller.action_counts=self.controller.action_counts
            controller.rng.setstate(self.controller.rng.getstate())
        elif self._resume_path is not None:
            controller.load_checkpoint(self._resume_path)
            self._resume_path=None
        self.controller=controller
        limit=runtime.maximum_ticks if max_actions is None else max(1,min(int(max_actions),runtime.maximum_ticks))
        action_counts:dict[str,int]={}; harvested:dict[str,int]={}; consumed:dict[str,int]={}
        successful=failed=water=regrowth=0; rest_gain=0.0; trace=[]
        executed=0
        while not runtime.terminal and executed<limit:
            record=controller.step(terminal_reward_fn=lambda ev: terminal_reward(runtime)[0])
            event=record.event; executed+=1
            action_counts[record.action]=action_counts.get(record.action,0)+1
            successful+=int(event.success); failed+=int(not event.success)
            change=event.inventory_change or {}
            if "added_item" in change:
                key=str(change["added_item"]); harvested[key]=harvested.get(key,0)+int(change.get("quantity",0))
            if change.get("collected_item")=="water": water+=int(change.get("quantity",0))
            if "used_item" in change:
                key=str(change["used_item"]); consumed[key]=consumed.get(key,0)+1
            rest_gain+=float(change.get("rest_energy_gain",0.0))
            regrowth+=len(event.regenerated_resources or [])
            if keep_trace:
                trace.append({"decision_action":record.action,"explored":record.explored,
                    "q_values":record.action_values,"q_update":record.q_update,"event":event.to_dict()})
            else:
                controller.records.clear()
                executor.events.clear()
        self.episodes_completed+=1; self.total_actions+=executed
        reward=None; duration=runtime.tick/runtime.maximum_ticks; quality=0.0
        if runtime.terminal:
            reward,duration,quality=terminal_reward(runtime)
        else:
            energy_ratio=runtime.agent.energy/float(runtime.config["survival"]["maximum_energy"])
            hunger_ratio=runtime.agent.hunger/float(runtime.config["survival"]["maximum_hunger"])
            quality=(max(0.0,min(1.0,energy_ratio))+1.0-max(0.0,min(1.0,hunger_ratio)))/2.0
        result=EpisodeResult(seed,self.profile_id,runtime.terminal,
            runtime.terminal_reason if runtime.terminal else "technical_interruption:max_actions",
            runtime.tick,runtime.day,duration,runtime.agent.energy,runtime.agent.hunger,quality,reward,
            executed,action_counts,successful,failed,harvested,water,consumed,round(rest_gain,4),regrowth,
            trace if keep_trace else None)
        if self.checkpoint_path is not None and self.learning_enabled:
            self.save_checkpoint()
        return result
    def run_many(self,seeds:list[int], *, max_actions_per_episode: int|None=None, keep_trace: bool=False) -> list[EpisodeResult]:
        return [self.run_episode(seed,max_actions=max_actions_per_episode,keep_trace=keep_trace) for seed in seeds]
    def learning_summary(self) -> dict[str,Any]:
        if self.controller is None:
            return {"condition":"learning" if self.learning_enabled else "control","learning_enabled":self.learning_enabled,"episodes_completed":self.episodes_completed,"total_actions":self.total_actions,"learning_loaded":False}
        q=self.controller.q_agent
        return {"condition":"learning" if self.learning_enabled else "control","learning_enabled":self.learning_enabled,"episodes_completed":self.episodes_completed,"total_actions":self.total_actions,
            "q_state_count":len(q.q_values),"q_entry_count":sum(len(v) for v in q.q_values.values()),
            "q_update_count":q.update_count,"state_action_visit_count":sum(self.controller.action_counts.values()),
            "learning_influence_audit":audit_learning_controller(self.controller)}
