"""Action System 001 + interaction integration: observations, resources, and inventory."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any
from .runtime import WorldRuntime
from .perception import PerceptionSystem, PerceptionError
from .inventory import add_item, remove_item, count_items, inventory_snapshot

FOOD_EFFECTS = {
    "berries": {"energy": 6.0, "hunger": 4.0},
    "mushrooms": {"energy": 5.0, "hunger": 2.0},
    "fruit": {"energy": 10.0, "hunger": 7.0},
}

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
    observation: dict[str, Any] | None = None
    inventory_before: list[dict[str, Any]] | None = None
    inventory_after: list[dict[str, Any]] | None = None
    inventory_change: dict[str, Any] | None = None
    day_before: int = 1
    day_after: int = 1
    regenerated_resources: list[dict[str, Any]] | None = None
    def to_dict(self) -> dict[str, Any]:
        data=asdict(self)
        data["position_before"]=list(self.position_before)
        data["position_after"]=list(self.position_after)
        return data

class ActionSystemError(ValueError):
    """Invalid or unsupported action request."""

class ActionExecutor:
    SUPPORTED={"WAIT","LOOK","MOVE","HARVEST","PICK_UP","DROP","USE","COLLECT_WATER","REST"}
    RESOURCE_ITEMS={"berry_bush":"berries","mushroom_patch":"mushrooms","fruit_tree":"fruit",
        "wood_tree":"wood","stone_deposit":"stone","seed_plant":"seeds"}
    def __init__(self, runtime: WorldRuntime):
        self.runtime=runtime
        self.consecutive_look_actions=0
        self.energy_zero_ticks=0
        self.hunger_max_ticks=0
        self.events:list[ActionEvent]=[]
        self.perception=PerceptionSystem(int(runtime.config["agent"].get("perception_radius_chebyshev",2)))
    def _platform(self, platform_id: str|None, x: int|None, y: int|None, kind: str|None=None):
        rt=self.runtime
        if platform_id:
            return next((p for p in rt.resources.platforms if p.platform_id==platform_id and (kind is None or p.kind==kind)),None)
        tx=rt.agent.x if x is None else x; ty=rt.agent.y if y is None else y
        if not rt.in_bounds(tx,ty): return None
        ids=rt.resources.tile_platforms[ty][tx]
        return next((p for p in rt.resources.platforms if p.platform_id in ids and (kind is None or p.kind==kind)),None)
    def _water_feature(self, x: int, y: int):
        rt=self.runtime
        if not rt.in_bounds(x,y): return None
        fid=rt.water.tile_features[y][x]
        return next((f for f in rt.water.features if f.feature_id==fid),None) if fid else None
    def execute(self, action: str, *, dx: int|None=None, dy: int|None=None,
                x: int|None=None, y: int|None=None, platform_id: str|None=None,
                item: str|None=None, quantity: int=1, resource_kind: str|None=None) -> ActionEvent:
        if self.runtime.terminal or not self.runtime.agent.alive:
            raise ActionSystemError("Cannot execute actions after the episode has ended.")
        if not isinstance(action,str): raise ActionSystemError("Action name must be a string.")
        name=action.strip().upper()
        if name not in self.SUPPORTED: raise ActionSystemError(f"Unsupported action: {name}")
        rt=self.runtime; ag=rt.agent; before_tick=rt.tick; before_energy=ag.energy; before_hunger=ag.hunger
        before_pos=(ag.x,ag.y); before_inventory=inventory_snapshot(ag.inventory); before_day=rt.day
        cost=0.0; success=True; reason=None; params={}; observation=None; change=None
        settings=rt.config["agent"]; survival=rt.config["survival"]
        if name=="MOVE":
            params={"dx":dx,"dy":dy}
            valid=isinstance(dx,int) and not isinstance(dx,bool) and isinstance(dy,int) and not isinstance(dy,bool)
            if not valid or not rt.can_move(dx,dy):
                success=False; reason="invalid_direction_or_blocked"; self.consecutive_look_actions=0
            else:
                cost=float(settings["movement_energy_cost_diagonal" if dx and dy else "movement_energy_cost_straight"])
                ag.x+=dx; ag.y+=dy; ag.energy=max(0.0,ag.energy-cost); self.consecutive_look_actions=0
        elif name=="LOOK":
            self.consecutive_look_actions+=1
            free=int(settings["look_free_consecutive_actions"])
            if self.consecutive_look_actions>free and self.consecutive_look_actions%(free+1)==0:
                cost=float(settings["look_energy_cost_each_fifth_consecutive"]); ag.energy=max(0.0,ag.energy-cost)
            observation=self.perception.observe(rt)
        elif name=="WAIT": self.consecutive_look_actions=0
        elif name=="REST":
            self.consecutive_look_actions=0
            gain=float(settings.get("rest_energy_gain_per_tick",survival.get("rest_energy_gain_per_tick",0.5)))
            before_rest=ag.energy
            ag.energy=min(float(survival["maximum_energy"]),ag.energy+gain)
            change={"rest_energy_gain":round(ag.energy-before_rest,4)}
        elif name=="HARVEST":
            params={"platform_id":platform_id,"x":x,"y":y,"resource_kind":resource_kind}; self.consecutive_look_actions=0
            p=self._platform(platform_id,x,y,resource_kind)
            if p is None: success=False; reason="no_resource_platform_at_target"
            elif max(abs(p.x-ag.x),abs(p.y-ag.y))>1: success=False; reason="resource_not_adjacent"
            else:
                stock=rt.resource_stock.get(p.platform_id,0)
                if stock<=0: success=False; reason="resource_depleted"
                else:
                    item_name=self.RESOURCE_ITEMS[p.kind]; qty=min(stock,int(p.yield_per_cycle))
                    accepted=add_item(ag.inventory,ag.inventory_capacity,item_name,qty)
                    if accepted<=0: success=False; reason="inventory_full"
                    else:
                        rt.resource_stock[p.platform_id]=stock-accepted
                        cost=float(settings.get("harvest_energy_cost",1.0)); ag.energy=max(0.0,ag.energy-cost)
                        change={"added_item":item_name,"quantity":accepted,"platform_id":p.platform_id,"stock_remaining":stock-accepted}
            params.update({"resolved_platform_id":p.platform_id if p else None})
        elif name=="PICK_UP":
            params={"item":item,"quantity":quantity}; self.consecutive_look_actions=0
            if not isinstance(quantity,int) or isinstance(quantity,bool) or quantity<1:
                success=False; reason="invalid_quantity"
            else:
                matches=[d for d in rt.dropped_items if d["x"]==ag.x and d["y"]==ag.y and (item is None or d["item"]==item)]
                if not matches: success=False; reason="no_dropped_items_here"
                else:
                    drop=matches[0]; wanted=min(quantity,drop["quantity"]); got=add_item(ag.inventory,ag.inventory_capacity,drop["item"],wanted)
                    if got==0: success=False; reason="inventory_full"
                    else:
                        drop["quantity"]-=got
                        if drop["quantity"]==0: rt.dropped_items.remove(drop)
                        cost=float(settings.get("pickup_energy_cost",0.5)); ag.energy=max(0.0,ag.energy-cost)
                        change={"picked_item":drop["item"],"quantity":got}
        elif name=="DROP":
            params={"item":item,"quantity":quantity}; self.consecutive_look_actions=0
            if not item or not isinstance(quantity,int) or isinstance(quantity,bool) or quantity<1 or not remove_item(ag.inventory,item,quantity):
                success=False; reason="item_or_quantity_unavailable"
            else:
                rt.dropped_items.append({"x":ag.x,"y":ag.y,"item":item,"quantity":quantity})
                cost=float(settings.get("drop_energy_cost",0.1)); ag.energy=max(0.0,ag.energy-cost)
                change={"dropped_item":item,"quantity":quantity}
        elif name=="USE":
            params={"item":item}; self.consecutive_look_actions=0
            if item=="water" and count_items(ag.inventory,"water")>0:
                remove_item(ag.inventory,"water",1)
                gain=float(settings.get("drink_energy_gain",0.2))
                cost=float(settings.get("collect_water_energy_cost",0.1))
                ag.energy=min(float(survival["maximum_energy"]),max(0.0,ag.energy+gain-cost))
                change={"used_item":"water","energy_gain":gain}
            elif item in FOOD_EFFECTS and count_items(ag.inventory,item)>0:
                remove_item(ag.inventory,item,1); effects=FOOD_EFFECTS[item]
                cost=float(settings.get("eat_energy_cost",1.5))
                ag.energy=min(float(survival["maximum_energy"]),max(0.0,ag.energy+effects["energy"]-cost))
                ag.hunger=max(0.0,ag.hunger-effects["hunger"])
                change={"used_item":item,"energy_gain":effects["energy"],"hunger_reduction":effects["hunger"]}
            else: success=False; reason="item_not_usable_or_not_carried"
        elif name=="COLLECT_WATER":
            tx=ag.x if x is None else x; ty=ag.y if y is None else y; params={"x":tx,"y":ty}
            self.consecutive_look_actions=0
            if max(abs(tx-ag.x),abs(ty-ag.y))>1: success=False; reason="water_not_adjacent"
            else:
                feature=self._water_feature(tx,ty)
                if feature is None: success=False; reason="no_water_at_target"
                else:
                    remaining=rt.water_stock.get(feature.feature_id)
                    if remaining is not None and remaining<=0: success=False; reason="water_depleted"
                    else:
                        accepted=add_item(ag.inventory,ag.inventory_capacity,"water",1)
                        if accepted<=0: success=False; reason="inventory_full"
                        else:
                            if remaining is not None: rt.water_stock[feature.feature_id]=remaining-1
                            cost=float(settings.get("collect_water_energy_cost",0.1)); ag.energy=max(0.0,ag.energy-cost)
                            change={"collected_item":"water","quantity":1,"feature_id":feature.feature_id,"stock_remaining":rt.water_stock[feature.feature_id]}
        rt.advance_clock(1)
        regrowth=rt.regrow_resources()
        precision=int(survival["internal_precision_decimal_places"])
        ag.hunger=min(float(survival["maximum_hunger"]),ag.hunger+float(survival["hunger_increase_per_tick"]))
        ag.energy=round(ag.energy,precision); ag.hunger=round(ag.hunger,precision)
        self.energy_zero_ticks=self.energy_zero_ticks+1 if ag.energy<=0 else 0
        self.hunger_max_ticks=self.hunger_max_ticks+1 if ag.hunger>=float(survival["maximum_hunger"]) else 0
        deaths=[]
        if self.energy_zero_ticks>=int(survival["energy_death_grace_ticks"]): deaths.append("energy_depleted")
        if self.hunger_max_ticks>=int(survival["hunger_death_grace_ticks"]): deaths.append("hunger_maximum")
        if deaths:
            ag.alive=False; ag.death_reason="+".join(deaths); rt.terminal=True; rt.terminal_reason="death:"+ag.death_reason
        event=ActionEvent(before_tick,rt.tick,name,params,success,reason,before_energy,ag.energy,before_hunger,ag.hunger,
            cost,before_pos,(ag.x,ag.y),rt.terminal,rt.terminal_reason,observation,before_inventory,inventory_snapshot(ag.inventory),change,before_day,rt.day,regrowth)
        self.events.append(event); return event
    def event_log(self) -> list[dict[str,Any]]:
        return [e.to_dict() for e in self.events]
