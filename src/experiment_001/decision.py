"""Agent Policy 001: observation-grounded action selection with Q-learning."""
from __future__ import annotations
from dataclasses import dataclass
import random
import json
from pathlib import Path
from typing import Any, Callable
from .actions import ActionExecutor, ActionEvent
from .inventory import count_items
from .q_learning import QLearningAgent

def _encode(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_encode(v) for v in value]
    if isinstance(value, list):
        return [_encode(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _encode(v) for k, v in value.items()}
    return value

def _decode(value: Any) -> Any:
    if isinstance(value, list):
        return tuple(_decode(v) for v in value)
    if isinstance(value, dict):
        return {k: _decode(v) for k, v in value.items()}
    return value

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
    def __init__(self, executor: ActionExecutor, *, seed: int=1, exploration_rate: float=0.1, learning_enabled: bool=True):
        if not 0.0 <= exploration_rate <= 1.0:
            raise ValueError("exploration_rate must be between 0 and 1.")
        self.executor=executor
        cfg=executor.runtime.config["learning"]
        self.q_agent=QLearningAgent(float(cfg["learning_rate"]),float(cfg["discount_factor"]))
        self.exploration_rate=exploration_rate
        self.learning_enabled=bool(learning_enabled)
        self.rng=random.Random(seed)
        self.last_observation: dict[str,Any] | None=None
        self.records:list[DecisionRecord]=[]
        self.action_counts: dict[tuple[tuple[Any,...],str],int]={}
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
        if self.learning_enabled:
            values=self.q_agent.available_values(state,actions)
        else:
            known=self.q_agent.q_values.get(state,{})
            values={action:known.get(action,0.0) for action in actions}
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
    def step(self, *, terminal_reward: float=0.0, terminal_reward_fn: Callable[[ActionEvent],float] | None=None) -> DecisionRecord:
        state=self.state()
        actions=self.available_actions()
        chosen,values,explored=self.choose_action(state,actions)
        count_key=(state,chosen)
        self.action_counts[count_key]=self.action_counts.get(count_key,0)+1
        event=self._execute_label(chosen)
        if event.observation is not None:
            self.last_observation=event.observation
        next_state=self.state()
        next_actions=[] if event.terminal else self.available_actions()
        reward=float(terminal_reward_fn(event)) if event.terminal and terminal_reward_fn is not None else float(terminal_reward)
        updated=(self.q_agent.update(state,chosen,reward,next_state,next_actions,terminal=event.terminal)
                 if self.learning_enabled else 0.0)
        record=DecisionRecord(state,chosen,values,explored,event,updated)
        self.records.append(record)
        return record
    def reset_episode(self) -> None:
        """Clear episode-local observation and decision records; learning persists."""
        self.last_observation=None
        self.records.clear()

    def save_checkpoint(self, path: str | Path) -> None:
        """Atomically save Q-values, action counts, and RNG state as JSON."""
        payload={
            "checkpoint_version":1,
            "profile_id":self.executor.runtime.profile_id,
            "learning_rate":self.q_agent.learning_rate,
            "discount_factor":self.q_agent.discount_factor,
            "exploration_rate":self.exploration_rate,
            "update_count":self.q_agent.update_count,
            "q_values":[{"state":_encode(state),"values":dict(values)}
                for state,values in self.q_agent.q_values.items()],
            "action_counts":[{"state":_encode(state),"action":action,"count":count}
                for (state,action),count in self.action_counts.items()],
            "rng_state":_encode(self.rng.getstate()),
        }
        target=Path(path)
        target.parent.mkdir(parents=True,exist_ok=True)
        temp=target.with_suffix(target.suffix+".tmp")
        temp.write_text(json.dumps(payload,indent=2,sort_keys=True),encoding="utf-8")
        temp.replace(target)

    def load_checkpoint(self, path: str | Path) -> None:
        """Load a checkpoint after validating version and learning parameters."""
        payload=json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("checkpoint_version")!=1:
            raise ValueError("Unsupported learning checkpoint version.")
        if payload.get("profile_id")!=self.executor.runtime.profile_id:
            raise ValueError("Checkpoint profile does not match the active profile.")
        if float(payload["learning_rate"])!=self.q_agent.learning_rate or float(payload["discount_factor"])!=self.q_agent.discount_factor:
            raise ValueError("Checkpoint learning parameters do not match the active profile.")
        if float(payload["exploration_rate"])!=self.exploration_rate:
            raise ValueError("Checkpoint exploration rate does not match the controller.")
        self.q_agent.q_values.clear()
        for row in payload.get("q_values",[]):
            state=_decode(row["state"])
            self.q_agent.q_values[state].update({str(a):float(v) for a,v in row["values"].items()})
        self.q_agent.update_count=int(payload.get("update_count",0))
        self.action_counts.clear()
        for row in payload.get("action_counts",[]):
            key=(_decode(row["state"]),str(row["action"]))
            self.action_counts[key]=int(row["count"])
        self.rng.setstate(_decode(payload["rng_state"]))
