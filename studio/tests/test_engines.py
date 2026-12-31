import json, pathlib, subprocess, sys, tempfile, tomllib, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import engines as E
CL, CX, AG = E.ALL['claude'], E.ALL['codex'], E.ALL['antigravity']


class Engines(unittest.TestCase):
    def test_claude_is_started_as_always(self):
        self.assertEqual(CL.session('do it', '/x/lock.json'), ['claude', '-p', 'do it', '--model', 'opus', '--effort', 'high', '--settings', '/x/lock.json', '--permission-mode', 'dontAsk', '--setting-sources', 'project', '--strict-mcp-config', '--tools', 'Bash,Read,Edit,Write,WebSearch,WebFetch,Skill,Agent', '--max-turns', '400', '--output-format', 'json'])
        self.assertEqual(CL.session('doors', '/x/lock.json', model='haiku', effort=None, turns=4, tools='Bash'), ['claude', '-p', 'doors', '--model', 'haiku', '--settings', '/x/lock.json', '--permission-mode', 'dontAsk', '--setting-sources', 'project', '--strict-mcp-config', '--tools', 'Bash', '--max-turns', '4', '--output-format', 'json'])
    def test_claude_answers(self):
        r = CL.read(json.dumps(dict(is_error=False, result='done', num_turns=7, usage=dict(output_tokens=1200), permission_denials=[1]))); self.assertEqual((r['ok'], r['turns'], r['written'], r['refused'], r['limit']), (True, 7, 1200, 1, False))
        self.assertTrue(CL.read(json.dumps(dict(is_error=True, result='You have hit your limit')))['limit']); self.assertFalse(CL.read(json.dumps(dict(is_error=True, subtype='error_max_turns', result='limit')))['limit']); self.assertTrue(CL.read('')['empty'])
    def test_everything_shut_for_claude_is_shut_for_codex(self):
        r, p = E.rules(), CX.profile(); f = p['filesystem']
        for x in r['shut']: self.assertEqual(f[x], 'deny', x)
        for x in r['fixed']: self.assertEqual(f[str(E.TOP/x[2:]) if x.startswith('./') else x], 'read', x)
        self.assertEqual({k for k, v in f.items() if v == 'write'}, {':tmpdir', ':slash_tmp', *(str(E.TOP/x) for x in ('reels', 'brain', 'outputs'))}); self.assertEqual(f[str(E.TOP/'brain/rules.md')], 'read'); self.assertEqual(f['~/.codex'], 'deny')
        self.assertEqual({d for d, v in p['network']['domains'].items() if v == 'allow'}, set(r['sites'])); self.assertEqual(p['network']['domains']['github.com'], 'deny')
    def test_codex_understands_the_lock(self):
        L = CX.flags(); v = [L[i+1] for i in range(0, len(L), 2)]; t = tomllib.loads('\n'.join(x for x in v)); self.assertEqual(t['permissions']['nightspool']['filesystem']['~/.ssh'], 'deny'); self.assertTrue(CX.locked(L)); self.assertFalse(CX.locked([x for x in L if 'filesystem' not in x])); self.assertEqual(t['approval_policy'], 'never')
    def test_another_channel_stays_shut(self):
        x = dict(root='/s/channels/b', shut=['/s/voice', '/s/brain'], fixed=['/s/channels/c']); f = CX.profile(x)['filesystem']; self.assertEqual((f['/s/voice'], f['/s/channels/c'], f['/s/channels/b/reels']), ('deny', 'read', 'write')); self.assertNotIn(str(E.TOP/'reels'), f)
        s = AG.settings(x)['permissions']; self.assertIn('read_file(/s/voice)', s['deny']); self.assertIn('write_file(/s/channels/b/reels)', s['allow']); self.assertNotIn(f"write_file({E.TOP/'reels'})", s['allow'])
    def test_codex_answers(self):
        L = '\n'.join(json.dumps(x) for x in (dict(type='thread.started'), dict(type='item.completed', item=dict(type='agent_message', text='done')), dict(type='turn.completed', usage=dict(output_tokens=50)))); r = CX.read(L); self.assertEqual((r['ok'], r['text'], r['written']), (True, 'done', 50))
        r = CX.read(json.dumps(dict(type='turn.failed', error=dict(message='usage limit reached')))); self.assertEqual((r['ok'], r['limit']), (False, True)); self.assertTrue(CX.read('')['empty'])
    def test_antigravity_answers(self):
        r = AG.read(json.dumps(dict(status='SUCCESS', response='done', num_turns=1, usage=dict(output_tokens=9)))); self.assertEqual((r['ok'], r['text']), (True, 'done')); self.assertTrue(AG.read(json.dumps(dict(status='ERROR', error='quota exceeded')))['limit']); self.assertTrue(AG.read('x')['empty'])
    def test_antigravity_never_leaves_its_sandbox(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(type(AG), 'home', pathlib.Path(t)): f, env = AG.lock(None, {}); self.assertTrue(AG.locked(f)); self.assertEqual(env, dict(HOME=t)); q = json.loads(f.read_text())
        for x in ('unsandboxed(*)', 'mcp(*)', 'command(security)', 'read_url(github.com)', f"read_file({E.H/'.ssh'})"): self.assertIn(x, q['permissions']['deny'])
        self.assertNotIn('--dangerously-skip-permissions', AG.session('x', f))
    def test_codex_tells_its_limits(self):
        r = CX.left(dict(rateLimits=dict(primary=dict(usedPercent=37, windowDurationMins=300, resetsAt=1798736400), secondary=dict(usedPercent=61, windowDurationMins=10080, resetsAt=None)))); self.assertEqual(r, dict(five=dict(used=37, resets='2026-12-31T17:00:00+00:00'), week=dict(used=61, resets=None)))
        for x in (None, {}, dict(rateLimits=dict(primary=None, secondary=None)), dict(rateLimits=dict(primary=dict(usedPercent=5, windowDurationMins=None)))): self.assertIsNone(CX.left(x))
    def test_antigravity_tells_its_limits(self):
        q = {'quota': {'3p-5h': {'remaining_fraction': .2, 'reset_time': '2026-12-31T09:00:00Z'}, 'gemini-5h': {'remaining_fraction': .9378, 'reset_time': '2026-07-06T07:50:32Z', 'reset_in_seconds': 900}, 'gemini-weekly': {'remaining_fraction': .5, 'reset_time': '2026-07-10T07:50:32Z'}}}
        self.assertEqual(AG.left(q), dict(five=dict(used=6, resets='2026-07-06T07:50:32Z'), week=dict(used=50, resets='2026-07-10T07:50:32Z')))
        rows = [{'model_group': 'Gemini models', 'limit': 'Weekly limit', 'remaining': '80%', 'resets_at': '2026-07-10T07:50:32Z'}, {'model_group': 'Gemini models', 'limit': 'Five-hour limit', 'remaining': '25%', 'resets_at': 'in 2 h'}]; self.assertEqual(AG.left(rows), dict(week=dict(used=20, resets='2026-07-10T07:50:32Z'), five=dict(used=75, resets=None)))
        for x in ({}, [], {'plan': 'pro'}, {'credits': {'remaining_amount': 900}}): self.assertIsNone(AG.left(x))
    def test_all_three_read_the_same(self):
        self.assertEqual(E.sync(check=True), [], 'run: python3 studio/engines.py sync'); W = E.copies(); n = len(list((E.TOP/'.claude/agents').glob('*.md')))
        for k in ('.codex/agents/', '.agents/agents/'): self.assertEqual(sum(x.startswith(k) for x in W), n)
        for p, t in W.items():
            if p.endswith('.toml'): d = tomllib.loads(t); self.assertTrue(d['name'] and d['description'] and len(d['developer_instructions']) > 200)
    def test_who_is_chosen(self):
        with mock.patch.dict(E.os.environ, NIGHTSPOOL_ENGINE='codex'): self.assertEqual(E.chosen().id, 'codex')
        with mock.patch.dict(E.os.environ, NIGHTSPOOL_ENGINE='nobody'), self.assertRaises(SystemExit): E.chosen()


if __name__ == '__main__': unittest.main()
