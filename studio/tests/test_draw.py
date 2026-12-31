import json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock
T = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(T)); import draw as D


class Draw(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.r = pathlib.Path(self.t.name).resolve()/'reels/x'; (self.r/'film').mkdir(parents=True)
    def tearDown(self): self.t.cleanup()
    def test_who_draws(self):
        self.assertEqual(D.maker(self.r), 'scene')
        for f, m in (('index.jsx', 'remotion'), ('index.html', 'page'), ('make.sh', 'own')): (self.r/'film'/f).write_text(''); self.assertEqual(D.maker(self.r), m)
    def test_only_known_words_come_in(self):
        self.assertEqual(D.clean(['--probe', '1,2.5', '--scale', '.2', '--sheet', 'work/a-1.jpg']), ['--probe', '1,2.5', '--scale', '.2', '--sheet', 'work/a-1.jpg']); self.assertEqual(D.clean(['--out', '/etc/passwd', '--covers']), ['--out', '--covers'])
        for bad in (['--probe', '1;rm -rf /'], ['--probe', '1', '--sheet', '../../brain/x.jpg'], ['--probe', '1', '--sheet', '/tmp/x.jpg'], ['--props', 'x'], ['--scale', '.2'], [], ['--strip', '1:2'], ['-c', 'x']):
            with self.assertRaises(SystemExit, msg=str(bad)): D.clean(bad)
    def test_a_film_of_another_skill(self):
        (self.r/'film/make.sh').write_text('ffmpeg -y -v error -f lavfi -i testsrc2=s=108x192:r=30:d=2 -pix_fmt yuv420p "$1"; for i in 1 2 3; do echo $i > cover$i.jpg; done\n')
        with mock.patch('builtins.print'), self.assertRaises(SystemExit): D.draw(self.r, ['--probe', '1'])
        with mock.patch('builtins.print'): D.draw(self.r, ['--out', '--covers']); D.draw(self.r, ['--strip', '0:1:4', '--scale', '.5', '--sheet', 'work/s.jpg'])
        self.assertTrue((self.r/'work/film.mp4').stat().st_size > 1000 and (self.r/'work/s.jpg').exists()); self.assertEqual([(self.r.parent.parent/f'outputs/x/x_cover{e}.jpg').read_text().strip() for e in ('', '_b', '_c')], ['1', '2', '3'])
    def test_a_colour_stays_the_colour(self):          # 31 Dec 2026: paper #e9e4da came out slightly green
        import webbox
        if not webbox.there() or not pathlib.Path(webbox.CHROME).exists(): self.skipTest('no tool box for web films here')
        (self.r/'audio').mkdir(); (self.r/'audio/timing.json').write_text(json.dumps(dict(total=.4, voice='none', lines=[]))); (self.r/'film/index.html').write_text('<body style="margin:0;background:#e9e4da"><div style="height:960px;background:#d8432f">')
        with mock.patch('builtins.print'): D.draw(self.r, ['--out'])
        for y, want in ((400, (216, 67, 47)), (1500, (233, 228, 218))): b = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(self.r/'work/film.mp4'), '-vf', f'crop=4:4:500:{y},scale=1:1:in_color_matrix=bt709:in_range=tv,format=rgb24', '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True).stdout; self.assertLessEqual(max(abs(x-w) for x, w in zip(b, want)), 3, (tuple(b), want))
    def test_behind_the_lock_it_asks(self):
        (self.r/'film/index.html').write_text(''); (self.r/'work').mkdir(); q = self.r/'work/draw.ask'
        def sleep(s): q.exists() and (self.r/'work/draw.answer').write_text(json.dumps(dict(ok=False, why='too long', log='x '+q.read_text())))
        with mock.patch.object(D.time, 'sleep', sleep), mock.patch('builtins.print') as p, self.assertRaises(SystemExit) as e: D.ask(self.r, ['--out'])
        self.assertIn('too long', str(e.exception)); self.assertEqual(p.call_args[0][0], 'x ["--out"]')


class Room(unittest.TestCase):
    """the locked room for drawing at night, tried for real with sandbox-exec"""
    @classmethod
    def setUpClass(c):
        c.old = sys.argv, os.getcwd(); sys.argv = ['night.py']; sys.path.insert(0, str(T.parent/'night')); import night; c.N = night
    @classmethod
    def tearDownClass(c): sys.argv = c.old[0]; os.chdir(c.old[1])
    def test_every_door(self): self.assertEqual(self.N.room_doors(), [])
    def test_a_link_is_no_way_out(self):
        n = '00-link'; r = self.N.ROOT/'reels'/n
        try:
            (r/'work').mkdir(parents=True, exist_ok=True); (r/'film').mkdir(exist_ok=True); (r/'film/x').symlink_to('/etc'); (r/'work/draw.ask').write_text('["--out"]')
            with mock.patch.object(self.N.S, 'load', lambda k: {n: {}}), mock.patch.object(self.N, 'log'): self.N.drawing(n)
            d = json.loads((r/'work/draw.answer').read_text()); self.assertEqual((d['ok'], d['why']), (False, 'links are not allowed in the folder of a reel'))
        finally: __import__('shutil').rmtree(r, ignore_errors=True)


if __name__ == '__main__': unittest.main()
