import unittest
from build_replay import scenarios

def alerts(samples):
    return [r['time_s'] for r in samples if not r['in_eclipse'] and r['solar_w']<r['load_w']]

class ScenariosTest(unittest.TestCase):
    def test_eclipse_discharge_and_recovery_without_a_fault(self):
        scene=scenarios()['eclipse']
        frames={r['time_s']:r for r in scene['samples']}
        self.assertEqual(frames[3705]['solar_w'],0)
        self.assertTrue(frames[3705]['in_eclipse'])
        self.assertLess(frames[5700]['battery_pct'],frames[3705]['battery_pct'])
        self.assertEqual(frames[5700]['solar_w'],120)
        self.assertGreater(frames[6000]['battery_pct'],frames[5700]['battery_pct'])
        self.assertEqual(alerts(scene['samples']),[])

    def test_fault_replay_keeps_t7_and_nominal_comparison(self):
        scene=scenarios()['fault']
        self.assertEqual(alerts(scene['samples'])[0],7)
        self.assertEqual(alerts(scene['nominal']),[])
        self.assertEqual(scene['samples'][7]['solar_w'],15)
        self.assertEqual(scene['nominal'][7]['solar_w'],120)
        self.assertLess(scene['samples'][8]['battery_pct'],scene['nominal'][8]['battery_pct'])
