#!/usr/bin/env python3
"""bring.py : for reels you have made yourself. The studio does the rest: calendar, your yes, posting on both apps, first comment, replies, numbers, learning.
  bring.py FILM.mp4 [--title ".."] [--caption FILE.txt] [--youtube FILE.txt] [--cover PICTURE.jpg] [--on YYYY-MM-DD]     one film
  bring.py inbox          everything that lies in own/inbox (the heartbeat of the Mac does this every 5 minutes, if the folder is there)
The easy way: drop the film into own/inbox. Files with the same name belong to it: dogs.mp4, dogs.txt (caption), dogs.jpg (cover), dogs.youtube.txt. What is missing can be written on the website before it goes out. Your file stays as it is, in own/inbox/done."""
import json, pathlib, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import adopt as A, config as C, fit, studio as S
BOX = C.ROOT/'own/inbox'


def film(p, out):
    """Upright, 1080 x 1920, 30 pictures a second, with sound, small enough. A film that is right already is not pressed again."""
    i = A.probe(p) or sys.exit(f'NO  {p.name} is no film I can read')
    if i['h'] <= i['w']: sys.exit(f'NO  {p.name} is not upright ({i["w"]} x {i["h"]}). Reels and Shorts need 9:16')
    if not 3 <= i['sec'] <= 180: sys.exit(f'NO  {p.name} is {i["sec"]:.0f} seconds long. YouTube Shorts take up to 180')
    v = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_name,pix_fmt,width,height,avg_frame_rate', '-of', 'json', str(p)], capture_output=True, text=True).stdout)['streams'][0]; a, b = map(int, v['avg_frame_rate'].split('/')); same = v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p' and (v['width'], v['height']) == (1080, 1920) and b and 23 <= a/b <= 60
    with tempfile.TemporaryDirectory() as t:
        pic, snd = pathlib.Path(t)/'v.mp4', pathlib.Path(t)/'a.wav'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(p), '-an', *(['-c:v', 'copy'] if same else ['-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17']), str(pic)], check=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', *(['-i', str(p), '-vn'] if i['sound'] else ['-f', 'lavfi', '-i', f'anullsrc=r=48000:cl=stereo:d={i["sec"]}']), '-ar', '48000', '-ac', '2', str(snd)], check=True); fit.fit(pic, snd, out)
    return i['sec']
def texts(n, title, caption, youtube):
    o = S.OUT/n; (o/f'{n}_caption.txt').write_text((caption or title).strip()+'\n')
    (o/f'{n}_youtube.txt').write_text((youtube.strip()+'\n') if youtube and 'TITLE' in youtube else f'TITLE (paste when uploading)\n{title[:95]}\n\nSPARE TITLE (if the first one does badly)\n{title[:95]}\n\nDESCRIPTION\n{(youtube or caption or title).strip()}\n\nFIRST COMMENT\nWhat do you think?\n'); (o/f'{n}_credits.md').write_text('# Credits\n\nThis film was made and brought by the owner of the channel, who holds the rights for its pictures, music and voice.\n')


def bring(p, title='', caption=None, youtube=None, cover=None, on=None):
    p = pathlib.Path(p).expanduser().resolve(); p.is_file() or sys.exit(f'NO  no such file: {p}'); beside = lambda e: next((q for q in (p.with_suffix(e), p.with_name(p.stem+e)) if q.is_file() and q != p), None); title = title or A.name(p) or p.stem
    read = lambda f: pathlib.Path(f).expanduser().read_text(errors='replace') if f else None; caption, youtube = read(caption or beside('.txt') or beside('.md')), read(youtube or beside('.youtube.txt')); cover = cover or beside('.jpg') or beside('.png') or beside('.jpeg')
    R = S.load('reels'); slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:28].strip('-') or 'reel'; k = max([int(x[:2]) for x in R if re.match(r'\d\d-', x)]+[int(q.name[:2]) for q in S.REELS.glob('[0-9][0-9]-*')]+[0])+1; n = f'{k:02d}-{slug}'; o = S.OUT/n; o.mkdir(parents=True, exist_ok=True); (S.REELS/n).mkdir(parents=True, exist_ok=True)
    try: sec = film(p, o/f'{n}.mp4')
    except BaseException: shutil.rmtree(o, ignore_errors=True); shutil.rmtree(S.REELS/n, ignore_errors=True); raise
    for i, x in enumerate(('', '_b', '_c')):
        c = o/f'{n}_cover{x}.jpg'; src = ['-i', str(cover)] if cover and i == 0 else ['-ss', f'{sec*(.02, .4, .75)[i]:.2f}', '-i', str(o/f'{n}.mp4')]; subprocess.run(['ffmpeg', '-y', '-v', 'error', *src, '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920', '-frames:v', '1', '-q:v', '2', str(c)], check=True)
    texts(n, title, caption, youtube); first = (caption or '').strip().splitlines(); R[n] = dict(title=title[:140], date=on, started=S.now(), steps={}, look=None, approved=None, posted={}, numbers=[], brought=dict(at=S.now(), file=p.name, sec=sec, first=first[0][:140] if first else '')); S.save('reels', R); print(f"{n}: {sec:.0f} s, {(o/f'{n}.mp4').stat().st_size/1e6:.0f} MB{'' if caption else '. No caption yet, please write it on the website'}"); return n


def inbox(push):
    import fcntl
    done = BOX/'done'; out = []
    if not BOX.is_dir(): return out
    lock = open(BOX/'.busy', 'w')
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)      # a big film can take longer than five minutes: never the same one twice
    except OSError: return out
    for p in sorted(BOX.glob('*')):
        if p.suffix.lower() not in A.VIDEO or p.is_symlink() or time.time()-p.stat().st_mtime < 60: continue      # younger than a minute: it may still be copied
        why = BOX/f'{p.stem}.why.txt'
        if why.exists() and why.stat().st_mtime > p.stat().st_mtime: continue
        try: n = bring(p); push(n)
        except SystemExit as e: why.write_text(f'{e}\nRepair the film and drop it in again, or delete this note to try once more.\n'); print(e); continue
        done.mkdir(exist_ok=True); [shutil.move(str(q), str(done/q.name)) for q in BOX.glob('*') if q.is_file() and (q.stem == p.stem or q.name == p.stem+'.youtube.txt')]; out.append(n)
    return out
def up(n): r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('cloud.py')), 'push', n, *(['--on', S.load('reels')[n]['date']] if S.load('reels')[n]['date'] else []), '--note', 'You brought this film.' if (S.OUT/n/f'{n}_caption.txt').read_text().strip() != S.load('reels')[n]['title'] else 'You brought this film. Please write its caption before you say yes.']); r.returncode and sys.exit(f'NO  {n} is ready, but could not be uploaded. Try: python3 studio/cloud.py push {n}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == 'inbox': print('\n'.join(f'{n}: on the website' for n in inbox(up)) or 'nothing new in own/inbox')
    else: K = {k: S.opt(a, '--'+k) for k in ('title', 'caption', 'youtube', 'cover', 'on')}; up(bring(a[0], K['title'] or '', K['caption'], K['youtube'], K['cover'], K['on']))
