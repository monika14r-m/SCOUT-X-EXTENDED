import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from attack_injector import AttackInjector, AttackSchedule
from main import run
from telemetry_stream import TelemetrySample
from uav_simulator import UAVSimulator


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


class RandomStateIsolationTests(unittest.TestCase):
    @staticmethod
    def sample():
        return TelemetrySample(
            timestamp=0.5,
            seq=1,
            gps_lat=12.9716,
            gps_lon=77.5946,
            gps_alt=60.0,
            gps_speed=5.0,
            imu_accel=(0.0, 0.0, 9.81),
            imu_gyro=(0.0, 0.0, 0.0),
            baro_alt=60.0,
            cmd_waypoint=(12.972, 77.595, 60.0),
            cmd_max_velocity=15.0,
        )

    def test_simulator_instances_do_not_share_random_state(self):
        first = UAVSimulator(seed=123)
        interleaved = UAVSimulator(seed=123)
        observed = []

        for _ in range(5):
            observed.append(first.step())
            interleaved.step()

        reference = UAVSimulator(seed=123)
        expected = [reference.step() for _ in range(5)]
        self.assertEqual(observed, expected)

    def test_attack_injectors_with_same_seed_are_independent(self):
        schedule = [AttackSchedule("gps_spoofing", 0.0, 1.0)]
        first = AttackInjector(schedule, seed=321)
        second = AttackInjector(schedule, seed=321)
        first_results = []
        second_results = []

        for _ in range(5):
            first_results.append(first.apply(self.sample()))
            second_results.append(second.apply(self.sample()))

        self.assertEqual(first_results, second_results)

    def test_simulation_does_not_mutate_module_random_state(self):
        random.seed(99)
        state_before = random.getstate()

        with tempfile.TemporaryDirectory() as tmp:
            run(2, 5, 42, tmp)

        self.assertEqual(random.getstate(), state_before)


if __name__ == "__main__":
    unittest.main()
