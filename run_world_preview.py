"""Generate and print terrain, water, resource, and spawn layers for a seed."""
from __future__ import annotations
import argparse, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"src"))
from experiment_001.configuration import load_configuration
from experiment_001.terrain import generate_terrain
from experiment_001.water import generate_water
from experiment_001.resources import generate_resources
from experiment_001.spawn import generate_spawn
TERRAIN_SYMBOLS={"grassland":".","forest":"T","rocky":"^","wetland":"~","other":","}
WATER_SYMBOLS={"lake":"L","pond":"P","river":"R","small_source":"s","wetland_water":"w"}
RESOURCE_SYMBOLS={"berry_bush":"b","mushroom_patch":"m","fruit_tree":"f","wood_tree":"W","stone_deposit":"S","seed_plant":"p"}
def main():
    parser=argparse.ArgumentParser(description="Preview Experiment 001 world layers and spawn.")
    parser.add_argument("--seed",type=int,default=1,help="Integer world seed (default: 1)")
    parser.add_argument("--profile",default="baseline_001",help="Configuration profile ID")
    args=parser.parse_args()
    config=load_configuration(args.profile)
    terrain=generate_terrain(config,args.seed); water=generate_water(terrain,config)
    resources=generate_resources(terrain,config); spawn=generate_spawn(terrain,water,resources)
    water_symbols=dict(TERRAIN_SYMBOLS)
    for feature in water.features:
        for x,y in feature.tiles: water_symbols[f"{x},{y}"]=WATER_SYMBOLS[feature.kind]
    print(f"World preview | seed={args.seed} | profile={args.profile} | size={terrain.width}x{terrain.height}")
    print(f"Spawn: ({spawn.x},{spawn.y}) | terrain={terrain.terrain[spawn.y][spawn.x]} | water=none")
    print(f"Elevation scale: {terrain.elevation_scale} | Moisture scale: {terrain.moisture_scale}")
    print("\nTerrain + water layer (A = spawn):")
    for y,row in enumerate(terrain.terrain):
        print("".join("A" if (x,y)==(spawn.x,spawn.y) else water_symbols.get(f"{x},{y}",TERRAIN_SYMBOLS[tile]) for x,tile in enumerate(row)))
    print("Legend: A spawn | . grassland | T forest | ^ rocky | ~ wetland | , other")
    print("        L lake | P pond | R river | s small source | w wetland water")
    print("Terrain counts:",terrain.terrain_counts()); print("Water feature counts:",water.feature_counts())
    print("\nResource layer (blank = no resource; A = spawn):")
    platform_lookup={p.platform_id:p for p in resources.platforms}
    for y in range(terrain.height):
        chars=[]
        for x in range(terrain.width):
            ids=resources.tile_platforms[y][x]
            kinds={platform_lookup[pid].kind for pid in ids}
            char="*" if len(kinds)>1 else (RESOURCE_SYMBOLS[next(iter(kinds))] if kinds else " ")
            chars.append("A" if (x,y)==(spawn.x,spawn.y) else char)
        print("".join(chars))
    print("Legend: A spawn | b berry | m mushroom | f fruit | W wood | S stone | p seed | * multiple types")
    print("Resource platform counts:",resources.platform_counts()); print("Resource cluster counts:",resources.cluster_counts())
    for p in resources.platforms:
        print(f"  {p.platform_id}: {p.kind} at ({p.x},{p.y}), stock={p.initial_stock}/{p.max_stock}, cluster={p.cluster_id} ({p.cluster_type}), recovery={p.recovery_days}d, growth={p.growth_days}d")
if __name__=="__main__": main()
