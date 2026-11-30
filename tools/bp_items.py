"""Parse Gen I-III item lists from cached Bulbapedia location pages (Items sections, {{itemlist}} rows).
Output: site/data/litems.json {locId: [[itemKey, [versionIds], how, note], ...]}, itemKey = PokeAPI item id (str) or 'm<moveId>' for TM/HM rows
or 'n:<name>' when no PokeAPI match. Also adds new item names/descriptions to dex.json items/itemDesc."""
import json, glob, re, os, csv, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bp_parse import clean, strip_tpl
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
pages = {}
for f in glob.glob(os.path.join(ROOT, 'raw-bulbapedia', 'pages', '*.json')):
    r = json.load(open(f)); pages[r['title']] = r
plan = json.load(open(os.path.join(ROOT, 'raw-maps', 'plan.json')))
dex = json.load(open(os.path.join(ROOT, 'site', 'data', 'dex.json')))
R = os.path.join(ROOT, 'raw', 'csv') + '/'
names = {r['item_id']: r['name'] for r in csv.DictReader(open(R + 'item_names.csv')) if r['local_language_id'] == '9'}
prose = {r['item_id']: r['short_effect'] for r in csv.DictReader(open(R + 'item_prose.csv')) if r['local_language_id'] == '9'}
gen = collections.defaultdict(lambda: 99)
for r in csv.DictReader(open(R + 'item_game_indices.csv')): gen[r['item_id']] = min(gen[r['item_id']], int(r['generation_id']))
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower().replace('é', 'e').replace('poke', 'poke'))
byname = {}
for i, n in names.items():
    k = norm(n)
    if k not in byname or gen[i] < gen[byname[k]]: byname[k] = i
ALIAS = {'thunderstone': 'thunderstone', 'kingsrock': 'kingsrock', 'tinymushroom': 'tinymushroom', 'silverpowder': 'silverpowder', 'blackglasses': 'blackglasses', 'nevermeltice': 'nevermeltice', 'twistedspoon': 'twistedspoon', 'deepseatooth': 'deepseatooth', 'deepseascale': 'deepseascale', 'parlyzheal': 'paralyzeheal', 'exppshare': 'expshare', 'expshare': 'expshare', 'pokedoll': 'pokedoll', 'tm': '', 'elixer': 'elixir', 'maxelixer': 'maxelixir', 'xdefend': 'xdefense', 'xspecial': 'xspatk', 'stick': 'leek', 'whtapricorn': 'whiteapricorn', 'bluapricorn': 'blueapricorn', 'blkapricorn': 'blackapricorn', 'pnkapricorn': 'pinkapricorn', 'grnapricorn': 'greenapricorn', 'ylwapricorn': 'yellowapricorn', 'pinkbow': 'pinkbow', 'mysteryberry': 'mysteryberry'}
moves = {norm(m['n']): m['id'] for m in dex['moves']}
OLD_MOVE = {'softboiled': 'softboiled', 'thunderpunch': 'thunderpunch', 'solarbeam': 'solarbeam', 'dynamicpunch': 'dynamicpunch', 'hijumpkick': 'highjumpkick', 'vicegrip': 'visegrip', 'faintattack': 'feintattack', 'smellingsalt': 'smellingsalts', 'selfdestruct': 'selfdestruct', 'doubleslap': 'doubleslap'}
V = {'R': 1, 'B': 2, 'Y': 3, 'G': 4, 'S': 5, 'C': 6, 'Ru': 7, 'Sa': 8, 'E': 9, 'FR': 10, 'LG': 11, 'Colo': 19, 'XD': 20}
MOVES_HM = re.compile(r'\{\{m\|(Surf|Cut|Strength|Rock Smash|Waterfall|Dive|Flash|Rock Climb|Whirlpool|Fly)\}\}')
def split_args(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '{[': depth += 1
        elif ch in '}]': depth -= 1
        if ch == '|' and depth == 0: out.append(cur); cur = ''
        else: cur += ch
    out.append(cur); return out
annotated = {}
res, unmatched, stats = {}, collections.Counter(), collections.Counter()
from bp_common import SUBPAGES, PAGE2LID
SOURCES = [(lid, v['page'], '') for lid, v in plan.items()] + [(PAGE2LID[p], p, p) for p in SUBPAGES if PAGE2LID.get(p)]
for lid, pg, prefix in SOURCES:
    c = (pages.get(pg) or {}).get('content') or ''
    m = re.search(r'^(={2,3})\s*Items\s*=+\s*$', c, re.M)
    if not m: continue
    lvl = len(m.group(1)); rest = c[m.end():]
    e = re.search(r'^={2,%d}[^=].*?=+\s*$' % lvl, rest, re.M)
    sec = rest[:e.start()] if e else rest
    ann = re.findall(r'File:([^|\]]*annotated[^|\]]*)', sec)
    if ann and not prefix: annotated[lid] = ann
    heading, rows = '', []
    for line in sec.splitlines():
        h = re.match(r'^(={3,6})\s*(.*?)\s*\1\s*$', line)
        if h: heading = h.group(2); continue
        im = re.match(r'\{\{[Ii]temlist\|(.*)\}\}\s*$', line.strip())
        if not im: continue
        a = split_args(im.group(1))
        item, desc = a[0].strip(), (a[1] if len(a) > 1 else '')
        kw = {x.split('=', 1)[0].strip(): x.split('=', 1)[1] for x in a[2:] if '=' in x}
        vs = sorted(V[k] for k, val in kw.items() if k in V and val.strip().lower() == 'yes')
        if not vs: continue
        disp = kw.get('display', '')
        key = None
        tm = re.search(r'\{\{(TM|HM)\|(\d+)\|([^}|]+)', disp)
        if tm:
            mv = moves.get(OLD_MOVE.get(norm(tm.group(3)), norm(tm.group(3))))
            label = f"{tm.group(1)}{tm.group(2)} {tm.group(3)}"
            key = f'm{mv}:{label}' if mv else f'n:{label}'
        else:
            nm = clean(disp) if disp else item
            qty = re.search(r'×\s*(\d+)', nm) or re.match(r'^(\d+)\s', nm)
            nm = re.sub(r'\s*×\s*\d+$', '', nm).strip()
            if re.match(r'^coins?( \(game corner\))?$', item.strip().lower()) or re.search(r'\{\{OBP\|Coin\|', disp): nm = 'Coins'
            k = norm(nm); k = ALIAS.get(k, k)
            iid = byname.get(k)
            key = iid if iid else f'n:{nm}'
            if not iid: unmatched[nm] += 1
        d = clean(desc)
        if not tm and qty: d = f'×{qty.group(1)} · {d}'
        low = (d + ' ' + heading).lower()
        if 'hidden' in low or 'itemfinder' in low: how = 'Hidden'
        elif re.match(r'(berries from|random berr|berry master|if the player)', heading.lower()) or 'rewards' in heading.lower(): how = 'Gift / NPC'
        elif heading.lower().startswith(('berry plant', 'berry tree')) or 'berry tree' in low or 'loamy soil' in low or 'soft soil' in low: how = 'Berry tree'
        elif 'rock smash' in heading.lower() or 'smashing' in low: how = 'Rock Smash'
        elif re.match(r'(gift|received|reward|from |given|obtained from|talk|win|prize|buy|purchase|exchange|trade)', d.lower()) or ' from the ' in d.lower()[:40] or 'prize' in heading.lower(): how = 'Gift / NPC'
        elif 'underwater' in heading.lower() or 'dive' in low: how = 'Underwater (Dive)'
        else: how = 'Visible'
        req = sorted(set(MOVES_HM.findall(desc)))
        if req and how in ('Visible', 'Hidden'): how += ' · needs ' + '/'.join(req)
        note = re.sub(r"\s*\(hidden\)", '', d).strip()
        if heading and heading.lower() not in ('items', 'generation i', 'generation ii', 'generation iii'): note = f'{heading}: {note}' if note else heading
        if prefix: note = f'{prefix} · {note}' if note else prefix
        rows.append([key, vs, how, note[:180]])
        stats['rows'] += 1
    if rows: res.setdefault(lid, []).extend(rows)
# extend item names/desc used anywhere
items = dex['items']; desc = dex.setdefault('itemDesc', {})
for rows in res.values():
    for r in rows:
        if not r[0].startswith(('m', 'n:')): items.setdefault(r[0], names[r[0]])
for i in items: desc.setdefault(i, prose.get(i, ''))
json.dump(dex, open(os.path.join(ROOT, 'site', 'data', 'dex.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(annotated, open(os.path.join(ROOT, 'raw-maps', 'annotated.json'), 'w'), indent=1)
json.dump(res, open(os.path.join(ROOT, 'site', 'data', 'litems.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('locations with Gen I-III item data:', len(res), '/', len(plan), '| rows:', stats['rows'], '| items:', len(items))
print('unmatched names (kept as text):', unmatched.most_common(40))
