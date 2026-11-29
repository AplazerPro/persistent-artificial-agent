import unittest

from experiment_001.configuration import load_configuration
from experiment_001.terrain import generate_terrain
from experiment_001.water import CAPACITIES, generate_water


def connected(tiles):
    remaining = set(tiles)
    if not remaining:
        return True
    pending = [remaining.pop()]
    while pending:
        x, y = pending.pop()
        for point in list(remaining):
            if max(abs(point[0] - x), abs(point[1] - y)) <= 1:
                remaining.remove(point)
                pending.append(point)
    return not remaining


class TestWaterGeneration(unittest.TestCase):
    def setUp(self):
        self.config = load_configuration("baseline_001")

    def test_same_seed_reproduces_water_features(self):
        terrain = generate_terrain(self.config, 912)
        first = generate_water(terrain, self.config)
        second = generate_water(terrain, self.config)
        self.assertEqual(first.to_dict(), second.to_dict())

    def test_water_does_not_mutate_terrain(self):
        terrain = generate_terrain(self.config, 913)
        before = terrain.to_dict()
        generate_water(terrain, self.config)
        self.assertEqual(terrain.to_dict(), before)

    def test_features_are_in_bounds_non_overlapping_and_connected(self):
        terrain = generate_terrain(self.config, 914)
        water = generate_water(terrain, self.config)
        occupied = set()
        for feature in water.features:
            self.assertTrue(feature.tiles)
            self.assertTrue(connected(feature.tiles))
            self.assertEqual(feature.capacity_units, CAPACITIES[feature.kind])
            for x, y in feature.tiles:
                self.assertTrue(0 <= x < terrain.width)
                self.assertTrue(0 <= y < terrain.height)
                self.assertNotIn((x, y), occupied)
                occupied.add((x, y))
                self.assertEqual(water.tile_features[y][x], feature.feature_id)

    def test_rivers_are_narrow_connected_paths(self):
        terrain = generate_terrain(self.config, 915)
        water = generate_water(terrain, self.config)
        for feature in water.features:
            if feature.kind == "river":
                self.assertGreaterEqual(len(feature.tiles), 5)
                self.assertTrue(connected(feature.tiles))
                self.assertIsNone(feature.capacity_units)

    def test_rivers_do_not_make_material_uphill_steps(self):
        for seed in range(1, 101):
            terrain = generate_terrain(self.config, seed)
            water = generate_water(terrain, self.config)
            for feature in water.features:
                if feature.kind != "river":
                    continue
                elevations = [terrain.elevation[y][x] for x, y in feature.tiles]
                for before, after in zip(elevations, elevations[1:]):
                    self.assertLessEqual(
                        after - before,
                        0.0200000001,
                        msg=f"River {feature.feature_id} in seed {seed} rises by {after - before:.4f}",
                    )

    def test_wetland_water_only_appears_on_wetland_tiles(self):
        for seed in range(1, 101):
            terrain = generate_terrain(self.config, seed)
            water = generate_water(terrain, self.config)
            for feature in water.features:
                if feature.kind == "wetland_water":
                    self.assertEqual(len(feature.tiles), 1)
                    x, y = feature.tiles[0]
                    self.assertEqual(terrain.terrain[y][x], "wetland")
                    self.assertGreater(terrain.moisture[y][x], 0.50)
                    self.assertLess(terrain.elevation[y][x], 0.28)
                    self.assertEqual(feature.capacity_units, 10)

    def test_wetland_water_probability_zero_disables_placement(self):
        config = load_configuration("baseline_001")
        config["environment"]["water_generation"]["wetland_water"]["tile_probability"] = 0
        for seed in range(1, 21):
            terrain = generate_terrain(config, seed)
            water = generate_water(terrain, config)
            self.assertFalse(any(f.kind == "wetland_water" for f in water.features))

    def test_wetland_water_probability_one_uses_all_remaining_eligible_tiles(self):
        config = load_configuration("baseline_001")
        config["environment"]["water_generation"]["wetland_water"]["tile_probability"] = 1
        terrain = generate_terrain(config, 926)
        water = generate_water(terrain, config)
        occupied_before_wetland_water = {
            tile for feature in water.features if feature.kind != "wetland_water"
            for tile in feature.tiles
        }
        expected = {
            (x, y)
            for y in range(terrain.height)
            for x in range(terrain.width)
            if terrain.terrain[y][x] == "wetland"
            and terrain.moisture[y][x] > 0.50
            and terrain.elevation[y][x] < 0.28
            and (x, y) not in occupied_before_wetland_water
        }
        actual = {
            feature.tiles[0]
            for feature in water.features
            if feature.kind == "wetland_water"
        }
        self.assertEqual(actual, expected)

    def test_invalid_wetland_water_probability_is_rejected(self):
        config = load_configuration("baseline_001")
        config["environment"]["water_generation"]["wetland_water"]["tile_probability"] = 1.5
        terrain = generate_terrain(config, 927)
        with self.assertRaises(ValueError):
            generate_water(terrain, config)

    def test_disabled_water_returns_empty_layer(self):
        config = load_configuration("baseline_001")
        config["environment"]["water_generation"]["enabled"] = False
        terrain = generate_terrain(config, 916)
        water = generate_water(terrain, config)
        self.assertEqual(water.features, [])
        self.assertTrue(all(value is None for row in water.tile_features for value in row))

    def test_water_seed_can_be_separated_from_terrain_seed(self):
        terrain = generate_terrain(self.config, 917)
        first = generate_water(terrain, self.config, seed=1)
        second = generate_water(terrain, self.config, seed=2)
        self.assertNotEqual(first.to_dict(), second.to_dict())


if __name__ == "__main__":
    unittest.main()
