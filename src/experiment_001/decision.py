"""Agent Policy 001: observation-grounded action selection with Q-learning."""
from __future__ import annotations
from dataclasses import dataclass
import random
from typing import Any
from .actions import ActionExecutor, ActionEvent
from .inventory import count_items
from .q_learning import QLearningAgent

@dataclass
class DecisionRecord:
    state: tuple[Any, ...]
    action: str
    action_values: dict[str, float]
    explored: bool
    event: ActionEvent
    q_update: float

class AgentController:
    """A compact epsilon-greedy policy using only the agent's observation cache.

    The environment supplies legal action outcomes, but action candidates are
    generated from visible observations and carried inventory rather than hidden
    world layers. LOOK is an explicit action; observations are not refreshed for
    free after movement.
    """
    MOVE_DELTAS=((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1))
    def __init__(self, executor: ActionExecutor, *, seed: int=1, exploration_rate: float=0.1):
        if not 0.0 <= exploration_rate <= 1.0:
            raise ValueError("exploration_rate must be between 0 and 1.")
        self.executor=executor
        cfg=executor.runtime.config["learning"]
        self.q_agent=QLearningAgent(float(cfg["learning_rate"]),float(cfg["discount_factor"]))
        self.exploration_rate=exploration_rate
        self.rng=random.Random(seed)
        self.last_observation: dict[str,Any] | None=None
        self.records:list[DecisionRecord]=[]
    def state(self) -> tuple[Any,...]:
        rt=self.executor.runtime; ag=rt.agent
        energy_bin=min(10,int(ag.energy//10)); hunger_bin=min(10,int(ag.hunger//10))
        items=tuple(sorted((s["item"],int(s["quantity"])) for s in ag.inventory))
        if self.last_observation is None:
            return ("unobserved",energy_bin,hunger_bin,items)
        origin=self.last_observation.get("agent_position",{})
        ox=int(origin.get("x",ag.x)); oy=int(origin.get("y",ag.y))
        offset=(ag.x-ox,ag.y-oy)
        tiles=[]
        for t in self.last_observation.get("visible_tiles",[]):
            rel=(int(t["x"])-ox,int(t["y"])-oy)
            tiles.append((rel,t.get("terrain"),t.get("water"),tuple(t.get("resources",[]))))
        return ("observed",energy_bin,hunger_bin,items,offset,tuple(sorted(tiles)))
    def available_actions(self) -> list[str]:
        rt=self.executor.runtime; ag=rt.agent
        if self.last_observation is None:
            return ["LOOK","WAIT","REST"]
        actions=["LOOK","WAIT","REST"]
        for dx,dy in self.MOVE_DELTAS:
            actions.append(f"MOVE:{dx},{dy}")
        for tile in self.last_observation.get("visible_tiles",[]):
            tx,ty=int(tile["x"]),int(tile["y"])
            for kind in tile.get("resources",[]):
                if kind in self.executor.RESOURCE_ITEMS:
                    actions.append(f"HARVEST:{tx},{ty}:{kind}")
            if tile.get("water") is not None:
                actions.append(f"COLLECT_WATER:{tx},{ty}")
        for item in ("berries","mushrooms","fruit","water"):
            if count_items(ag.inventory,item)>0:
                actions.append(f"USE:{item}")
        return list(dict.fromkeys(actions))
    def choose_action(self,state: tuple[Any,...],actions: list[str]) -> tuple[str,dict[str,float],bool]:
        if not actions: raise ValueError("No actions available.")
        values=self.q_agent.available_values(state,actions)
        if self.rng.random()<self.exploration_rate:
            return self.rng.choice(actions),values,True
        maximum=max(values.values())
        ties=[a for a in actions if values[a]==maximum]
        return self.rng.choice(ties),values,False
    def _execute_label(self,label: str) -> ActionEvent:
        parts=label.split(":")
        verb=parts[0]
        if verb=="MOVE":
            dx,dy=(int(v) for v in parts[1].split(","))
            return self.executor.execute("MOVE",dx=dx,dy=dy)
        if verb=="HARVEST":
            coords,kind=parts[1],parts[2]
            x,y=(int(v) for v in coords.split(","))
            return self.executor.execute("HARVEST",x=x,y=y,resource_kind=kind)
        if verb=="COLLECT_WATER":
            x,y=(int(v) for v in parts[1].split(","))
            return self.executor.execute("COLLECT_WATER",x=x,y=y)
        if verb=="USE":
            return self.executor.execute("USE",item=parts[1])
        return self.executor.execute(verb)
    def step(self, *, terminal_reward: float=0.0) -> DecisionRecord:
        state=self.state()
        actions=self.available_actions()
        chosen,values,explored=self.choose_action(state,actions)
        event=self._execute_label(chosen)
        if event.observation is not None:
            self.last_observation=event.observation
        next_state=self.state()
        next_actions=[] if event.terminal else self.available_actions()
        updated=self.q_agent.update(state,chosen,float(terminal_reward),next_state,next_actions,terminal=event.terminal)
        record=DecisionRecord(state,chosen,values,explored,event,updated)
        self.records.append(record)
        return record
    def reset_observation(self) -> None:
        """Clear per-episode observation cache; Q-values remain intact."""
        self.last_observation=None
