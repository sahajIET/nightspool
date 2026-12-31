"""fit.py: a film may be as big as the range allows; only a heavier one is pressed, and it lands inside the range."""
import hashlib, pathlib, subprocess, sys, tempfile, unittest
S = pathlib.Path(__file__).parent.parent; sh = lambda *c: subprocess.run([str(x) for x in c], capture_output=True, text=True, check=True).stdout
def md5(f, m, *k): return sh('ffmpeg', '-v', 'error', '-i', f, '-map', m, *k, '-f', 'md5', '-')
class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.d = tempfile.TemporaryDirectory(); c.t = pathlib.Path(c.d.name); c.film, c.wav, c.done = c.t/'film.mp4', c.t/'mix.wav', c.t/'done.mp4'
        sh('ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=270x480:r=30:d=4,noise=alls=22:allf=t', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', c.film); sh('ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=440:d=4:r=48000', '-ac', '2', c.wav)
    @classmethod
    def tearDownClass(c): c.d.cleanup()
    def fit(s, snd, out, a, b): return sh(sys.executable, S/'fit.py', s.film, snd, s.t/out, '--from', a, '--to', b)
    def notes(s, f): return [w for w in (b'x264', b'Lavc', b'Lavf') if w in f.read_bytes()]
    def test_light_film_is_not_touched(s):
        s.fit(s.wav, 'a.mp4', 90, 99); s.assertEqual(md5(s.film, '0:v'), md5(s.t/'a.mp4', '0:v')); s.assertEqual(s.notes(s.t/'a.mp4'), [])
    def test_heavy_film_lands_in_the_range(s):
        big = s.film.stat().st_size/1e6; a, b = round(big*.60, 3), round(big*.64, 3); s.fit(s.wav, 'b.mp4', a, b); n = (s.t/'b.mp4').stat().st_size/1e6
        s.assertTrue(a <= n <= b, (big, a, n, b)); s.assertEqual(s.notes(s.t/'b.mp4'), []); s.assertEqual(sh('ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', s.t/'b.mp4').strip(), '120')
    def test_finished_sound_is_copied(s):
        s.fit(s.wav, 'c.mp4', 90, 99); big = s.film.stat().st_size/1e6; s.film, keep = s.t/'c.mp4', s.film
        try: s.fit(s.t/'c.mp4', 'e.mp4', round(big*.6, 3), round(big*.66, 3)); s.assertEqual(md5(s.t/'c.mp4', '0:a', '-c', 'copy'), md5(s.t/'e.mp4', '0:a', '-c', 'copy'))
        finally: s.film = keep
    def test_one_place_for_the_range(s):
        import json; r = json.loads((S/'size.json').read_text()); s.assertTrue(r['from'] < r['to'] <= 49.9); [s.assertIn('size.json' if f != 'finish.sh' else 'fit.py', (S/f).read_text(), f) for f in ('studio.py', 'gate.py', 'finish.sh')]; s.assertIn('fit.', (S/'cloud.py').read_text())
