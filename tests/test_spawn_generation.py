import unittest
from dataclasses import replace
from experiment_001.configuration import load_configuration
from experiment_001.terrain import generate_terrain
from experiment_001.water import generate_water
from experiment_001.resources import generate_resources
from experiment_001.spawn import SpawnGenerationError, generate_spawn
class TestSpawnGeneration(unittest.TestCase):
    def build_world(self, seed):
        cfg=load_configuration("resource_density_half_001")
        t=generate_terrain(cfg,seed); w=generate_water(t,cfg); r=generate_resources(t,cfg)
        return t,w,r
    def test_spawn_is_inside_world_and_dry(self):
        t,w,r=self.build_world(1); s=generate_spawn(t,w,r)
        self.assertTrue(0<=s.x<t.width and 0<=s.y<t.height)
        self.assertIsNone(w.tile_features[s.y][s.x])
    def test_reproducible_same_seed(self):
        world=self.build_world(2026)
        self.assertEqual(generate_spawn(*world).to_dict(),generate_spawn(*world).to_dict())
    def test_different_seeds_vary(self):
        a=generate_spawn(*self.build_world(1)); b=generate_spawn(*self.build_world(2))
        self.assertNotEqual((a.x,a.y),(b.x,b.y))
    def test_seed_mismatch_rejected(self):
        t,w,r=self.build_world(3)
        with self.assertRaises(SpawnGenerationError): generate_spawn(t,w,r,seed=4)
    def test_dimension_mismatch_rejected(self):
        t,w,r=self.build_world(5)
        with self.assertRaises(SpawnGenerationError): generate_spawn(t,replace(w,width=w.width+1),r)
if __name__=="__main__": unittest.main()
