import unittest

from experiment_001.configuration import (
    ConfigurationError,
    load_configuration,
    load_schema,
    validate_configuration,
)


class TestConfiguration(unittest.TestCase):
    def test_baseline_loads_and_validates(self):
        config = load_configuration("baseline_001")
        self.assertEqual(config["environment"]["width"], 20)
        self.assertEqual(validate_configuration(config), [])

    def test_schema_has_editable_categories(self):
        schema = load_schema()
        category_ids = {category["id"] for category in schema["categories"]}
        self.assertTrue({"world", "survival", "agent", "learning", "experiment"} <= category_ids)

    def test_invalid_learning_rate_is_rejected(self):
        config = load_configuration("baseline_001")
        config["learning"]["learning_rate"] = 1.5
        errors = validate_configuration(config)
        self.assertTrue(any("learning.learning_rate" in error for error in errors))

    def test_inconsistent_episode_length_is_rejected(self):
        config = load_configuration("baseline_001")
        config["environment"]["maximum_ticks_per_episode"] = 999
        errors = validate_configuration(config)
        self.assertTrue(any("maximum_ticks_per_episode" in error for error in errors))

    def test_baseline_cannot_be_overwritten(self):
        from experiment_001.configuration import save_profile

        config = load_configuration("baseline_001")
        with self.assertRaises(ConfigurationError):
            save_profile(config, "baseline_001")


if __name__ == "__main__":
    unittest.main()
