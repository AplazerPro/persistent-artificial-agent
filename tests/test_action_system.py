import unittest

from experiment_001.runtime import create_world_runtime
from experiment_001.actions import ActionExecutor, ActionSystemError


class TestActionSystem001(unittest.TestCase):
    def setUp(self):
        self.runtime = create_world_runtime("baseline_001", 23)
        self.executor = ActionExecutor(self.runtime)

    def test_wait_advances_tick_and_hunger(self):
        event = self.executor.execute("WAIT")
        self.assertEqual(self.runtime.tick, 1)
        self.assertAlmostEqual(self.runtime.agent.hunger, 0.05)
        self.assertEqual(event.energy_cost, 0)
        self.assertTrue(event.success)

    def test_look_free_four_then_costs_one_on_fifth(self):
        for _ in range(4):
            self.executor.execute("LOOK")
        self.assertEqual(self.runtime.agent.energy, 100)
        event = self.executor.execute("LOOK")
        self.assertEqual(event.energy_cost, 1)
        self.assertEqual(self.runtime.agent.energy, 99)
        self.executor.execute("WAIT")
        self.executor.execute("LOOK")
        self.assertEqual(self.runtime.agent.energy, 99)

    def test_move_validity_and_cost(self):
        # Find a legal adjacent move from spawn.
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
        move = next(((dx, dy) for dx, dy in directions if self.runtime.can_move(dx, dy)), None)
        self.assertIsNotNone(move)
        x0, y0 = self.runtime.agent.x, self.runtime.agent.y
        event = self.executor.execute("MOVE", dx=move[0], dy=move[1])
        self.assertTrue(event.success)
        self.assertEqual(self.runtime.tick, 1)
        self.assertEqual((self.runtime.agent.x, self.runtime.agent.y), (x0 + move[0], y0 + move[1]))
        expected = 1 if move[0] and move[1] else 0.5
        self.assertEqual(event.energy_cost, expected)
        self.assertEqual(self.runtime.agent.energy, 100 - expected)

    def test_failed_move_consumes_tick_but_not_move_energy(self):
        event = self.executor.execute("MOVE", dx=9, dy=0)
        self.assertFalse(event.success)
        self.assertEqual(event.failure_reason, "invalid_direction_or_blocked")
        self.assertEqual(self.runtime.tick, 1)
        self.assertEqual(self.runtime.agent.energy, 100)

    def test_zero_energy_grace_death(self):
        self.runtime.agent.energy = 0
        for _ in range(4):
            self.executor.execute("WAIT")
            self.assertTrue(self.runtime.agent.alive)
        self.executor.execute("WAIT")
        self.assertFalse(self.runtime.agent.alive)
        self.assertEqual(self.runtime.terminal_reason, "death:energy_depleted")

    def test_hunger_grace_death(self):
        self.runtime.agent.hunger = 100
        for _ in range(9):
            self.executor.execute("WAIT")
            self.assertTrue(self.runtime.agent.alive)
        self.executor.execute("WAIT")
        self.assertFalse(self.runtime.agent.alive)
        self.assertEqual(self.runtime.terminal_reason, "death:hunger_maximum")

    def test_log_contains_action_transition(self):
        event = self.executor.execute("WAIT")
        record = event.to_dict()
        self.assertEqual(record["tick_before"], 0)
        self.assertEqual(record["tick_after"], 1)
        self.assertEqual(record["position_before"], record["position_after"])
        self.assertEqual(len(self.executor.event_log()), 1)

    def test_reject_unsupported_and_terminal_action(self):
        with self.assertRaises(ActionSystemError):
            self.executor.execute("HARVEST")
        self.runtime.terminal = True
        with self.assertRaises(ActionSystemError):
            self.executor.execute("WAIT")


if __name__ == "__main__":
    unittest.main()
