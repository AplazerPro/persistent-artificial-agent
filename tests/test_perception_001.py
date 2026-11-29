"""Basic local perception regression tests."""
import unittest
from types import SimpleNamespace
from experiment_001.perception import PerceptionSystem, PerceptionError

def runtime(terrain, wood=None):
    h=len(terrain); w=len(terrain[0]); wood=wood or [[False]*w for _ in range(h)]
    ps=[]; ids=[[[] for _ in range(w)] for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if wood[y][x]:
                p=SimpleNamespace(platform_id=f"p{x}_{y}",kind="wood_tree")
                ps.append(p); ids[y][x].append(p.platform_id)
    return SimpleNamespace(agent=SimpleNamespace(x=2,y=2),width=w,height=h,
        terrain=SimpleNamespace(terrain=terrain),
        water=SimpleNamespace(tile_features=[[None]*w for _ in range(h)],features=[]),
        resources=SimpleNamespace(tile_platforms=ids,platforms=ps))

class TestPerception(unittest.TestCase):
    def test_default_radius_square(self):
        r=runtime([["grassland"]*5 for _ in range(5)])
        self.assertEqual(PerceptionSystem().observe(r)["visible_tile_count"],25)
    def test_edge_clip(self):
        r=runtime([["grassland"]*5 for _ in range(5)])
        r.agent.x=0; r.agent.y=0
        self.assertEqual(PerceptionSystem(2).observe(r)["visible_tile_count"],9)
    def test_forest_occludes(self):
        t=[["grassland"]*5 for _ in range(5)]; t[2][3]="forest"
        coords={(v["x"],v["y"]) for v in PerceptionSystem().observe(runtime(t))["visible_tiles"]}
        self.assertIn((3,2),coords); self.assertNotIn((4,2),coords)
    def test_tree_platform_occludes(self):
        w=[[False]*5 for _ in range(5)]; w[2][3]=True
        obs=PerceptionSystem().observe(runtime([["grassland"]*5 for _ in range(5)],w))
        coords={(v["x"],v["y"]) for v in obs["visible_tiles"]}
        self.assertIn((3,2),coords); self.assertNotIn((4,2),coords)
    def test_reject_bad_radius(self):
        with self.assertRaises(PerceptionError): PerceptionSystem(-1)

if __name__=="__main__": unittest.main()
