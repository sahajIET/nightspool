#!/usr/bin/env python3
"""instagram.py : takes the Instagram key the owner copied from Meta, tries it, and locks it in this Mac's Keychain. It can look, it cannot post.
  connect channel    the key of the channel's Instagram account
  connect test       the key of the small test account
  who                the accounts the kept keys belong to, and whether Instagram gives us its trending songs"""
import base64, datetime as dt, getpass, json, os, pathlib, subprocess, sys
os.environ.setdefault('SSL_CERT_FILE', '/etc/ssl/cert.pem'); import urllib.error, urllib.parse as up, urllib.request as ur
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
FB, IG, V, MAIN = os.environ.get('IG_FB', 'https://graph.facebook.com'), os.environ.get('IG_IG', 'https://graph.instagram.com'), 'v27.0', C.ME['handle'].lstrip('@').lower()
ITEM = lambda w: (os.environ.get('IG_ITEM') or C.item('instagram'))+('-test' if w == 'test' else '')
class No(Exception): pass
def keep(w, d):
    b = base64.b64encode(json.dumps(d).encode()).decode(); p = subprocess.run(['security', '-i'], input=f'add-generic-password -U -a {C.KEYS} -s {ITEM(w)} -w {b}\n', text=True, capture_output=True)
    if p.returncode or key(w) != d: raise No('the Keychain did not take the key')
def key(w):
    p = subprocess.run(['security', 'find-generic-password', '-a', C.KEYS, '-s', ITEM(w), '-w'], capture_output=True, text=True); return json.loads(base64.b64decode(p.stdout.strip())) if p.returncode == 0 and p.stdout.strip() else None
def get(host, path, token, **q):
    try:
        with ur.urlopen(ur.Request(f'{host}/{V}/{path}?{up.urlencode(q)}', headers={'authorization': 'Bearer '+token}), timeout=30) as r: return json.load(r)
    except ur.HTTPError as e:
        try: x = json.loads(e.read())['error']; raise No(f"{x.get('code')}: {x.get('message', '')[:300]}")
        except (ValueError, KeyError): raise No(f'answer {e.code}')
    except (ur.URLError, TimeoutError) as e: raise No(f'no connection: {e}')
def accounts(t):                                     # Meta gives two kinds of keys. The first one also opens the trending songs
    why = []
    for host, path, q, f in ((FB, 'me/assigned_instagram_accounts', dict(fields='id,username'), lambda d: [(x['id'], x['username']) for x in d.get('data', [])]), (IG, 'me', dict(fields='user_id,username'), lambda d: [(str(d['user_id']), d['username'])])):
        try: L = f(get(host, path, t, **q))
        except No as e: why.append(str(e)); continue
        if L: return host, L
        why.append('no Instagram account belongs to this key')
    raise No('Meta did not accept this key.\n    '+'\n    '.join(why))
def songs(k): return get(FB, 'ig_audio', k['token'], audio_type='music', user_id=k['id']).get('audio', []) if k['host'] == FB else []
def connect(a):
    w = a[0] if a and a[0] in ('channel', 'test') else sys.exit(__doc__); print(f"\nPaste the key for {'@'+MAIN if w == 'channel' else 'your TEST account'} and press Enter. Nothing appears while you paste, that is normal."); t = ''.join((sys.stdin.readline() if os.environ.get('IG_FB') else getpass.getpass('')).split())
    if len(t) < 40: raise No(f'that was only {len(t)} letters. Please copy the whole key and run this again')
    print('Trying it with Instagram...', flush=True); host, L = accounts(t); hit = [x for x in L if (x[1].lower() == MAIN) == (w == 'channel')]
    if not hit: raise No(f"this key belongs to {', '.join('@'+x[1] for x in L)}. "+(f'I need the key of @{MAIN}' if w == 'channel' else 'That is the channel itself. I need the key of the small test account'))
    k = dict(host=host, id=hit[0][0], token=t, name=hit[0][1], at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')); keep(w, k); print(f"It works. Connected to: @{k['name']}\nThe key is locked in your Keychain."); listen(k); print(f"\nGo back to {__import__('engines').chosen().name} and write: instagram {'connected' if w == 'channel' else 'test connected'}")
def listen(k):
    try: S = songs(k); print(f"Trending songs: yes, for example {S[0].get('title')}" if S else 'Trending songs: not with this kind of key' if k['host'] != FB else 'Trending songs: Instagram sent an empty list')
    except No as e: print('Trending songs: not yet, Instagram said', e)
if __name__ == '__main__':
    A = sys.argv[1:]
    try:
        if A[:1] == ['connect']: connect(A[1:])
        elif A[:1] == ['who']:
            for w in ('channel', 'test'):
                k = key(w); print(f'{w}:', f"@{accounts(k['token'])[1][0][1]}" if k else 'not connected'); k and listen(k)
        else: sys.exit(__doc__)
    except No as e: sys.exit(f'NO  {e}')
    except KeyboardInterrupt: sys.exit('\nstopped, nothing was saved')
