import json, os, pathlib, subprocess, sys, tempfile, unittest
T = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(T)); import words as W
class Config(unittest.TestCase):
    """an invented studio with two channels: each tool must find its own folder, keys and jobs, and nothing of the other one"""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name).resolve(); (self.d/'channels/b/reels/x').mkdir(parents=True); (self.d/'studio').symlink_to(T)
        (self.d/'studio.json').write_text(json.dumps(dict(supabase='abcdefghijklmnopqrst', keychain='nightspool', mail='s@example.com', channels={'a': '.', 'b': 'channels/b'})))
        (self.d/'channel.json').write_text(json.dumps(dict(id='a', name='Alpha', keychain='old-name', jobs='old.job'))); (self.d/'channels/b/channel.json').write_text(json.dumps(dict(id='b', name='Beta', handle='@beta', about='one-minute "travel" films', language='Hinglish')))
        self.code = "import sys, json; sys.path.insert(0, %r); import pathlib; pathlib.Path.resolve_ = pathlib.Path.resolve; import config as C; C.TOP = pathlib.Path(%r); C.ROOT = C.folder(C.ID); " % (str(T), str(self.d))
    def tearDown(self): self.t.cleanup()
    def ask(self, what, channel=None, cwd=None):
        src = (T/'config.py').read_text().replace("TOP = pathlib.Path(__file__).resolve().parent.parent", f"TOP = pathlib.Path({str(self.d)!r})"); f = self.d/'c.py'; f.write_text(src); e = {k: v for k, v in os.environ.items() if k not in ('NIGHTSPOOL_CHANNEL', 'NIGHTSPOOL_ROOT', 'NIGHTSPOOL_STUDIO')}
        if channel: e['NIGHTSPOOL_CHANNEL'] = channel
        p = subprocess.run([sys.executable, str(f), 'get', what], capture_output=True, text=True, env=e, cwd=cwd or self.d); return p.stdout.strip() or p.stderr.strip()
    def test_the_first_channel_is_meant_when_nobody_says(self): self.assertEqual((self.ask('id'), self.ask('folder'), self.ask('name')), ('a', str(self.d), 'Alpha'))
    def test_the_other_one_by_name_or_by_folder(self): self.assertEqual((self.ask('name', 'b'), self.ask('folder', 'b')), ('Beta', str(self.d/'channels/b'))); self.assertEqual(self.ask('id', cwd=self.d/'channels/b/reels/x'), 'b')
    def test_unknown(self): self.assertIn('has no channel "zz"', self.ask('id', 'zz'))
    def test_logs_and_jobs_never_mix(self): self.assertEqual((self.ask('logs'), self.ask('logs', 'b')), (str(self.d/'night/logs'), str(self.d/'night/logs/b'))); self.assertEqual((self.ask('label-night'), self.ask('label-night', 'b')), ('old.job.night', 'nightspool.b.night'))
    def test_keys_never_mix(self):
        src = (T/'config.py').read_text().replace("TOP = pathlib.Path(__file__).resolve().parent.parent", f"TOP = pathlib.Path({str(self.d)!r})"); g = {'__name__': 'c', '__file__': str(T/'config.py')}; around = os.environ.pop('NIGHTSPOOL_STUDIO', None); os.environ['NIGHTSPOOL_CHANNEL'] = 'b'
        try: exec(src, g)
        finally:
            del os.environ['NIGHTSPOOL_CHANNEL']
            if around: os.environ['NIGHTSPOOL_STUDIO'] = around
        self.assertEqual([g['item'](x) for x in ('instagram', 'youtube', 'supabase-key')], ['nightspool-b-instagram', 'nightspool-b-youtube', 'nightspool-supabase-key']); self.assertEqual(g['item']('instagram', 'a'), 'old-name-instagram'); self.assertEqual(g['fill']('{NAME} is about {ABOUT} {X}'), 'Beta is about one-minute "travel" films {X}')
class Words(unittest.TestCase):
    def test_hooks(self):
        good = ["You've never seen a stone float.", 'Many libraries once banned umbrellas.', 'Your calendar is lying to you.']; bad = ['Did you know this amazing fact about history?', 'In this video we will talk about something interesting', 'There is a thing that many people do', '']
        self.assertTrue(all(W.hook(x)[0] >= 65 for x in good), [W.hook(x) for x in good]); self.assertTrue(all(W.hook(x)[0] < 50 for x in bad), [W.hook(x) for x in bad])
    def test_caption(self): self.assertEqual(W.caption('Send this to a friend who eats soup loudly.\n\nIt was banned.\n\n#soup #kitchen #history')[0], []); b = ' '.join(W.caption('#one '+'x'*130+' https://a.b #2 #3 #4 #5 #6')[0]); [self.assertIn(x, b) for x in ('hashtag', '125', 'links', 'at most 5')]; self.assertTrue(W.caption('')[0])
    def test_title(self): self.assertEqual(W.title('Snow in January? Blame the Wind', 'YOUR CALENDAR IS LYING')[0], []); self.assertIn('say the same', W.title('Why soup was banned', 'SOUP BANNED')[0][0]); self.assertTrue(W.title('x'*61)[0])
    def test_beat(self): R = [dict(channel='a', title=str(i), views=v) for i, v in enumerate([100, 110, 90, 105, 900])]+[dict(channel='b', title='alone', views=10**6)]; B = W.beat(R); self.assertEqual([(b['title'], b['usual']) for b in B], [('4', 102)])
    def test_leave(self): self.assertEqual([x['at'] for x in W.leave([(0, 1), (.1, .6), (.2, .59), (.3, .58), (.4, .57)], 50)], [0])
if __name__ == '__main__': unittest.main()
