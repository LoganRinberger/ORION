import unittest
from orion import simulate


class SimulatorTests(unittest.TestCase):
    def test_one_sample_per_second_and_deterministic(self):
        run = list(simulate(3))
        self.assertEqual([row.time_s for row in run], [0, 1, 2, 3])
        self.assertEqual(run, list(simulate(3)))

    def test_fault_changes_solar_output_then_battery_trend(self):
        run = list(simulate(3, fault_at=1))
        self.assertEqual([r.solar_w for r in run], [120, 15, 15, 15])
        self.assertGreater(run[1].battery_pct, run[0].battery_pct)
        self.assertLess(run[2].battery_pct, run[1].battery_pct)

    def test_eclipse_and_orbit_wrap(self):
        run = list(simulate(5700))
        self.assertFalse(run[3704].in_eclipse)
        self.assertTrue(run[3705].in_eclipse)
        self.assertEqual(run[3705].solar_w, 0)
        self.assertLess(run[3706].battery_pct, run[3705].battery_pct)
        self.assertFalse(run[-1].in_eclipse)
        self.assertEqual(run[-1].orbit_phase_pct, 0)

    def test_bounds_and_bad_input(self):
        self.assertEqual(min(r.battery_pct for r in simulate(8000, 0)), 0)
        self.assertEqual(max(r.battery_pct for r in simulate(8000)), 100)
        with self.assertRaises(ValueError):
            list(simulate(10, 11))


if __name__ == "__main__":
    unittest.main()
