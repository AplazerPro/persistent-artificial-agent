"""Generate and print terrain and water layers for a chosen seed."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from experiment_001.configuration import load_configuration  # noqa: E402
from experiment_001.terrain import generate_terrain  # noqa: E402
from experiment_001.water import generate_water  # noqa: E402\nfrom experiment_001.resources import generate_resources  # noqa: E402


TERRAIN_SYMBOLS = {
    "grassland": ".",
    "forest": "T",
    "rocky": "^",
    "wetland": "~",
    "other": ",",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview Experiment 001 terrain and water.")
    parser.add_argument("--seed", type=int, default=1, help="Integer world seed (default: 1)")
    parser.add_argument("--profile", default="baseline_001", help="Configuration profile ID")
    args = parser.parse_args()

    config = load_configuration(args.profile)
    terrain = generate_terrain(config, args.seed)
    water = generate_water(terrain, config)\n    resources = generate_resources(terrain, config)

    symbols = dict(TERRAIN_SYMBOLS)
    feature_symbols = {
        "lake": "L",
        "pond": "P",
        "river": "R",
        "small_source": "s",
        "wetland_water": "w",
    }
    for feature in water.features:
        symbol = feature_symbols[feature.kind]
        for x, y in feature.tiles:
            symbols[f"{x},{y}"] = symbol

    print(f"World preview | seed={args.seed} | size={terrain.width}x{terrain.height}")
    print(f"Elevation scale: {terrain.elevation_scale} | Moisture scale: {terrain.moisture_scale}")
    print()
    for y, row in enumerate(terrain.terrain):
        print("".join(symbols.get(f"{x},{y}", TERRAIN_SYMBOLS[tile]) for x, tile in enumerate(row)))
    print()
    print("Legend: . grassland | T forest | ^ rocky | ~ wetland | , other")
    print("        L lake | P pond | R river | s small source | w wetland water")
    print("Terrain counts:", terrain.terrain_counts())
    print("Water feature counts:", water.feature_counts())\n    print("Resource platform counts:", resources.platform_counts())\n    print("Resource cluster counts:", resources.cluster_counts())\n    resource_symbols = {\n        "berry_bush": "b", "mushroom_patch": "m", "fruit_tree": "f",\n        "wood_tree": "W", "stone_deposit": "S", "seed_plant": "p",\n    }\n    print("\\nResource layer preview (blank = no resource):")\n    for y in range(terrain.height):\n        line = []\n        for x in range(terrain.width):\n            ids = resources.tile_platforms[y][x]\n            kinds = {next(platform.kind for platform in resources.platforms if platform.platform_id == pid) for pid in ids}\n            line.append("*" if len(kinds) > 1 else (resource_symbols[next(iter(kinds))] if kinds else " "))\n        print("".join(line))\n    print("Legend: b berry | m mushroom | f fruit | W wood | S stone | p seed | * multiple types")\n    for platform in resources.platforms:\n        print(f"  {platform.platform_id}: {platform.kind} at ({platform.x},{platform.y}), stock={platform.initial_stock}/{platform.max_stock}, cluster={platform.cluster_id} ({platform.cluster_type})")
    for feature in water.features:
        print(f"  {feature.feature_id}: {feature.kind}, {len(feature.tiles)} tiles, capacity={feature.capacity_units}")


if __name__ == "__main__":
    main()
