"""Run a reproducible multi-seed audit of terrain and water generation.

Usage:
    python audit_water_generation.py --count 100
    python audit_water_generation.py --count 100 --start-seed 1 --output-dir reports
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from experiment_001.configuration import load_configuration  # noqa: E402
from experiment_001.terrain import generate_terrain  # noqa: E402
from experiment_001.water import CAPACITIES, generate_water  # noqa: E402


def is_connected(tiles: list[tuple[int, int]]) -> bool:
    remaining = set(tiles)
    if not remaining:
        return False
    pending = [remaining.pop()]
    while pending:
        x, y = pending.pop()
        joined = {
            point for point in remaining
            if max(abs(point[0] - x), abs(point[1] - y)) <= 1
        }
        remaining.difference_update(joined)
        pending.extend(joined)
    return not remaining


def audit_worlds(config: dict, count: int = 100, start_seed: int = 1) -> dict:
    if count < 1:
        raise ValueError("Audit count must be at least 1.")

    feature_worlds = Counter()
    feature_totals = Counter()
    feature_sizes: dict[str, list[int]] = defaultdict(list)
    terrain_tile_totals = Counter()
    terrain_overlap_by_feature: dict[str, Counter] = defaultdict(Counter)
    river_steps = Counter()
    river_net_drops: list[float] = []
    river_uphill_increases: list[float] = []
    world_rows = []
    violations = []
    worlds_without_water = 0
    worlds_without_river = 0
    worlds_without_lake = 0
    worlds_without_pond = 0
    worlds_without_small_source = 0
    worlds_without_wetland_water = 0
    total_water_tiles = 0
    total_wetland_tiles = 0
    total_wetland_tiles_with_water = 0
    total_wetland_water_feature_tiles = 0

    for seed in range(start_seed, start_seed + count):
        terrain = generate_terrain(config, seed)
        water = generate_water(terrain, config)
        counts = water.feature_counts()
        terrain_counts = terrain.terrain_counts()
        for terrain_type, amount in terrain_counts.items():
            terrain_tile_totals[terrain_type] += amount
        wetland_tiles_this_world = terrain_counts.get("wetland", 0)
        total_wetland_tiles += wetland_tiles_this_world

        if not water.features:
            worlds_without_water += 1
        for kind, amount in counts.items():
            feature_totals[kind] += amount
            if amount:
                feature_worlds[kind] += 1
        worlds_without_river += counts["river"] == 0
        worlds_without_lake += counts["lake"] == 0
        worlds_without_pond += counts["pond"] == 0
        worlds_without_small_source += counts["small_source"] == 0
        worlds_without_wetland_water += counts["wetland_water"] == 0

        occupied = set()
        expected_lookup = [[None for _ in range(terrain.width)] for _ in range(terrain.height)]
        water_tiles_this_world = 0
        wetland_accessible_tiles = set()
        wetland_water_feature_tiles = 0
        river_lengths = []
        for feature in water.features:
            feature_sizes[feature.kind].append(len(feature.tiles))
            if feature.capacity_units != CAPACITIES[feature.kind]:
                violations.append({"seed": seed, "issue": "incorrect_capacity", "feature_id": feature.feature_id})
            if not is_connected(feature.tiles):
                violations.append({"seed": seed, "issue": "disconnected_feature", "feature_id": feature.feature_id})
            if feature.kind == "lake" and not 8 <= len(feature.tiles) <= 16:
                violations.append({"seed": seed, "issue": "lake_size_out_of_range", "feature_id": feature.feature_id, "size": len(feature.tiles)})
            if feature.kind == "pond" and not 3 <= len(feature.tiles) <= 7:
                violations.append({"seed": seed, "issue": "pond_size_out_of_range", "feature_id": feature.feature_id, "size": len(feature.tiles)})
            if feature.kind in ("small_source", "wetland_water") and len(feature.tiles) != 1:
                violations.append({"seed": seed, "issue": "single_tile_source_has_wrong_size", "feature_id": feature.feature_id, "kind": feature.kind, "size": len(feature.tiles)})

            for x, y in feature.tiles:
                if not (0 <= x < terrain.width and 0 <= y < terrain.height):
                    violations.append({"seed": seed, "issue": "out_of_bounds", "feature_id": feature.feature_id, "tile": [x, y]})
                    continue
                if (x, y) in occupied:
                    violations.append({"seed": seed, "issue": "overlap", "feature_id": feature.feature_id, "tile": [x, y]})
                occupied.add((x, y))
                expected_lookup[y][x] = feature.feature_id
                terrain_type = terrain.terrain[y][x]
                terrain_overlap_by_feature[feature.kind][terrain_type] += 1
                water_tiles_this_world += 1
                if terrain_type == "wetland":
                    wetland_accessible_tiles.add((x, y))
                if feature.kind == "wetland_water":
                    wetland_water_feature_tiles += 1
                    if terrain_type != "wetland":
                        violations.append({"seed": seed, "issue": "wetland_water_outside_wetland", "feature_id": feature.feature_id, "tile": [x, y]})

            if feature.kind == "river":
                river_lengths.append(len(feature.tiles))
                elevations = [terrain.elevation[y][x] for x, y in feature.tiles]
                river_net_drops.append(elevations[0] - elevations[-1])
                for before, after in zip(elevations, elevations[1:]):
                    difference = after - before
                    if difference < -0.02:
                        river_steps["downhill"] += 1
                    elif difference > 0.02:
                        river_steps["uphill"] += 1
                        river_uphill_increases.append(difference)
                        if difference > 0.12:
                            river_steps["uphill_over_0_12"] += 1
                    else:
                        river_steps["near_level"] += 1

        if expected_lookup != water.tile_features:
            violations.append({"seed": seed, "issue": "tile_lookup_mismatch"})
        total_water_tiles += water_tiles_this_world
        total_wetland_tiles_with_water += len(wetland_accessible_tiles)
        total_wetland_water_feature_tiles += wetland_water_feature_tiles
        world_rows.append({
            "seed": seed,
            "terrain_counts": terrain_counts,
            "water_feature_counts": counts,
            "water_feature_tiles": water_tiles_this_world,
            "wetland_tiles_with_accessible_water": len(wetland_accessible_tiles),
            "wetland_water_feature_tiles": wetland_water_feature_tiles,
            "river_lengths": river_lengths,
        })

    feature_summary = {}
    for kind in CAPACITIES:
        sizes = feature_sizes[kind]
        feature_summary[kind] = {
            "worlds_with_feature": feature_worlds[kind],
            "world_occurrence_rate": feature_worlds[kind] / count,
            "total_features": feature_totals[kind],
            "mean_features_per_world": feature_totals[kind] / count,
            "mean_size_tiles": mean(sizes) if sizes else 0,
            "min_size_tiles": min(sizes) if sizes else 0,
            "max_size_tiles": max(sizes) if sizes else 0,
        }

    area = config["environment"]["width"] * config["environment"]["height"]
    return {
        "audit": {
            "seed_count": count,
            "start_seed": start_seed,
            "end_seed": start_seed + count - 1,
            "map_width": config["environment"]["width"],
            "map_height": config["environment"]["height"],
            "generator": "terrain-generator-001 + water-generator-002",
        },
        "world_summary": {
            "worlds_without_any_water": worlds_without_water,
            "worlds_without_any_water_rate": worlds_without_water / count,
            "worlds_without_river": worlds_without_river,
            "worlds_without_lake": worlds_without_lake,
            "worlds_without_pond": worlds_without_pond,
            "worlds_without_small_source": worlds_without_small_source,
            "worlds_without_wetland_water": worlds_without_wetland_water,
            "mean_water_tiles_per_world": total_water_tiles / count,
            "mean_water_tile_share": total_water_tiles / (count * area),
            "mean_wetland_tiles_per_world": total_wetland_tiles / count,
            "total_wetland_tiles": total_wetland_tiles,
            "total_wetland_tiles_with_accessible_water": total_wetland_tiles_with_water,
            "wetland_tiles_with_accessible_water_share": (
                total_wetland_tiles_with_water / total_wetland_tiles
                if total_wetland_tiles else 0
            ),
            "total_wetland_water_feature_tiles": total_wetland_water_feature_tiles,
            "wetland_water_feature_tile_share": (
                total_wetland_water_feature_tiles / total_wetland_tiles
                if total_wetland_tiles else 0
            ),
            "terrain_tile_totals": dict(terrain_tile_totals),
        },
        "feature_summary": feature_summary,
        "terrain_overlap_by_feature": {
            kind: dict(counter) for kind, counter in terrain_overlap_by_feature.items()
        },
        "river_elevation": {
            "step_counts": dict(river_steps),
            "uphill_step_share": (
                river_steps["uphill"] / (river_steps["downhill"] + river_steps["near_level"] + river_steps["uphill"])
                if (river_steps["downhill"] + river_steps["near_level"] + river_steps["uphill"]) else 0
            ),
            "maximum_uphill_step": max(river_uphill_increases) if river_uphill_increases else 0,
            "mean_start_to_end_elevation_drop": mean(river_net_drops) if river_net_drops else None,
            "river_count_with_measurements": len(river_net_drops),
        },
        "structural_violation_count": len(violations),
        "structural_violations": violations,
        "worlds": world_rows,
    }


def write_reports(report: dict, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "water-audit-002.json"
    csv_path = output_dir / "water-audit-002.csv"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "seed", "lakes", "ponds", "rivers", "small_sources", "wetland_water_features",
            "water_feature_tiles", "wetland_tiles_with_accessible_water",
            "wetland_water_feature_tiles", "river_lengths",
            "grassland_tiles", "forest_tiles", "rocky_tiles", "wetland_tiles", "other_tiles",
        ])
        for world in report["worlds"]:
            counts = world["water_feature_counts"]
            terrain = world["terrain_counts"]
            writer.writerow([
                world["seed"], counts["lake"], counts["pond"], counts["river"],
                counts["small_source"], counts["wetland_water"], world["water_feature_tiles"],
                world["wetland_tiles_with_accessible_water"], world["wetland_water_feature_tiles"],
                ";".join(map(str, world["river_lengths"])),
                terrain.get("grassland", 0), terrain.get("forest", 0),
                terrain.get("rocky", 0), terrain.get("wetland", 0), terrain.get("other", 0),
            ])
    return json_path, csv_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit terrain and water generation across multiple seeds.")
    parser.add_argument("--count", type=int, default=100, help="Number of sequential seeds to audit (default: 100).")
    parser.add_argument("--start-seed", type=int, default=1, help="First seed to audit (default: 1).")
    parser.add_argument("--profile", default="baseline_001", help="Configuration profile ID.")
    parser.add_argument("--output-dir", default="reports", help="Directory for JSON and CSV reports.")
    args = parser.parse_args()

    config = load_configuration(args.profile)
    report = audit_worlds(config, args.count, args.start_seed)
    json_path, csv_path = write_reports(report, Path(args.output_dir))
    print(f"Audited {args.count} worlds (seeds {args.start_seed}–{args.start_seed + args.count - 1}).")
    print("Feature summary:")
    for kind, values in report["feature_summary"].items():
        print(
            f"  {kind}: appeared in {values['worlds_with_feature']}/{args.count} worlds; "
            f"{values['total_features']} total; mean size {values['mean_size_tiles']:.2f} tiles"
        )
    summary = report["world_summary"]
    print(f"Worlds without water: {summary['worlds_without_any_water']}/{args.count}")
    print(
        "Wetland tiles with accessible water: "
        f"{summary['total_wetland_tiles_with_accessible_water']}/"
        f"{summary['total_wetland_tiles']} "
        f"({summary['wetland_tiles_with_accessible_water_share']:.1%})"
    )
    print(f"River elevation steps: {report['river_elevation']['step_counts']}")
    print(f"Maximum uphill river step: {report['river_elevation']['maximum_uphill_step']:.4f}")
    print(f"Structural violations: {report['structural_violation_count']}")
    for violation in report["structural_violations"][:25]:
        print("  VIOLATION:", json.dumps(violation, sort_keys=True))
    if len(report["structural_violations"]) > 25:
        print("  Additional violations:", len(report["structural_violations"]) - 25)
    print(f"JSON report: {json_path}")
    print(f"CSV report:  {csv_path}")
    return 1 if report["structural_violation_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
