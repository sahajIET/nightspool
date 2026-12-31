import json, os, pathlib, shutil, subprocess, sys, tempfile, time, unittest
from unittest import mock
T = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(T)); import adopt as A, bring as B, style as Y, recorded as RC
ff = lambda *a: subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, a)], check=True)


def creator(d):
    """an invented channel that exists already, the way such folders really look"""
    w = lambda p, t='x': ((d/p).parent.mkdir(parents=True, exist_ok=True), (d/p).write_text(t)); w('Style Guide.md', 'Always cut paper. Never black. The last line says: see you on the next page.'); w('brand/theme.css', ':root { --ink: #1c1a17; --paper: #e9e4da }'); w('.claude/skills/paper-cut/SKILL.md', '---\nname: paper-cut\ndescription: Use when paper is cut.\n---\nFold first.')
    w('.claude/skills/paper-cut/notes.md'); w('.claude/agents/paper-critic.md', '---\nname: paper-critic\ndescription: x\n---\n'); w('template/package.json', '{"dependencies": {"remotion": "4.0.1"}}'); w('template/src/Film.jsx', 'film'); w('template/node_modules/big/x.js'); w('template/out/old.mp4'); w('template/.env.local', 'KEY=1'); w('.env', 'SECRET=abc'); w('youtube-token.json', '{}'); w('intro.aep'); w('notes/shopping.txt'); w('brand/logo.svg', '<svg/>')
    shutil.copy(T/'fonts/SofiaSans-600.ttf', d/'brand/PaperHand.ttf'); (d/'exports').mkdir()
    for i, (n, sec, c) in enumerate((('Why paper folds seven times_final', 6, 'e9e4da'), ('The oldest map 1080p v2', 7, 'd8432f'), ('Reel (3)', 8, 'e9e4da'))): ff('-f', 'lavfi', '-i', f'color=0x{c}:s=270x480:r=30:d={sec/2}', '-f', 'lavfi', '-i', f'color=0x1c1a17:s=270x480:r=30:d={sec/2}', '-f', 'lavfi', '-i', f'sine=300:d={sec}', '-filter_complex', '[0][1]concat=n=2[v]', '-map', '[v]', '-map', '2:a', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-b:v', '1M', '-minrate', '1M', '-maxrate', '1M', '-bufsize', '1M', '-nal-hrd', 'cbr', d/f'exports/{n}.mp4')
    ff('-f', 'lavfi', '-i', 'testsrc=s=640x360:r=30:d=6', '-b:v', '3M', '-pix_fmt', 'yuv420p', d/'exports/wide talk.mp4'); ff('-f', 'lavfi', '-i', 'sine=200:d=5', d/'voice samples/calm.m4a') if (d/'voice samples').mkdir() is None else None


class Adopt(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.src = tempfile.TemporaryDirectory(); c.f = pathlib.Path(c.src.name).resolve()/'Paper Planet'; c.f.mkdir(); creator(c.f)
    @classmethod
    def tearDownClass(c): c.src.cleanup()
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); r = self.r = pathlib.Path(self.t.name).resolve(); [(r/x).mkdir() for x in ('brain', 'reels', 'outputs')]; (r/'brain/topics.json').write_text('{"topics": []}')
        self.m = [mock.patch.object(A.C, 'ROOT', r), mock.patch.object(A, 'OWN', r/'own'), mock.patch.object(A.S, 'B', r/'brain'), mock.patch.object(A.S, 'REELS', r/'reels'), mock.patch.object(A.S, 'OUT', r/'outputs'), mock.patch.object(B, 'BOX', r/'own/inbox'), mock.patch('builtins.print')]; [x.start() for x in self.m]
    def tearDown(self): [x.stop() for x in self.m]; self.t.cleanup()
    def taken(self): F = A.look([self.f]); V = [(p, i) for p in F['videos'] if (i := A.probe(p)) and i['h'] > i['w'] and 5 <= i['sec'] <= 200]; return F, V, A.take([self.f], F, V)
    def test_everything_finds_its_place(self):
        before = {p: p.stat().st_mtime for p in self.f.rglob('*')}; F, V, (K, old) = self.taken(); o = self.r/'own'; self.assertEqual(before, {p: p.stat().st_mtime for p in self.f.rglob('*')}, 'the originals were touched')
        for p in ('rules/Style Guide.md', 'rules/theme.css', 'fonts/PaperHand.ttf', 'skills/paper-cut/SKILL.md', 'skills/paper-cut/notes.md', 'agents/paper-critic.md', 'pictures/logo.svg', 'code/template/src/Film.jsx', 'found.md', 'found.json'): self.assertTrue((o/p).exists(), p)
        self.assertTrue((self.r/'voice/recordings/calm.m4a').exists()); self.assertEqual(len(V), 3); self.assertEqual(len(list((self.r/'brain/level').glob('own-*.jpg'))), 3); self.assertIn('After Effects', ' '.join(A.report(F, V)))
    def test_no_key_is_ever_copied(self):
        self.taken(); names = [p.name for p in (self.r/'own').rglob('*')]; self.assertFalse([n for n in names if n.startswith('.env') or 'token' in n or n in ('node_modules', 'old.mp4')], names)
    def test_habits_are_measured(self):
        _, _, (K, old) = self.taken(); self.assertEqual((K['reels'], K['usual_length'], K['sound']), (3, 7.0, 3)); self.assertLessEqual(K['length'][0], 6); self.assertGreaterEqual(K['length'][1], 8); self.assertEqual(K['shot'], 3.5); self.assertTrue(any(c.startswith('#e') for c in K['palette']))
        T_ = json.loads((self.r/'brain/topics.json').read_text())['topics']; self.assertEqual({(t['text'], t['state']) for t in T_}, {('Why paper folds seven times', 'used'), ('The oldest map', 'used')})
    def test_not_the_whole_disk(self):
        for x in (str(pathlib.Path.home()), '/', str(T.parent)): self.assertNotEqual(subprocess.run([sys.executable, str(T/'adopt.py'), 'look', x], capture_output=True).returncode, 0)
    def test_the_adopted_style_keeps_its_own_limits(self):
        self.taken(); s = Y.full(dict(name='Paper Planet', maker='remotion', pictures='cut paper on a table', movement='hands fold and turn', ground='light paper', type='PaperHand', colours='ink and one red', never='black backgrounds', skills=['paper-cut'], voice='none', ways=dict(fold='a sheet folds itself into the thing we talk about'), limits=dict(length=[5, 30], goodbye='next page')))
        self.assertEqual(Y.wrong(s), []); self.assertEqual((s['limits']['length'], s['limits']['goodbye'], s['limits']['words']), ([5, 30], 'next page', 165)); self.assertIn('the skill nobody is not in own/skills', Y.wrong(dict(s, skills=['nobody']))); self.assertTrue(Y.wrong(dict(s, limits=dict(lenght=[1, 2]))))


class Bring(Adopt):
    test_everything_finds_its_place = test_no_key_is_ever_copied = test_habits_are_measured = test_not_the_whole_disk = test_the_adopted_style_keeps_its_own_limits = None
    def test_drop_a_film(self):
        box = self.r/'own/inbox'; box.mkdir(parents=True); f = box/'Why paper folds.mp4'; shutil.copy(self.f/'exports/Why paper folds seven times_final.mp4', f); (box/'Why paper folds.txt').write_text('Fold it once.\n\n#paper'); up = []; self.assertEqual(B.inbox(up.append), [], 'a film younger than a minute may still be copied')
        old = time.time()-300; os.utime(f, (old, old)); self.assertEqual(B.inbox(up.append), ['01-why-paper-folds']); self.assertEqual(up, ['01-why-paper-folds']); o = self.r/'outputs/01-why-paper-folds'; i = A.probe(o/'01-why-paper-folds.mp4'); self.assertEqual((i['w'], i['h'], i['sound']), (1080, 1920, True))
        R = A.S.load('reels'); self.assertEqual(A.S.missing('01-why-paper-folds', R['01-why-paper-folds']), []); self.assertEqual((o/'01-why-paper-folds_caption.txt').read_text(), 'Fold it once.\n\n#paper\n'); self.assertEqual(len(list(o.glob('*cover*.jpg'))), 3); self.assertEqual(sorted(p.name for p in (box/'done').iterdir()), ['Why paper folds.mp4', 'Why paper folds.txt']); self.assertEqual(B.inbox(up.append), [])
        import learn; self.assertEqual({k: learn.made('01-why-paper-folds', R['01-why-paper-folds'])[k] for k in ('sec', 'first')}, dict(sec=6.0, first='Fold it once.'))
    def test_a_wrong_film_stays_and_says_why(self):
        box = self.r/'own/inbox'; box.mkdir(parents=True); f = box/'wide.mp4'; shutil.copy(self.f/'exports/wide talk.mp4', f); old = time.time()-300; os.utime(f, (old, old)); self.assertEqual(B.inbox(lambda n: 0), []); self.assertIn('not upright', (box/'wide.why.txt').read_text()); self.assertTrue(f.exists()); self.assertEqual((A.S.load('reels'), list((self.r/'outputs').iterdir())), ({}, []))


class Recorded(unittest.TestCase):
    def test_words_are_found_in_a_recording(self):
        L = [dict(id=1, text='Paper folds seven times.'), dict(id=2, text='Then it stops, always.')]; H = [('paper', .5, .8), ('folds', .8, 1.1), ('7', 1.1, 1.4), ('times.', 1.4, 1.9), ('Then', 3, 3.2), ('it', 3.2, 3.3), ('stops,', 3.3, 3.7), ('always.', 3.8, 4.3)]; W, r = RC.match(L, H, 5)
        self.assertEqual([w[0] for w in W[0]], ['Paper', 'folds', 'seven', 'times.']); self.assertEqual(W[0][2][1:], (1.1, 1.4)); self.assertEqual(W[1][0][1], 3); self.assertGreater(min(r), .75); self.assertLess(RC.match([dict(id=1, text='Something quite different here')], H, 5)[1][0], .7)


if __name__ == '__main__': unittest.main()
