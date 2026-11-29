import unittest

from experiment_001.configuration import load_configuration
from audit_water_generation import audit_worlds


class TestWaterAudit(unittest.TestCase):
    def test_audit_covers_requested_seed_range_and_reports_metrics(self):
        config = load_configuration("baseline_001")
        report = audit_worlds(config, count=100, start_seed=1)
        self.assertEqual(report["audit"]["seed_count"], 100)
        self.assertEqual(report["audit"]["start_seed"], 1)
        self.assertEqual(report["audit"]["end_seed"], 100)
        self.assertEqual(set(report["feature_summary"]), {"lake", "pond", "river", "small_source"})
        self.assertIn("worlds_without_any_water", report["world_summary"])
        self.assertIn("step_counts", report["river_elevation"])
        self.assertEqual(report["structural_violation_count"], 0)


if __name__ == "__main__":
    unittest.main()
