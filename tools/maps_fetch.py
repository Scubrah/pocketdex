"""Find & download Bulbapedia location maps (Gen III-era preferred) + town-map highlight images.
Polite: sequential, >=1.3s between requests, everything cached under raw-maps/ (and raw-bulbapedia/ for wikitext)."""
import json, os, re, sys, time, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bp_fetch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
RM = os.path.join(ROOT, 'raw-maps'); FILES = os.path.join(RM, 'files')
ARCH = 'https://archives.bulbagarden.net/w/api.php'
DELAY = 1.3
REGION = {1: 'Kanto', 2: 'Johto', 3: 'Hoenn', 11: 'Orre'}
OVERRIDE = {(1, 'Safari Zone'): 'Kanto Safari Zone', (3, 'Safari Zone'): 'Hoenn Safari Zone', (1, 'Victory Road'): 'Victory Road (Kanto)',
    (3, 'Victory Road'): 'Victory Road (Hoenn)', (2, 'Victory Road'): 'Victory Road (Kanto)', (3, 'Magma Hideout'): 'Magma Hideout (Jagged Pass)',
    (3, 'Mirage Island'): 'Mirage Island (Generation III)', (1, 'Viapos Chamber'): 'Tanoby Chambers', (1, 'Kanto Underground Path'): 'Underground Path (Kanto)'}
MAIN_OVERRIDE = {"Dragon's Den": 'Dragons Den GS.png', 'Sprout Tower': 'Sprout Tower 1F GS.png', 'Bell Tower': 'Tin Tower 1F GSC.png', 'Ilex Forest': 'HGSS Ilex Forest-Day.png'}
SKIP = {'Kanto Pokecenter', 'Hoenn Pokecenter'}
enc = json.load(open(os.path.join(ROOT, 'site', 'data', 'enc.json')))
locs = [l for l in enc['locations'] if l['r'] in REGION and not l['n'].startswith('Roaming') and l['n'] not in SKIP]
def title_for(l):
    if (l['r'], l['n']) in OVERRIDE: return OVERRIDE[(l['r'], l['n'])]
    m = re.match(r'^(?:Sea )?Route (\d+)$', l['n'])
    if m: return f"{REGION[l['r']]} Route {m.group(1)}"
    return l['n']
def page(t):
    bp_fetch.fetch([t]); return bp_fetch.cached(t)
def is_disambig(c): return bool(re.search(r'\{\{\s*(disambig|dab)', c or '', re.I)) or 'may refer to' in (c or '')[:3000]
def infobox_params(c):
    m = re.search(r'\{\{\s*(Route infobox|Infobox location|Location infobox|Infobox Location|Town infobox|City infobox)(.*?)\n\}\}', c or '', re.S | re.I)
    if not m: return {}
    out = {}
    for line in m.group(2).split('\n|'):
        if '=' in line:
            k, v = line.split('=', 1); out[k.strip().lstrip('|')] = v.strip()
    return out
PREF = {1: ['imageIII', 'imageI', 'imageII', 'image'], 2: ['imageII', 'imageIV', 'image'], 3: ['imageIII', 'image'], 11: ['image']}
TAGS = {1: r'(FRLG|RBY|RB|Y)', 2: r'(GSC|GS|C)', 3: r'(RSE|RS|E)', 11: r'(Colo|XD|Colosseum)'}
plan = {}
for l in locs:
    t = title_for(l); p = page(t)
    if p['missing'] or is_disambig(p['content']) or not infobox_params(p['content']):
        t2 = f"{l['n']} ({REGION[l['r']]})"; p2 = page(t2)
        if not p2['missing']: t, p = t2, p2
    c = p['content'] or ''
    ib = infobox_params(c)
    main = next((ib[k] for k in PREF[l['r']] if ib.get(k)), None)
    clean = lambda s: re.sub(r'\[\[|\]\]|^File:', '', s.split('|')[0]).strip() if s else s
    main = clean(main)
    if main and '{{' in main: main = None
    tagged = main and re.search(TAGS[l['r']] + r'\.png$', main)
    if not tagged:  # scan body for a Gen-appropriate layout image
        cands = re.findall(r'(?:File|Image):([^|\]\n]+?' + TAGS[l['r']] + r'\.png)', c)
        cands = [x[0] for x in cands if 'Map' not in x[0] and not re.search(r'(sprite|Spr|VS|OD|artwork|Dream|anime|Battle)', x[0], re.I)]
        name_cands = [x for x in cands if l['n'].split(' (')[0].replace('.', '').split()[0] in x.replace('.', '')]
        if name_cands: main = name_cands[0]
    main = MAIN_OVERRIDE.get(l['n'], main)
    rmap = clean(ib.get('map')) or None
    rcands = [rmap] if rmap else []
    rcands += [f"{t} Map.png", f"Sevii Islands {l['n']} Map.png", f"{l['n']} Map.png", f"{REGION[l['r']]} {l['n'].replace('.', '')} Map.png", f"{REGION[l['r']]} {l['n']} Map.png"]
    plan[l['id']] = dict(n=l['n'], page=p['title'] if not p['missing'] else None, main=main, region_cands=list(dict.fromkeys(x for x in rcands if x)))
json.dump(plan, open(os.path.join(RM, 'plan.json'), 'w'), indent=1, ensure_ascii=False)
print('pages resolved:', sum(1 for v in plan.values() if v['page']), '/', len(plan), ' with main image:', sum(1 for v in plan.values() if v['main']), flush=True)
# imageinfo lookups (cached)
infop = os.path.join(RM, 'imageinfo.json'); info = json.load(open(infop)) if os.path.exists(infop) else {}
want = sorted({v['main'] for v in plan.values() if v['main']} | {x for v in plan.values() for x in v['region_cands']})
todo = [f for f in want if f not in info]
for i in range(0, len(todo), 20):
    batch = todo[i:i + 20]
    q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'formatversion': '2', 'prop': 'imageinfo', 'iiprop': 'url|size', 'redirects': '1', 'titles': '|'.join('File:' + f for f in batch)})
    data = json.load(urllib.request.urlopen(urllib.request.Request(ARCH + '?' + q, headers={'User-Agent': bp_fetch.UA}), timeout=60))
    norm = {n['to']: n['from'] for n in data['query'].get('normalized', [])}
    red = {r['to']: r['from'] for r in data['query'].get('redirects', [])}
    for pg in data['query']['pages']:
        t = pg['title']; src = red.get(t, t); src = norm.get(src, src)
        key = src[5:] if src.startswith('File:') else src
        ii = pg.get('imageinfo')
        info[key] = ii[0] if ii else None
    for f in batch: info.setdefault(f, None)
    json.dump(info, open(infop, 'w'), indent=1); print('imageinfo', i + len(batch), '/', len(todo), flush=True); time.sleep(DELAY)
# downloads
dl = []
for lid, v in plan.items():
    if v['main'] and info.get(v['main']): dl.append(v['main'])
    r = next((x for x in v['region_cands'] if info.get(x)), None); v['region'] = r
    if r: dl.append(r)
json.dump(plan, open(os.path.join(RM, 'plan.json'), 'w'), indent=1, ensure_ascii=False)
dl = list(dict.fromkeys(dl)); print('files to have:', len(dl), flush=True)
for n, f in enumerate(dl):
    out = os.path.join(FILES, f.replace('/', '_'))
    if os.path.exists(out): continue
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(info[f]['url'], headers={'User-Agent': bp_fetch.UA}), timeout=60).read()
            open(out, 'wb').write(data); break
        except Exception as e:
            print('retry', f, e, flush=True); time.sleep(20 * (attempt + 1))
    if n % 20 == 0: print('downloaded', n, '/', len(dl), flush=True)
    time.sleep(DELAY)
print('DONE', flush=True)
