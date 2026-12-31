import datetime as dt, json, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import capacity as C
UTC = dt.timezone.utc; NOW = dt.datetime(2026, 12, 29, 18, 48, tzinfo=UTC); CASES = pathlib.Path(__file__).resolve().parents[2]/'cloud/site-test/capacity.json'
PAGE = """You are currently using your subscription to power your Claude Code usage

Current session: 13% used · 1h 47m of 5h · resets Dec 30 at 3:30am (Asia/Calcutta)
Current week (all models): 73% used · day 6 of 7 · resets Dec 31 at 9:30pm (Asia/Calcutta)
Current week (Sonnet only): 4% used · resets Dec 31 at 9:30pm (Asia/Calcutta)
"""
class Capacity(unittest.TestCase):
    def test_reads_the_usage_page(self):
        u = C.read_usage(PAGE, NOW); self.assertEqual(u, dict(five=dict(used=13, resets='2026-12-29T22:00:00+00:00'), week=dict(used=73, resets='2026-12-31T16:00:00+00:00')))
        self.assertEqual(C.moment('5:30am (Asia/Calcutta)', NOW).isoformat(), '2026-12-30T00:00:00+00:00'); self.assertEqual(C.moment('Jan 2 at 9pm (UTC)', NOW).isoformat(), '2027-01-02T21:00:00+00:00')
        for t in ('', 'Pay per use', 'Current session: unknown'): self.assertIsNone(C.read_usage(t, NOW))
    def test_no_answer_is_no_guess(self):
        with mock.patch.object(C.subprocess, 'run', side_effect=OSError): self.assertIsNone(C.usage(NOW))
        self.assertIsNone(C.one_reel([])); self.assertIsNone(C.predict(NOW, NOW, NOW+dt.timedelta(hours=7), None, None))
    def test_what_a_reel_used(self):
        a = dict(five=dict(used=10, resets='2026-12-30T00:00:00+00:00'), week=dict(used=70, resets='2026-12-31T16:00:00+00:00')); b = dict(five=dict(used=61, resets='2026-12-30T00:01:00+00:00'), week=dict(used=74, resets='2026-12-31T16:00:00+00:00'))
        self.assertEqual(C.used(a, b), dict(five=51, week=4)); b['five']['resets'] = '2026-12-30T05:00:00+00:00'; self.assertEqual(C.used(a, b), dict(five=None, week=4)); self.assertEqual(C.used(None, b), dict(five=None, week=None))
    def test_measured_beats_calculated(self):
        old = [dict(slug=str(i), minutes=m, five=f, week=None, how='calculated') for i, (m, f) in enumerate([(86, 21), (110, 47), (100, 62), (89, 55)])]
        r = C.one_reel(old); self.assertEqual((r['count'], r['minutes'], r['slow'], r['five'], r['five_slow'], r['five_real'], r['week']), (4, 94.5, 110, 51, 62, 0, None))
        new = [dict(slug='n'+str(i), minutes=95, five=f, week=6, how='measured') for i, f in enumerate([30, 32, 34])]; r = C.one_reel(old+new); self.assertEqual((r['five'], r['five_real'], r['week']), (32, 3, 6))
        self.assertEqual(C.one_reel([dict(slug=str(i), minutes=200, five=None) for i in range(20)]+[dict(slug='x'+str(i), minutes=60, five=None) for i in range(12)])['minutes'], 60)      # only the last twelve
    def test_the_night_that_really_happened(self):
        # 29 Dec: from 0:42 on, a window until 5:30, one reel then another. The studio really was done at 2:23 and 6:12
        t = C.ready_times(0, 418, (6, 288), None, 95, 58, None); self.assertEqual(t[0], 95); self.assertTrue(280 < t[1] < 340, t)
    def test_same_as_the_website(self):
        for c in json.loads(CASES.read_text()): self.assertEqual(C.ready_times(*c['in']), c['out'], c['what'])
    def test_logs(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(C, 'LOGS', pathlib.Path(t)):
            (pathlib.Path(t)/'2026-12-29.log').write_text("23:59:00  Claude starts: a, try 1, until 07:39\n00:59:00  Claude stopped: a, 60 min, 1 turns\n02:00:00  Claude starts: a, try 2, until 07:39\n02:23:00  Claude stopped: a, 23 min\n02:24:00  a is on the website\n03:00:00  Claude starts: b, try 1, until 07:39\n03:10:00  Claude stopped: b, 10 min\n23:30:00  Claude starts: topics, try 1, until 00:26\n23:40:00  Claude stopped: topics, 10 min\n")
            self.assertEqual([(r['slug'], r['minutes']) for r in C.from_logs()], [('a', 83)])
if __name__ == '__main__': unittest.main()
