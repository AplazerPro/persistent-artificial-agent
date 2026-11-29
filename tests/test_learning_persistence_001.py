"""Learning persistence regression tests."""
import json
import tempfile
import unittest
from pathlib import Path
from experiment_001.runtime import create_world_runtime
from experiment_001.actions import ActionExecutor
from experiment_001.decision import AgentController

class TestLearningPersistence(unittest.TestCase):
    def controller(self,seed=7):
        rt=create_world_runtime("baseline_001",seed)
        return AgentController(ActionExecutor(rt),seed=seed,exploration_rate=0.25)
    def test_checkpoint_roundtrip_q_table_counts_and_rng(self):
        first=self.controller()
        state=("sample",2,3,("berries",4))
        first.q_agent.q_values[state]["LOOK"]=4.25
        first.q_agent.q_values[state]["WAIT"]=-1.0
        first.q_agent.update_count=17
        first.action_counts[(state,"LOOK")]=9
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"memory.json"
            first.save_checkpoint(path)
            second=self.controller()
            second.load_checkpoint(path)
            self.assertEqual(second.q_agent.q_values[state]["LOOK"],4.25)
            self.assertEqual(second.q_agent.q_values[state]["WAIT"],-1.0)
            self.assertEqual(second.q_agent.update_count,17)
            self.assertEqual(second.action_counts[(state,"LOOK")],9)
            options=["LOOK","WAIT","REST"]
            seq1=[first.choose_action(state,options)[0] for _ in range(10)]
            seq2=[second.choose_action(state,options)[0] for _ in range(10)]
            self.assertEqual(seq1,seq2)
    def test_reset_episode_preserves_learning_and_counts(self):
        controller=self.controller()
        state=controller.state()
        controller.q_agent.q_values[state]["REST"]=3.0
        controller.action_counts[(state,"REST")]=2
        controller.last_observation={"agent_position":{"x":1,"y":1},"visible_tiles":[]}
        controller.records.append(object())
        controller.reset_episode()
        self.assertIsNone(controller.last_observation)
        self.assertEqual(controller.records,[])
        self.assertEqual(controller.q_agent.q_values[state]["REST"],3.0)
        self.assertEqual(controller.action_counts[(state,"REST")],2)
    def test_checkpoint_version_validation(self):
        controller=self.controller()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.json"
            path.write_text(json.dumps({"checkpoint_version":999}),encoding="utf-8")
            with self.assertRaises(ValueError): controller.load_checkpoint(path)

if __name__=="__main__": unittest.main()
