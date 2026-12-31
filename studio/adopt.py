#!/usr/bin/env python3
"""adopt.py : for a channel that exists already. Takes over what its owner has: rules, style guide, fonts, colours, skills, templates, pictures, voice samples, finished reels and their topics.
  adopt.py look FOLDER...      only looks, changes nothing: what is there and what it would become
  adopt.py take FOLDER...      copies it into this channel and measures the finished reels. The originals are never touched, keys and passwords are never copied
Everything goes into the folder own/ of the channel: rules/ fonts/ skills/ pictures/ code/ and found.json, found.md with what the reels have in common. Then the skill take-over-channel turns it into the look and the rules of the channel, together with the owner."""
import collections, json, os, pathlib, re, shlex, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C, studio as S
OWN = C.ROOT/'own'; VIDEO, PIC, FONT, SOUND, TEXT = ('.mp4', '.mov', '.m4v', '.webm'), ('.png', '.jpg', '.jpeg', '.webp', '.svg'), ('.ttf', '.otf', '.woff2'), ('.m4a', '.wav', '.mp3', '.aac', '.flac'), ('.md', '.txt', '.rtf', '.pdf', '.docx', '.html')
SKIP = {'node_modules', '.git', '.venv', 'venv', '__pycache__', 'dist', 'build', '.next', '.cache', 'Library', '.Trash', '.envs'}; SECRET = re.compile(r'(^\.env|\.pem$|\.key$|\.p12$|id_rsa|id_ed25519|secret|credential|password|token|client_\w*\.json$|cookies)', re.I)
PROJECT = {'.aep': 'After Effects', '.prproj': 'Premiere', '.drp': 'DaVinci Resolve', '.fcpxml': 'Final Cut', '.blend': 'Blender', '.psd': 'Photoshop', '.ai': 'Illustrator', '.fig': 'Figma', '.capcut': 'CapCut'}
RULE = re.compile(r'(style|brand|guide|rule|tone|voice|identity|do.?s.?and.?don|checklist|template|prompt|claude|agents|gemini|cursorrules|readme|format|script)', re.I)


def walk(roots):
    n = 0
    for r in roots:
        for d, D, F in os.walk(r):
            D[:] = [x for x in D if x not in SKIP and not x.endswith(('.app', '.photoslibrary')) and (not x.startswith('.') or x in ('.claude', '.agents', '.codex', '.cursor'))]
            for f in F:
                n += 1
                if n > 40000: sys.exit('NO  that is more than 40,000 files. Please give me only the folder of the channel, not the whole disk')
                p = pathlib.Path(d)/f
                if not p.is_symlink() and p.name != '.DS_Store': yield pathlib.Path(r), p


def look(roots):
    """What lies there, by what it is good for. Nothing is opened except small texts."""
    F = collections.defaultdict(list); skill = set()
    for r, p in walk(roots):
        e, size = p.suffix.lower(), p.stat().st_size
        if SECRET.search(p.name): F['left out: may hold a key'].append(p); continue
        if p.name == 'SKILL.md': skill.add(p.parent); F['skills'].append(p.parent); continue
        if p.parent.name == 'agents' and e in ('.md', '.toml'): F['agents'].append(p); continue
        if e in PROJECT: F['projects'].append(p)
        elif p.name == 'package.json' and size < 2e5:
            t = p.read_text(errors='ignore'); k = 'Remotion' if '"remotion"' in t else 'HyperFrames' if 'hyperframes' in t else 'three.js' if '"three"' in t else 'GSAP' if '"gsap"' in t else ''; k and F['templates'].append((p.parent, k))
        elif e == '.py' and size < 4e5 and re.search(r'from manim|import manim|import bpy|import skia|moviepy', p.read_text(errors='ignore')): F['templates'].append((p.parent, 'Python'))
        elif e in FONT: F['fonts'].append(p)
        elif e in VIDEO and size > 2e5: F['videos'].append(p)
        elif e in SOUND and re.search(r'(voice|vo[-_ ]|narrat|sample|record|speak)', str(p.relative_to(r)), re.I): F['voice'].append(p)
        elif e in PIC and re.search(r'(logo|intro|outro|overlay|frame|watermark|brand|icon|texture|background|end.?card|avatar)', str(p.relative_to(r)), re.I) and size < 3e7: F['pictures'].append(p)
        elif e in TEXT and size < 2e6 and RULE.search(p.name): F['rules'].append(p)
        elif e in ('.css', '.scss', '.json', '.ts', '.js') and size < 2e5 and re.search(r'(theme|token|color|colour|palette|style|brand)', p.name, re.I): F['colours'].append(p)
    F['rules'] = [p for p in F['rules'] if not any(s in p.parents for s in skill)]; F['templates'] = list({str(d): (d, k) for d, k in F['templates'] if not any(s == d or s in d.parents for s in skill)}.values()); return F


# ---------------------------------------------------------------- what the finished reels have in common, measured and not guessed
def probe(p):
    try: d = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(p)], capture_output=True, text=True, timeout=30).stdout); v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    except (ValueError, KeyError, StopIteration, subprocess.TimeoutExpired): return None
    w, h = int(v['width']), int(v['height']); turn = abs(int(next((x.get('rotation', 0) for x in v.get('side_data_list', []) if 'rotation' in x), 0))); w, h = (h, w) if turn in (90, 270) else (w, h); return dict(w=w, h=h, sec=round(float(d['format'].get('duration') or 0), 1), sound=any(s['codec_type'] == 'audio' for s in d['streams']))
def measure(p, sec):
    """Cuts, light, colours and loudness of one reel. One picture a second is enough."""
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(p), '-vf', "scale=160:-2,select='gt(scene,0.32)',metadata=print:file=-", '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, timeout=240); cuts = [round(float(x), 1) for x in re.findall(r'pts_time:([\d.]+)', e.stdout)]; I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e.stderr)
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-vf', 'fps=1,scale=18:32', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, timeout=240).stdout; q = [tuple(b[i:i+3]) for i in range(0, len(b)-2, 3)]; count = collections.Counter(tuple(min(255, (c+16)//32*32) for c in x) for x in q); light = sum(.213*r+.715*g+.072*b_ for r, g, b_ in q)/max(1, len(q))/255; sat = sum((max(x)-min(x))/(max(x) or 1) for x in q)/max(1, len(q)); top = []
    for c, n in count.most_common(60):
        if all(sum(abs(a-b_) for a, b_ in zip(c, t)) > 96 for t, _ in top): top.append((c, n))
        if len(top) == 5: break
    return dict(cuts=cuts, shot=round(sec/(len(cuts)+1), 1), loud=float(I[-1]) if I and float(I[-1]) > -69 else None, light=round(light, 2), colour=round(sat, 2), palette=['#%02x%02x%02x' % c for c, _ in top])
def sheet(p, out, sec): n = min(60, max(4, round(sec))); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(p), '-vf', f'fps={n/max(1, sec):.4f},scale=216:-2,tile=10x{-(-n//10)}', '-frames:v', '1', str(out)], timeout=240)


def common(M):
    """The habits of the channel, from the numbers of its reels: the middle of all of them, and the range nearly all lie in."""
    if not M: return {}
    s = sorted(m['sec'] for m in M); mid = lambda k: (lambda v: round(sorted(v)[len(v)//2], 2) if v else None)([m[k] for m in M if m.get(k) is not None]); cut = lambda q: s[min(len(s)-1, max(0, round(q*(len(s)-1))))]; C_ = collections.Counter(c for m in M for c in m['palette'])
    return dict(reels=len(M), length=[max(3, int(cut(.05)*.9)), int(cut(.95)*1.1)+1], usual_length=mid('sec'), shot=mid('shot'), loud=mid('loud'), light=mid('light'), colour=mid('colour'), palette=[c for c, _ in C_.most_common(6)], ground='light' if (mid('light') or 0) > .55 else 'dark' if (mid('light') or 0) < .32 else 'medium', sound=sum(m['sound'] for m in M))
name = lambda p: re.sub(r'\s+', ' ', re.sub(r'(final|export|render|copy|v\d+|\(\d+\)|1080p?|4k|reel|short|\d{4}-\d\d-\d\d|\d{6,})', ' ', p.stem.replace('_', ' ').replace('-', ' '), flags=re.I)).strip(' .').capitalize()


def report(F, V):
    L = []; add = lambda t, X, f=lambda p: p.name, n=8: X and L.append(f'{len(X):>4} {t}: '+', '.join(f(x) for x in X[:n])+(' ...' if len(X) > n else ''))
    add('rules and guides', F['rules']); add('skills', F['skills']); add('agents', F['agents']); add('fonts', F['fonts'], lambda p: p.stem); add('files with colours', F['colours']); add('pictures of the brand', F['pictures']); add('templates', F['templates'], lambda x: f'{x[1]} in {x[0].name}'); add('project files', F['projects'], lambda p: f'{p.name} ({PROJECT[p.suffix.lower()]})'); add('voice samples', F['voice']); add('finished reels, upright', V, lambda x: x[0].name); add('left out, they may hold a key', F['left out: may hold a key'])
    return L or ['nothing that belongs to a channel']


def take(roots, F, V):
    for d in ('rules', 'fonts', 'skills', 'pictures', 'code', 'agents'): (OWN/d).mkdir(parents=True, exist_ok=True)
    def put(p, d):                                   # two files with the same name both stay
        q = d/p.name; k = 2
        while q.exists() and q.read_bytes() != p.read_bytes(): q = d/f'{p.stem}-{k}{p.suffix}'; k += 1
        shutil.copyfile(p, q); return q
    for k, d in (('rules', 'rules'), ('colours', 'rules'), ('fonts', 'fonts'), ('pictures', 'pictures'), ('agents', 'agents')): [put(p, OWN/d) for p in F[k][:300]]
    drop = lambda d, N: [n for n in N if n in SKIP or SECRET.search(n) or (pathlib.Path(d)/n).is_symlink() or (pathlib.Path(d)/n).is_file() and (pathlib.Path(d)/n).stat().st_size > 6e7]
    for s in F['skills']: shutil.copytree(s, OWN/'skills'/s.name, dirs_exist_ok=True, ignore=drop)
    code = lambda d, N: set(drop(d, N)) | {n for n in N if pathlib.Path(n).suffix.lower() in VIDEO or n.lower() in ('out', 'exports', 'renders', 'output')}
    for d, k in F['templates'][:12]: shutil.copytree(d, OWN/'code'/d.name, dirs_exist_ok=True, ignore=code)
    if F['voice']: (C.ROOT/'voice/recordings').mkdir(parents=True, exist_ok=True); [put(p, C.ROOT/'voice/recordings') for p in F['voice'][:12]]
    M, B = [], C.ROOT/'brain'; (B/'level').mkdir(parents=True, exist_ok=True); new = sorted(V, key=lambda x: -x[0].stat().st_mtime)[:12]
    for p, i in new:
        try: M.append(dict(i, name=p.stem, **measure(p, i['sec']))); sheet(p, B/'level'/f"own-{re.sub(r'[^a-z0-9]+', '-', p.stem.lower()).strip('-')[:50] or 'reel'}.jpg", i['sec']); print(f"  measured {p.name}: {i['sec']} s, a cut every {M[-1]['shot']} s")
        except (subprocess.TimeoutExpired, OSError) as e: print(f'  {p.name} could not be measured: {type(e).__name__}')
    K = common(M); T = S.load('topics') or {}; T.setdefault('topics', []); have = {t['text'].lower() for t in T['topics']}; old = [t for t in dict.fromkeys(name(p) for p, _ in V) if len(t.split()) >= 2 and t.lower() not in have]
    T['topics'] += [dict(text=t, score=None, why='made before the studio', state='used', added=S.now()) for t in old[:400]]; S.save('topics', T)
    (OWN/'found.json').write_text(json.dumps(dict(at=S.now(), folders=[str(r) for r in roots], common=K, reels=M, templates=[[str(d), k] for d, k in F['templates']], projects=[str(p) for p in F['projects'][:60]]), indent=1, ensure_ascii=False))
    (OWN/'found.md').write_text('\n'.join(['# What this channel brought along', '', *[f'- {l.strip()}' for l in report(F, V)], '', '## What its reels have in common (measured)', '', *([f"- {K['reels']} reels measured, usually {K['usual_length']} s long, nearly all between {K['length'][0]} and {K['length'][1]} s", f"- a new picture about every {K['shot']} s", f"- {K['ground']} pictures (light {K['light']} of 1), strength of colour {K['colour']} of 1, often {', '.join(K['palette'])}", f"- loudness {K['loud']} LUFS, sound in {K['sound']} of {K['reels']}", '- one sheet for each of them: `brain/level/own-*.jpg`'] if K else ['- no finished upright reel was found']), '', f'{len(old)} old topics are in the topic list as used, so they are not offered again.', ''])); return K, len(old)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ('look', 'take'): sys.exit(__doc__)
    R = [pathlib.Path(x).expanduser().resolve() for x in a[1:]]; bad = [str(r) for r in R if not r.is_dir()]
    if bad: sys.exit('NO  no such folder: '+', '.join(bad))
    if any(r == pathlib.Path.home() or r in pathlib.Path.home().parents or C.TOP == r or C.TOP in r.parents for r in R): sys.exit('NO  please give me only the folder of the channel, not your home folder, the whole disk or this studio')
    F = look(R); V = [(p, i) for p in F['videos'] if (i := probe(p)) and i['h'] > i['w'] and 5 <= i['sec'] <= 200]; print('\n'.join(report(F, V)))
    if a[0] == 'look': print('\nNothing was changed. To take it over: adopt.py take '+' '.join(map(shlex.quote, a[1:])))
    else: K, n = take(R, F, V); print(f"\nTaken into {OWN}. {len(F['skills'])} skills, {len(F['fonts'])} fonts, {len(F['rules'])} rules and guides, {n} old topics. Next: write to your helper: take over my channel")
