import math
import unittest

from attack_injector import AttackInjector, AttackSchedule, default_schedule


class AttackScheduleValidationTests(unittest.TestCase):
    def test_rejects_unknown_attack_type(self):
        with self.assertRaisesRegex(ValueError, "unsupported attack type"):
            AttackSchedule("gps_spoof", 1.0, 2.0)

    def test_rejects_invalid_time_windows(self):
        for start, end in ((-1.0, 1.0), (1.0, 1.0), (2.0, 1.0)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                AttackSchedule("gps_spoofing", start, end)

    def test_rejects_non_finite_times(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                AttackSchedule("gps_spoofing", value, 2.0)

    def test_rejects_wrong_time_types_and_booleans(self):
        for value in (True, "1"):
            with self.subTest(value=value), self.assertRaises(TypeError):
                AttackSchedule("gps_spoofing", value, 2.0)

    def test_attack_window_is_half_open(self):
        schedule = AttackSchedule("gps_spoofing", 1.0, 2.0)
        self.assertFalse(schedule.active_at(0.999))
        self.assertTrue(schedule.active_at(1.0))
        self.assertFalse(schedule.active_at(2.0))

    def test_active_at_rejects_non_finite_time(self):
        schedule = AttackSchedule("gps_spoofing", 1.0, 2.0)
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                schedule.active_at(value)

    def test_active_at_rejects_wrong_types_and_booleans(self):
        schedule = AttackSchedule("gps_spoofing", 1.0, 2.0)
        for value in (True, "1", None):
            with self.subTest(value=value), self.assertRaises(TypeError):
                schedule.active_at(value)


class AttackInjectorConfigurationTests(unittest.TestCase):
    def test_rejects_non_sequence_schedule(self):
        with self.assertRaisesRegex(TypeError, "list or tuple"):
            AttackInjector(None)

    def test_rejects_invalid_schedule_entries(self):
        with self.assertRaisesRegex(TypeError, "every schedule entry"):
            AttackInjector([{"attack_type": "gps_spoofing"}])

    def test_default_schedule_rejects_invalid_duration(self):
        for value in (0, -1, math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                default_schedule(value)

    def test_default_schedule_rejects_wrong_types_and_booleans(self):
        for value in (True, "60"):
            with self.subTest(value=value), self.assertRaises(TypeError):
                default_schedule(value)

    def test_default_schedule_returns_supported_windows(self):
        schedule = default_schedule(60)
        self.assertEqual(len(schedule), 4)
        self.assertTrue(all(item.attack_type in {
            "gps_spoofing", "imu_manipulation", "control_hijack", "baro_interference"
        } for item in schedule))


if __name__ == "__main__":
    unittest.main()
