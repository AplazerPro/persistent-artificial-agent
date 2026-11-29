import unittest
from experiment_001.runtime import WorldRuntimeError, create_world_runtime
class TestWorldRuntime(unittest.TestCase):
    def test_initial_runtime_state(self):
        rt=create_world_runtime("resource_density_half_001",12)
        self.assertEqual((rt.tick,rt.day),(0,1))
        self.assertEqual(rt.agent.energy,100.0)
        self.assertEqual(rt.agent.hunger,0.0)
        self.assertEqual(rt.agent.inventory,[])
        self.assertEqual(rt.agent.inventory_capacity,5)
        self.assertTrue(rt.is_walkable(rt.agent.x,rt.agent.y))
    def test_same_seed_reproducible(self):
        a=create_world_runtime("resource_density_half_001",77)
        b=create_world_runtime("resource_density_half_001",77)
        self.assertEqual(a.to_summary(),b.to_summary())
        self.assertEqual(a.terrain.to_dict(),b.terrain.to_dict())
        self.assertEqual(a.water.to_dict(),b.water.to_dict())
        self.assertEqual(a.resources.to_dict(),b.resources.to_dict())
    def test_profile_and_seed_are_recorded(self):
        rt=create_world_runtime("baseline_001",2)
        self.assertEqual(rt.profile_id,"baseline_001")
        self.assertEqual(rt.seed,2)
    def test_bounds_and_water_blocking(self):
        rt=create_world_runtime("baseline_001",6)
        self.assertFalse(rt.is_walkable(-1,0))
        self.assertFalse(rt.is_walkable(rt.width,0))
        water_tiles=[(x,y) for y in range(rt.height) for x in range(rt.width) if rt.water.tile_features[y][x] is not None]
        if water_tiles:
            x,y=water_tiles[0]
            self.assertFalse(rt.is_walkable(x,y))
    def test_movement_validity_no_side_effect(self):
        rt=create_world_runtime("baseline_001",4)
        original=(rt.agent.x,rt.agent.y,rt.agent.energy)
        self.assertFalse(rt.can_move(0,0))
        self.assertFalse(rt.can_move(2,0))
        self.assertEqual((rt.agent.x,rt.agent.y,rt.agent.energy),original)
    def test_clock_day_transitions_and_terminal(self):
        rt=create_world_runtime("baseline_001",1)
        rt.advance_clock(99)
        self.assertEqual((rt.tick,rt.day),(99,1))
        rt.advance_clock()
        self.assertEqual((rt.tick,rt.day),(100,1))
        rt.advance_clock()
        self.assertEqual((rt.tick,rt.day),(101,2))
        rt.advance_clock(rt.maximum_ticks-101)
        self.assertEqual(rt.tick,rt.maximum_ticks)
        self.assertTrue(rt.terminal)
        self.assertEqual(rt.terminal_reason,"time_limit")
        with self.assertRaises(WorldRuntimeError): rt.advance_clock()
    def test_clock_overflow_and_invalid_increment(self):
        rt=create_world_runtime("baseline_001",8)
        with self.assertRaises(WorldRuntimeError): rt.advance_clock(0)
        with self.assertRaises(WorldRuntimeError): rt.advance_clock(rt.maximum_ticks+1)
    def test_config_is_copy_not_shared(self):
        a=create_world_runtime("baseline_001",3)
        b=create_world_runtime("baseline_001",3)
        a.config["survival"]["starting_energy"]=2
        self.assertEqual(b.config["survival"]["starting_energy"],100)
if __name__=="__main__": unittest.main()
