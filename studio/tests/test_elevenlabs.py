import http.server, json, os, pathlib, subprocess, sys, tempfile, threading, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import elevenlabs as E
W = {}; TONE = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=2', '-f', 'mp3', '-'], capture_output=True).stdout
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, b): self.send_response(code); self.end_headers(); self.wfile.write(b if isinstance(b, bytes) else json.dumps(b).encode())
    def do_GET(self):
        if self.headers['xi-api-key'] != 'K'*24: return self.out(401, {'detail': 'invalid'})
        self.out(200, dict(subscription=dict(character_limit=10000, character_count=W.get('used', 0), tier='creator')) if self.path == '/v1/user' else dict(voices=W.get('voices', [dict(voice_id='x1', name='Rachel', category='premade'), dict(voice_id='v/1', name='My <voice>', category='cloned')]), has_more=False))
    def do_POST(self):
        raw = self.rfile.read(int(self.headers['content-length']))
        if self.path == '/v1/voices/add': W['form'] = (self.headers['content-type'], raw); return self.out(400, {'detail': {'message': 'can_not_use_instant_voice_cloning'}}) if W.get('free') else self.out(200, dict(voice_id='new1', requires_verification=bool(W.get('verify'))))
        b = json.loads(raw); W.setdefault('said', []).append((self.path, b))
        if W.get('busy'): W['busy'] -= 1; return self.out(429, {'detail': 'busy'})
        if W.get('strict') and 'previous_text' in b: return self.out(422, {'detail': 'previous_text not supported'})
        self.out(200, b'' if W.get('silent') else TONE)
class Eleven(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=c.s.serve_forever, daemon=True).start(); E.API = f'http://127.0.0.1:{c.s.server_port}'
    @classmethod
    def tearDownClass(c): c.s.shutdown()
    def setUp(self):
        W.clear(); self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name); E.INFO = self.d/'voice/engines.json'; (self.d/'audio/takes').mkdir(parents=True)
        (self.d/'script.json').write_text(json.dumps(dict(passages=[dict(id=1, lines=[1, 2], pace=160, seeds=[1, 2, 3, 4]), dict(id=2, lines=[3], pace=300)], segments=[dict(id=1, text='One 1.', spoken='One one.'), dict(id=2, text='Two.'), dict(id=3, text='Three, follow.')])))
        for p in (mock.patch.object(E, 'key', lambda: 'K'*24), mock.patch.object(E.time, 'sleep', lambda s: None)): p.start(); self.addCleanup(p.stop)
    def tearDown(self): self.t.cleanup()
    def on(self): E.INFO.parent.mkdir(exist_ok=True); E.INFO.write_text(json.dumps(dict(elevenlabs=dict(voice_id='v/1', voice='My <voice>', model='eleven_v4'))))
    def takes(self): return sorted(f.name for f in (self.d/'audio/takes').glob('p*.wav'))
    def test_speaks_two_takes_of_each_passage(self):
        self.on(); (self.d/'audio/takes/p1_s1_abc.wav').write_bytes(b'x'); E.speak(self.d); T = self.takes(); self.assertEqual([t[:5] for t in T], ['p1_e1', 'p1_e2', 'p2_e1', 'p2_e2']); self.assertTrue((self.d/'audio/takes/other-voice/p1_s1_abc.wav').exists(), 'the other voice goes into the drawer')
        path, b = W['said'][0]; self.assertIn('/v1/text-to-speech/v%2F1?', path); self.assertEqual((b['text'], b['next_text'], b['model_id'], b['seed']), ('One one. Two.', 'Three, follow.', 'eleven_v4', 1)); self.assertEqual(W['said'][2][1]['voice_settings']['speed'], 1.15)
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=sample_rate,channels:format_tags', '-of', 'json', str(self.d/'audio/takes'/T[0])], capture_output=True, text=True).stdout; self.assertIn('"48000"', r); self.assertIn('"channels": 1', r)
        n = len(W['said']); E.speak(self.d); self.assertEqual(len(W['said']), n, 'nothing is paid twice')
    def test_a_model_that_refuses_the_neighbours(self): self.on(); W['strict'] = 1; E.speak(self.d); self.assertEqual(len(self.takes()), 4)
    def test_busy_then_fine(self): self.on(); W['busy'] = 2; E.speak(self.d); self.assertEqual(len(self.takes()), 4)
    def test_not_enough_letters(self):
        self.on(); W['used'] = 9990
        with self.assertRaisesRegex(E.No, 'needs 54 letters, your ElevenLabs plan has 10 left'): E.speak(self.d)
        self.assertNotIn('said', W)
    def test_silence_and_missing_connection(self):
        with self.assertRaisesRegex(E.No, 'not connected'): E.speak(self.d)
        self.on(); W['silent'] = 1
        with self.assertRaisesRegex(E.No, 'no sound'): E.speak(self.d)
        self.assertEqual(self.takes(), [])
    def test_connect(self):
        said = []; A = iter(['1', '']); run = mock.Mock(return_value=mock.Mock(returncode=0))
        with mock.patch.object(E.subprocess, 'run', run): E.connect(said.append, lambda: ' '+'K'*24+' ', lambda q: next(A))
        self.assertEqual(json.loads(E.INFO.read_text())['elevenlabs'], dict(voice_id='v/1', voice='My <voice>', model='eleven_v4')); self.assertIn('add-generic-password', run.call_args[0][0]); self.assertNotIn('K'*24, ' '.join(said)+E.INFO.read_text()); self.assertNotIn('Rachel', ' '.join(said), 'with an own voice only own voices are offered')
    def test_connect_refuses(self):
        for k, A, why in (('short', [], 'does not look like a key'), ('X'*24, [], 'does not accept the key'), ('K'*24, ['9'], 'no such number'), ('K'*24, ['1', '7'], 'no such number')):
            with self.subTest(why), mock.patch.object(E.subprocess, 'run') as run, self.assertRaisesRegex(E.No, why): E.connect(lambda t: None, lambda: k, lambda q, A=iter(A): next(A))
            run.assert_not_called(); self.assertFalse(E.INFO.exists())
    def record(self, **clips):
        d = self.d/'voice/recordings'; d.mkdir(parents=True, exist_ok=True); [subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'sine=d={s}', '-metadata', 'title=Secret place', str(d/f'{n}.m4a')], check=True) for n, s in clips.items()]; (d/'notes.txt').write_text('x')
    def link(self, *answers):
        said = []; A = iter(answers); real = E.subprocess.run
        with mock.patch.object(E.subprocess, 'run', lambda c, **k: mock.Mock(returncode=0) if c[0] == 'security' else real(c, **k)): E.connect(said.append, lambda: 'K'*24, lambda q: next(A))
        return ' '.join(said)
    def test_a_clone_from_the_sample_folder(self):
        W['voices'] = []; self.record(calm=12, told=8, short=2); s = self.link('0', 'yes', ''); kind, form = W['form']; b = kind.split('boundary=')[1].encode()
        self.assertEqual(json.loads(E.INFO.read_text())['elevenlabs']['voice_id'], 'new1'); self.assertIn('from your 2 recordings', s); self.assertEqual(form.count(b'name="files"; filename="sample'), 2); self.assertEqual(form.count(b'name="name"'), 1); self.assertTrue(form.endswith(b'--'+b+b'--\r\n')); self.assertNotIn(b'Secret place', form); self.assertNotIn(b'told', form)
    def test_nothing_is_sent_without_a_clear_yes(self):
        self.record(calm=12)
        with self.assertRaisesRegex(E.No, 'nothing was sent'): self.link('0', '')
        self.assertNotIn('form', W); self.assertFalse(E.INFO.exists())
    def test_the_plan_has_no_cloning(self):
        self.record(calm=12); W['free'] = 1
        with self.assertRaisesRegex(E.No, 'Starter plan'): self.link('0', 'yes', '')
        self.assertFalse(E.INFO.exists())
    def test_without_recordings_the_folder_is_named(self):
        self.assertIn('voice/recordings, one to two minutes', self.link('1', '')); W['voices'] = []
        with self.assertRaisesRegex(E.No, 'no voice in this account'): self.link('0')
    def test_confirming_the_voice_is_said(self): self.record(calm=12); W['verify'] = 1; self.assertIn('confirm this voice', self.link('0', 'yes', ''))
if __name__ == '__main__': unittest.main()
