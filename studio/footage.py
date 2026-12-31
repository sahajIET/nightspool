#!/usr/bin/env python3
"""footage.py : what a picture or clip really is, and whether a channel that earns money may use it. Reads the licence off the source's own page.

  check URL ...                      title, maker, licence, yes or no (Mixkit, Wikimedia Commons, NASA, Archive.org)
  search mixkit|nasa|commons WORDS   titles to choose from (always check the one you pick)
  sheet FILE.jpg "WORDS" "Category:Barques" ...   many free Commons pictures at once on one sheet, to choose by eye (one search at a time, be patient)
  pictures REEL_FOLDER               downloads every line "NAME URL" of its pictures.txt into assets/photos, after checking each licence
  get URL FILE [START SECONDS]       checks first, then downloads; START SECONDS cuts a piece out of a film"""
import html, json, pathlib, re, subprocess, sys, time, urllib.parse as up
UA = 'Mozilla/5.0 (compatible; media-reader/1.0)'
def curl(u, tries=3):
    for k in range(tries):
        p = subprocess.run(['curl', '-sL', '-m', '40', '-A', UA, '-w', '\n%{http_code} %{url_effective}', u], capture_output=True); b, _, tail = p.stdout.decode('utf-8', 'replace').rpartition('\n'); code, _, eff = tail.partition(' ')
        if code == '429': time.sleep(20*(k+1)); continue
        return code, eff, b
    return code, eff, b
def free(l): l = l.lower().strip(); return bool(re.match(r'(public domain|pd\b|pdm|cc0|cc[- ]by([- ]sa)?[- ]?\d|cc[- ]by([- ]sa)?$|no restrictions)', l)) and not re.search(r'\b(nc|nd)\b', l)
def slug(u): m = re.search(r'/free-stock-video/([a-z0-9-]+?)-(\d+)/?', u); return m.groups() if m else ('', '')
def mixkit(page, asked, eff):
    t = html.unescape((re.search(r'<title>(.*?)(?: - Free Stock Video)?</title>', page, re.S) or [0, ''])[1].strip()); L = set(re.findall(r'data-license="(video\w+)"', page)); i = slug(eff)[1] or slug(asked)[1]; why = ''
    if slug(asked)[0] and slug(eff)[0] and slug(asked)[0] != slug(eff)[0]: why = f'this link opens another clip: "{t}"'
    elif 'videoRestricted' in L: why = 'restricted licence: not for channels that earn money'
    elif 'videoFree' not in L: why = 'no free licence found on the page'
    return dict(ok=not why, why=why, title=t, by='Mixkit', licence='Mixkit Stock Video Free License' if 'videoFree' in L else ', '.join(L) or 'none', page=eff, file=f'https://assets.mixkit.co/videos/{i}/{i}-1080.mp4')
def commons(u):
    f = up.unquote(u.split('/wiki/')[1].split('?')[0]); c, e, b = curl('https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url|extmetadata|size&iiurlwidth=2000&titles='+up.quote(f)); p = next(iter(json.loads(b)['query']['pages'].values())) if b.startswith('{') else {}
    if 'imageinfo' not in p: return dict(ok=False, why='page not found, or the site asked us to slow down', title=f)
    i = p['imageinfo'][0]; m = i['extmetadata']; g = lambda k: re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', m.get(k, {}).get('value', '')))).strip(); l = g('LicenseShortName')
    return dict(ok=free(l), why='' if free(l) else f'licence "{l}" is not free for an earning channel', title=g('ObjectName') or f, about=g('ImageDescription')[:260], by=(g('Artist') or g('Attribution') or g('Credit') or ('NAME MISSING: open the page, CC BY needs it' if 'by' in l.lower() else ''))[:120], date=g('DateTimeOriginal')[:60], licence=l, page=i['descriptionurl'], file=((i.get('thumburl') or '').replace('//thumb.', '//upload.') if i['width'] > 2600 and not re.search(r'\.(webm|ogv)$', f) else i['url']).split('?')[0], size=f"{i['width']}x{i['height']}", original=i['url'].split('?')[0])
def sheet(out, Q):                                  # the numbers on the sheet are the lines printed below it
    import io; from PIL import Image, ImageDraw; R = []
    for s in Q:
        w = f'generator=categorymembers&gcmtype=file&gcmlimit=30&gcmtitle={up.quote(s)}' if s.startswith('Category:') else f"generator=search&gsrnamespace=6&gsrlimit=12&gsrsearch={up.quote(s+' filetype:bitmap')}"
        for k in range(3):
            c, e, b = curl(f'https://commons.wikimedia.org/w/api.php?action=query&format=json&{w}&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=330'); d = json.loads(b) if b.startswith('{') else {}
            if 'query' in d or 'error' not in d and d: break
            time.sleep(8*(k+1))
        for p in sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
            i = p['imageinfo'][0]; l = i['extmetadata'].get('LicenseShortName', {}).get('value', '?')
            if free(l) and i['width']*i['height'] > 5e5: R.append((p['title'], f"{i['width']}x{i['height']}", l, i['thumburl'].replace('//thumb.', '//upload.')))
        time.sleep(2.5)
    S = Image.new('RGB', (8*230, max(1, -(-len(R)//8))*250), '#222'); D = ImageDraw.Draw(S)
    for n, r in enumerate(R):
        t = subprocess.run(['curl', '-sL', '-m', '20', '-A', UA, r[3]], capture_output=True).stdout; x, y = n % 8*230, n//8*250
        try: m = Image.open(io.BytesIO(t)).convert('RGB'); m.thumbnail((224, 222)); S.paste(m, (x+3, y+3))
        except OSError: pass
        D.text((x+4, y+230), f'{n}  {r[1]}', fill='yellow'); print(n, r[2], r[1], 'https://commons.wikimedia.org/wiki/'+up.quote(r[0].replace(' ', '_'), safe=':/(),'))
    S.save(out, quality=82); print(len(R), 'pictures on', out)
def nasa(u):
    i = re.search(r'(?:details|image|video)[-/]([\w-]+)', u.replace('.html', '')).group(1); c, e, b = curl('https://images-api.nasa.gov/search?nasa_id='+up.quote(i)); it = json.loads(b)['collection']['items'] if b.startswith('{') else []
    if not it: return dict(ok=False, why='no such NASA id', title=i)
    d = it[0]['data'][0]; c, e, b = curl('https://images-api.nasa.gov/asset/'+up.quote(i)); F = [x['href'].replace('http://', 'https://') for x in json.loads(b)['collection']['items']]; best = next((x for k in ('~large.jpg', '~orig.jpg', '~orig.mp4', '~large.mp4', '~medium.jpg') for x in F if x.endswith(k)), F[0]); cr = d.get('copyright') or (re.search(r'(?:©|copyright)[^.]*', d.get('description', ''), re.I) or [''])[0]
    return dict(ok=not cr, why=f'copyright note on the page: {cr}' if cr else '', title=d['title'], about=d.get('description', '')[:260], by=d.get('photographer') or d.get('secondary_creator') or 'NASA', date=d.get('date_created', '')[:10], licence='NASA media, free to use (no logo, no endorsement)', page=f'https://images.nasa.gov/details/{i}', file=up.quote(best, safe=':/%~'))
def archive(u):
    i = re.search(r'/(?:details|download|metadata)/([^/?#]+)', u).group(1); c, e, b = curl('https://archive.org/metadata/'+i); j = json.loads(b) if b.startswith('{') else {}; m = j.get('metadata')
    if not m: return dict(ok=False, why='no such item', title=i)
    l = m.get('licenseurl') or m.get('rights') or m.get('possible-copyright-status') or ''; l = ' '.join(l) if isinstance(l, list) else l; col = ' '.join(m['collection']) if isinstance(m.get('collection'), list) else m.get('collection', ''); pd = bool(re.search(r'publicdomain|public domain|/by/|/by-sa/|no known (copyright )?restrictions', l, re.I)); yr = re.search(r'1[89]\d\d', str(m.get('date', ''))) or re.search(r'(?<=\()1[89]\d\d(?=\))', str(m.get('title', ''))); old = bool(yr) and int(yr.group()) <= 1930; gov = bool(re.search(r'\bnasa\b|loc-film|usgov|fedflix', col+' '+i, re.I))
    v = sorted([f for f in j['files'] if re.search(r'\.(mp4|mpeg|mov|mxf|ogv)$', f['name'], re.I)], key=lambda f: -float(f.get('size', 0))); ok = pd or old or gov
    return dict(ok=ok, why='' if ok else f'licence not clear ("{l or "nothing written"}")', title=m.get('title', i), by=str(m.get('creator', '')), date=str(m.get('date', '')), licence=l or ('published 1930 or earlier: public domain in the US and India; in Europe it can be protected until 70 years after the director died' if old else 'US government film' if gov else ''), page=f'https://archive.org/details/{i}', file=f"https://archive.org/download/{i}/{up.quote(v[0]['name'])}" if v else '', files=[f"{f['name']} {float(f.get('size', 0))/1e6:.0f} MB" for f in v[:6]])
def check(u):
    h = up.urlparse(u).netloc
    if 'mixkit.co' in h: c, e, b = curl(u); return mixkit(b, u, e) if c == '200' else dict(ok=False, why=f'page answers {c}', title=u)
    if 'commons.wikimedia.org' in h and '/wiki/' in u: return commons(u)
    if 'nasa.gov' in h: return nasa(u)
    if 'archive.org' in h: return archive(u)
    return dict(ok=False, why=f'{h or u} is not a source we know. Open its page, find the licence there, and write the exact words into credits.md before using it', title=u)
def show(u, r): print(f"{'YES' if r['ok'] else 'NO '}  {r['title']}{'' if r['ok'] else '   <- '+r['why']}"); [print(f'     {k}: {r[k]}') for k in ('about', 'by', 'date', 'licence', 'size', 'page', 'file', 'files') if r.get(k)]
def search(site, q):
    if site == 'mixkit':
        c, e, b = curl('https://mixkit.co/free-stock-video/'+re.sub(r'\W+', '-', q.lower()).strip('-')+'/'); S = dict.fromkeys(re.findall(r'/free-stock-video/[a-z0-9-]+-\d+/', b)); print('\n'.join('https://mixkit.co'+x for x in S) or 'nothing')
    elif site == 'nasa': c, e, b = curl('https://images-api.nasa.gov/search?page_size=25&media_type=image,video&q='+up.quote(q)); [print(f"https://images.nasa.gov/details/{i['data'][0]['nasa_id']}  {i['data'][0]['media_type']}  {i['data'][0].get('date_created', '')[:10]}  {i['data'][0]['title'][:90]}") for i in json.loads(b)['collection']['items'][:25]]
    elif site == 'commons': c, e, b = curl('https://commons.wikimedia.org/w/api.php?action=query&format=json&list=search&srnamespace=6&srlimit=25&srsearch='+up.quote(q)); [print('https://commons.wikimedia.org/wiki/'+up.quote(i['title'].replace(' ', '_'))) for i in json.loads(b).get('query', {}).get('search', [])] if b.startswith('{') else print('the site asked us to slow down; wait a minute')
    else: sys.exit(__doc__)
def get(u, out, cut=()):
    r = check(u); show(u, r)
    if not r['ok']: sys.exit('not downloaded')
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    for f in ([r['file'].replace('-1080', '-2160'), r['file'], r['file'].replace('-1080', '-720')] if 'mixkit' in r['file'] else [r['file'], *([r['original']] if r.get('original', r['file']) != r['file'] else [])]):
        c = ['ffmpeg', '-y', '-v', 'error', '-user_agent', UA, '-ss', cut[0], '-t', cut[1], '-i', f, '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', out] if cut else ['curl', '-sfL', '-m', '600', '-A', UA, '-o', out, f]
        if subprocess.run(c, stderr=subprocess.DEVNULL).returncode == 0: print('saved', out, f'{pathlib.Path(out).stat().st_size/1e6:.1f} MB from', f); return
    sys.exit('download failed')
if __name__ == '__main__':
    A = sys.argv[1:]
    if len(A) < 2: sys.exit(__doc__)
    if A[0] == 'check':
        bad = 0
        for k, u in enumerate(A[1:]): r = check(u); show(u, r); bad += not r['ok']; time.sleep(5 if 'wikimedia' in u and k < len(A)-2 else .3)
        sys.exit(1 if bad else 0)
    elif A[0] == 'search': search(A[1], ' '.join(A[2:]))
    elif A[0] == 'sheet': sheet(A[1], A[2:])
    elif A[0] == 'get': get(A[1], A[2], A[3:5])
    elif A[0] == 'pictures':
        d = pathlib.Path(A[1])
        for l in (d/'pictures.txt').read_text().splitlines():
            if l.strip() and l[0] != '#' and not (d/f'assets/photos/{l.split()[0]}.jpg').exists(): get(l.split()[1], str(d/f'assets/photos/{l.split()[0]}.jpg'))
    else: sys.exit(__doc__)
