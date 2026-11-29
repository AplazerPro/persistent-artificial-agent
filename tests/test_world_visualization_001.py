"""World preview helper tests."""
import unittest
from experiment_001.runtime import create_world_runtime
from experiment_001.world_visualization import build_world_preview

class TestWorldVisualization(unittest.TestCase):
    def test_preview_contains_every_tile_and_spawn(self):
        runtime=create_world_runtime("baseline_001",12)
        data=build_world_preview(runtime)
        self.assertEqual(len(data["tiles"]),runtime.width*runtime.height)
        self.assertEqual(data["spawn"],{"x":runtime.spawn.x,"y":runtime.spawn.y})
        spawn_tiles=[t for t in data["tiles"] if t["spawn"]]
        self.assertEqual(len(spawn_tiles),1)
    def test_water_and_resource_overlay_data(self):
        runtime=create_world_runtime("baseline_001",23)
        data=build_world_preview(runtime)
        self.assertTrue(all("color" in t and "marker" in t for t in data["tiles"]))
        self.assertEqual(data["resource_counts"],runtime.resources.platform_counts())

if __name__=="__main__":unittest.main()
