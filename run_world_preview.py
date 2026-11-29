"""Generate and print a terrain-only preview for a chosen seed."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from experiment_001.configuration import load_configuration  # noqa: E402
from experiment_001.terrain import generate_terrain  # noqa: E402


SYMBOLS = {
    "grassland": ".",
    "forest": "T",
    "rocky": "^",
    "water": "~",
    "other": ",",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview an Experiment 001 terrain map.")
    parser.add_argument("--seed", type=int, default=1, help="Integer world seed (default: 1)")
    parser.add_argument("--profile", default="baseline_001", help="Configuration profile ID")
    args = parser.parse_args()

    config = load_configuration(args.profile)
    world = generate_terrain(config, args.seed)

    print(f"Terrain preview | seed={world.seed} | size={world.width}x{world.height}")
    print(f"Elevation scale: {world.elevation_scale} tiles")
    print(f"Moisture scale:  {world.moisture_scale} tiles")
    print()
    for row in world.terrain:
        print("".join(SYMBOLS[tile] for tile in row))
    print()
    print("Legend: . grassland | T forest | ^ rocky | ~ water | , other")
    print("Counts:", world.terrain_counts())


if __name__ == "__main__":
    main()
