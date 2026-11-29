"""Episode Runner 001 tests."""
import unittest
from experiment_001.runtime import create_world_runtime
from experiment_001.runner import ExperimentRunner, terminal_reward

class TestTerminalReward(unittest.TestCase):
    def test_success_reward_quality_formula(self):
        rt=create_world_runtime("baseline_001",5)
        rt.tick=rt.maximum_ticks; rt.day=rt.maximum_days
        rt.terminal=True; rt.terminal_reason="time_limit"
        rt.agent.energy=50; rt.agent.hunger=20
        reward,d,q=terminal_reward(rt)
        self.assertAlmostEqual(d,1.0)
        self.assertAlmostEqual(q,0.65)
        self.assertAlmostEqual(reward,93.0)
    def test_death_reward_survival_weight(self):
        rt=create_world_runtime("baseline_001",5)
        rt.tick=rt.maximum_ticks//2; rt.day=50
        rt.terminal=True; rt.terminal_reason="death:energy_depleted"
        rt.agent.alive=False; rt.agent.energy=0; rt.agent.hunger=100
        reward,d,q=terminal_reward(rt)
        self.assertAlmostEqual(d,0.5)
        self.assertAlmostEqual(q,0.0)
        self.assertAlmostEqual(reward,-55.0)

class TestEpisodeRunner(unittest.TestCase):
    def test_interrupted_episode_is_not_marked_death(self):
        runner=ExperimentRunner("baseline_001",exploration_rate=0.0)
        result=runner.run_episode(23,max_actions=4)
        self.assertFalse(result.terminal)
        self.assertEqual(result.terminal_reason,"technical_interruption:max_actions")
        self.assertEqual(result.action_count,4)
        self.assertIsNone(result.terminal_reward)
    def test_multiple_episodes_retain_q_memory(self):
        runner=ExperimentRunner("baseline_001",exploration_rate=0.0)
        results=runner.run_many([23,24],max_actions_per_episode=3)
        self.assertEqual(len(results),2)
        self.assertEqual(runner.episodes_completed,2)
        self.assertGreater(runner.learning_summary()["q_update_count"],0)
    def test_control_condition_does_not_update_or_retain_q_values(self):
        runner=ExperimentRunner("baseline_001",exploration_rate=0.0,learning_enabled=False)
        results=runner.run_many([23,24],max_actions_per_episode=5)
        self.assertEqual(len(results),2)
        summary=runner.learning_summary()
        self.assertEqual(summary["condition"],"control")
        self.assertFalse(summary["learning_enabled"])
        self.assertEqual(summary["q_state_count"],0)
        self.assertEqual(summary["q_update_count"],0)

    def test_control_rejects_checkpoint_loading(self):
        runner=ExperimentRunner("baseline_001",learning_enabled=False)
        with self.assertRaises(ValueError):
            runner.load_checkpoint("unused.json")

    def test_trace_optional_and_capture(self):
        runner=ExperimentRunner("baseline_001",exploration_rate=0.0)
        result=runner.run_episode(23,max_actions=2,keep_trace=True)
        self.assertEqual(len(result.trace),2)
        self.assertIsNotNone(result.trace[0]["event"])

if __name__=="__main__": unittest.main()
