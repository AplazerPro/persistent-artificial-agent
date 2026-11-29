"""Batch 1 interaction regression tests."""
import unittest
from experiment_001.runtime import create_world_runtime
from experiment_001.actions import ActionExecutor
from experiment_001.inventory import add_item, remove_item, count_items
from experiment_001.water import WaterFeature

class InventoryTests(unittest.TestCase):
    def test_stack_and_slot_limit(self):
        inv=[]
        self.assertEqual(add_item(inv,2,"berries",105),105)
        self.assertEqual(len(inv),2)
        self.assertEqual(count_items(inv,"berries"),105)
        self.assertEqual(add_item(inv,2,"water",1),0)
    def test_partial_capacity(self):
        inv=[]
        self.assertEqual(add_item(inv,1,"stone",150),99)
    def test_remove_quantity(self):
        inv=[]
        add_item(inv,2,"fruit",5)
        self.assertTrue(remove_item(inv,"fruit",3))
        self.assertEqual(count_items(inv,"fruit"),2)
        self.assertFalse(remove_item(inv,"fruit",3))

class InteractionTests(unittest.TestCase):
    def setUp(self):
        self.rt=create_world_runtime("baseline_001",23)
        self.ex=ActionExecutor(self.rt)
    def test_look_returns_observation_and_advances(self):
        ev=self.ex.execute("LOOK")
        self.assertEqual(ev.tick_after,1)
        self.assertIsNotNone(ev.observation)
        self.assertGreater(ev.observation["visible_tile_count"],0)
        self.assertEqual(ev.energy_cost,0)
    def test_harvest_stock_and_inventory(self):
        p=self.rt.resources.platforms[0]
        self.rt.agent.x,self.rt.agent.y=p.x,p.y
        initial=self.rt.resource_stock[p.platform_id]
        ev=self.ex.execute("HARVEST",platform_id=p.platform_id)
        self.assertTrue(ev.success,ev.failure_reason)
        self.assertEqual(self.rt.resource_stock[p.platform_id],initial-ev.inventory_change["quantity"])
        self.assertEqual(count_items(self.rt.agent.inventory,ActionExecutor.RESOURCE_ITEMS[p.kind]),ev.inventory_change["quantity"])
        self.assertEqual(ev.energy_cost,1.0)
    def test_failed_harvest_still_ticks(self):
        ev=self.ex.execute("HARVEST",platform_id="bad-id")
        self.assertFalse(ev.success)
        self.assertEqual(self.rt.tick,1)
        self.assertEqual(ev.energy_cost,0)
    def test_drop_and_pickup(self):
        add_item(self.rt.agent.inventory,self.rt.agent.inventory_capacity,"stone",3)
        drop=self.ex.execute("DROP",item="stone",quantity=2)
        self.assertTrue(drop.success)
        self.assertEqual(count_items(self.rt.agent.inventory,"stone"),1)
        pick=self.ex.execute("PICK_UP",item="stone",quantity=2)
        self.assertTrue(pick.success)
        self.assertEqual(count_items(self.rt.agent.inventory,"stone"),3)
    def test_collect_and_use_water(self):
        x,y=self.rt.agent.x,self.rt.agent.y
        tx,ty=(x+1,y) if x+1<self.rt.width else (x-1,y)
        feature=WaterFeature("test_source","small_source",[(tx,ty)],5)
        self.rt.water.features.append(feature)
        self.rt.water.tile_features[ty][tx]="test_source"
        self.rt.water_stock["test_source"]=5
        collected=self.ex.execute("COLLECT_WATER",x=tx,y=ty)
        self.assertTrue(collected.success,collected.failure_reason)
        self.assertEqual(self.rt.water_stock["test_source"],4)
        self.assertEqual(count_items(self.rt.agent.inventory,"water"),1)
        self.rt.agent.energy=50
        used=self.ex.execute("USE",item="water")
        self.assertTrue(used.success)
        self.assertAlmostEqual(self.rt.agent.energy,50.1)
        self.assertEqual(count_items(self.rt.agent.inventory,"water"),0)
    def test_rest_recovers_energy_and_increases_hunger(self):
        self.rt.agent.energy=20
        self.rt.agent.hunger=5
        ev=self.ex.execute("REST")
        self.assertTrue(ev.success)
        self.assertAlmostEqual(self.rt.agent.energy,20.5)
        self.assertAlmostEqual(self.rt.agent.hunger,5.05)
        self.assertEqual(ev.energy_cost,0)
        self.assertEqual(ev.inventory_change["rest_energy_gain"],0.5)
    def test_resource_regrows_after_recovery_interval(self):
        p=next(p for p in self.rt.resources.platforms if p.kind=="berry_bush")
        self.rt.resource_stock[p.platform_id]=0
        self.rt.resource_regrowth_day[p.platform_id]=1
        self.rt.tick=10*self.rt.ticks_per_day
        self.rt.day=10
        ev=self.ex.execute("WAIT")
        self.assertEqual(self.rt.day,11)
        self.assertEqual(self.rt.resource_stock[p.platform_id],p.yield_per_cycle)
        self.assertTrue(any(x["platform_id"]==p.platform_id for x in ev.regenerated_resources))
    def test_nonrenewable_stone_does_not_regrow(self):
        p=next((p for p in self.rt.resources.platforms if p.kind=="stone_deposit"),None)
        if p is None: self.skipTest("No stone platform in this seed.")
        self.rt.resource_stock[p.platform_id]=0
        self.rt.resource_regrowth_day[p.platform_id]=1
        self.rt.tick=99*self.rt.ticks_per_day
        self.rt.day=100
        ev=self.ex.execute("WAIT")
        self.assertEqual(self.rt.resource_stock[p.platform_id],0)
        self.assertNotIn(p.platform_id,[x["platform_id"] for x in ev.regenerated_resources])
    def test_food_use_effect(self):
        add_item(self.rt.agent.inventory,self.rt.agent.inventory_capacity,"berries",1)
        self.rt.agent.energy=50
        self.rt.agent.hunger=10
        ev=self.ex.execute("USE",item="berries")
        self.assertTrue(ev.success)
        self.assertAlmostEqual(self.rt.agent.energy,54.5)
        self.assertAlmostEqual(self.rt.agent.hunger,6.05)
        self.assertEqual(count_items(self.rt.agent.inventory,"berries"),0)

if __name__=="__main__": unittest.main()
