import json, os, pathlib, subprocess, sys, tempfile, unittest
T = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(T)); import style as Y
A = dict(Y.USUAL, name='Real pictures in the dark', pictures='real photos and real films', movement='one camera travels through a built world', ground='dark and filmic', type='heavy condensed capitals', colours='white and one strong colour', never='cartoon looks', ways=dict(place='one real place changes in front of us'), real=.85)
B = dict(Y.USUAL, name='Paper country', maker='remotion', pictures='cut paper, printed maps and stamps', movement='pages fold and turn by hand', ground='light, warm paper of each country', type='rounded handwriting', colours='two inks per country', never='black backgrounds', ways=dict(fold='a map folds itself into the thing we talk about'))


class Style(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); d = self.d = pathlib.Path(self.t.name).resolve(); (d/'studio').symlink_to(T); (d/'examples/place').mkdir(parents=True)
        for f, n in (('.', 'Alpha'), ('channels/b', 'Beta')): (d/f/'brain/level').mkdir(parents=True); (d/f/'channel.json').write_text(json.dumps(dict(name=n)))
        (d/'studio.json').write_text(json.dumps(dict(channels=dict(a='.', b='channels/b')))); (d/'brain/style.json').write_text(json.dumps(dict(A, where='examples'))); (d/'brain/style.md').write_text('the look of Alpha '*50); (d/'brain/level/x.jpg').write_bytes(b'x')
    def tearDown(self): self.t.cleanup()
    def run_(self, *a, channel='b'):
        code = f"import sys; sys.path.insert(0, {str(T)!r}); import pathlib, config as C; C.TOP = pathlib.Path({str(self.d)!r}); C.ROOT = C.folder(C.ID); C.ME = C.read(C.ROOT/'channel.json'); sys.argv = ['style.py', *{list(a)!r}]; exec(open({str(T/'style.py')!r}).read(), {{'__name__': '__main__', '__file__': {str(T/'style.py')!r}}})"
        p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=self.d, env=dict(os.environ, NIGHTSPOOL_STUDIO=str(self.d/'studio.json'), NIGHTSPOOL_CHANNEL=channel)); return p.returncode, (p.stdout+p.stderr).strip()
    def look(self, s, words=200): f = self.d/'new'; f.mkdir(exist_ok=True); (f/'style.json').write_text(json.dumps(s)); (f/'style.md').write_text('word '*words); return str(f)
    def test_a_new_channel_has_no_look(self): c, o = self.run_(); self.assertEqual(c, 1); self.assertIn('no look of its own yet', o)
    def test_it_sees_only_one_line_of_the_others(self): c, o = self.run_('others'); self.assertEqual((c, o.count('\n')), (0, 0)); self.assertIn('Alpha: Real pictures', o)
    def test_its_own_look_is_taken(self): c, o = self.run_('choose', self.look(B)); self.assertEqual(c, 0, o); self.assertIn('Paper country', self.run_()[1])
    def test_the_look_of_another_channel_is_refused(self):
        for s in (A, dict(A, ways=dict(spot='one place seen from very far above')), dict(B, ways=A['ways'])): c, o = self.run_('choose', self.look(s)); self.assertEqual(c, 1); self.assertRegex(o, 'too close to Alpha|belongs to Alpha')
        self.assertFalse((self.d/'channels/b/brain/style.json').exists())
    def test_an_unfinished_look_is_refused(self):
        for s, w in ((dict(B, never=''), 200), (dict(B, ways={}), 200), (dict(B, real=3), 200), (dict(B, maker='magic'), 200), (B, 20)): self.assertEqual(self.run_('choose', self.look(s, w))[0], 1)
    def test_copied_only_on_the_owners_words(self):
        self.assertEqual(self.run_('copy', 'a')[0], 1); self.assertEqual(self.run_('copy', 'a', '--words', 'ok')[0], 1); self.assertEqual(self.run_('copy', 'nobody', '--words', 'please copy that one')[0], 1); self.assertFalse((self.d/'channels/b/brain/style.json').exists())
        c, o = self.run_('copy', 'a', '--words', 'copy the style of Alpha for Beta'); self.assertEqual(c, 0, o); s = json.loads((self.d/'channels/b/brain/style.json').read_text()); self.assertEqual((s['copied_from'], s['ways']), ('Alpha', A['ways'])); self.assertTrue((self.d/'channels/b/examples/place').is_dir() and (self.d/'channels/b/brain/level/x.jpg').exists())
    def test_no_picture_plan_without_a_look(self):
        import studio as S; from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            r = pathlib.Path(t); (r/'x').mkdir(); (r/'x/vision.json').write_text('{}')
            with mock.patch.object(S, 'REELS', r), mock.patch.object(S.style, 'mine', lambda: None): self.assertEqual(S.plain('x'), [Y.NONE])


if __name__ == '__main__': unittest.main()
