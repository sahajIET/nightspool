#!/usr/bin/env python3
"""youtube.py : the Mac's side of YouTube. It can only put films up as PRIVATE; making one public is the cloud's job, at the posting time and after the owner's yes.
  connect            the owner logs in to Google once and allows the studio; the key is locked in this Mac's Keychain
  who                the channel this key belongs to
  upload REEL        a finished reel goes up as a private video, only the owner sees it
  state VIDEO_ID     private or public, and how far YouTube is with it
  drop VIDEO_ID      removes a video the studio put up, only while it is private"""
import base64, hashlib, http.server, json, os, pathlib, secrets, subprocess, sys, time
os.environ.setdefault('SSL_CERT_FILE', '/etc/ssl/cert.pem'); import urllib.error, urllib.parse as up, urllib.request as ur
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
ITEM, HANDLE, NAME = os.environ.get('YT_ITEM') or C.item('youtube'), C.ME['handle'].lower(), C.ME['name']; LANG = {'English': 'en', 'Hindi': 'hi', 'Hinglish': 'hi', 'German': 'de', 'Spanish': 'es', 'French': 'fr', 'Portuguese': 'pt'}.get(C.ME['language'], C.ME.get('code', 'en'))
LOGIN, TOKEN, API = os.environ.get('YT_LOGIN', 'https://accounts.google.com/o/oauth2/v2/auth'), os.environ.get('YT_TOKEN', 'https://oauth2.googleapis.com/token'), os.environ.get('YT_API', 'https://www.googleapis.com')
SCOPES = ['https://www.googleapis.com/auth/'+x for x in ('youtube.force-ssl', 'youtube.readonly', 'yt-analytics.readonly')]
class No(Exception): pass

# ------------------------------------------------------------------ the key
def keep(d):                                         # goes in through a pipe, so it never shows up in the list of running programs
    w = base64.b64encode(json.dumps(d).encode()).decode(); p = subprocess.run(['security', '-i'], input=f'add-generic-password -U -a {C.KEYS} -s {ITEM} -w {w}\n', text=True, capture_output=True)
    if p.returncode or key() != d: raise No('the Keychain did not take the key')
def key():
    p = subprocess.run(['security', 'find-generic-password', '-a', C.KEYS, '-s', ITEM, '-w'], capture_output=True, text=True); return json.loads(base64.b64decode(p.stdout.strip())) if p.returncode == 0 and p.stdout.strip() else None
def post(url, form):
    try:
        with ur.urlopen(ur.Request(url, data=up.urlencode(form).encode()), timeout=30) as r: return json.load(r)
    except ur.HTTPError as e:
        try: d = json.loads(e.read())
        except ValueError: d = {}
        raise No(f"Google said {e.code}: {d.get('error_description') or d.get('error') or 'no reason'}")
_t = {}
def token(k=None):
    if k is None and _t.get('till', 0) > time.time(): return _t['t']
    k = k or key()
    if not k: raise No('YouTube is not connected yet. Run: bash cloud/connect-youtube.sh')
    d = post(TOKEN, dict(client_id=k['id'], client_secret=k['secret'], refresh_token=k['refresh'], grant_type='refresh_token')); _t.update(t=d['access_token'], till=time.time()+d.get('expires_in', 3600)-120); return _t['t']
def go(m, path, body=None, t=None, kind='application/json', raw=False, **h):
    d = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    for k in range(4):
        try:
            with ur.urlopen(ur.Request(path if path.startswith('http') else API+path, method=m, data=d, headers={'authorization': 'Bearer '+(t or token()), 'content-type': kind, **h}), timeout=600) as r: b = r.read(); return (r.headers, b) if raw else json.loads(b) if b else {}
        except ur.HTTPError as e:
            b = e.read()
            if e.code >= 500 and k < 3 and m != 'POST': time.sleep(2**k*3); continue
            try: x = json.loads(b)['error']; w = (x.get('errors') or [{}])[0].get('reason', ''); raise No('YouTube is not switched on for this key yet. Open console.cloud.google.com/apis/library/youtube.googleapis.com, click Enable, wait two minutes and run this again' if w in ('accessNotConfigured', 'SERVICE_DISABLED') or 'has not been used in project' in x.get('message', '') else f"YouTube said {e.code} {w}: {x.get('message', '')[:300]}")
            except (ValueError, KeyError, TypeError): raise No(f'YouTube said {e.code}: {b[:200]!r}')
        except (ur.URLError, TimeoutError, ConnectionError) as e:
            if k == 3 or m == 'POST': raise No(f'no connection to YouTube: {e}')
            time.sleep(2**k*3)
def channel(t=None):
    I = go('GET', '/youtube/v3/channels?part=snippet,status&mine=true', t=t).get('items') or []
    if not I: raise No('this Google account has no YouTube channel')
    s = I[0]['snippet']; return dict(id=I[0]['id'], name=s['title'], handle=s.get('customUrl', ''))

# ------------------------------------------------------------------ the owner logs in, once
def keyfile():
    F = sorted((f for f in pathlib.Path(os.environ.get('YT_DOWNLOADS', pathlib.Path.home()/'Downloads')).glob('client_secret*.json')), key=lambda f: f.stat().st_mtime, reverse=True)
    for f in F:
        try: d = json.loads(f.read_text())
        except (ValueError, OSError): continue
        if 'installed' in d: return f, d['installed']['client_id'], d['installed']['client_secret']
        if 'web' in d: raise No('this key was made for a "Web application". Please make one for a "Desktop app" and download it again')
    raise No('I do not find the key file in your Downloads folder. In the Google window click "Download JSON", then run this again')
def connect(a):
    f, cid, sec = keyfile(); print(f'\nKey file found. Your browser opens now: choose the {NAME} account, then click Allow.\n', flush=True)
    ver, state = secrets.token_urlsafe(64), secrets.token_urlsafe(24); got = {}
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = {k: v[0] for k, v in up.parse_qs(up.urlsplit(self.path).query).items()}
            if not ('code' in q or 'error' in q) or q.get('state') != state: self.send_error(404); return
            got.update(q); self.send_response(200); self.send_header('content-type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write('<body style="font:22px Helvetica;padding:80px;background:#0c1417;color:#efe6d2">You can close this window and go back to the Terminal.'.encode())
        def log_message(self, *a): pass
    s = http.server.HTTPServer(('127.0.0.1', 0), H); s.timeout = 5; back = f'http://127.0.0.1:{s.server_port}'
    url = LOGIN+'?'+up.urlencode(dict(client_id=cid, redirect_uri=back, response_type='code', scope=' '.join(SCOPES), state=state, access_type='offline', prompt='consent', code_challenge_method='S256', code_challenge=base64.urlsafe_b64encode(hashlib.sha256(ver.encode()).digest()).decode().rstrip('=')))
    subprocess.run([os.environ.get('YT_OPEN', 'open'), url], check=True); end = time.time()+600
    while not got and time.time() < end: s.handle_request()
    s.server_close()
    if not got: raise No('nobody logged in for 10 minutes. Please run this again')
    if 'error' in got: raise No('Google gave no permission ('+got['error']+'). Please run this again and click Allow')
    d = post(TOKEN, dict(client_id=cid, client_secret=sec, code=got['code'], code_verifier=ver, grant_type='authorization_code', redirect_uri=back))
    if set(SCOPES)-set(d.get('scope', '').split()): raise No('one permission is missing. Please run this again and tick every box before you click Continue')
    if not d.get('refresh_token'): raise No('Google gave no lasting key. Please run this again')
    c = channel(d['access_token'])
    if c['handle'].lower() != HANDLE: raise No(f"this is the channel \"{c['name']}\" {c['handle']}, not {HANDLE}. Please run this again and choose {NAME}")
    k = dict(id=cid, secret=sec, refresh=d['refresh_token'], channel=c['id']); keep(k); token(k); left = d.get('refresh_token_expires_in')
    if left: print(f'\nATTENTION: Google ends this key in {max(1, round(left/86400))} days, because your project there is still in "Testing".\nOpen console.cloud.google.com/auth/audience, click "Publish app" and confirm. Then run this again, so that you get a key without an end.\n')
    print(f"It works. Connected to: {c['name']} {c['handle']}\nThe key is locked in your Keychain."); a_ = input('The downloaded key file is not needed any more. Press Enter to delete it (or type n to keep it): ')
    if a_.strip().lower() not in ('n', 'no'): f.unlink(); print('Deleted.')
    print('\nGo back to your helper and write: youtube connected')

# ------------------------------------------------------------------ films
def film(n):                                         # what goes up: the finished film and its texts
    sys.path.insert(0, str(pathlib.Path(__file__).parent)); import studio as S
    R = S.load('reels'); n = S.reel(R, n); r = R[n]; M = S.missing(n, r) if not r.get('old') else []
    if M: raise No('not finished: '+', '.join(M))
    o = S.OUT/n; y = (o/f'{n}_youtube.txt').read_text(); part = lambda h, e: y.split(h, 1)[1].split('\n', 1)[1].split(e, 1)[0].strip()
    return n, S.film(n), o/f'{n}.mp4', part('TITLE', '\nSPARE TITLE'), part('DESCRIPTION', '\nFIRST COMMENT'), o/f'{n}_cover.jpg'
def put(f, title, text, cover=None):                 # always private, whatever anybody asks
    size = f.stat().st_size; body = dict(snippet=dict(title=title[:100], description=text[:4900], categoryId='27', defaultLanguage=LANG, defaultAudioLanguage=LANG), status=dict(privacyStatus='private', selfDeclaredMadeForKids=False, embeddable=True, license='youtube', publicStatsViewable=True), paidProductPlacementDetails=dict(hasPaidProductPlacement=False))
    H, _ = go('POST', '/upload/youtube/v3/videos?uploadType=resumable&notifySubscribers=true&part=snippet,status,paidProductPlacementDetails', body, raw=True, **{'x-upload-content-length': str(size), 'x-upload-content-type': 'video/mp4'}); place, at, v = H['location'], 0, None
    if not place or not place.startswith(API.split('//')[0]): raise No('YouTube gave no place for the film')
    bad = 0                                          # the film travels in pieces of 4 MB. A dead line is noticed after 90 seconds and goes on where it stopped; it never starts a second video
    with open(f, 'rb') as x:
        while not v and bad < 8:
            try:
                x.seek(at); b = x.read(4*1048576)
                with ur.urlopen(ur.Request(place, method='PUT', data=b, headers={'authorization': 'Bearer '+token(), 'content-type': 'video/mp4', 'content-range': f'bytes {at}-{at+len(b)-1}/{size}' if b else f'bytes */{size}'}), timeout=90) as r: v = json.load(r)
            except ur.HTTPError as e:
                if e.code == 308: at = int(e.headers['range'].split('-')[1])+1 if e.headers.get('range') else 0; continue
                if e.code < 500: raise No(f'YouTube refused the film: {e.code} {e.read()[:300]!r}')
                bad += 1; at = where(place, size, at, bad)
            except (ur.URLError, TimeoutError, ConnectionError, OSError): bad += 1; at = where(place, size, at, bad)
    if not v: raise No('the film did not get through')
    st = state(v['id'])
    if st['privacy'] != 'private': go('DELETE', f"/youtube/v3/videos?id={v['id']}"); raise No('YouTube did not keep the video private, so it was removed at once')
    return v['id']
def where(place, size, at, bad):                     # ask YouTube how much has arrived. size = everything, only the last answer is missing
    time.sleep(min(30, 2**bad))
    try:
        with ur.urlopen(ur.Request(place, method='PUT', data=b'', headers={'authorization': 'Bearer '+token(), 'content-range': f'bytes */{size}'}), timeout=30): return size
    except ur.HTTPError as h: return (int(h.headers['range'].split('-')[1])+1 if h.headers.get('range') else 0) if h.code == 308 else at
    except (ur.URLError, TimeoutError, ConnectionError, OSError): return at
def state(i):
    I = go('GET', f'/youtube/v3/videos?part=status,processingDetails,snippet&id={up.quote(i)}').get('items') or []
    if not I: raise No('YouTube does not know this video')
    return dict(privacy=I[0]['status']['privacyStatus'], upload=I[0]['status'].get('uploadStatus'), ready=(I[0].get('processingDetails') or {}).get('processingStatus'), title=I[0]['snippet']['title'], channel=I[0]['snippet']['channelId'])
def thumb(i, f): go('POST', f'/upload/youtube/v3/thumbnails/set?uploadType=media&videoId={up.quote(i)}', f.read_bytes(), kind='image/jpeg')
def drop(i):
    if state(i)['privacy'] != 'private': raise No('this video is public. Only the owner removes public videos')
    go('DELETE', f'/youtube/v3/videos?id={up.quote(i)}')
if __name__ == '__main__':
    A = sys.argv[1:]
    try:
        if A[:1] == ['connect']: connect(A[1:])
        elif A[:1] == ['who']: c = channel(); print(c['name'], c['handle'])
        elif A[:1] == ['state']: print(json.dumps(state(A[1])))
        elif A[:1] == ['drop']: drop(A[1]); print('removed:', A[1])
        else: sys.exit(__doc__)
    except No as e: sys.exit(f'NO  {e}')
    except KeyboardInterrupt: sys.exit('\nstopped, nothing was saved')
