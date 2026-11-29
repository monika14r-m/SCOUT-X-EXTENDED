import json
import math
import tempfile
import unittest
from pathlib import Path

from main import run


class MainRunValidationTests(unittest.TestCase):
    def test_invalid_duration_values_are_rejected(self):
        for value in (0, -1, math.nan, math.inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    run(value, 10, 42, "results")

    def test_duration_wrong_types_are_rejected(self):
        for value in (True, "60"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    run(value, 10, 42, "results")

    def test_invalid_hz_values_are_rejected(self):
        for value in (0, -1, math.nan, math.inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    run(60, value, 42, "results")

    def test_hz_wrong_types_are_rejected(self):
        for value in (True, "10"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    run(60, value, 42, "results")

    def test_seed_must_be_integer_and_not_boolean(self):
        for value in (True, 1.5, "42"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    run(60, 10, value, "results")

    def test_too_short_run_cannot_emit_empty_metrics(self):
        with self.assertRaisesRegex(ValueError, "at least one sample"):
            run(0.05, 10, 42, "results")

    def test_results_dir_must_not_be_empty(self):
        with self.assertRaisesRegex(ValueError, "non-empty path"):
            run(1, 1, 42, "")


class MainRunIntegrationTests(unittest.TestCase):
    def test_run_writes_consistent_metrics_and_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            metrics = run(20, 5, 42, tmp)
            self.assertEqual(metrics["run_config"]["n_samples"], 100)
            counts = metrics["confusion_matrix"]
            self.assertEqual(sum(counts.values()), 100)
            self.assertEqual(set(metrics["per_attack_detection"]), {
                "gps_spoofing", "imu_manipulation", "control_hijack", "baro_interference"
            })

            metrics_file = Path(tmp) / "metrics.json"
            run_log_file = Path(tmp) / "run_log.json"
            telemetry_file = Path(tmp) / "telemetry_dump.json"
            self.assertTrue(metrics_file.exists())
            self.assertTrue(run_log_file.exists())
            self.assertTrue(telemetry_file.exists())
            self.assertEqual(json.loads(metrics_file.read_text()), metrics)
            self.assertEqual(len(json.loads(run_log_file.read_text())), 100)
            self.assertEqual(len(json.loads(telemetry_file.read_text())), 100)


if __name__ == "__main__":
    unittest.main()
