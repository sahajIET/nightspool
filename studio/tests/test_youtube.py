"""The YouTube side against an invented Google on this Mac: no real account, no internet. The Keychain entry has its own test name and is removed at the end."""
import base64, hashlib, http.server, importlib.util, json, os, pathlib, subprocess, sys, tempfile, threading, unittest, urllib.parse as up
ROOT = pathlib.Path(__file__).parents[1]; W = {}
class Google(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, c, d=None, **h):
        b = json.dumps(d).encode() if d is not None else b''; self.send_response(c); [self.send_header(k.replace('_', '-'), v) for k, v in h.items()]; self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self): return self.rfile.read(int(self.headers.get('content-length') or 0))
    def do_GET(self):
        u = up.urlsplit(self.path); q = {k: v[0] for k, v in up.parse_qs(u.query).items()}
        if u.path == '/auth':
            W['ask'] = q; back = dict(state=q['state'], code='CODE') if W['answer'] == 'yes' else dict(state=q['state'], error='access_denied') if W['answer'] == 'no' else dict(state='wrong', code='CODE')
            return self.out(302, location=q['redirect_uri']+'/?'+up.urlencode(back))
        if u.path.endswith('/channels'): return self.out(200, dict(items=[dict(id='UC1', snippet=dict(title=W['name'], customUrl=W['handle']))]))
        if u.path.endswith('/videos'): v = W['videos'].get(q['id']); return self.out(200, dict(items=[dict(status=dict(privacyStatus=v, uploadStatus='processed'), processingDetails=dict(processingStatus='succeeded'), snippet=dict(title='T', channelId='UC1'))] if v else []))
        self.out(404)
    def do_POST(self):
        b = self.body(); u = up.urlsplit(self.path)
        if u.path == '/token':
            f = {k: v[0] for k, v in up.parse_qs(b.decode()).items()}; W['token'] = f
            if f['grant_type'] == 'authorization_code':
                if base64.urlsafe_b64encode(hashlib.sha256(f['code_verifier'].encode()).digest()).decode().rstrip('=') != W['ask']['code_challenge']: return self.out(400, dict(error='invalid_grant'))
                return self.out(200, dict(access_token='A', refresh_token='R', expires_in=3600, scope=W['scope'] or W['ask']['scope'], **({'refresh_token_expires_in': 604799} if W.get('ends') else {})))
            return self.out(200, dict(access_token='A', expires_in=3600)) if f['refresh_token'] == 'R' else self.out(400, dict(error='invalid_grant', error_description='Token has been revoked'))
        if u.path.endswith('/upload/youtube/v3/videos'): W['meta'] = json.loads(b); W['got'] = b''; W['starts'] = W.get('starts', 0)+1; return self.out(200, location=f'http://127.0.0.1:{PORT}/place')
        self.out(404)
    def do_PUT(self):
        r = self.headers['content-range']; size = int(r.split('/')[1]); b = self.body()
        if not r.startswith('bytes */'):
            at = int(r.split()[1].split('-')[0]); assert at == len(W['got']), 'the film went on at the wrong place'
            if W['breaks']: W['breaks'] -= 1; W['got'] += b[:len(b)//2]; return self.out(503) if W['breaks'] % 2 else self.connection.close()
            W['got'] += b
        if len(W['got']) == size: W['videos']['V1'] = W['kept']; return self.connection.close() if W.pop('mute', 0) else self.out(200, dict(id='V1'))
        self.out(308, **(dict(range=f"bytes=0-{len(W['got'])-1}") if W['got'] else {}))
    def do_DELETE(self): W['videos'].pop(up.parse_qs(up.urlsplit(self.path).query)['id'][0], None); self.out(204)
S = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Google); PORT = S.server_port; threading.Thread(target=S.serve_forever, daemon=True).start()
os.environ.update(YT_ITEM=f'nightspool-youtube-test-{os.getpid()}', YT_LOGIN=f'http://127.0.0.1:{PORT}/auth', YT_TOKEN=f'http://127.0.0.1:{PORT}/token', YT_API=f'http://127.0.0.1:{PORT}')
s = importlib.util.spec_from_file_location('youtube', ROOT/'youtube.py'); Y = importlib.util.module_from_spec(s); s.loader.exec_module(Y); Y.time.sleep = lambda *_: None
class T(unittest.TestCase):
    def setUp(self):
        W.clear(); W.update(answer='yes', name='Example Channel', handle='@examplechannel', scope='', videos={}, breaks=0, kept='private'); Y._t.clear(); self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = pathlib.Path(self.t.name)
        o = self.d/'browser.sh'; o.write_text('#!/bin/bash\ncurl -sL "$1" -o /dev/null &\n'); o.chmod(0o755); self.env = dict(os.environ, YT_DOWNLOADS=str(self.d), YT_OPEN=str(o))
        self.j = self.d/'client_secret_1.json'; self.j.write_text(json.dumps(dict(installed=dict(client_id='ID', client_secret='SEC'))))
    def tearDown(self): subprocess.run(['security', 'delete-generic-password', '-a', 'nightspool', '-s', os.environ['YT_ITEM']], capture_output=True)
    def connect(self, press='\n'): return subprocess.run([sys.executable, str(ROOT/'youtube.py'), 'connect'], input=press, text=True, capture_output=True, env=self.env, timeout=40)
    def test_login(self):
        p = self.connect(); self.assertEqual(p.returncode, 0, p.stderr); self.assertIn('It works', p.stdout); self.assertNotIn('SEC', p.stdout+p.stderr); self.assertEqual(Y.key(), dict(id='ID', secret='SEC', refresh='R', channel='UC1')); self.assertFalse(self.j.exists()); self.assertEqual(W['ask']['access_type'], 'offline')
    def test_a_key_with_an_end_is_named(self): self.assertNotIn('ATTENTION', self.connect().stdout); self.j.write_text(json.dumps(dict(installed=dict(client_id='ID', client_secret='SEC')))); W['ends'] = 1; self.assertRegex(self.connect().stdout, r'ends this key in 7 days[\s\S]*Publish app')
    def test_keeps_the_file_if_asked(self): self.connect('n\n'); self.assertTrue(self.j.exists())
    def test_wrong_channel(self): W.update(name='Me', handle='@me'); p = self.connect(); self.assertIn('choose Example Channel', p.stderr); self.assertIsNone(Y.key())
    def test_owner_says_no(self): W['answer'] = 'no'; p = self.connect(); self.assertIn('no permission', p.stderr); self.assertIsNone(Y.key())
    def test_box_not_ticked(self): W['scope'] = Y.SCOPES[0]; p = self.connect(); self.assertIn('tick every box', p.stderr); self.assertIsNone(Y.key())
    def test_no_key_file(self): self.j.unlink(); self.assertIn('Download JSON', self.connect().stderr)
    def test_wrong_kind_of_key(self): self.j.write_text(json.dumps(dict(web=dict(client_id='x', client_secret='y')))); self.assertIn('Desktop app', self.connect().stderr)
    def film(self): f = self.d/'f.mp4'; f.write_bytes(os.urandom(9*1048576+5)); Y.keep(dict(id='ID', secret='SEC', refresh='R', channel='UC1')); return f
    def test_upload_is_private(self):
        f = self.film(); self.assertEqual(Y.put(f, 'T', 'D'), 'V1'); self.assertEqual(W['got'], f.read_bytes()); self.assertEqual(W['meta']['status']['privacyStatus'], 'private'); self.assertIs(W['meta']['status']['selfDeclaredMadeForKids'], False); self.assertEqual(W['meta']['snippet']['title'], 'T')
    def test_broken_line_goes_on(self): f = self.film(); W['breaks'] = 2; self.assertEqual(Y.put(f, 'T', 'D'), 'V1'); self.assertEqual(W['got'], f.read_bytes()); self.assertEqual(W['starts'], 1)
    def test_last_answer_lost(self): f = self.film(); W['mute'] = 1; self.assertEqual(Y.put(f, 'T', 'D'), 'V1'); self.assertEqual(W['starts'], 1); self.assertEqual(W['got'], f.read_bytes())
    def test_line_stays_dead(self):
        f = self.film(); W['breaks'] = 99
        with self.assertRaisesRegex(Y.No, 'did not get through'): Y.put(f, 'T', 'D')
    def test_not_kept_private_is_removed(self):
        f = self.film(); W['kept'] = 'public'
        with self.assertRaisesRegex(Y.No, 'removed at once'): Y.put(f, 'T', 'D')
        self.assertEqual(W['videos'], {})
    def test_public_videos_stay(self):
        self.film(); W['videos']['V9'] = 'public'
        with self.assertRaisesRegex(Y.No, 'Only the owner'): Y.drop('V9')
        self.assertIn('V9', W['videos'])
    def test_key_taken_back(self):
        Y.keep(dict(id='ID', secret='SEC', refresh='OLD', channel='UC1'))
        with self.assertRaisesRegex(Y.No, 'revoked'): Y.token()
if __name__ == '__main__': unittest.main()
