"""The Instagram key and the Mac's private YouTube upload, against an invented Instagram, storeroom and YouTube. Nothing leaves this Mac."""
import http.server, importlib, json, os, pathlib, subprocess, sys, tempfile, threading, unittest, urllib.parse as up
ROOT = pathlib.Path(__file__).parents[1]; W = {}
class Meta(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = up.urlsplit(self.path); t = self.headers['authorization'][7:]; side, _, path = u.path[1:].split('/', 2); c, d = 400, dict(error=dict(code=190, message='Invalid OAuth access token'))
        if side == 'fb' and path == 'me/assigned_instagram_accounts' and t in W['fb']: c, d = 200, dict(data=[dict(id=i, username=n) for i, n in W['fb'][t]])
        if side == 'ig' and path == 'me' and t in W['ig']: c, d = 200, dict(user_id=9, username=W['ig'][t])
        if side == 'fb' and path == 'ig_audio' and t in W['fb']: c, d = (200, dict(audio=[dict(title='Song', audio_id='5')])) if W['songs'] else (400, dict(error=dict(code=10, message='not allowed')))
        b = json.dumps(d).encode(); self.send_response(c); self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
S = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Meta); threading.Thread(target=S.serve_forever, daemon=True).start(); H = f'http://127.0.0.1:{S.server_port}'
NAME = f'nightspool-ig-trial-{os.getpid()}'; A, B, C = 'a'*60, 'b'*60, 'c'*60
class Key(unittest.TestCase):
    def setUp(self): W.update(fb={A: [('1', 'examplechannel')], B: [('2', 'dummy')]}, ig={C: 'examplechannel'}, songs=True); self.e = dict(os.environ, IG_FB=H+'/fb', IG_IG=H+'/ig', IG_ITEM=NAME)
    def tearDown(self): [subprocess.run(['security', 'delete-generic-password', '-a', 'nightspool', '-s', NAME+x], capture_output=True) for x in ('', '-test')]
    def go(self, w, t): return subprocess.run([sys.executable, str(ROOT/'instagram.py'), 'connect', w], input=t+'\n', text=True, capture_output=True, env=self.e)
    def kept(self, w=''): return subprocess.run(['security', 'find-generic-password', '-a', 'nightspool', '-s', NAME+w], capture_output=True).returncode == 0
    def test_channel(self): p = self.go('channel', A); self.assertIn('@examplechannel', p.stdout, p.stderr); self.assertIn('Trending songs: yes, for example Song', p.stdout); self.assertTrue(self.kept()); self.assertNotIn(A, p.stdout+p.stderr)
    def test_simple_key(self): p = self.go('channel', C); self.assertIn('It works', p.stdout, p.stderr); self.assertIn('not with this kind of key', p.stdout)
    def test_both_accounts_in_one_key(self): W['fb'][A] = [('2', 'dummy'), ('1', 'examplechannel')]; self.assertIn('@examplechannel', self.go('channel', A).stdout); self.assertIn('Connected to: @dummy', self.go('test', A).stdout)
    def test_test_key_in_the_wrong_place(self): p = self.go('channel', B); self.assertIn('@dummy', p.stderr); self.assertFalse(self.kept())
    def test_channel_key_is_never_the_test_key(self): p = self.go('test', A); self.assertIn('That is the channel itself', p.stderr); self.assertFalse(self.kept('-test'))
    def test_dead_key(self): p = self.go('channel', 'z'*60); self.assertIn('did not accept', p.stderr); self.assertNotIn('zzzz', p.stdout+p.stderr)
    def test_half_a_key(self): self.assertIn('only 5 letters', self.go('channel', 'abcde').stderr)
    def test_songs_refused_is_no_failure(self): W['songs'] = False; p = self.go('channel', A); self.assertEqual(p.returncode, 0); self.assertIn('not yet', p.stdout)
class Upload(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT)); self.C = importlib.import_module('cloud'); self.C.K = 'k'; self.C.time = type('T', (), dict(sleep=staticmethod(lambda s: None))); Y = self.C.Y; self.old = (self.C.go, Y.film, Y.put, Y.drop, Y.state, Y.thumb, self.C.S.OUT)
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = pathlib.Path(self.t.name); (self.d/'r').mkdir(); self.x = dict(id='R', film_sha='s', cover=2, posts=[]); self.log = []; self.C.S.OUT = self.d
        def go(m, p, b=None, *a, **h):
            if m == 'GET': return [self.x] if self.x else []
            self.log.append((m, b))
        self.C.go = go; Y.film = lambda n: ('r', 's', self.d/'f.mp4', 'T', 'D', None); Y.put = lambda *a: self.log.append('up') or 'V'; Y.drop = lambda i: self.log.append(('drop', i)); Y.state = lambda i: dict(ready=self.ready); Y.thumb = lambda i, f: self.log.append(('thumb', i, f.name)); self.ready = 'succeeded'
    def tearDown(self): Y = self.C.Y; self.C.go, Y.film, Y.put, Y.drop, Y.state, Y.thumb, self.C.S.OUT = self.old
    def test_new(self): self.C.youtube(['r']); self.assertEqual(self.log[0], 'up'); self.assertEqual(self.log[1][1]['remote_id'], 'V'); self.assertEqual(self.log[2], ('thumb', 'V', 'r_cover_b.jpg')); self.assertEqual(self.log[3], ('PATCH', dict(cover=2)))
    def test_never_twice(self): self.x['posts'] = [dict(platform='youtube', state='started', remote_id='V', film_sha='s', cover=2)]; self.C.youtube(['r']); self.assertEqual(self.log, [])
    def test_online_is_left_alone(self): self.x['posts'] = [dict(platform='youtube', state='online', remote_id='V', film_sha='old', cover=1)]; self.C.youtube(['r']); self.assertEqual(self.log, [])
    def test_new_film_replaces_the_old_private_one(self): self.x['posts'] = [dict(platform='youtube', state='started', remote_id='OLD', film_sha='old', cover=1)]; self.C.youtube(['r']); self.assertEqual(self.log[:2], [('drop', 'OLD'), 'up'])
    def test_other_film_on_the_website(self):
        self.x['film_sha'] = 'z'
        with self.assertRaises(self.C.Y.No): self.C.youtube(['r'])
        self.assertEqual(self.log, [])
    def test_slow_youtube(self): self.ready = 'processing'; self.C.youtube(['r']); self.assertEqual(len(self.log), 2)
if __name__ == '__main__': unittest.main()
