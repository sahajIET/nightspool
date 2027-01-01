#!/usr/bin/env python3
"""cloud.py : carries finished reels up to the website and your answers back down.
  push REEL [--on YYYY-MM-DD] [--note "what to look or listen for"]    only a reel that studio.py calls READY
  push REEL --backup                                                   the owner picked it as a backup: it goes to the Backup tab and needs one tap there
  pull                                                                 your answers from the website into brain/reels.json
  push REEL --for-day YYYY-MM-DD                                       the story belongs to this day (New Year, a festival): the calendar warns before it is moved away
  room                                                                 how many more reels fit into the plan before the night makes no new ones
  free [DATE]                                                          the next two free posting times from that day on: this is when a new reel really goes out
  night [DATE]                                                         when the night for that day starts, closes its choice and ends, how many reels it should make, and with which voice
  nightrun on|off                                                      the switch "Night run" on the website, when the night was switched on or off here on the Mac (night/switch.sh does it)
  topics FILE.json                                                     tonight's topics: [{question, surprise, risk, source, score, tag}], for tomorrow or --on DATE
  chosen DATE                                                          the topics for that day as JSON: yours first, then the ones taken by score
  carry DATE                                                           topics the owner chose for an earlier day that were never made
  saved                                                                topics the owner saved for another day
  forward DATE                                                         chosen from the saved ones and not made yet: stays chosen for this night
  topic ID making|made|offered|dropped                                 moves a topic on
  say KIND "TEXT" [--bad]                                              a line in the studio's diary on the website
  youtube REEL                                                         puts the film on YouTube as PRIVATE; the cloud makes it public at its time, after the yes. push does this by itself once YouTube is connected
  songs                                                                suggests a trending song for every reel that has none yet; does nothing while the switch on the website is off
  replies                                                              suggests a reply to every new comment (every 15 minutes while the Mac is on). What goes out is decided by the owner or their switch
  keys                                                                 carries the YouTube and Instagram keys from this Mac's Keychain into the vault of the cloud
  apps [none | youtube | instagram | youtube instagram]                where the studio posts by itself. Only on the owner's word
  brain [--if-new]                                                     sends what the studio is made of and what it has learned (studio/brainmap.py), and brings back what an admin has stopped on the website
  status                                                               what is up there
  clean                                                                removes films that were posted 2 or more days ago, or skipped 14 or more days ago"""
import datetime as dt, json, os, pathlib, subprocess, sys, tempfile, time
os.environ.setdefault('SSL_CERT_FILE', '/etc/ssl/cert.pem'); import urllib.error, urllib.parse as up, urllib.request as ur
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C, fit, instagram as I, replies as P, songs as G, studio as S, youtube as Y
URL, CH = C.URL, C.ID
def key(): p = subprocess.run(['security', 'find-generic-password', '-a', C.KEYS, '-s', C.item('supabase-key'), '-w'], capture_output=True, text=True); return p.stdout.strip() or sys.exit('NO  the key to the storeroom is not in the Keychain')
def go(m, path, body=None, kind='application/json', **h):
    d = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    for k in range(3):
        try:
            with ur.urlopen(ur.Request(URL+path, method=m, data=d, headers={'apikey': K, 'content-type': kind, **h}), timeout=300) as r: t = r.read(); return json.loads(t) if t[:1] in (b'{', b'[') else None
        except ur.HTTPError as e: sys.exit(f'NO  the storeroom said {e.code}: {e.read().decode()[:300]}')
        except (ur.URLError, TimeoutError, ConnectionError) as e:
            if k == 2: sys.exit(f'NO  no connection: {e}')
def slim(f, t):                                      # a film over the range travels as a pressed copy, the film on this Mac stays as it is
    if f.stat().st_size <= fit.size()[1]*1e6: return f
    fit.fit(f, f, pathlib.Path(t)/f.name); return pathlib.Path(t)/f.name
def push(a):
    backup = '--backup' in a; a = [x for x in a if x != '--backup']; day = S.opt(a, '--for-day'); on, note = day or S.opt(a, '--on'), S.opt(a, '--note', ''); R = S.load('reels'); n = S.reel(R, a[0]); r = R[n]; M = S.missing(n, r) if not r.get('old') else []
    if M: sys.exit('NO  not finished:\n  - '+'\n  - '.join(M))
    o = S.OUT/n; sha = S.film(n); base = f'{CH}/{n}/{sha}'; y = (o/f'{n}_youtube.txt').read_text(); part = lambda h, e: y.split(h, 1)[1].split('\n', 1)[1].split(e, 1)[0].strip() if h in y else ''
    with tempfile.TemporaryDirectory() as t:
        pv = pathlib.Path(t)/'p.mp4'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(o/f'{n}.mp4'), '-vf', 'scale=540:-2', '-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-c:a', 'aac', '-b:a', '96k', '-map_metadata', '-1', '-movflags', '+faststart', str(pv)], check=True); up_ = [(slim(o/f'{n}.mp4', t), f'{base}.mp4', 'video/mp4'), (pv, f'{base}_preview.mp4', 'video/mp4')]+[(o/f'{n}_cover{x}.jpg', f'{base}_cover{x}.jpg', 'image/jpeg') for x in ('', '_b', '_c') if (o/f'{n}_cover{x}.jpg').exists()]
        for f, p, k in up_: go('POST', '/storage/v1/object/films/'+up.quote(p), f.read_bytes(), k, **{'x-upsert': 'true'}); print(f'  up: {p.split("/")[-1]}  {f.stat().st_size/1e6:.1f} MB', flush=True)
    sec = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(o/f'{n}.mp4')], capture_output=True, text=True).stdout)
    row = dict(channel_id=CH, slug=n, title=r['title'], film_path=up_[0][1], preview_path=up_[1][1], cover_paths=[p for _, p, _ in up_[2:]], cover=1, film_sha=sha, seconds=round(sec, 1), caption=(o/f'{n}_caption.txt').read_text().strip(), youtube_title=part('TITLE', '\nSPARE TITLE'), youtube_description=part('DESCRIPTION', '\nFIRST COMMENT'), first_comment=part('FIRST COMMENT', '\0'), note=note, post_on=on or r.get('date'), **(dict(for_backup=True) if backup else {}), **(dict(for_day=day) if day else {}))
    x = go('POST', '/rest/v1/reels?on_conflict=channel_id,slug', row, Prefer='resolution=merge-duplicates,return=representation')[0]; print(f"{n}: on the website, {x['state']}", flush=True)
    if 'youtube' in go('GET', f'/rest/v1/channels?id=eq.{CH}&select=apps')[0]['apps']:
        try: youtube([n])
        except Exception as e: print(f'{n}: not on YouTube yet ({e}). The cloud puts it up itself before its time')      # never a reason to lose the reel
def youtube(a):                                      # one private video per film. The number is written down at once, so it never goes up twice
    n, sha, f, title, text, _ = Y.film(a[0]); x = go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&slug=eq.{n}&select=id,film_sha,cover,posts(id,platform,state,remote_id,film_sha,cover)')
    if not x or x[0]['film_sha'] != sha: raise Y.No('this film is not on the website')
    x = x[0]; p = next((p for p in x['posts'] if p['platform'] == 'youtube'), None)
    if p and p['state'] == 'online': return print(f'{n}: is already public on YouTube')
    if p and p['remote_id'] and p['film_sha'] != sha:
        try: Y.drop(p['remote_id']); print(f'{n}: the old private video is gone')
        except Y.No as e: print(f'{n}: the old private video stays ({e})')
    if p and p['remote_id'] and p['film_sha'] == sha: v = p['remote_id']; print(f'{n}: is already on YouTube, private')
    else:
        v = Y.put(f, title, text); row = dict(reel_id=x['id'], platform='youtube', film_sha=sha, remote_id=v, state='started', tries=0, cover=None, last_error=None); go('POST', '/rest/v1/posts?on_conflict=reel_id,platform', row, Prefer='resolution=merge-duplicates'); print(f'{n}: on YouTube, private: {v}', flush=True); p = None
    if p and p['cover'] == x['cover']: return
    for _ in range(24):                              # a cover is only taken when YouTube has worked through the film
        if Y.state(v)['ready'] == 'succeeded': break
        time.sleep(15)
    else: return print(f'{n}: YouTube still works on the film, the cloud sets the cover')
    c = S.OUT/n/f"{n}_cover{('', '_b', '_c')[x['cover']-1]}.jpg"; Y.thumb(v, c); go('PATCH', f"/rest/v1/posts?reel_id=eq.{x['id']}&platform=eq.youtube", dict(cover=x['cover'])); print(f'{n}: the cover is on')
def lines(n): f = S.ROOT/'reels'/n/'script.json'; return ' '.join(x['text'] for x in json.loads(f.read_text())['segments']) if f.exists() else ''
def songs(a):                                        # the suggestion only. Without the owner's tap no song is used
    if not go('GET', f'/rest/v1/channels?id=eq.{CH}&select=songs')[0]['songs']: return print('songs are switched off')
    X = go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&select=slug,title,state,song,slot,posts(song)'); old = (dt.datetime.now(dt.timezone.utc)-dt.timedelta(hours=8)).isoformat(); used = {str((s or {}).get('id')) for x in X for s in (x['song'], *(p['song'] for p in x['posts'])) if (s or {}).get('id')}
    todo = [dict(slug=x['slug'], title=x['title'], text=lines(x['slug'])) for x in X if x['state'] in ('waiting', 'approved', 'backup') and (not x['song'] or x['song'].get('none') and x['song'].get('at', '') < old)]      # nothing fitted yesterday: look again
    if not todo: return print('every reel has its answer already')
    for n, s in G.pick(G.trending(used), todo).items(): s = dict(s, at=dt.datetime.now(dt.timezone.utc).isoformat()); go('PATCH', f'/rest/v1/reels?channel_id=eq.{CH}&slug=eq.{n}', dict(song=s)); print(f"{n}: {s['title']+', '+s['artist'] if s.get('id') else 'no song'} | {s.get('why', '')}")
def story(n):
    f = S.ROOT/'reels'/n; J = json.loads((f/'script.json').read_text()); return f"Title: {J.get('title') or n}\nWhat the reel says: {' '.join(x['text'] for x in J['segments'])}\nMore checked facts: {' | '.join(x[0] if isinstance(x, list) else str(x.get('fact') or x.get('text') or '') if isinstance(x, dict) else str(x) for x in J.get('facts', []))}\nCaption: {(f/'caption.txt').read_text().split('Sources:')[0].strip() if (f/'caption.txt').exists() else ''}"
def replies(a):
    X = go('GET', f'/rest/v1/comments?state=eq.new&kind=is.null&select=id,text,posts!inner(reels!inner(slug,channel_id))&posts.reels.channel_id=eq.{CH}&order=at&limit=60') or []; by = {}
    for x in X: by.setdefault(x['posts']['reels']['slug'], []).append(dict(id=x['id'], text=x['text']))
    for n, L_ in by.items():
        before = [x['reply'] for x in go('GET', f'/rest/v1/comments?reply=not.is.null&select=reply,posts!inner(reels!inner(slug))&posts.reels.slug=eq.{n}&order=replied_at.desc.nullslast&limit=20') or []]
        try: L, T = P.suggest(story(n), L_[:20], before)
        except (G.I.No, OSError, KeyError, ValueError, subprocess.TimeoutExpired) as e: print(f"{dt.datetime.now():%d %b %H:%M}  {n}: no suggestions this time: {str(e)[:160]}"); continue
        go('POST', '/rest/v1/rpc/save_drafts', dict(p_list=L)); print(f"{dt.datetime.now():%d %b %H:%M}  {n}: {len(L)} comments, {sum(x['kind'] == 'easy' for x in L)} easy, {sum(x['kind'] == 'owner' for x in L)} for the owner, {sum(x['kind'] == 'spam' for x in L)} spam")
        for t in T: subprocess.run([sys.executable, str(C.TOP/'studio/studio.py'), 'topic', 'add', t, '--score', '50', '--why', f'a viewer asked this under {n}'], capture_output=True)
def keys(a):
    for name, k in (('youtube', Y.key()), ('instagram', I.key('channel')), ('instagram_test', I.key('test')), ('gmail', gmail())):
        if k: go('POST', '/rest/v1/rpc/set_channel_key', dict(p_channel=CH, p_name=name, p_value=k))      # every channel has its own drawer in the vault
        print(f"{name}: {'in the vault' if k else 'not connected on this Mac'}")
    end = {x: C.ME[f'goodbye_{x}'] for x in ('youtube', 'instagram') if C.ME.get(f'goodbye_{x}')}      # how our own first comment ends, from channel.json
    if end: go('PATCH', f'/rest/v1/channels?id=eq.{CH}', dict(texts=end)); print('goodbye under a reel:', ' | '.join(end.values()))
def gmail():                                         # the Gmail this channel sends its emails from: address and app password (cloud/set-mail.sh)
    p = subprocess.run(['security', 'find-generic-password', '-a', C.KEYS, '-s', C.item('gmail'), '-w'], capture_output=True, text=True).stdout.strip(); a = C.ME.get('mail') or C.STUDIO.get('mail'); return dict(user=a, password=p) if p and a else None
def apps(a):
    if a: L = [x for x in a if x != 'none']; set(L)-{'youtube', 'instagram'} and sys.exit(__doc__); go('PATCH', f'/rest/v1/channels?id=eq.{CH}', dict(apps=sorted(L)))
    print('the studio posts by itself on:', ', '.join(go('GET', f'/rest/v1/channels?id=eq.{CH}&select=apps')[0]['apps']) or 'nothing')
def pull(a):
    R = S.load('reels'); n = 0
    for x in go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&select=slug,state,film_sha,slot,cover,caption,decisions(answer,words,at,film_sha,bypass)'):
        D = sorted((d for d in x['decisions'] if d['film_sha'] == x['film_sha']), key=lambda d: d['at']); r = R.get(x['slug'])
        if not D or not r: continue
        ans = {'approved': 'yes', 'backup': 'yes', 'posting': 'yes', 'posted': 'yes', 'change': 'change', 'skipped': 'skip'}.get(x['state']); new = dict(answer=ans, words=D[-1]['words'] or f"{ans}{', as a backup' if x['state'] == 'backup' else ''}, on the website", at=D[-1]['at'][:16], of=x['film_sha'], slot=x['slot'], cover=x['cover'], caption=x['caption'])
        if ans and r.get('approved') != new: r['approved'] = new; n += 1; print(f"{x['slug']}: {ans}{' | '+D[-1]['words'] if D[-1]['words'] else ''}{' | goes out '+x['slot'] if x['slot'] else ''}{'' if S.film(x['slug']) == x['film_sha'] else ' | WARNING: the film on this Mac is a different one'}")
    here = lambda t: dt.datetime.fromisoformat(t.replace('Z', '+00:00')).astimezone().replace(tzinfo=None).isoformat(timespec='minutes')
    for q in go('GET', '/rest/v1/posts?state=eq.online&select=platform,url,posted_at,song,reels!inner(slug,channel_id),numbers(taken_at,age_hours,data)&reels.channel_id=eq.'+CH):      # links and numbers, for the insights analyst
        r = R.get(q['reels']['slug'])
        if not r: continue
        if q['platform'] not in r.get('posted', {}): r.setdefault('posted', {})[q['platform']] = dict(url=q['url'], at=here(q['posted_at']), **(dict(song=q['song']['title']) if (q['song'] or {}).get('title') else {})); print(f"{q['reels']['slug']}: online on {q['platform']}")
        for z in q['numbers']:
            row = {'on': q['platform'], 'at': here(z['taken_at']), 'age': float(z['age_hours']), 'n': {k: float(v) for k, v in z['data'].items() if isinstance(v, (int, float))}}
            if row not in r.setdefault('numbers', []): r['numbers'].append(row); print(f"{q['reels']['slug']}: numbers of {q['platform']} after {z['age_hours']:.0f} h")
    S.save('reels', R); F = S.B/'feedback.md'; T = F.read_text() if F.exists() else ''
    for k, r in R.items():                           # every reason the owner writes teaches the next reels
        q = r.get('approved') or {}; w = ' '.join((q.get('words') or '').split()); l = f'- {(q.get("at") or "")[:10]}, {k}, {q.get("answer")}: "{w}"\n'
        if w and not w.endswith('on the website') and w not in ' '.join(T.split()): T += l; F.write_text(T); print('new words from the owner:', w)
    print(n, 'new answers')
def topics(a):
    on = S.opt(a, '--on') or (dt.date.today()+dt.timedelta(days=1)).isoformat(); T = json.loads(pathlib.Path(a[0]).read_text()); go('PATCH', f'/rest/v1/topics?channel_id=eq.{CH}&state=eq.offered&offered_for=lte.{on}', dict(state='dropped')); go('PATCH', f'/rest/v1/topics?channel_id=eq.{CH}&state=eq.chosen&offered_for=lt.{on}', dict(state='dropped'))
    have = {x['question'].lower() for x in go('GET', f'/rest/v1/topics?channel_id=eq.{CH}&state=in.(saved,chosen,making,made)&select=question')}; T = [t for t in T if t['question'].lower() not in have]      # no question stands there twice
    if T: go('POST', '/rest/v1/topics', [dict(channel_id=CH, offered_for=on, **{k: t.get(k) or ('' if k != 'score' else None) for k in ('question', 'surprise', 'risk', 'source', 'score', 'tag')}) for t in T])
    print(len(T), 'topics are on the website for', on)
def forward(a): go('PATCH', f'/rest/v1/topics?channel_id=eq.{CH}&state=eq.chosen&offered_for=lt.{a[0]}&saved_at=not.is.null', dict(offered_for=a[0]))      # chosen from the saved ones and not made yet: it stays chosen for this night
def saved(a): print(json.dumps([x['question'] for x in go('GET', f'/rest/v1/topics?channel_id=eq.{CH}&state=eq.saved&select=question&order=saved_at')]))
def room(a):
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00', 'Z'); R = go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&or=(and(state.eq.approved,slot.gt.{now}),and(state.eq.waiting,for_backup.is.false))&select=slug'); print(max(0, go('GET', f'/rest/v1/channels?id=eq.{CH}&select=stock')[0]['stock']-len(R)))
def free(a):
    import zoneinfo; c = go('GET', f'/rest/v1/channels?id=eq.{CH}&select=timezone,post_times,special,starts_on')[0]; z = zoneinfo.ZoneInfo(c['timezone']); now = dt.datetime.now(z)+dt.timedelta(minutes=5); d = max([now.date().isoformat(), *a[:1], c['starts_on'] or '']); F = []
    T = {dt.datetime.fromisoformat(x['slot']).astimezone(z).strftime('%Y-%m-%d %H:%M') for x in go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&slot=not.is.null&state=in.(approved,posting,posted)&select=slot')}
    for k in range(60):
        n = str(dt.date.fromisoformat(d)+dt.timedelta(days=k))
        for t in sorted(c['special'].get(n) or c['post_times']):
            s = f"{n} {t[:5]}"
            if s not in T and s > now.strftime('%Y-%m-%d %H:%M'): F.append(s)
    print(', '.join(F[:2]))
def night(a): print(json.dumps(go('POST', '/rest/v1/rpc/night_plan', dict(p_channel=CH, p_day=a[0] if a else None))))
def nightrun(a): on = a[0] == 'on'; go('PATCH', f'/rest/v1/channels?id=eq.{CH}', dict(night=on)); say(['settings', f"the night run was switched {'on' if on else 'off'} on the Mac"])      # night/switch.sh tells the website, so that its switch shows the truth
def chosen(a): print(json.dumps(go('GET', f'/rest/v1/topics?channel_id=eq.{CH}&offered_for=eq.{a[0]}&state=in.(chosen,making)&select=id,question,surprise,risk,source,score,state,chosen_by,chosen_at&order=score.desc.nullslast')))
def carry(a): print(json.dumps(go('GET', f'/rest/v1/topics?channel_id=eq.{CH}&offered_for=lt.{a[0]}&state=eq.chosen&chosen_by=not.is.null&saved_at=is.null&select=question,surprise,risk,source,score,tag&order=offered_for.desc&limit=3')))
def topic(a): go('PATCH', f'/rest/v1/topics?id=eq.{a[0]}', dict(state=a[1]))
def say(a): bad = '--bad' in a; go('POST', '/rest/v1/events', dict(channel_id=CH, kind=a[0], ok=not bad, detail=a[1][:500]))
def brain(a):
    import brainmap, hashlib, learn
    f = C.LOGS/'.brain'; x = (go('GET', f'/rest/v1/brains?channel_id=eq.{CH}&select=stopped') or [{}])[0]; M = learn.load(); done = [i for i in x.get('stopped') or [] if learn.stop(M, i)]
    if done: learn.save(M); learn.book(M, learn.compare(S.load('reels')))
    d = brainmap.build(); h = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()
    if '--if-new' in a and not done and f.exists() and f.read_text() == h: return
    go('POST', '/rest/v1/brains?on_conflict=channel_id', dict(channel_id=CH, map=d, at=dt.datetime.now(dt.timezone.utc).isoformat(), stopped=[]), Prefer='resolution=merge-duplicates'); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(h); print(f"the brain is on the website: {len(d['agents'])} agents, {len(d['skills'])} skills, {sum(len(g['items']) for g in d['rules'])} rules, {len(d['reels'])} reels, {len(d['learning']['lessons'])} lessons")
def status(a): [print(f"{x['slug']:<24} {x['state']:<9} {x['slot'] or ''}") for x in go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&select=slug,state,slot&order=created_at')]
def clean(a):
    old, gone = [(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=k)).isoformat() for k in (2, 14)]; X = [x for x in go('GET', f'/rest/v1/reels?channel_id=eq.{CH}&state=in.(posted,skipped)&select=slug,state,slot,film_path,preview_path,cover_paths,decisions(at)') if (max([d['at'] for d in x['decisions']] or ['9']) < gone if x['state'] == 'skipped' else (x['slot'] or '9') < old)]
    for x in X: go('DELETE', '/storage/v1/object/films', {'prefixes': [x['film_path'], x['preview_path'], *x['cover_paths']]}); print('films removed from the cloud:', x['slug'])
    print('done; the films on this Mac stay')
if __name__ == '__main__':
    A = sys.argv[1:]; DO = dict(push=push, pull=pull, topics=topics, chosen=chosen, saved=saved, forward=forward, carry=carry, topic=topic, say=say, status=status, clean=clean, room=room, free=free, night=night, nightrun=nightrun, youtube=youtube, keys=keys, apps=apps, songs=songs, replies=replies, brain=brain)
    if not A or A[0] not in DO: sys.exit(__doc__)
    if A == ['replies'] and len(C.CHANNELS) > 1 and not os.environ.get('NIGHTSPOOL_CHANNEL'):      # the job of macOS: all channels, one after the other
        sys.exit(max(subprocess.run([sys.executable, __file__, 'replies'], env=dict(os.environ, NIGHTSPOOL_CHANNEL=c)).returncode for c in C.CHANNELS))
    K = key()
    try: DO[A[0]](A[1:])
    except (Y.No, I.No) as e: sys.exit(f'NO  {e}')
