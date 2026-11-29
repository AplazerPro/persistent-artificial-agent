import unittest

from experiment_001.configuration import load_configuration
from experiment_001.terrain import TERRAIN_TYPES, TerrainGenerationError, generate_terrain


class TestTerrainGeneration(unittest.TestCase):
    def setUp(self):
        self.config = load_configuration("baseline_001")

    def test_dimensions_and_values_are_valid(self):
        world = generate_terrain(self.config, seed=101)
        self.assertEqual(world.width, 20)
        self.assertEqual(world.height, 20)
        self.assertEqual(len(world.terrain), 20)
        self.assertTrue(all(len(row) == 20 for row in world.terrain))
        self.assertTrue(all(tile in TERRAIN_TYPES for row in world.terrain for tile in row))
        self.assertTrue(all(0.0 <= value <= 1.0 for row in world.elevation for value in row))
        self.assertTrue(all(0.0 <= value <= 1.0 for row in world.moisture for value in row))

    def test_low_elevation_high_moisture_is_wetland_not_water(self):
        from experiment_001.terrain import _classify
        self.assertEqual(_classify(0.10, 0.90), "wetland")

    def test_same_seed_reproduces_entire_terrain(self):
        first = generate_terrain(self.config, seed=2026)
        second = generate_terrain(self.config, seed=2026)
        self.assertEqual(first.to_dict(), second.to_dict())

    def test_different_seeds_change_world(self):
        first = generate_terrain(self.config, seed=11)
        second = generate_terrain(self.config, seed=12)
        self.assertNotEqual(first.terrain, second.terrain)

    def test_scale_is_selected_inside_configured_range(self):
        world = generate_terrain(self.config, seed=303)
        settings = self.config["environment"]["terrain"]
        self.assertGreaterEqual(world.elevation_scale, settings["elevation_scale_min_tiles"])
        self.assertLessEqual(world.elevation_scale, settings["elevation_scale_max_tiles"])
        self.assertGreaterEqual(world.moisture_scale, settings["moisture_scale_min_tiles"])
        self.assertLessEqual(world.moisture_scale, settings["moisture_scale_max_tiles"])

    def test_non_square_map_is_supported(self):
        config = load_configuration("baseline_001")
        config["environment"]["width"] = 13
        config["environment"]["height"] = 7
        world = generate_terrain(config, seed=404)
        self.assertEqual((world.width, world.height), (13, 7))

    def test_disabled_terrain_is_not_silently_replaced(self):
        config = load_configuration("baseline_001")
        config["environment"]["terrain"]["enabled"] = False
        with self.assertRaises(TerrainGenerationError):
            generate_terrain(config, seed=505)

    def test_invalid_seed_is_rejected(self):
        with self.assertRaises(TerrainGenerationError):
            generate_terrain(self.config, seed=True)


if __name__ == "__main__":
    unittest.main()
