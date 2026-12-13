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

    def test_fault_replay_shares_the_full_timeline_and_baseline(self):
        scenes=scenarios()
        scene=scenes['fault']
        frames={r['time_s']:r for r in scene['samples']}
        nominal={r['time_s']:r for r in scene['nominal']}
        self.assertEqual(list(frames),[r['time_s'] for r in scenes['eclipse']['samples']])
        self.assertEqual(scene['nominal'],scenes['eclipse']['samples'])
        self.assertEqual(list(frames)[-1],6300)
        self.assertEqual(alerts(scene['samples'])[0],7)
        self.assertEqual(alerts(scene['nominal']),[])
        self.assertEqual(frames[7]['solar_w'],15)
        self.assertEqual(nominal[7]['solar_w'],120)
        self.assertLess(frames[8]['battery_pct'],nominal[8]['battery_pct'])
        self.assertEqual(frames[3705]['solar_w'],0)
        self.assertEqual(frames[5700]['solar_w'],15)
        self.assertEqual(frames[6300]['battery_pct'],0)
        self.assertGreater(nominal[6300]['battery_pct'],0)

    def test_abort_timestamp_is_first_empty_sample_and_normal_never_aborts(self):
        scenes=scenarios()
        fault=scenes['fault']
        self.assertEqual(fault['abortAt'],4919)
        first=next(i for i,r in enumerate(fault['samples']) if r['time_s']==fault['abortAt'])
        self.assertTrue(all(r['battery_pct']>0 for r in fault['samples'][:first]))
        self.assertEqual(fault['samples'][first]['battery_pct'],0)
        self.assertIsNone(scenes['eclipse'].get('abortAt'))
        self.assertEqual(scenes['eclipse']['samples'][-1]['time_s'],6300)
