"""Generate and print terrain, water, and resource layers for a chosen seed."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from experiment_001.configuration import load_configuration  # noqa: E402
from experiment_001.terrain import generate_terrain  # noqa: E402
from experiment_001.water import generate_water  # noqa: E402
from experiment_001.resources import generate_resources  # noqa: E402

TERRAIN_SYMBOLS = {
    "grassland": ".", "forest": "T", "rocky": "^", "wetland": "~", "other": ",",
}
WATER_SYMBOLS = {
    "lake": "L", "pond": "P", "river": "R", "small_source": "s", "wetland_water": "w",
}
RESOURCE_SYMBOLS = {
    "berry_bush": "b", "mushroom_patch": "m", "fruit_tree": "f",
    "wood_tree": "W", "stone_deposit": "S", "seed_plant": "p",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview Experiment 001 world layers.")
    parser.add_argument("--seed", type=int, default=1, help="Integer world seed (default: 1)")
    parser.add_argument("--profile", default="baseline_001", help="Configuration profile ID")
    args = parser.parse_args()

    config = load_configuration(args.profile)
    terrain = generate_terrain(config, args.seed)
    water = generate_water(terrain, config)
    resources = generate_resources(terrain, config)

    water_symbols = dict(TERRAIN_SYMBOLS)
    for feature in water.features:
        for x, y in feature.tiles:
            water_symbols[f"{x},{y}"] = WATER_SYMBOLS[feature.kind]

    print(f"World preview | seed={args.seed} | size={terrain.width}x{terrain.height}")
    print(f"Elevation scale: {terrain.elevation_scale} | Moisture scale: {terrain.moisture_scale}")
    print("\nTerrain + water layer:")
    for y, row in enumerate(terrain.terrain):
        print("".join(water_symbols.get(f"{x},{y}", TERRAIN_SYMBOLS[tile]) for x, tile in enumerate(row)))
    print("Legend: . grassland | T forest | ^ rocky | ~ wetland | , other")
    print("        L lake | P pond | R river | s small source | w wetland water")
    print("Terrain counts:", terrain.terrain_counts())
    print("Water feature counts:", water.feature_counts())

    print("\nResource layer (blank = no resource):")
    for y in range(terrain.height):
        row_symbols = []
        for x in range(terrain.width):
            ids = resources.tile_platforms[y][x]
            kinds = {next(p.kind for p in resources.platforms if p.platform_id == pid) for pid in ids}
            row_symbols.append("*" if len(kinds) > 1 else (RESOURCE_SYMBOLS[next(iter(kinds))] if kinds else " "))
        print("".join(row_symbols))
    print("Legend: b berry | m mushroom | f fruit | W wood | S stone | p seed | * multiple types")
    print("Resource platform counts:", resources.platform_counts())
    print("Resource cluster counts:", resources.cluster_counts())
    for platform in resources.platforms:
        print(f"  {platform.platform_id}: {platform.kind} at ({platform.x},{platform.y}), "
              f"stock={platform.initial_stock}/{platform.max_stock}, cluster={platform.cluster_id} "
              f"({platform.cluster_type}), recovery={platform.recovery_days}d, growth={platform.growth_days}d")


if __name__ == "__main__":
    main()
