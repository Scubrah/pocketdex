"""Fetch Gen-III-era revisions of each location's town-map highlight image from Bulbagarden Archives.
Kanto: FRLG style (192x144), Hoenn: RSE style (257x159), Johto: HGSS style (212x145, current).
Polite: sequential, 1.5 s between requests, cached under raw-maps/regionrev/ (never refetched)."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bp_fetch
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RM = os.path.join(ROOT, 'raw-maps'); OUT = os.path.join(RM, 'regionrev'); os.makedirs(OUT, exist_ok=True)
API = 'https://archives.bulbagarden.net/w/api.php'
WANT = {1: [(192, 144)], 2: [(212, 145)], 3: [(257, 159)]}
plan = json.load(open(os.path.join(RM, 'plan.json')))
enc = json.load(open(os.path.join(ROOT, 'site', 'data', 'enc.json')))
REG = {str(l['id']): l['r'] for l in enc['locations']}
HIST = os.path.join(OUT, 'history.json'); hist = json.load(open(HIST)) if os.path.exists(HIST) else {}
last = [0]
def get(url):
    w = 1.5 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    for attempt in range(4):
        last[0] = time.time()
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': bp_fetch.UA}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 3: raise
            time.sleep(20 * (attempt + 1))  # back off politely
res = {}
for lid, v in plan.items():
    f = v.get('region'); r = REG.get(lid)
    if not f or r not in WANT: continue
    if f not in hist:
        q = urllib.parse.urlencode(dict(action='query', titles='File:' + f, prop='imageinfo', iiprop='timestamp|size|url', iilimit=30, format='json'))
        d = json.loads(get(API + '?' + q)); p = next(iter(d['query']['pages'].values()))
        hist[f] = p.get('imageinfo', []); json.dump(hist, open(HIST, 'w'))
    revs = hist[f]
    pick = next((i for i in revs if (i['width'], i['height']) in WANT[r]), None)
    if not pick and r == 1:  # Sevii maps etc. that are already Gen III
        pick = revs[0] if revs else None
    if not pick: continue
    out = os.path.join(OUT, f"{lid}.png")
    if not os.path.exists(out): open(out, 'wb').write(get(pick['url']))
    res[lid] = dict(file=f, ts=pick['timestamp'], w=pick['width'], h=pick['height'])
json.dump(res, open(os.path.join(OUT, 'picked.json'), 'w'), indent=1)
print('picked', len(res))
