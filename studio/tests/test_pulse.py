import datetime as dt, json, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import pulse as P
NOW = dt.datetime(2026, 12, 30, 3, 0); R = lambda *steps, **k: dict(dict(title='A <b>title</b>', started='2026-12-30T01:30', steps={s: {} for s in steps}), **k)
class Pulse(unittest.TestCase):
    def at(self, *steps, **k): x = P.making({'a': R(*steps, **k)}, NOW); return x[0]['at'] if x else None
    def test_stations(self):
        self.assertEqual(self.at(), 'script'); self.assertEqual(self.at('research', 'script', 'facts', 'viewer'), 'script'); self.assertEqual(self.at('script', 'facts', 'viewer', 'vision'), 'voice')
        self.assertEqual(self.at('script', 'facts', 'viewer', 'vision', 'footage', 'voice'), 'film'); self.assertEqual(self.at('script', 'facts', 'viewer', 'vision', 'footage', 'voice', 'picture', 'gate'), 'checks')
    def test_finished_or_old_reels_are_not_being_made(self):
        for k in (dict(old=True), dict(posted={}, approved={'answer': 'yes'}), dict(approved={'answer': 'skip'}), dict(started='2026-12-20T01:30'), dict(started=None)): self.assertIsNone(self.at('script', **k), k)
        self.assertIsNone(self.at('script', 'final'))
    def test_limit(self):
        hit = "03:00:01  Claude's limit is used up, trying again in 20 minutes"; self.assertTrue(P.limit('02:59:00  Claude starts: a\n03:00:00  Claude stopped: a\n'+hit, True)); self.assertFalse(P.limit(hit+'\n03:20:01  Claude starts: a', True)); self.assertFalse(P.limit(hit, False)); self.assertFalse(P.limit('', True))
    def test_claude_is_asked_rarely_and_tells_no_address(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(P, 'LOGS', pathlib.Path(t)/'logs'), mock.patch.object(P.subprocess, 'run') as run:
            run.return_value.stdout = json.dumps(dict(loggedIn=True, authMethod='claude.ai', planTier='pro', loginExpiresAt='2027-01-19T10:29:24.442Z', email='someone@example.com', orgName='Someone'))
            a = P.claude(NOW); b = P.claude(NOW+dt.timedelta(minutes=5)); self.assertEqual((a, run.call_count), (b, 1)); P.claude(NOW+dt.timedelta(minutes=16)); self.assertEqual(run.call_count, 2)
            self.assertEqual(a, {'in': True, 'by': 'plan', 'plan': 'pro', 'ends': '2027-01-19T10:29:24.442Z'}); self.assertNotIn('example.com', (pathlib.Path(t)/'logs/.claude.json').read_text())
            run.return_value.stdout = 'something else'; self.assertEqual(P.claude(NOW+dt.timedelta(hours=1)), a)      # no answer: the last known one stays
    def test_whole_heartbeat_is_small_and_plain(self):
        with mock.patch.object(P, 'claude', return_value={'in': False}), mock.patch.object(P, 'running', return_value=False), mock.patch.object(P, 'limits', return_value=None): d = P.beat(NOW)
        self.assertEqual(set(d), {'night', 'replies', 'engine', 'claude', 'limits', 'reel', 'voices', 'making', 'free'}); self.assertLess(len(json.dumps(d)), 4000); self.assertNotIn(str(pathlib.Path.home()), json.dumps(d))
    def plan(self, search, ends='2026-12-31T07:40:00'): z = lambda s: dt.datetime.fromisoformat(s).astimezone().isoformat(); return dict(day='2026-12-31', search=z(search), ends=z(ends))
    def test_the_alarm_follows_the_owner(self):
        at = dt.datetime(2026, 12, 30, 20, 0); p = self.plan('2026-12-30T23:30:00'); self.assertIsNone(P.alarm(p, at, '23:30', False, False)); self.assertEqual(P.alarm(self.plan('2026-12-30T21:00:00'), at, '23:30', False, False), ('set', '21:00'))
        self.assertIsNone(P.alarm(self.plan('2026-12-30T21:00:00'), at, '23:30', False, True), 'never while a night is running'); self.assertIsNone(P.alarm(p, at, None, False, False), 'the night is switched off: nothing turns it on')
    def test_a_start_that_is_already_here(self):
        p = self.plan('2026-12-30T23:30:00'); t = lambda h, m: dt.datetime(2026, 12, 30, h, m); self.assertEqual(P.alarm(p, t(23, 40), '23:30', False, False), ('start',)); self.assertIsNone(P.alarm(p, t(23, 31), '23:30', False, False), 'macOS gets two minutes to do it itself')
        self.assertIsNone(P.alarm(p, t(23, 40), '23:30', True, False), 'it has run already'); self.assertIsNone(P.alarm(p, dt.datetime(2026, 12, 31, 6, 30), '23:30', False, False), 'too late to finish anything')
    def test_follow_does_nothing_when_paused_or_off(self):
        with mock.patch.object(P.subprocess, 'run') as run:
            for a in (None, {}, dict(plan=self.plan('2026-12-30T21:00:00'), paused=True, night=True), dict(plan=self.plan('2026-12-30T21:00:00'), paused=False, night=False)): P.follow(a, NOW)
            run.assert_not_called()
    def test_the_switch_is_remembered_for_a_night_without_internet(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(P, 'LOGS', pathlib.Path(t)/'logs'):
            f = pathlib.Path(t)/'logs/.switch'
            for answer, want in ((dict(night=True, paused=False), 'on'), (dict(night=False, paused=False), 'off'), (dict(night=True, paused=True), 'off')): P.remember(answer); self.assertEqual(f.read_text(), want)
            for nothing in (None, {}, dict(plan={})): P.remember(nothing); self.assertEqual(f.read_text(), 'off')      # no answer: the last word stays
    def test_lock(self):
        log = '23:30:01  night for x begins\n23:30:02  the Mac lock is on: 40 doors checked'; self.assertEqual(P.lock_since(log, True), dict(since='23:30', doors=40)); self.assertEqual(P.lock_since('23:31:02  the Mac lock is on: the doors could not', True)['doors'], 0); self.assertIsNone(P.lock_since(log, False)); self.assertIsNone(P.lock_since('23:30:01  night', True))
    def test_limits_are_asked_rarely_and_old_ones_are_not_shown(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(P, 'LOGS', pathlib.Path(t)), mock.patch.object(P.capacity, 'usage', return_value=dict(five=dict(used=3))) as u:
            self.assertEqual(P.limits(NOW), dict(five=dict(used=3))); P.limits(NOW+dt.timedelta(minutes=9)); self.assertEqual(u.call_count, 1); u.return_value = None
            self.assertEqual(P.limits(NOW+dt.timedelta(minutes=30)), dict(five=dict(used=3))); self.assertIsNone(P.limits(NOW+dt.timedelta(minutes=61)))
if __name__ == '__main__': unittest.main()
