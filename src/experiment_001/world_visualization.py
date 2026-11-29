"""Pure world-preview data helpers for the experiment GUI."""
from __future__ import annotations
from typing import Any
from .runtime import WorldRuntime

TERRAIN_COLORS={"grassland":"#9acb79","forest":"#3f7b49","rocky":"#9a9690","wetland":"#9ac9b8","other":"#c7b9a0"}
WATER_COLOR="#4d9bd3"
RESOURCE_SYMBOLS={"berry_bush":"b","mushroom_patch":"m","fruit_tree":"f","wood_tree":"W","stone_deposit":"S","seed_plant":"p"}

def build_world_preview(runtime: WorldRuntime) -> dict[str,Any]:
    """Return tile-layer data without exposing any visual-only mutations."""
    platforms={p.platform_id:p for p in runtime.resources.platforms}
    water_features={f.feature_id:f for f in runtime.water.features}
    tiles=[]
    for y in range(runtime.height):
        for x in range(runtime.width):
            terrain=runtime.terrain.terrain[y][x]
            water_id=runtime.water.tile_features[y][x]
            water_kind=water_features[water_id].kind if water_id in water_features else None
            kinds=sorted({platforms[pid].kind for pid in runtime.resources.tile_platforms[y][x] if pid in platforms})
            symbols=[RESOURCE_SYMBOLS[k] for k in kinds]
            marker="*" if len(symbols)>1 else (symbols[0] if symbols else "")
            tiles.append({"x":x,"y":y,"terrain":terrain,"water":water_kind,"resources":kinds,
                "marker":marker,"spawn":(x,y)==(runtime.spawn.x,runtime.spawn.y),
                "color":WATER_COLOR if water_kind else TERRAIN_COLORS.get(terrain,TERRAIN_COLORS["other"])})
    return {"seed":runtime.seed,"profile_id":runtime.profile_id,"width":runtime.width,"height":runtime.height,
        "spawn":{"x":runtime.spawn.x,"y":runtime.spawn.y},"tiles":tiles,
        "terrain_counts":runtime.terrain.terrain_counts(),"water_counts":runtime.water.feature_counts(),
        "resource_counts":runtime.resources.platform_counts()}
