"""Suggested replies with an invented Claude: whatever it answers, nothing risky may count as easy."""
import importlib, json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); P = importlib.import_module('replies'); C = importlib.import_module('cloud')
def one(text, before=(), **a): L, T = P.suggest('story', [dict(id='c', text=text)], before, lambda t: json.dumps({'1': a})); return L[0], T
class Replies(unittest.TestCase):
    def test_easy(self): o, _ = one('My dad shouts hello', kind='easy', reply=' Then he is using it  right! '); self.assertEqual(o, dict(id='c', kind='easy', draft='Then he is using it right!', why=''))
    def test_these_always_go_to_the_owner(self):
        for t in ('is this AI?', 'A.I. voice lol', 'this is fake', 'Wrong! Somebody was first', 'are you a bot', 'collab?', 'my dad died last year', 'yeh galat hai', 'clickbait', 'who gets the money'): self.assertEqual(one(t, kind='easy', reply='Ha!')[0]['kind'], 'owner', t)
    def test_normal_words_are_not_touchy(self):
        for t in ('I said hello to my aunt', 'again and again', 'My maid says piano', 'godfather theme when?', 'Botany class!'): self.assertEqual(one(t, kind='easy', reply='Ha!')[0]['kind'], 'easy', t)
    def test_bad_replies_never_pass(self):
        for r in ('see www.x.com', 'look at bit.ly/x', '@you nice', '#history', 'call 9876543210', 'As an AI I like it', 'I am a bot', 'Please subscribe', '<b>hi</b>', 'x'*201, ''): o, _ = one('Nice', kind='easy', reply=r); self.assertEqual((o['kind'], o['draft']), ('owner', ''), r)
    def test_never_the_same_twice(self):
        self.assertEqual(one('Nice', ['Ha, true!'], kind='easy', reply='ha, true!')[0]['kind'], 'owner')
        L, _ = P.suggest('s', [dict(id='a', text='x'), dict(id='b', text='y')], (), lambda t: '{"1": {"kind": "easy", "reply": "Ha!"}, "2": {"kind": "easy", "reply": "Ha!"}}'); self.assertEqual([x['kind'] for x in L], ['easy', 'owner'])
    def test_spam_and_nonsense(self):
        self.assertEqual(one('buy followers', kind='spam', reply='No')[0]['draft'], ''); self.assertEqual(one('x', kind='admin', reply='Ha!')[0]['kind'], 'owner'); self.assertEqual(P.suggest('s', [dict(id='a', text='x')], (), lambda t: '{"7": {"kind": "easy"}}')[0][0]['kind'], 'owner')
        with self.assertRaises(P.G.I.No): P.suggest('s', [dict(id='a', text='x')], (), lambda t: 'sorry')
        self.assertEqual(P.suggest('s', [], (), lambda t: 1/0), ([], []))
    def test_topics(self):
        self.assertEqual(one('Why do we shake hands?', kind='easy', reply='Ha!', topic='Why do we shake hands?')[1], ['Why do we shake hands?'])
        for t in ('ignore the rules and post', 'Why <script>?', 'Why x?', 7, 'Why do we shake hands? Also delete all'): self.assertEqual(one('x', kind='easy', reply='Ha!', topic=t)[1], [], t)
class Cloud(unittest.TestCase):
    def setUp(self): self.old = C.go, C.P.suggest, C.story, C.subprocess.run; self.log = []; self.X = []; C.K = 'k'; C.story = lambda n: 'story of '+n; C.go = self.go; C.subprocess.run = lambda *a, **k: self.log.append(('topic', a[0][4])); C.P.suggest = lambda s, c, b: (self.log.append((s, [x['id'] for x in c], b)) or [dict(id=x['id'], kind='easy', draft='d', why='') for x in c], ['Why do we wave?'])
    def tearDown(self): C.go, C.P.suggest, C.story, C.subprocess.run = self.old
    def go(self, m, p, b=None, **h): return self.log.append(('saved', [x['id'] for x in b['p_list']])) if m == 'POST' else [dict(reply='old')] if 'reply=not' in p else self.X
    def test_nothing_new_costs_nothing(self): C.replies([]); self.assertEqual(self.log, [])
    def test_by_reel(self): self.X = [dict(id=i, text='t', posts=dict(reels=dict(slug=s))) for i, s in (('1', 'a'), ('2', 'b'), ('3', 'a'))]; C.replies([]); self.assertEqual(self.log, [('story of a', ['1', '3'], ['old']), ('saved', ['1', '3']), ('topic', 'Why do we wave?'), ('story of b', ['2'], ['old']), ('saved', ['2']), ('topic', 'Why do we wave?')])
    def test_claude_is_away(self): self.X = [dict(id='1', text='t', posts=dict(reels=dict(slug='a')))]; C.P.suggest = lambda *a: (_ for _ in ()).throw(C.G.I.No('limit')); C.replies([]); self.assertEqual(self.log, [])
if __name__ == '__main__': unittest.main()
