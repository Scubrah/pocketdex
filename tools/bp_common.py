"""Shared helpers for Bulbapedia parsing (v4): cached pages, wikitable grid, version detection, location/item/move resolvers."""
import json, glob, os, re, csv, collections, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bp_parse import clean, strip_tpl
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PAGES = {}
for f in glob.glob(os.path.join(ROOT, 'raw-bulbapedia', 'pages', '*.json')):
    r = json.load(open(f))
    if r.get('content'): PAGES.setdefault(r['title'], r); PAGES.setdefault(r['requested'], r)
def page(t): return (PAGES.get(t) or {}).get('content') or ''
PLAN = json.load(open(os.path.join(ROOT, 'raw-maps', 'plan.json')))
ENC = json.load(open(os.path.join(ROOT, 'site', 'data', 'enc.json')))
DEX = json.load(open(os.path.join(ROOT, 'site', 'data', 'dex.json')))
LOCS = {str(l['id']): l for l in ENC['locations']}
REGION_NAME = {1: 'Kanto', 2: 'Johto', 3: 'Hoenn', 11: 'Orre'}
R = os.path.join(ROOT, 'raw', 'csv') + '/'
ITEM_NAMES = {r['item_id']: r['name'] for r in csv.DictReader(open(R + 'item_names.csv')) if r['local_language_id'] == '9'}
ITEM_PROSE = {r['item_id']: r['short_effect'] for r in csv.DictReader(open(R + 'item_prose.csv')) if r['local_language_id'] == '9'}
ITEM_GEN = collections.defaultdict(lambda: 99)
for r in csv.DictReader(open(R + 'item_game_indices.csv')): ITEM_GEN[r['item_id']] = min(ITEM_GEN[r['item_id']], int(r['generation_id']))
def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower().replace('é', 'e'))
BYNAME = {}
for i, n in ITEM_NAMES.items():
    k = norm(n)
    if k not in BYNAME or ITEM_GEN[i] < ITEM_GEN[BYNAME[k]]: BYNAME[k] = i
ALIAS = {'elixer': 'elixir', 'maxelixer': 'maxelixir', 'xdefend': 'xdefense', 'xspecial': 'xspatk', 'stick': 'leek', 'whtapricorn': 'whiteapricorn',
         'bluapricorn': 'blueapricorn', 'blkapricorn': 'blackapricorn', 'pnkapricorn': 'pinkapricorn', 'grnapricorn': 'greenapricorn', 'ylwapricorn': 'yellowapricorn',
         'pokeballitem': 'pokeball', 'parlyzheal': 'paralyzeheal', 'coingamecorner': 'coin', 'mushroomitem': 'tinymushroom'}
MOVES = {norm(m['n']): m['id'] for m in DEX['moves']}
OLD_MOVE = {'hijumpkick': 'highjumpkick', 'vicegrip': 'visegrip', 'faintattack': 'feintattack', 'smellingsalt': 'smellingsalts', 'sandattack': 'sandattack'}
def move_id(n): k = norm(html.unescape(clean(n))); return MOVES.get(OLD_MOVE.get(k, k))
SPECIES = {norm(p['n']): p['id'] for p in DEX['pokemon'] if not p.get('form')}
SPECIES.update({'nidoranf': 29, 'nidoranm': 32, 'nidoran': 29})
def species_id(n):
    n = clean(n).replace('♀', 'f').replace('♂', 'm'); return SPECIES.get(norm(n))
def item_key(name, gen=3):
    """-> (key, display) ; key = PokeAPI item id | 'm<move>:TMxx Name' | 'n:<name>'"""
    name = html.unescape(clean(name)).replace('\xa0', ' ').strip()
    tm = re.match(r'^(TM|HM)\s*0*(\d+)\b\s*(.*)$', name)
    if tm and '|' in tm.group(3): tm = None
    if tm and tm.group(3):
        mv = move_id(tm.group(3)); label = f'{tm.group(1)}{int(tm.group(2)):02d} {clean(tm.group(3))}'
        return (f'm{mv}:{label}' if mv else f'n:{label}'), label
    base = re.sub(r'\s*\((item|Game Corner)\)$', '', name)
    base = re.sub(r'\s*×\s*\d+$', '', base).strip()
    k = norm(base); k = ALIAS.get(k, k)
    iid = BYNAME.get(k)
    return (iid if iid else f'n:{base}'), base
# ---------- versions ----------
GAMEWORDS = [(r'\bFireRed\b|\bFRLG\b|\bFR\b', [10]), (r'\bLeafGreen\b|\bFRLG\b|\bLG\b', [11]), (r'(?<!Fire)\bRed\b|\bRBY?\b|\bRGB\b', [1]),
    (r'\bBlue\b|\bRBY?\b|\bRGB\b', [2]), (r'\bYellow\b|\bRBY\b|(?<![\w/])Y(?![\w])', [3]), (r'(?<!Heart)\bGold\b|\bGSC?\b', [4]), (r'(?<!Soul)\bSilver\b|\bGSC?\b', [5]),
    (r'\bCrystal\b|\bGSC\b|(?<![\w/])C(?![\w])', [6]), (r'(?<!Omega )\bRuby\b|\bRSE?\b', [7]), (r'(?<!Alpha )\bSapphire\b|\bRSE?\b', [8]), (r'\bEmerald\b|\bRSE\b|(?<![\w/])E(?![\w])', [9]),
    (r'\bColosseum\b|\bColo\b', [19]), (r'\bXD\b', [20])]
LATER = r'HeartGold|SoulSilver|HGSS|Omega Ruby|Alpha Sapphire|ORAS|Diamond|Pearl|Platinum|DPPt|Black|White|\bX and Y\b|\bXY\b|Sun and Moon|Let\'s Go|\bLGPE\b|\bPE\b|Sword|Shield|Scarlet|Violet|Brilliant|Legends|Stadium'
ROMAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9}
def gen_versions(g, region):
    if g == 1: return [1, 2, 3] if region in (1, None) else []
    if g == 2: return [4, 5, 6] if region in (1, 2, None) else []
    if g == 3: return {1: [10, 11], 3: [7, 8, 9], 11: [19, 20]}.get(region, [7, 8, 9, 10, 11] if region is None else [])
    return []
def versions_in(text, region=None):
    """None = no version info in text; [] = only later games/gens mentioned."""
    t = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', text or '')
    def _r(m):
        parts = m.group(1).split('|'); nm = parts[0].strip().lower()
        if nm.endswith(('v2',)) or nm in ('game2', 'game3'): return ' ' + ' '.join(parts[1:]) + ' '
        if nm in ('color', 'color2', 'game', 'pkmn', 'g', 'v', 'gameabbrev') or nm.startswith('gameabbrev'): return ' ' + parts[-1] + ' '
        return ' '
    for _ in range(6):
        if '{{' not in t: break
        t = re.sub(r'\{\{([^{}]*)\}\}', _r, t)
    if 'Pocket Monsters' in t and not re.search(r'Pokémon (Red|Blue|Yellow|Green)\b', t): return []
    if re.search(r'\(Japan(?:ese)?\)|Japanese', t) and not re.search(r'Western|English', t): return []
    vs = set()
    for m in re.finditer(r'Generations?\s+((?:[IVX]+(?:\s*(?:,|and|&|to|–|-)\s*)?)+)', t):
        parts = re.findall(r'[IVX]+', m.group(1))
        if re.search(r'\bto\b|–|-', m.group(1)) and len(parts) == 2: parts = [k for k, v in ROMAN.items() if ROMAN[parts[0]] <= v <= ROMAN[parts[1]]]
        for p in parts: vs.update(gen_versions(ROMAN.get(p, 0), region))
    for m in re.finditer(r'\bGen\.?\s*([IVX]+)', t): vs.update(gen_versions(ROMAN.get(m.group(1), 0), region))
    t2 = re.sub(LATER, ' ', t)
    for rx, v in GAMEWORDS:
        if re.search(rx, t2): vs.update(v)
    if vs: return sorted(vs)
    if re.search(LATER, t) or re.search(r'Generations?\s+(IV|V|VI|VII|VIII|IX)\b', t): return []
    return None
REGION_GAMES = {1: [1, 2, 3, 4, 5, 6, 10, 11], 2: [4, 5, 6], 3: [7, 8, 9], 11: [19, 20]}
SEVII = {'One Island', 'Two Island', 'Three Island', 'Four Island', 'Five Island', 'Six Island', 'Seven Island', 'Trainer Tower', 'Joyful Game Corner'}
def default_versions(lid):
    l = LOCS.get(str(lid));
    if not l: return None
    if l['n'] in SEVII: return [10, 11]
    if l['r'] in (2, 3, 11): return REGION_GAMES[l['r']]
    return None
# ---------- wikitables ----------
def split_top(s, sep):
    out, depth, cur, i = [], 0, '', 0
    while i < len(s):
        if s.startswith('{{', i) or s.startswith('[[', i): depth += 1; cur += s[i:i + 2]; i += 2; continue
        if s.startswith('}}', i) or s.startswith(']]', i): depth -= 1; cur += s[i:i + 2]; i += 2; continue
        if depth <= 0 and s.startswith(sep, i): out.append(cur); cur = ''; i += len(sep); continue
        cur += s[i]; i += 1
    out.append(cur); return out
def parse_cell(raw):
    parts = split_top(raw, '|')
    if len(parts) > 1 and re.search(r'(style|rowspan|colspan|class|align|width)\s*=', parts[0]):
        attrs, content = parts[0], '|'.join(parts[1:])
    else: attrs, content = '', raw
    rs = re.search(r'rowspan\s*=\s*"?(\d+)', attrs); cs = re.search(r'colspan\s*=\s*"?(\d+)', attrs)
    return dict(t=content.strip(), a=attrs, rs=int(rs.group(1)) if rs else 1, cs=int(cs.group(1)) if cs else 1)
def tables(text):
    """yield (start_offset, rows) where rows = list of dict(h=bool, style=str, cells=[content...]) with rowspans/colspans expanded."""
    for m in re.finditer(r'^\{\|.*?^\|\}', text, re.S | re.M):
        body = m.group(0); rows, cur, style = [], None, ''
        lines = body.split('\n')[1:-1]
        buf = []
        for ln in lines:  # join continuation lines into previous cell
            if ln.startswith(('|', '!')) or not buf: buf.append(ln)
            else: buf[-1] += '\n' + ln
        for ln in buf:
            if ln.startswith('|-'):
                cur = dict(h=False, style=ln[2:], cells=[]); rows.append(cur); continue
            if ln.startswith('|+'): continue
            if cur is None: cur = dict(h=False, style='', cells=[]); rows.append(cur)
            if ln.startswith('!'):
                cur['h'] = True; cells = split_top(ln[1:], '!!')
            elif ln.startswith('|'): cells = split_top(ln[1:], '||')
            else: continue
            cur['cells'] += [parse_cell(c) for c in cells]
        rows = [r for r in rows if r['cells']]
        # expand spans
        grid, pending = [], {}
        for r in rows:
            out, col, it = [], 0, iter(r['cells'])
            cells = list(r['cells']); ci = 0
            while ci < len(cells) or col in pending:
                if col in pending:
                    c, left = pending[col]; out.append(c['t'])
                    if left > 1: pending[col] = (c, left - 1)
                    else: del pending[col]
                    col += 1; continue
                c = cells[ci]; ci += 1
                for k in range(c['cs']):
                    out.append(c['t'])
                    if c['rs'] > 1: pending[col] = (c, c['rs'] - 1)
                    col += 1
            grid.append(dict(h=r['h'], style=r['style'] + ' ' + ' '.join(c['a'] for c in r['cells']), cells=out))
        yield m.start(), grid
def headings_at(text, pos):
    return [re.sub(r'\{\{anchor\|[^}]*\}\}', '', h).strip() for h in _headings_at(text, pos)]
def _headings_at(text, pos):
    """heading path (level -> title) in effect at pos"""
    path = {}
    for m in re.finditer(r'^(={2,6})\s*(.*?)\s*\1\s*$', text[:pos], re.M):
        lv = len(m.group(1)); path = {k: v for k, v in path.items() if k < lv}; path[lv] = m.group(2)
    return [path[k] for k in sorted(path)]
# ---------- locations ----------
SUBPAGES = {  # Bulbapedia building/sub-pages folded into a town/route page: page -> (town location name, region)
    'Celadon Department Store': ('Celadon City', 1), 'Celadon Game Corner': ('Celadon City', 1), 'Team Rocket Hideout': ('Celadon City', 1),
    'Celadon Condominiums': ('Celadon City', 1), 'Celadon Gym': ('Celadon City', 1), 'Silph Co.': ('Saffron City', 1), 'Fighting Dojo': ('Saffron City', 1),
    'Saffron Gym': ('Saffron City', 1), 'Pokémon Fan Club': ('Vermilion City', 1), 'Vermilion Gym': ('Vermilion City', 1), 'Pewter Museum of Science': ('Pewter City', 1),
    'Pewter Gym': ('Pewter City', 1), 'Cinnabar Lab': ('Cinnabar Island', 1), 'Cinnabar Gym': ('Cinnabar Island', 1), 'Cerulean Gym': ('Cerulean City', 1),
    'Fuchsia Gym': ('Fuchsia City', 1), 'Viridian Gym': ('Viridian City', 1), 'Joyful Game Corner': ('Two Island', 1), 'Sea Cottage': ('Route 25', 1),
    'Goldenrod Department Store': ('Goldenrod City', 2), 'Goldenrod Game Corner': ('Goldenrod City', 2), 'Goldenrod Radio Tower': ('Goldenrod City', 2),
    'Goldenrod Gym': ('Goldenrod City', 2), 'Violet Gym': ('Violet City', 2), 'Azalea Gym': ('Azalea Town', 2), 'Ecruteak Gym': ('Ecruteak City', 2),
    'Cianwood Gym': ('Cianwood City', 2), 'Olivine Gym': ('Olivine City', 2), 'Mahogany Gym': ('Mahogany Town', 2), 'Blackthorn Gym': ('Blackthorn City', 2),
    'Lilycove Department Store': ('Lilycove City', 3), 'Mauville Game Corner': ('Mauville City', 3), 'Devon Corporation': ('Rustboro City', 3),
    'Mossdeep Space Center': ('Mossdeep City', 3), 'Trick House': ('Route 110', 3), 'Weather Institute': ('Route 119', 3), 'Trainer Hill': ('Route 111', 3),
    'Battle Tower (Generation III)': ('Hoenn Battle Frontier', 3), 'Rustboro Gym': ('Rustboro City', 3), 'Dewford Gym': ('Dewford Town', 3),
    'Mauville Gym': ('Mauville City', 3), 'Lavaridge Gym': ('Lavaridge Town', 3), 'Petalburg Gym': ('Petalburg City', 3), 'Fortree Gym': ('Fortree City', 3),
    'Mossdeep Gym': ('Mossdeep City', 3), 'Sootopolis Gym': ('Sootopolis City', 3),
    'Pokémon League (Hoenn)': ('Ever Grande City', 3), 'Goldenrod Tunnel': ('Goldenrod City', 2),
}
EXTRA_ALIAS = {'Professor Oak\'s Laboratory': ('Pallet Town', 1), "Oak's Lab": ('Pallet Town', 1), 'Pokémon Tower': ('Pokémon Tower', 1), 'Underground Path': ('Kanto Underground Path', 1),
    'Kanto Routes 5–6': ('Kanto Underground Path', 1), 'Mr. Psychic\'s house': ('Saffron City', 1), 'Copycat\'s house': ('Saffron City', 1), 'Pokémon League': (None, None),
    'Cerulean Cave': ('Cerulean Cave', 1), 'Cape Brink': ('Cape Brink', 1), 'Mt. Ember': ('Mt. Ember', 1), "Bill's house": ('Route 25', 1),
    'Safari Zone': (None, None), 'Indigo Plateau': ('Indigo Plateau', 1), 'Ever Grande City': ('Ever Grande City', 3), 'Battle Frontier': ('Hoenn Battle Frontier', 3),
    'Battle Frontier (Generation III)': ('Hoenn Battle Frontier', 3), 'Weather Institute': ('Route 119', 3), 'Pokémon Lab': ('Cinnabar Island', 1),
    'Route 5': ('Route 5', 1), 'Contest Hall': (None, None), 'Pokémon HQ Lab': ('Pokémon HQ Lab', 11), 'Mt. Battle': ('Mt. Battle', 11)}
NAME2LID = collections.defaultdict(list)
for l in ENC['locations']: NAME2LID[l['n']].append((l['r'], str(l['id'])))
PAGE2LID = {v['page']: k for k, v in PLAN.items() if v.get('page')}
def lid_by_name(n, region=None):
    c = NAME2LID.get(n) or []
    for r, i in c:
        if region in (None, r): return i
    return c[0][1] if c else None
for p, (n, r) in SUBPAGES.items(): PAGE2LID.setdefault(p, lid_by_name(n, r))
def resolve_target(t, region=None):
    t = t.split('#')[0].strip()
    if not t: return None
    if t in PAGE2LID and PAGE2LID[t]: return PAGE2LID[t]
    m = re.match(r'^(Kanto|Johto|Hoenn) Route (\d+)$', t)
    if m: return lid_by_name(('Sea Route ' if False else 'Route ') + m.group(2), {'Kanto': 1, 'Johto': 2, 'Hoenn': 3}[m.group(1)]) or lid_by_name('Sea Route ' + m.group(2))
    if t in EXTRA_ALIAS:
        n, r = EXTRA_ALIAS[t]; return lid_by_name(n, r) if n else None
    t2 = re.sub(r'\s*\((Kanto|Johto|Hoenn|Orre|town|city|Generation III|location)\)$', '', t)
    rg = {'Kanto': 1, 'Johto': 2, 'Hoenn': 3, 'Orre': 11}.get((re.search(r'\((Kanto|Johto|Hoenn|Orre)\)', t) or [None, None])[1], region)
    return lid_by_name(t2, rg)
def resolve_loc(text, region=None):
    """first resolvable location reference in a wikitext snippet -> lid (str) or None"""
    cands = []
    for m in re.finditer(r'\{\{\s*rtn?\|(\d+)\|(\w+)[^}]*\}\}|\{\{\s*(?:OBP|DL|gdis|tc)\|([^|}]+)(?:\|([^|}]*))?[^}]*\}\}|\{\{\s*(ka|jo|ho)\|([^|}]+)[^}]*\}\}|\[\[([^\]|]+)(?:\|[^\]]*)?\]\]', text or ''):
        if m.group(1): cands.append(f'{m.group(2)} Route {m.group(1)}')
        elif m.group(3):
            x = m.group(3).strip(); y = (m.group(4) or '').strip()
            cands.append(x if y.lower() in ('', 'town', 'city', 'location') else f'{x} ({y})'); cands.append(x)
        elif m.group(5): cands.append(f"{m.group(6)} ({ {'ka': 'Kanto', 'jo': 'Johto', 'ho': 'Hoenn'}[m.group(5)] })"); cands.append(m.group(6))
        elif m.group(7): cands.append(m.group(7))
    for c in cands:
        r = resolve_target(c, region)
        if r: return r
    plain = clean(text or '')
    for n in sorted(NAME2LID, key=len, reverse=True):
        if len(n) > 5 and n in plain: return lid_by_name(n, region)
    return None
