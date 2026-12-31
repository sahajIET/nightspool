"""Run: python3 -m unittest discover studio/tests   (works on a throwaway copy, never on the real reels)"""
import datetime as dt, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
TOOL = pathlib.Path(__file__).parent.parent/'studio.py'
PLAN = {'question': 'Why tea?', 'answer': 'Because.', 'steps': ['a', 'b', 'c'], 'surprise': 'x', 'send_to': 'a friend', 'cut': ['y']}
SCRIPT = {'title': 'T', 'plan': PLAN, 'segments': [{'id': 1, 'text': 'Hello there.'}, {'id': 2, 'text': 'Follow for more, and hear the next one.'}]}

VISION = {**{k: 'one two three four five' for k in ('world', 'camera', 'thread', 'light', 'sound')}, 'way': 'place', 'shots': [{'lines': [1 if i < 3 else 2], 'kind': 'world', 'real': 'photo: a kettle', 'seen': 'a kettle opens up like a flower', 'move': f'turns {i} times', 'shows': 'how the leaves unfold'} for i in range(6)]}

class Studio(unittest.TestCase):
    def setUp(s):
        s.d = tempfile.TemporaryDirectory(); s.r = pathlib.Path(s.d.name); [(s.r/x).mkdir() for x in ('brain', 'reels', 'outputs')]; s.look()
    def look(s, **k): (s.r/'brain/style.json').write_text(json.dumps(dict(dict(name='Real pictures', maker='scene', pictures='real photos', movement='one camera', ground='dark', type='heavy', colours='one colour', never='cartoon looks', ways={w: 'one way to build a film here' for w in ('place', 'wall', 'record', 'night', 'word')}, real=.85, plain=.34, plain_in=dict(word=.5), shows=6), **k)))
    def tearDown(s): s.d.cleanup()
    def go(s, *a):
        p = subprocess.run([sys.executable, str(TOOL), *map(str, a)], capture_output=True, text=True, env={**os.environ, 'NIGHTSPOOL_ROOT': str(s.r)}); return p.returncode, p.stdout+p.stderr
    def ok(s, *a): c, o = s.go(*a); s.assertEqual(c, 0, o); return o
    def no(s, *a): c, o = s.go(*a); s.assertNotEqual(c, 0, 'should have been refused: '+o); return o
    def verdict(s, reel, name, v): d = s.r/'reels'/reel/'checks'; d.mkdir(exist_ok=True); (d/f'{name}.md').write_text(f'VERDICT: {v}\nwhy')
    def script(s, reel, txt=None): j = json.loads(json.dumps(SCRIPT)); j['segments'][0]['text'] = txt or j['segments'][0]['text']; (s.r/'reels'/reel/'script.json').write_text(json.dumps(j))
    def vision(s, reel, **k): (s.r/'reels'/reel/'vision.json').write_text(json.dumps({**VISION, **k}))
    def files(s, reel, mb=1, caption='A caption.'):
        o = s.r/'outputs'/reel; o.mkdir(exist_ok=True); (o/f'{reel}.mp4').write_bytes(b'x'*int(mb*1e6)); [(o/f'{reel}_{n}').write_text('x') for n in ('cover.jpg', 'cover_b.jpg', 'cover_c.jpg', 'youtube.txt', 'credits.md')]; (o/f'{reel}_caption.txt').write_text(caption)
        w = s.r/'reels'/reel/'work'; w.mkdir(exist_ok=True); (w/'gate.json').write_text(json.dumps([{'check': 'Length', 'ok': True}]))
    def finished(s, reel='01-tea', **k):
        s.ok('new', 'tea', 'Why tea', '--date', '2026-12-31'); s.script(reel); s.ok('look', reel, 'Oswald', 'red', 'a kettle')
        for x in ('research', 'script'): s.ok('step', reel, x)
        for x in ('facts', 'viewer'): s.verdict(reel, x, 'PASS'); s.ok('step', reel, x)
        s.vision(reel); s.verdict(reel, 'vision', 'PASS'); s.ok('step', reel, 'vision'); s.files(reel, **k); s.verdict(reel, 'stills', 'PASS')
        for x in ('footage', 'voice', 'picture', 'gate', 'package'): s.ok('step', reel, x)
        s.verdict(reel, 'final', 'PASS'); s.ok('step', reel, 'final'); return reel

    def test_new_takes_next_number(s):
        (s.r/'reels/06-map').mkdir(); s.assertIn('07-tea', s.ok('new', 'tea', 'Why tea')); s.assertTrue((s.r/'reels/07-tea/checks').is_dir())
    def test_voice_waits_for_facts_and_viewer(s):
        s.ok('new', 'tea', 'Why tea'); s.script('01-tea'); s.ok('step', '01-tea', 'research'); s.ok('step', '01-tea', 'script'); s.assertIn('facts', s.no('step', '01-tea', 'voice'))
    def test_script_needs_a_plan_with_something_cut(s):
        s.ok('new', 'tea', 'Why tea'); s.ok('step', '01-tea', 'research'); s.no('step', '01-tea', 'script'); p = s.r/'reels/01-tea/script.json'
        for k, v in (('cut', []), ('steps', ['a', 'b', 'c', 'd', 'e']), ('question', '')): p.write_text(json.dumps({**SCRIPT, 'plan': {**PLAN, k: v}})); s.assertIn(k, s.no('step', '01-tea', 'script'))
    def test_viewer_text_is_written_by_the_tool(s):
        s.ok('new', 'tea', 'Why tea'); s.script('01-tea'); s.ok('step', '01-tea', 'research'); s.ok('step', '01-tea', 'script'); s.assertEqual((s.r/'reels/01-tea/checks/script.txt').read_text(), 'Hello there.\nFollow for more, and hear the next one.\n')
    def test_check_needs_a_pass_verdict(s):
        s.ok('new', 'tea', 'Why tea'); s.script('01-tea'); s.ok('step', '01-tea', 'research'); s.ok('step', '01-tea', 'script'); s.no('step', '01-tea', 'facts'); s.verdict('01-tea', 'facts', 'FIX'); s.assertIn('FIX', s.no('step', '01-tea', 'facts'))
    def test_finished_reel_is_ready(s): s.assertIn('READY', s.ok('ready', s.finished()))
    def test_script_changed_after_check(s): r = s.finished(); s.script(r, 'Something else.'); s.assertIn('script changed', s.no('ready', r))
    def test_only_caption_layout_changed_is_fine(s):
        r = s.finished(); p = s.r/'reels'/r/'script.json'; j = json.loads(p.read_text()); j['segments'][0]['gap'] = .7; p.write_text(json.dumps(j)); s.ok('ready', r)
    def gate(s, r, *bad): (s.r/'reels'/r/'work/gate.json').write_text(json.dumps([{'check': b, 'ok': False} for b in bad]+[{'check': f'c{i}', 'ok': True} for i in range(27-len(bad))]))
    def test_one_small_miss_of_27_is_fine(s): r = s.finished(); s.gate(r, 'Longest shot'); s.ok('ready', r); s.gate(r, 'Longest shot', 'Average shot'); s.no('ready', r)
    def test_a_stopper_always_holds(s): r = s.finished(); s.gate(r, 'Voice over background'); s.assertIn('Voice over background', s.no('ready', r))
    def test_owner_accepts_small_points(s):
        r = s.finished(); s.verdict(r, 'final', 'FIX'); s.no('ready', r); s.no('accept', r); s.ok('accept', r, 'no rework needed'); s.ok('ready', r); s.no('canpost', r); (s.r/f'outputs/{r}/{r}.mp4').write_bytes(b'new'); s.no('ready', r)
    def test_owner_cannot_wave_through_a_wrong_fact(s): r = s.finished(); s.verdict(r, 'facts', 'FIX'); s.no('accept', r, 'fine')
    def test_stills_before_the_full_film(s): r = s.finished(); s.verdict(r, 'stills', 'FIX'); s.assertIn('stills', s.no('step', r, 'picture'))
    def test_liked_style_may_come_back(s): s.finished(); s.ok('new', 'cup', 'Why cups'); s.no('look', '02-cup', 'Oswald', 'red', 'a kettle'); s.ok('like', '01-tea'); s.ok('look', '02-cup', 'Oswald', 'red', 'a kettle')
    def test_script_problems_show_before_the_voice(s): s.ok('new', 'tea', 'Why tea'); s.ok('step', '01-tea', 'research'); s.script('01-tea', 'word '*170); s.assertIn('words', s.no('step', '01-tea', 'script'))
    def test_a_plain_film_is_refused_before_it_is_made(s):
        s.ok('new', 'tea', 'Why tea'); s.script('01-tea'); [s.ok('step', '01-tea', x) for x in ('research', 'script')]; s.assertIn('vision.json', s.no('step', '01-tea', 'vision')); s.verdict('01-tea', 'vision', 'PASS'); q = VISION['shots']
        s.vision('01-tea', shots=[{**x, 'kind': 'clip'} for x in q]); o = s.no('step', '01-tea', 'vision'); s.assertIn('only plays', o); s.assertIn('fewer than 6', o)
        s.vision('01-tea', shots=[{**x, 'move': 'slow zoom'} for x in q]); s.assertIn('same move', s.no('step', '01-tea', 'vision')); s.vision('01-tea', shots=q[:3]); s.assertIn('line 2', s.no('step', '01-tea', 'vision')); s.vision('01-tea', world='a room'); s.assertIn('world', s.no('step', '01-tea', 'vision')); s.vision('01-tea'); s.ok('step', '01-tea', 'vision')
    def test_a_plain_film_never_reaches_the_owner(s): r = s.finished(); s.gate(r, 'Built, not played'); s.assertIn('Built, not played', s.no('ready', r))
    def test_reels_from_before_need_no_vision(s): r = s.finished(); p = s.r/'brain/reels.json'; j = json.loads(p.read_text()); j[r]['steps'].pop('vision'); p.write_text(json.dumps(j)); s.no('ready', r); j[r]['started'] = '2026-12-26T18:00'; p.write_text(json.dumps(j)); s.ok('ready', r)
    def test_too_big(s): r = s.finished(mb=49.6); s.assertIn('the limit is 49 MB', s.no('ready', r))
    def test_inside_the_range_is_fine(s): s.assertIn('READY', s.ok('ready', s.finished(mb=48.7)))
    def test_tool_names_never_leak(s): r = s.finished(caption='Made with Claude Code'); s.assertIn('claude', s.no('ready', r).lower())
    def test_ordinary_words_are_not_tool_names(s): s.ok('ready', s.finished(caption='He said it again on air. The claudette fair.'))
    def test_same_look_as_recent_reel(s):
        s.finished(); s.ok('new', 'cup', 'Why cups'); s.assertIn('01-tea', s.no('look', '02-cup', 'Oswald', 'blue', 'a cup'))
    def test_house_style_may_come_every_day(s):        # liked once, then again and again, also after a reel nobody has judged yet
        s.finished(); s.ok('like', '01-tea'); s.ok('new', 'cup', 'Why cups'); s.ok('look', '02-cup', 'Oswald', 'red', 'a kettle'); s.ok('new', 'pen', 'Why pens'); s.ok('look', '03-pen', 'Oswald', 'red', 'a kettle')
    def test_a_new_kind_of_animation_is_refused(s):      # reel 9, 28 Dec 2026
        s.ok('new', 'sea', 'Why sea'); s.script('01-sea'); [s.ok('step', '01-sea', x) for x in ('research', 'script')]; s.verdict('01-sea', 'vision', 'PASS'); q = VISION['shots']; go = lambda **k: (s.vision('01-sea', **k), s.no('step', '01-sea', 'vision'))[1]
        s.assertIn('ways of this channel', go(way='ocean')); s.assertIn('ways of this channel', go(way=None)); s.assertIn('no real photo', go(shots=[{**x, 'real': ''} for x in q])); s.assertIn('no real photo', go(shots=[{**x, 'real': '' if i > 3 else x['real']} for i, x in enumerate(q)]))
        s.vision('01-sea'); s.ok('step', '01-sea', 'vision')
    def test_another_channel_needs_no_real_pictures(s):      # 31 Dec 2026: every channel has its own cinematography
        s.ok('new', 'sea', 'Why sea'); s.script('01-sea'); [s.ok('step', '01-sea', x) for x in ('research', 'script')]; s.verdict('01-sea', 'vision', 'PASS'); paper = [{**x, 'real': ''} for x in VISION['shots']]
        s.look(real=0, ways=dict(fold='a map folds itself into the thing we talk about')); s.vision('01-sea', way='fold', shots=paper); s.ok('step', '01-sea', 'vision'); s.vision('01-sea', way='place', shots=paper); s.assertIn('ways of this channel', s.no('step', '01-sea', 'vision'))
    def test_no_posting_without_owner(s): r = s.finished(); s.assertIn('NO', s.no('canpost', r))
    def test_owner_yes_lets_it_post(s): r = s.finished(); s.no('approve', r, 'yes'); s.ok('approve', r, 'yes', 'yes post it'); s.assertIn('YES', s.ok('canpost', r))
    def test_owner_yes_is_for_that_file_only(s): r = s.finished(); s.ok('approve', r, 'yes', 'yes'); (s.r/f'outputs/{r}/{r}.mp4').write_bytes(b'new'); s.assertIn('changed', s.no('canpost', r))
    def test_change_or_skip_is_not_yes(s): r = s.finished(); s.ok('approve', r, 'change', 'louder please'); s.no('canpost', r)
    def test_unfinished_cannot_be_approved(s): s.ok('new', 'tea', 'Why tea'); s.no('approve', '01-tea', 'yes', 'yes')
    def test_posted_and_numbers(s):
        r = s.finished(); s.no('posted', r, 'instagram', 'https://x'); s.ok('approve', r, 'yes', 'ok'); s.ok('posted', r, 'instagram', 'https://x', '--at', '2026-12-31T09:00')
        s.ok('numbers', r, 'instagram', 'views=100', 'watch=30.5', 'sends=4', '--at', '2027-01-01T09:00'); o = s.ok('numbers'); s.assertIn('24 h', o); s.assertIn('early', o)
        s.ok('numbers', r, 'instagram', 'views=300', '--at', '2027-01-03T10:00'); s.assertIn('73 h', s.ok('numbers'))
    def test_topics(s):
        s.ok('topic', 'add', 'Why we fold napkins', '--score', '81', '--why', 'New Year'); s.assertIn('fold', s.ok('topic', 'list')); s.no('topic', 'add', 'why we fold napkins'); s.ok('topic', 'use', 'Why we fold napkins'); s.assertNotIn('fold', s.ok('topic', 'list'))
    def heavy(s, r, day):                               # a reel that was finished `day` days ago, with heavy working files
        d = s.r/'reels'/r; (d/'footage.md').write_text('| 1 | tea | https://mixkit.co/x |'); (d/'scene.py').write_text('x'); X = [d/'assets/source/a.mp4', d/'assets/clips/a/0.jpg', d/'audio/takes/1.wav', d/'work/part00.mp4', d/'work/look/try.mp4']
        [(x.parent.mkdir(parents=True, exist_ok=True), x.write_bytes(b'x'*2_000_000)) for x in X]; (d/'work/fix.py').write_text('x'); s.change(r, lambda q: q['steps']['final'].update(at=(dt.datetime.now()-dt.timedelta(days=day)).isoformat(timespec='minutes'))); return X
    def change(s, r, f): p = s.r/'brain/reels.json'; J = json.loads(p.read_text()); f(J[r]); p.write_text(json.dumps(J))
    def website(s, r): s.change(r, lambda q: q['approved'].update(slot='2026-12-31T03:30:00+00:00'))      # what cloud.py pull writes after a tap
    def test_clean_removes_old_working_files_and_keeps_the_reel(s):
        r = s.finished(); X = s.heavy(r, 2); s.ok('approve', r, 'yes', 'ok'); s.website(r); s.assertIn(r, s.ok('clean')); s.assertTrue(all(x.exists() for x in X)); o = s.ok('clean', '--yes'); s.assertIn('10 MB', o); s.assertFalse(any(x.exists() for x in X))
        for k in (f'reels/{r}/scene.py', f'reels/{r}/script.json', f'reels/{r}/footage.md', f'reels/{r}/work/gate.json', f'reels/{r}/work/fix.py', f'outputs/{r}/{r}.mp4', f'outputs/{r}/{r}_caption.txt'): s.assertTrue((s.r/k).exists(), k)
        s.ok('canpost', r); s.assertIn('nothing', s.ok('clean', '--yes'))
    def test_clean_keeps_today_and_yesterday(s):
        r = s.finished(); s.ok('approve', r, 'yes', 'ok'); s.website(r)
        for day in (0, 1): X = s.heavy(r, day); s.ok('clean', '--yes'); s.assertTrue(all(x.exists() for x in X), day); s.no('clean', r, '--yes')
    def test_clean_keeps_what_may_still_change(s):
        r = s.finished(); X = s.heavy(r, 9); there = lambda: all(x.exists() for x in X); s.ok('clean', '--yes'); s.assertTrue(there(), 'no answer yet'); s.ok('approve', r, 'change', 'louder'); s.website(r); s.ok('clean', '--yes'); s.assertTrue(there(), 'a change is wanted')
        s.ok('approve', r, 'yes', 'ok'); s.ok('clean', '--yes'); s.assertTrue(there(), 'not on the website'); s.website(r); (s.r/f'reels/{r}/footage.md').write_text('none'); s.ok('clean', '--yes'); s.assertTrue(there(), 'nobody knows where the footage came from')
        (s.r/f'reels/{r}/footage.md').write_text('https://a.b'); (s.r/f'outputs/{r}/{r}.mp4').write_bytes(b'other'); s.ok('clean', '--yes'); s.assertTrue(there(), 'the film on this Mac is another one')
    def test_clean_never_leaves_the_reel_folder(s):
        r = s.finished(); s.heavy(r, 5); s.ok('approve', r, 'yes', 'ok'); s.website(r); out = s.r/'mine'; out.mkdir(); (out/'big.mp4').write_bytes(b'x'*2_000_000); d = s.r/'reels'/r; (d/'work/link').symlink_to(out); shutil.rmtree(d/'assets/source'); (d/'assets/source').symlink_to(out)
        s.ok('clean', '--yes'); s.assertTrue((out/'big.mp4').exists())
    def test_status_runs_on_empty(s): s.ok('status')
if __name__ == '__main__': unittest.main()
