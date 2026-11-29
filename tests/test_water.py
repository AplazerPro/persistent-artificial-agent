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

    def test_disabled_water_returns_empty_layer(self):
        terrain = generate_terrain(self.config, 916)
        config = load_configuration("baseline_001")
        config["environment"]["water_generation"]["enabled"] = False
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
