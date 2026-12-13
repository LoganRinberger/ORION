import unittest
from build_replay import scenarios

class ScenariosTest(unittest.TestCase):
    def setUp(self):
        self.s = scenarios()

    def test_normal_eclipse_discharges_and_recovers_without_fault(self):
        frames={r['time_s']:r for r in self.s['eclipse']['samples']}
        self.assertEqual(frames[3705]['solar_w'],0)
        self.assertTrue(frames[3705]['in_eclipse'])
        self.assertLess(frames[5700]['battery_pct'],frames[3705]['battery_pct'])
        self.assertEqual(frames[5700]['solar_w'],120)
        self.assertGreater(frames[6000]['battery_pct'],frames[5700]['battery_pct'])

    def test_shared_clock_and_decision(self):
        self.assertEqual(self.s['decisionAt'],720)
        healthy=self.s['eclipse']['samples']
        self.assertEqual(self.s['fault']['nominal'],healthy)
        frames={r['time_s']:r for r in self.s['fault']['samples']}
        self.assertEqual(frames[720]['solar_w'],15)
        self.assertFalse(frames[720]['in_eclipse'])
        self.assertEqual(list(frames)[-1],6300)
        for branch in self.s['responses'].values():
            self.assertEqual([r['time_s'] for r in branch['samples']],list(frames))
            self.assertEqual([r for r in branch['samples'] if r['time_s']<720],
                [r for r in healthy if r['time_s']<720])

    def test_two_saves_and_three_distinct_aborts(self):
        o=self.s['responses']
        self.assertEqual(len(o),5)
        self.assertEqual({k for k,b in o.items() if b['abortAt'] is None},{'backup','reset'})
        fails = {k:o[k]['abortAt'] for k in ('payload','monitor','reserve')}
        self.assertLess(720,fails['payload'])
        self.assertLess(fails['payload'],fails['monitor'])
        self.assertLess(fails['monitor'],fails['reserve'])
        self.assertLess(fails['reserve'],6300)
        for key,t in fails.items():
            first=next(r for r in o[key]['samples'] if r['battery_pct']==0)
            self.assertEqual(first['time_s'],t)
        self.assertEqual(o['reset']['samples'][-1]['solar_w'],120)
        self.assertEqual(o['backup']['samples'][-1]['solar_w'],100)
        for k in ('reset','backup'):
            self.assertGreater(o[k]['samples'][-1]['battery_pct'],0)
