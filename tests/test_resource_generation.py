import unittest

from experiment_001.configuration import load_configuration
from experiment_001.terrain import generate_terrain
from experiment_001.resources import RESOURCE_TYPES, RESOURCE_DEFINITIONS, ResourceGenerationError, generate_resources


class TestResourceGeneration(unittest.TestCase):
    def setUp(self):
        self.config = load_configuration("baseline_001")

    def test_dimensions_and_platform_data(self):
        terrain = generate_terrain(self.config, 101)
        world = generate_resources(terrain, self.config)
        self.assertEqual((world.width, world.height), (terrain.width, terrain.height))
        self.assertEqual(set(world.platform_counts()), set(RESOURCE_TYPES))
        for platform in world.platforms:
            self.assertTrue(0 <= platform.x < world.width)
            self.assertTrue(0 <= platform.y < world.height)
            definition = RESOURCE_DEFINITIONS[platform.kind]
            self.assertEqual(platform.initial_stock, definition["initial_stock"])
            self.assertEqual(platform.max_stock, definition["max_stock"])
            self.assertEqual(platform.renewable, definition["renewable"])

    def test_same_seed_reproduces_resources(self):
        terrain = generate_terrain(self.config, 2026)
        first = generate_resources(terrain, self.config)
        second = generate_resources(terrain, self.config)
        self.assertEqual(first.to_dict(), second.to_dict())

    def test_different_seeds_change_resource_placement(self):
        first = generate_resources(generate_terrain(self.config, 11), self.config)
        second = generate_resources(generate_terrain(self.config, 12), self.config)
        self.assertNotEqual(first.to_dict(), second.to_dict())

    def test_resources_do_not_mutate_terrain(self):
        terrain = generate_terrain(self.config, 303)
        before = terrain.to_dict()
        generate_resources(terrain, self.config)
        self.assertEqual(terrain.to_dict(), before)

    def test_no_same_kind_duplicate_platforms_on_tile(self):
        terrain = generate_terrain(self.config, 404)
        world = generate_resources(terrain, self.config)
        seen = set()
        for platform in world.platforms:
            key = (platform.kind, platform.x, platform.y)
            self.assertNotIn(key, seen)
            seen.add(key)

    def test_tile_lookup_matches_platforms(self):
        terrain = generate_terrain(self.config, 505)
        world = generate_resources(terrain, self.config)
        lookup_ids = {
            platform_id
            for row in world.tile_platforms
            for tile in row
            for platform_id in tile
        }
        self.assertEqual(lookup_ids, {p.platform_id for p in world.platforms})
        for p in world.platforms:
            self.assertIn(p.platform_id, world.tile_platforms[p.y][p.x])

    def test_cluster_counts_and_membership(self):
        terrain = generate_terrain(self.config, 606)
        world = generate_resources(terrain, self.config)
        grouped = {}
        for p in world.platforms:
            grouped.setdefault((p.kind, p.cluster_id), []).append(p)
        for (kind, cluster_id), members in grouped.items():
            cluster_type = members[0].cluster_type
            self.assertTrue(all(m.cluster_type == cluster_type for m in members))
            if cluster_type == "individual":
                self.assertEqual(len(members), 1)
            elif cluster_type == "small":
                self.assertGreaterEqual(len(members), 1)  # Partial placement is allowed.
                self.assertLessEqual(len(members), 3)
            else:
                self.assertGreaterEqual(len(members), 1)  # Partial placement is allowed.
                self.assertLessEqual(len(members), 6)

    def test_clusters_are_within_configured_radius(self):
        terrain = generate_terrain(self.config, 707)
        world = generate_resources(terrain, self.config)
        grouped = {}
        for p in world.platforms:
            grouped.setdefault(p.cluster_id, []).append(p)
        for members in grouped.values():
            cluster_type = members[0].cluster_type
            radius = {"individual": 0, "small": 2, "large": 4}[cluster_type]
            x0, y0 = members[0].x, members[0].y
            for p in members:
                self.assertLessEqual(max(abs(p.x-x0), abs(p.y-y0)), radius)

    def test_platforms_can_share_tile_across_resource_types(self):
        config = load_configuration("baseline_001")
        config["environment"]["resources"]["base_placement_event_probabilities"] = {
            kind: 1.0 for kind in RESOURCE_TYPES
        }
        terrain = generate_terrain(config, 808)
        world = generate_resources(terrain, config)
        tiles = {}
        for p in world.platforms:
            tiles.setdefault((p.x, p.y), set()).add(p.kind)
        self.assertTrue(any(len(kinds) > 1 for kinds in tiles.values()))

    def test_zero_probability_removes_kind(self):
        config = load_configuration("baseline_001")
        config["environment"]["resources"]["base_placement_event_probabilities"]["berry_bush"] = 0
        world = generate_resources(generate_terrain(config, 909), config)
        self.assertFalse(any(p.kind == "berry_bush" for p in world.platforms))

    def test_probability_one_generates_placement_events_everywhere(self):
        config = load_configuration("baseline_001")
        config["environment"]["resources"]["base_placement_event_probabilities"] = {
            kind: 1.0 for kind in RESOURCE_TYPES
        }
        world = generate_resources(generate_terrain(config, 910), config)
        for kind in RESOURCE_TYPES:
            self.assertGreater(world.platform_counts()[kind], 0)

    def test_invalid_probability_rejected(self):
        config = load_configuration("baseline_001")
        config["environment"]["resources"]["base_placement_event_probabilities"]["wood_tree"] = 2
        with self.assertRaises(ResourceGenerationError):
            generate_resources(generate_terrain(config, 911), config)

    def test_invalid_cluster_probability_rejected(self):
        config = load_configuration("baseline_001")
        config["environment"]["resources"]["cluster_probabilities"]["fruit_tree"]["large"] = 0.9
        with self.assertRaises(ResourceGenerationError):
            generate_resources(generate_terrain(config, 912), config)

    def test_resource_seed_override_is_independent_and_deterministic(self):\n        terrain = generate_terrain(self.config, 1001)\n        first = generate_resources(terrain, self.config, seed=2001)\n        second = generate_resources(terrain, self.config, seed=2001)\n        other = generate_resources(terrain, self.config, seed=2002)\n        self.assertEqual(first.to_dict(), second.to_dict())\n        self.assertNotEqual(first.to_dict(), other.to_dict())\n\n    def test_resource_layer_is_independent_of_water_settings(self):\n        terrain = generate_terrain(self.config, 1002)\n        first = generate_resources(terrain, self.config)\n        altered = load_configuration("baseline_001")\n        altered["environment"]["water_generation"]["enabled"] = False\n        second = generate_resources(terrain, altered)\n        self.assertEqual(first.to_dict(), second.to_dict())\n\n    def test_empty_config_defaults_are_used(self):
        config = load_configuration("baseline_001")
        config["environment"]["resources"].pop("base_placement_event_probabilities")
        config["environment"]["resources"].pop("cluster_probabilities")
        world = generate_resources(generate_terrain(config, 913), config)
        self.assertIsInstance(world.platform_counts(), dict)


if __name__ == "__main__":
    unittest.main()
