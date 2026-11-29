"""Perception 001: bounded local observations with line-of-sight occlusion."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from .runtime import WorldRuntime

class PerceptionError(ValueError):
    """Invalid perception request."""

@dataclass(frozen=True)
class VisibleTile:
    x: int
    y: int
    terrain: str
    water: str | None
    resources: tuple[str, ...]
    def to_dict(self) -> dict[str, Any]:
        return {"x":self.x,"y":self.y,"terrain":self.terrain,"water":self.water,"resources":list(self.resources)}

def _line(start: tuple[int,int], end: tuple[int,int]) -> list[tuple[int,int]]:
    """Bresenham line including both endpoints."""
    x0,y0=start; x1,y1=end
    dx,dy=abs(x1-x0),abs(y1-y0); sx=1 if x0<x1 else -1; sy=1 if y0<y1 else -1
    err=dx-dy; points=[]
    while True:
        points.append((x0,y0))
        if (x0,y0)==(x1,y1): break
        e2=2*err
        if e2>-dy: err-=dy; x0+=sx
        if e2<dx: err+=dx; y0+=sy
    return points

class PerceptionSystem:
    """Default radius 2 using Chebyshev distance."""
    def __init__(self, radius: int=2):
        if not isinstance(radius,int) or isinstance(radius,bool) or radius<0:
            raise PerceptionError("Vision radius must be a non-negative integer.")
        self.radius=radius
    def observe(self, runtime: WorldRuntime) -> dict[str, Any]:
        if runtime is None or not hasattr(runtime,"agent"):
            raise PerceptionError("A valid WorldRuntime is required.")
        origin=(runtime.agent.x,runtime.agent.y); visible=[]
        # Determine opaque tiles first so ray occlusion does not depend on iteration order.
        blockers=set()
        for y in range(runtime.height):
            for x in range(runtime.width):
                terrain=runtime.terrain.terrain[y][x]
                ids=runtime.resources.tile_platforms[y][x]
                kinds={p.kind for p in runtime.resources.platforms if p.platform_id in ids}
                if terrain=="forest" or "wood_tree" in kinds: blockers.add((x,y))
        for y in range(max(0,origin[1]-self.radius),min(runtime.height,origin[1]+self.radius+1)):
            for x in range(max(0,origin[0]-self.radius),min(runtime.width,origin[0]+self.radius+1)):
                if max(abs(x-origin[0]),abs(y-origin[1]))>self.radius: continue
                tile=(x,y); ray=_line(origin,tile)
                if any(p in blockers for p in ray[1:-1]): continue
                terrain=runtime.terrain.terrain[y][x]; water_id=runtime.water.tile_features[y][x]
                water=None
                if water_id is not None:
                    feature=next((f for f in runtime.water.features if f.feature_id==water_id),None)
                    water=feature.kind if feature else "water"
                ids=runtime.resources.tile_platforms[y][x]
                kinds=sorted({p.kind for p in runtime.resources.platforms if p.platform_id in ids})
                visible.append(VisibleTile(x,y,terrain,water,tuple(kinds)))
        return {"agent_position":{"x":origin[0],"y":origin[1]},"vision_radius":self.radius,
                "visible_tiles":[t.to_dict() for t in visible],"visible_tile_count":len(visible)}
