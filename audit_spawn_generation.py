"""Audit random spawn selection over reproducible seeds."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent/"src"))
from experiment_001.configuration import load_configuration
from experiment_001.terrain import generate_terrain
from experiment_001.water import generate_water
from experiment_001.resources import generate_resources
from experiment_001.spawn import generate_spawn
FOOD={"berry_bush","mushroom_patch","fruit_tree"}
def nearest(s,platforms,kinds=None):
    pts=[(p.x,p.y) for p in platforms if kinds is None or p.kind in kinds]
    return min((max(abs(s.x-x),abs(s.y-y)) for x,y in pts),default=None)
def main():
    p=argparse.ArgumentParser(); p.add_argument("--profile",default="resource_density_half_001"); p.add_argument("--start-seed",type=int,default=1); p.add_argument("--count",type=int,default=100); p.add_argument("--output",default="reports/generated/spawn-audit.json"); a=p.parse_args()
    cfg=load_configuration(a.profile); rows=[]
    for seed in range(a.start_seed,a.start_seed+a.count):
        t=generate_terrain(cfg,seed); w=generate_water(t,cfg); r=generate_resources(t,cfg); s=generate_spawn(t,w,r)
        rows.append({"seed":seed,"x":s.x,"y":s.y,"terrain":t.terrain[s.y][s.x],"spawn_on_water":w.tile_features[s.y][s.x] is not None,"nearest_food":nearest(s,r.platforms,FOOD),"nearest_resource":nearest(s,r.platforms)})
    validfood=[v["nearest_food"] for v in rows if v["nearest_food"] is not None]; validres=[v["nearest_resource"] for v in rows if v["nearest_resource"] is not None]
    summary={"profile":a.profile,"seed_range":[a.start_seed,a.start_seed+a.count-1],"worlds":len(rows),"spawn_terrain_counts":dict(Counter(x["terrain"] for x in rows)),"spawns_on_water":sum(x["spawn_on_water"] for x in rows),"nearest_food_distance_counts":dict(Counter(str(x["nearest_food"]) for x in rows)),"nearest_resource_distance_counts":dict(Counter(str(x["nearest_resource"]) for x in rows)),"mean_nearest_food_distance":sum(validfood)/len(validfood) if validfood else None,"mean_nearest_resource_distance":sum(validres)/len(validres) if validres else None,"worlds_without_food":sum(x["nearest_food"] is None for x in rows),"worlds_without_resources":sum(x["nearest_resource"] is None for x in rows),"spawn_points":rows}
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(summary,indent=2),encoding="utf8"); print(json.dumps({k:v for k,v in summary.items() if k!="spawn_points"},indent=2)); print("Saved",out)
if __name__=="__main__": main()
