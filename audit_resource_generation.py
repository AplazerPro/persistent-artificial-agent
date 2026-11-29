"""Multi-seed quality audit for Resource Generator 001."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from experiment_001.configuration import load_configuration  # noqa: E402
from experiment_001.terrain import generate_terrain  # noqa: E402
from experiment_001.resources import RESOURCE_TYPES, generate_resources  # noqa: E402


FOOD_TYPES = {"berry_bush", "mushroom_patch", "fruit_tree"}


def audit_worlds(config: dict, count: int = 100, start_seed: int = 1) -> dict:
    if count < 1:
        raise ValueError("Audit count must be at least one.")
    totals = Counter()
    terrain_overlap = {kind: Counter() for kind in RESOURCE_TYPES}
    cluster_sizes = {kind: Counter() for kind in RESOURCE_TYPES}
    cluster_distance_counts = {kind: Counter() for kind in RESOURCE_TYPES}
    cluster_type_totals = {kind: Counter() for kind in RESOURCE_TYPES}
    nearest_food_distances = []
    worlds_without_food = 0
    worlds_without_any_resource = 0
    total_unique_resource_tiles = 0
    structural_violations = []
    rows = []
    cluster_settings = config.get("environment", {}).get("resources", {}).get("clusters", {})

    for seed in range(start_seed, start_seed + count):
        terrain = generate_terrain(config, seed)
        resources = generate_resources(terrain, config)
        counts = resources.platform_counts()
        totals.update(counts)
        cluster_counts = resources.cluster_counts()
        for kind, mix_counts in cluster_counts.items():
            cluster_type_totals[kind].update(mix_counts)
        cluster_groups = defaultdict(list)
        unique_kind_tiles = set()
        for p in resources.platforms:
            cluster_groups[(p.kind, p.cluster_id)].append(p)
            tile_key = (p.kind, p.x, p.y)
            if tile_key in unique_kind_tiles:
                structural_violations.append({"seed": seed, "issue": "same_kind_duplicate_tile", "id": p.platform_id})
            unique_kind_tiles.add(tile_key)
            if not (0 <= p.x < terrain.width and 0 <= p.y < terrain.height):
                structural_violations.append({"seed": seed, "issue": "platform_out_of_bounds", "id": p.platform_id})
            else:
                terrain_overlap[p.kind][terrain.terrain[p.y][p.x]] += 1
            if p.initial_stock < 0 or p.initial_stock > p.max_stock:
                structural_violations.append({"seed": seed, "issue": "invalid_stock", "id": p.platform_id})

        for (kind, cluster_id), members in cluster_groups.items():
            cluster_sizes[kind][len(members)] += 1
            if len({(p.x, p.y) for p in members}) != len(members):
                structural_violations.append({"seed": seed, "issue": "duplicate_tile_in_cluster", "cluster_id": cluster_id})
            cluster_type = members[0].cluster_type
            if any(p.cluster_type != cluster_type for p in members):
                structural_violations.append({"seed": seed, "issue": "cluster_type_mismatch", "cluster_id": cluster_id})
            max_members = {"individual": 1, "small": cluster_settings.get("small_max_platforms", 3), "large": cluster_settings.get("large_max_platforms", 6)}[cluster_type]
            if len(members) > max_members:
                structural_violations.append({"seed": seed, "issue": "cluster_size_exceeded", "cluster_id": cluster_id, "size": len(members)})
            radius = {"individual": 0, "small": cluster_settings.get("small_max_radius_tiles", 2), "large": cluster_settings.get("large_max_radius_tiles", 4)}[cluster_type]
            x0, y0 = members[0].x, members[0].y
            distances = [max(abs(p.x-x0), abs(p.y-y0)) for p in members]
            cluster_distance_counts[kind].update(distances)
            if any(distance > radius for distance in distances):
                structural_violations.append({"seed": seed, "issue": "cluster_radius_exceeded", "cluster_id": cluster_id})

        lookup_ids = {pid for row in resources.tile_platforms for tile in row for pid in tile}
        expected_ids = {p.platform_id for p in resources.platforms}
        if lookup_ids != expected_ids:
            structural_violations.append({"seed": seed, "issue": "tile_lookup_mismatch"})

        food = [p for p in resources.platforms if p.kind in FOOD_TYPES]
        unique_resource_tiles = {(p.x, p.y) for p in resources.platforms}
        total_unique_resource_tiles += len(unique_resource_tiles)
        worlds_without_food += not food
        worlds_without_any_resource += not resources.platforms
        spawn_rng_seed = int.from_bytes(hashlib.sha256(
            f"experiment-001:resource-audit-spawn:{seed}".encode()).digest()[:8], "big")
        spawn_rng = random.Random(spawn_rng_seed)
        spawn = (spawn_rng.randrange(terrain.width), spawn_rng.randrange(terrain.height))
        nearest_food = min((max(abs(p.x-spawn[0]), abs(p.y-spawn[1])) for p in food), default=None)
        if nearest_food is not None:
            nearest_food_distances.append(nearest_food)

        rows.append({
            "seed": seed,
            "resource_counts": counts,
            "unique_resource_tiles": len(unique_resource_tiles),
            "cluster_counts": cluster_counts,
            "nearest_food_distance_chebyshev": nearest_food,
            "spawn": list(spawn),
            "terrain_counts": terrain.terrain_counts(),
        })

    area = config["environment"]["width"] * config["environment"]["height"]
    cluster_summary = {}
    for kind in RESOURCE_TYPES:
        values = cluster_sizes[kind]
        cluster_summary[kind] = {
            "cluster_count": sum(values.values()),
            "actual_platforms_per_cluster_distribution": dict(sorted(values.items())),
            "observed_cluster_type_counts": dict(cluster_type_totals[kind]),
            "chebyshev_distance_distribution_from_cluster_center": dict(sorted(cluster_distance_counts[kind].items())),
        }
    return {
        "audit": {
            "generator": "terrain-generator-001 + water-generator-002 + resource-generator-001",
            "configuration_id": config.get("configuration_id", "unknown"),
            "configuration_version": config.get("configuration_version", "unknown"),
            "seed_count": count,
            "start_seed": start_seed,
            "end_seed": start_seed + count - 1,
            "map_width": config["environment"]["width"],
            "map_height": config["environment"]["height"],
            "map_area": area,
            "spawn_distance_method": "audit-only pseudo-random valid tile; actual spawn generator not implemented",
        },
        "world_summary": {
            "worlds_without_any_resource": worlds_without_any_resource,
            "worlds_without_food": worlds_without_food,
            "total_platforms_by_type": dict(totals),
            "mean_platforms_per_world": {kind: totals[kind] / count for kind in RESOURCE_TYPES},
            "mean_resource_platforms_per_world": sum(totals.values()) / count,
            "mean_unique_resource_tile_share_of_map": total_unique_resource_tiles / (count * area),
            "nearest_food_chebyshev_distance_mean": statistics.mean(nearest_food_distances) if nearest_food_distances else None,
            "nearest_food_chebyshev_distance_median": statistics.median(nearest_food_distances) if nearest_food_distances else None,
            "nearest_food_distance_sample_count": len(nearest_food_distances),
        },
        "cluster_summary": cluster_summary,
        "terrain_overlap": {kind: dict(counts) for kind, counts in terrain_overlap.items()},
        "structural_violation_count": len(structural_violations),
        "structural_violations": structural_violations,
        "worlds": rows,
    }


def write_reports(report: dict, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "resource-audit-001.json"
    csv_path = output_dir / "resource-audit-001.csv"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["seed", *RESOURCE_TYPES, "nearest_food_distance", "spawn_x", "spawn_y"])
        for world in report["worlds"]:
            writer.writerow([
                world["seed"], *[world["resource_counts"][kind] for kind in RESOURCE_TYPES],
                world["nearest_food_distance_chebyshev"], *world["spawn"],
            ])
    return json_path, csv_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Resource Generator 001 across multiple seeds.")
    parser.add_argument("--count", type=int, default=100, help="Number of seeds to audit")
    parser.add_argument("--start-seed", type=int, default=1, help="First seed")
    parser.add_argument("--profile", default="baseline_001", help="Configuration profile")
    parser.add_argument("--output-dir", type=Path, default=Path("reports"))
    args = parser.parse_args()
    config = load_configuration(args.profile)
    report = audit_worlds(config, args.count, args.start_seed)
    json_path, csv_path = write_reports(report, args.output_dir)
    print("Resource audit", report["audit"])
    print("Platforms per resource type:")
    for kind, values in report["world_summary"]["mean_platforms_per_world"].items():
        print(f"  {kind}: {report['world_summary']['total_platforms_by_type'][kind]} total, mean {values:.2f}/world")
    print("Worlds without any resources:", report["world_summary"]["worlds_without_any_resource"])
    print("Worlds without food:", report["world_summary"]["worlds_without_food"])
    print("Mean nearest-food distance:", report["world_summary"]["nearest_food_chebyshev_distance_mean"])
    print("Structural violations:", report["structural_violation_count"])
    print("Reports:", json_path, csv_path)
    return 1 if report["structural_violation_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
