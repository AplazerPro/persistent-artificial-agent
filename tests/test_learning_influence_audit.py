"""Tests for learning influence audit diagnostics and action-value sensitivity."""
import unittest
from experiment_001.runtime import create_world_runtime
from experiment_001.actions import ActionExecutor
from experiment_001.decision import AgentController
from experiment_001.learning_audit import audit_learning_controller


class TestLearningInfluenceAudit(unittest.TestCase):
    def make_controller(self, learning_enabled=True):
        runtime = create_world_runtime("baseline_001", 23)
        return AgentController(ActionExecutor(runtime), seed=44, exploration_rate=0.0,
                             learning_enabled=learning_enabled)

    def test_q_value_diagnostics_and_state_reuse(self):
        controller = self.make_controller()
        state = controller.state()
        controller.q_agent.q_values[state].update({"A": 2.0, "B": -3.0, "C": 0.0})
        controller.action_counts[(state, "A")] = 4
        controller.action_counts[(state, "B")] = 2
        audit = audit_learning_controller(controller)
        self.assertEqual(audit["q_entry_count"], 3)
        self.assertEqual(audit["q_values_positive"], 1)
        self.assertEqual(audit["q_values_negative"], 1)
        self.assertEqual(audit["q_values_zero"], 1)
        self.assertEqual(audit["repeatedly_visited_state_count"], 1)
        self.assertEqual(audit["states_with_multiple_learned_actions"], 1)
        self.assertEqual(audit["state_action_visit_count"], 6)

    def test_greedy_choice_follows_q_values_and_reverses(self):
        controller = self.make_controller()
        state = controller.state()
        actions = ["ACTION_A", "ACTION_B"]
        controller.q_agent.q_values[state].update({"ACTION_A": 1.0, "ACTION_B": 9.0})
        choice_one, values_one, explored_one = controller.choose_action(state, actions)
        self.assertEqual(choice_one, "ACTION_B")
        self.assertEqual(values_one["ACTION_B"], 9.0)
        self.assertFalse(explored_one)
        controller.q_agent.q_values[state].update({"ACTION_A": 10.0, "ACTION_B": -2.0})
        choice_two, _, explored_two = controller.choose_action(state, actions)
        self.assertEqual(choice_two, "ACTION_A")
        self.assertFalse(explored_two)

    def test_control_reports_zero_q_table_and_no_updates(self):
        controller = self.make_controller(learning_enabled=False)
        audit = audit_learning_controller(controller)
        self.assertFalse(audit["learning_enabled"])
        self.assertEqual(audit["q_entry_count"], 0)
        self.assertEqual(audit["q_update_count"], 0)

    def test_audit_is_non_mutating(self):
        controller = self.make_controller()
        before_updates = controller.q_agent.update_count
        before_q = dict(controller.q_agent.q_values)
        audit_learning_controller(controller)
        self.assertEqual(controller.q_agent.update_count, before_updates)
        self.assertEqual(dict(controller.q_agent.q_values), before_q)


if __name__ == "__main__":
    unittest.main()
