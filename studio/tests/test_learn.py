import copy, json, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import learn as L


def reel(k, opening=60, hold=80, views=1000, sends=5, follows=2, learn=None, age=73, apps=('instagram', 'youtube')):
    ig = dict(views=views, skip=100-opening, watch=hold*.6, sends=sends*views/1000); yt = dict(views=views, engagedViews=views*opening/100, averageViewPercentage=hold, shares=sends*views/1000, subscribersGained=follows*views/1000)
    return dict(title=f'Reel {k}', posted={a: dict(at=f'2027-01-{k:02d}T09:00', url='https://www.youtube.com/shorts/abcdefghijk') for a in apps}, numbers=[dict(on=a, age=age, n=ig if a == 'instagram' else yt) for a in apps], learn=learn or {})


class Learn(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); p = pathlib.Path(self.d.name); [(p/x).mkdir() for x in ('brain', 'reels')]
        self.m = [mock.patch.object(L.S, 'REELS', p/'reels'), mock.patch.object(L, 'FILE', p/'brain/learning.json'), mock.patch.object(L, 'BOOK', p/'brain/playbook.md'), mock.patch('builtins.print'), mock.patch.object(L, 'made', lambda n, r: dict(sec=60, posted=min(x['at'] for x in r['posted'].values()), first='x?', opening='a question'))]; [m.start() for m in self.m]
    def tearDown(self): [m.stop() for m in self.m]; self.d.cleanup()
    def base(self, n=5, **k): return {f'r{i:02d}': reel(i, opening=58+i % 3, **k) for i in range(1, n+1)}
    def idea(self, **k): return dict(experiment=dict(dict(change='Open with a plain question', keep='length, voice, posting times', why='two of five lost people at the first line', measure='opening'), **k))

    def test_waits_for_five_reels_with_both_apps(self):
        R = self.base(4); M = L.load(); self.assertFalse(L.due(M, L.compare(R))); R['r05'] = reel(5, apps=('youtube',)); self.assertFalse(L.due(M, L.compare(R)))
        R['r05'] = reel(5, age=30); self.assertFalse(L.due(M, L.compare(R))); R['r05'] = reel(5); self.assertTrue(L.due(M, L.compare(R)))
        with self.assertRaises(ValueError): L.propose(M, L.compare(self.base(4)), self.idea())
    def test_a_good_change_is_kept(self):
        R = self.base(); M = L.propose(L.load(), L.compare(R), self.idea()); i = M['experiment']['id']
        for k in (6, 7): R[f'r{k:02d}'] = reel(k, opening=80, learn=dict(experiment=i)); M = L.update(M, L.compare(R)); self.assertEqual(M['experiment']['state'], 'running')
        R['r08'] = reel(8, opening=78, learn=dict(experiment=i)); M = L.update(M, L.compare(R)); self.assertIsNone(M['experiment']); self.assertEqual([l['state'] for l in M['lessons']], ['holds']); self.assertTrue(L.due(M, L.compare(R)))
        L.book(M, L.compare(R)); self.assertIn('Open with a plain question', L.BOOK.read_text().split('## Keep doing')[1])
    def test_a_bad_change_is_dropped_and_never_tried_again(self):
        R = self.base(); M = L.propose(L.load(), L.compare(R), self.idea()); i = M['experiment']['id']
        for k in (6, 7, 8): R[f'r{k:02d}'] = reel(k, opening=35, learn=dict(experiment=i))
        M = L.update(M, L.compare(R)); self.assertEqual((M['experiment'], M['dropped'][0]['state']), (None, 'hurt'))
        with self.assertRaises(ValueError): L.propose(M, L.compare(R), self.idea())
    def test_no_difference_ends_after_six(self):
        R = self.base(); M = L.propose(L.load(), L.compare(R), self.idea()); i = M['experiment']['id']
        for k in range(6, 12): R[f'r{k:02d}'] = reel(k, opening=58+k % 3, learn=dict(experiment=i)); M = L.update(M, L.compare(R)); self.assertEqual(M['experiment'] is None, k == 11)
        self.assertEqual(M['dropped'][0]['state'], 'no difference')
    def test_a_change_that_costs_too_much_is_dropped(self):
        R = self.base(); M = L.propose(L.load(), L.compare(R), self.idea()); i = M['experiment']['id']
        for k in (6, 7, 8): R[f'r{k:02d}'] = reel(k, opening=80, hold=45, learn=dict(experiment=i))
        M = L.update(M, L.compare(R)); self.assertEqual(M['lessons'], []); self.assertIn('cost too much', M['dropped'][0]['state'])
    def test_an_old_lesson_can_stop_working(self):
        R = self.base(); M = L.propose(L.load(), L.compare(R), self.idea()); i = M['experiment']['id']
        for k in (6, 7, 8): R[f'r{k:02d}'] = reel(k, opening=80, learn=dict(experiment=i))
        M = L.update(M, L.compare(R)); states = []
        for k in range(9, 18): R[f'r{k:02d}'] = reel(k, opening=40, learn=dict(lessons=[i])); M = L.update(M, L.compare(R)); states.append(M['lessons'][0]['state'] if M['lessons'] else 'gone')
        self.assertEqual(states[0], 'holds'); self.assertIn('doubtful', states); self.assertEqual(states[-1], 'gone'); self.assertEqual(M['dropped'][-1]['state'], 'stopped working')
    def test_few_views_are_no_discovery(self):
        R = self.base(); R['r06'] = reel(6, opening=100, sends=300, views=4); T = L.compare(R); self.assertLess(T['r06']['rel']['opening'], 1.1); self.assertLess(T['r06']['rel']['send'], 4)
    def test_same_numbers_same_answer(self): self.assertEqual(L.judge([1.2, 1.1, 1.3], [1, .9, 1]), L.judge([1.2, 1.1, 1.3], [1, .9, 1]))
    def test_one_change_with_one_number(self):
        T = L.compare(self.base())
        for bad in (dict(measure='likes'), dict(change='x'), dict(change='Open with a question and also post earlier'), dict(keep='')):
            with self.assertRaises(ValueError): L.propose(L.load(), T, self.idea(**bad))
        M = L.propose(L.load(), T, self.idea())
        with self.assertRaises(ValueError): L.propose(M, T, self.idea(change='Something else entirely'))
    def test_a_script_must_answer_the_experiment(self):
        M = L.propose(L.load(), L.compare(self.base()), self.idea()); L.save(M); f = L.S.REELS/'x'; f.mkdir(); w = lambda t: (f/'script.json').write_text(json.dumps(dict(plan=dict(test=t))))
        w(''); self.assertIn('experiment', L.carries('x')[1]); w('The first line is a question of six words'); self.assertEqual(L.carries('x'), (dict(experiment='e1', lessons=[]), '')); w('no: this story needs its date first'); self.assertIsNone(L.carries('x')[0]['experiment'])
    def test_the_owner_can_stop_it(self):
        M = L.propose(L.load(), L.compare(self.base()), self.idea()); self.assertFalse(L.stop(copy.deepcopy(M), 'e9')); self.assertTrue(L.stop(M, 'e1')); self.assertIsNone(M['experiment'])
        with self.assertRaises(ValueError): L.propose(M, L.compare(self.base()), self.idea())
    def test_where_people_leave(self):
        lines = [dict(start=0, text='one'), dict(start=10, text='two'), dict(start=20, text='three')]; c = [1.0]*34+[1-.02*i for i in range(33)]+[.34]*33
        self.assertEqual(L.leaves(c, lines, 30)[0]['line'], 'two'); self.assertEqual(L.leaves([], lines, 30), [])


if __name__ == '__main__': unittest.main()
