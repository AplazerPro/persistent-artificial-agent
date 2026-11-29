import unittest
from experiment_001.runtime import create_world_runtime
class TestRuntimeDiagonalRules(unittest.TestCase):
    def test_diagonal_cannot_cut_blocked_corner(self):
        rt=create_world_runtime("baseline_001",13)
        found=False
        for y in range(1,rt.height-1):
            for x in range(1,rt.width-1):
                # Find a dry tile with a dry diagonal target.
                if rt.water.tile_features[y][x] is not None: continue
                if rt.water.tile_features[y+1][x+1] is not None: continue
                rt.agent.x,rt.agent.y=x,y
                rt.water.tile_features[y+1][x]="blocked-test"
                rt.water.tile_features[y][x+1]=None
                self.assertFalse(rt.can_move(1,1))
                found=True
                break
            if found: break
        self.assertTrue(found,"Could not find suitable test location")
if __name__=="__main__": unittest.main()
