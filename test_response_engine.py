import unittest

from response_engine import ResponseEngine


def anomaly(timestamp, components=("gps",)):
    return {
        "timestamp": timestamp,
        "is_anomaly": True,
        "untrusted_components": list(components),
        "component_scores": {component: 0.3 for component in components},
    }


def clean(timestamp):
    return {"timestamp": timestamp, "is_anomaly": False}


class ResponseEngineThresholdTests(unittest.TestCase):
    def test_threshold_must_be_positive_integer(self):
        for value in (True, 1.5, "3", None):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    ResponseEngine(escalate_after=value)
        for value in (0, -1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ResponseEngine(escalate_after=value)

    def test_sustained_anomaly_escalates_at_configured_threshold_once(self):
        engine = ResponseEngine(escalate_after=2)
        engine.handle(anomaly(0))
        self.assertFalse(engine.emergency_triggered)
        engine.handle(anomaly(1))
        self.assertTrue(engine.emergency_triggered)
        engine.handle(anomaly(2))
        actions = [entry["action"] for entry in engine.log]
        self.assertEqual(actions.count("EMERGENCY_ESCALATION"), 1)
        self.assertEqual(actions.count("RTL_TRIGGERED"), 1)
        self.assertEqual(actions.count("SECURE_WIPE_TRIGGERED"), 1)

    def test_multi_component_anomaly_escalates_immediately(self):
        engine = ResponseEngine(escalate_after=5)
        engine.handle(anomaly(0, ("gps", "imu")))
        escalation = next(
            entry for entry in engine.log
            if entry["action"] == "EMERGENCY_ESCALATION"
        )
        self.assertEqual(escalation["reason"], "multi_component_compromise")
        self.assertTrue(engine.emergency_triggered)

    def test_clean_samples_decay_streak_and_restore_component(self):
        engine = ResponseEngine(escalate_after=3)
        engine.handle(anomaly(0))
        engine.handle(anomaly(1))
        self.assertEqual(engine.untrusted_streak["gps"], 2)
        engine.handle(clean(2))
        self.assertEqual(engine.untrusted_streak["gps"], 1)
        self.assertIn("gps", engine.isolated_components)
        engine.handle(clean(3))
        self.assertNotIn("gps", engine.untrusted_streak)
        self.assertNotIn("gps", engine.isolated_components)
        self.assertEqual(engine.log[-1]["action"], "RESTORE")

    def test_manual_reset_allows_a_later_emergency(self):
        engine = ResponseEngine(escalate_after=1)
        engine.handle(anomaly(0))
        engine.reset_emergency()
        engine.handle(anomaly(1))
        actions = [entry["action"] for entry in engine.log]
        self.assertEqual(actions.count("EMERGENCY_ESCALATION"), 2)


if __name__ == "__main__":
    unittest.main()
