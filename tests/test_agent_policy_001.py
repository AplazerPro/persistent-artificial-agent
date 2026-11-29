"""Agent Policy 001 regression tests."""
import unittest
from experiment_001.runtime import create_world_runtime
from experiment_001.actions import ActionExecutor
from experiment_001.decision import AgentController

class TestAgentController(unittest.TestCase):
    def setUp(self):
        self.rt=create_world_runtime("baseline_001",23)
        self.ex=ActionExecutor(self.rt)
        self.controller=AgentController(self.ex,seed=44,exploration_rate=0.0)
    def test_initial_action_space_does_not_assume_map(self):
        actions=self.controller.available_actions()
        self.assertEqual(actions,["LOOK","WAIT","REST"])
    def test_look_updates_observation_and_action_catalog(self):
        state=self.controller.state()
        self.controller.q_agent.q_values[state]["LOOK"]=1.0
        rec=self.controller.step()
        self.assertEqual(rec.action,"LOOK")
        self.assertIsNotNone(self.controller.last_observation)
        actions=self.controller.available_actions()
        self.assertIn("MOVE:1,0",actions)
        self.assertIn("LOOK",actions)
        self.controller.last_observation={"agent_position":{"x":0,"y":0},"visible_tiles":[
            {"x":1,"y":0,"terrain":"grassland","water":None,"resources":["berry_bush"]},
            {"x":0,"y":1,"terrain":"wetland","water":"pond","resources":[]}]}
        actions=self.controller.available_actions()
        self.assertIn("HARVEST:1,0:berry_bush",actions)
        self.assertIn("COLLECT_WATER:0,1",actions)
    def test_step_updates_q_and_event_trace(self):
        state=self.controller.state()
        self.controller.q_agent.q_values[state]["LOOK"]=1.0
        rec=self.controller.step()
        self.assertEqual(rec.action,"LOOK")
        self.assertEqual(self.rt.tick,1)
        self.assertEqual(self.controller.q_agent.update_count,1)
        self.assertEqual(rec.event.action,"LOOK")
    def test_seed_reproducible_action_selection(self):
        other=AgentController(ActionExecutor(create_world_runtime("baseline_001",23)),seed=44,exploration_rate=0.25)
        seq1=[self.controller.choose_action(self.controller.state(),self.controller.available_actions())[0] for _ in range(10)]
        seq2=[other.choose_action(other.state(),other.available_actions())[0] for _ in range(10)]
        self.assertEqual(seq1,seq2)
    def test_terminal_reward_updates_without_bootstrap(self):
        state=self.controller.state()
        updated=self.controller.q_agent.update(state,"LOOK",reward=7,next_state=("terminal",),next_actions=[],terminal=True)
        self.assertAlmostEqual(updated,0.7)
    def test_reject_bad_exploration_rate(self):
        with self.assertRaises(ValueError): AgentController(self.ex,exploration_rate=1.1)

if __name__=="__main__": unittest.main()
