"""Build site/data/cheats.json from the two cached source pages in raw-cheats/ (fetched once, politely).
Codes are copied verbatim (only whitespace runs collapsed); nothing is invented or corrected."""
import json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cheats_parse_pc import parse, lines_of
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); RC = os.path.join(ROOT, 'raw-cheats')
SRC = {'pc': dict(name='PokemonCoders', url='https://www.pokemoncoders.com/pokemon-emerald-cheats/'),
       'sc': dict(name='SuperCheats', url='https://www.supercheats.com/gameboyadvance/pokemon-emerald/13884/important-pokemon-emerald-game/')}
HX = r'[0-9A-Fa-fXxYyZz]'
CODE = re.compile(rf'^({HX}{{6,8}} ?{HX}{{4,8}})$')
CODE_LBL = re.compile(rf'^({HX}{{6,8}} {HX}{{4,8}})\s*(?:=|–|-)?\s*(.*[A-Za-z].*?)\s*\.?$')
IDROW = re.compile(r'^([0-9A-Fa-f]{3,4})\s*(?:=|–|-)\s*(.+?)\s*\.?$')
def is_code(s): return bool(CODE.match(s)) and bool(re.search(r'[0-9]', s) or re.fullmatch(r'[XYZxyz ]+', s))
dex = json.load(open(os.path.join(ROOT, 'site', 'data', 'dex.json')))
def norm(s): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower())
PN = {norm(p['n']): p['id'] for p in dex['pokemon'] if not p.get('form')}
PN.update({'nidoranfemale': 29, 'nidoranmale': 32, 'nidoranf': 29, 'nidoranm': 32, 'mrmime': 122, 'farfetchd': 83, 'hooh': 250})
IN = {norm(n): k for k, n in dex['items'].items()}
IN.update({'paralyzheal': IN.get('parlyzheal') or IN.get('paralyzeheal'), 'hrup': None})
MN = {norm(m['n']): m['id'] for m in dex['moves']}
LN = {}
for l in sorted(json.load(open(os.path.join(ROOT, 'site', 'data', 'enc.json')))['locations'], key=lambda l: l.get('r') != 3):
    LN.setdefault(norm(l['n']), l['id'])
def links(name):
    n = norm(re.sub(r'\(.*?\)|\[.*?\]', '', name)); out = {}
    m = re.match(r'^(?:TM|HM)\d+\s*=?\s*(.+)$', name.strip())
    if m and norm(m.group(1)) in MN: out['m'] = MN[norm(m.group(1))]
    if n in PN: out['p'] = PN[n]
    elif n in IN and IN[n]: out['i'] = IN[n]
    elif n in MN: out['m'] = MN[n]
    elif n in LN: out['l'] = LN[n]
    return out
def ctype(s):
    s = s.lower()
    if 'code breaker' in s or 'codebreaker' in s: return 'CodeBreaker'
    if 'gameshark' in s or 'action replay' in s: return 'GameShark v3 / Action Replay'
    return None
def fmt_type(lines):
    l = lines[0].replace(' ', '')
    return 'CodeBreaker' if len(l) == 12 else 'GameShark v3 / Action Replay' if len(l) == 16 else None
def build_entries(lines, title_type):
    E, cur, pend_type = [], None, title_type
    for i, l in enumerate(lines):
        t = ctype(l) if 'type' in l.lower() or 'breaker' in l.lower() else None
        if is_code(l):
            if E and E[-1][0] == 'c' and cur is E[-1] and lines[i - 1] and is_code(lines[i - 1]): cur[2].append(l); continue
            label = ''
            if E and E[-1][0] == 't' and len(E[-1][1]) <= 90 and not re.match(r'(?i)(how to|note|important|example|information|watch|this |more details)', E[-1][1]):
                label = E.pop()[1]
                if ctype(label): pend_type = ctype(label)
                label = re.sub(r'\(?Cheat type:[^)]*\)?', '', label).strip().rstrip(':').strip()
            cur = ['c', label, [l], pend_type]; E.append(cur); continue
        m = CODE_LBL.match(l)
        if m and re.search(r'[0-9]', m.group(1)) and not IDROW.match(l):
            cur = ['c', m.group(2).strip(), [m.group(1)], pend_type]; E.append(cur); continue
        m = IDROW.match(l)
        if m and not is_code(l):
            E.append(['i', m.group(1), m.group(2), links(m.group(2))]); cur = None; continue
        if t: pend_type = t
        E.append(['t', l]); cur = None
    for e in E:  # device label: stated on the page, else from the code's format
        if e[0] == 'c':
            if not e[3]: ft = fmt_type(e[2]); e[3] = (ft + ' (by format)') if ft else 'Unknown'
            e.append(links(e[1]) if e[1] else {})
    return E
CATS = [('master', 'Master codes'), ('wild', 'Wild Pokémon modifiers'), ('shiny', 'Shiny'), ('items', 'Items'), ('event', 'Key & event items'),
        ('money', 'Money & points'), ('wtw', 'Walk Through Walls'), ('exp', 'EXP'), ('battle', 'Battle'), ('teleport', 'Teleport / warp'), ('misc', 'Misc')]
def cat_of(t):
    t = t.lower()
    for k, kw in [('master', ['master code']), ('shiny', ['shiny']), ('wtw', ['walk through walls']), ('teleport', ['teleport', 'warp']),
                  ('event', ['key item']), ('exp', ['exp gain', 'infinite exp']),
                  ('money', ['money', 'battle points', '₽1', 'max price']),
                  ('wild', ['wild pokemon', 'legendary pokemon encounter', 'starter', 'nature modifier', 'battle legendary', 'gender modifier', 'level modifier', '31 ivs', 'pokerus']),
                  ('items', ['tms', 'item', 'rare candy', 'master ball', 'exp share', 'berries', 'potions', 'super rod', 'buy any']),
                  ('battle', ['catch', 'max stats', 'your turn', 'infinite pp', 'one hit', 'lose hp', 'stats to', 'move modifier', 'random battles'])]:
        if any(w in t for w in kw): return k
    return 'misc'
def clean_title(t):
    ty = None
    m = re.search(r'\((?:Cheat type:\s*)?([^)]*(?:GameShark|Action Replay|Code ?Breaker)[^)]*)\)', t, re.I)
    if m: ty = ctype(m.group(1)); t = t.replace(m.group(0), '')
    t = re.sub(r'🌟\s*NEW|NEW$', '', t); t = re.sub(r'\)p$', ')', t); t = re.sub(r'\s+p$', '', t.strip())
    return re.sub(r'\s+', ' ', t).strip(' -'), ty
cheats = []
for c in parse(os.path.join(RC, 'pokemoncoders.html')):
    t, ty = clean_title(c['title'])
    lines = c['lines']
    if lines and not ty and ctype(lines[0]) and len(lines[0]) < 40: ty = ctype(lines[0]); lines = lines[1:]
    shared = re.search(r'\((Shared by|Credit to)[^)]*\)', t)
    cheats.append(dict(t=t, ty=ty, src=['pc'], st='community' if c['section'].startswith('Community') else 'verified', cat=cat_of(t), e=build_entries(lines, ty)))
# SuperCheats: plain article, split at its headings
sc = lines_of(open(os.path.join(RC, 'supercheats.html'), encoding='utf-8', errors='replace').read())
a = next(i for i, l in enumerate(sc) if l.startswith('Collection of the most important')); b = next(i for i, l in enumerate(sc) if l.startswith('Thanks for reading'))
HEADS = ['Master Code:', 'Wild Pokemon Modifier:', 'Teleport Codes:', 'Buy Any Item:', 'No Random Battles:', 'Full lights in dark area (without using the move Flash):']
blocks, curb = [], None
for l in sc[a + 1:b]:
    if l in HEADS: curb = dict(t=l.rstrip(':'), lines=[]); blocks.append(curb)
    elif curb: curb['lines'].append(l)
for bl in blocks:
    t = bl['t'] if bl['t'] != 'Master Code' else 'Master code (GameShark v3 / Action Replay)'
    cheats.append(dict(t=t, ty=None, src=['sc'], st=None, cat='master' if bl['t'] == 'Master Code' else cat_of(t), e=build_entries(bl['lines'], None)))
# dedupe identical code groups across the sites (not the shared master codes, which many cheats repeat on purpose)
sig = lambda g: tuple(x.replace(' ', '').upper() for x in g[2])
pcsig = {}
for c in cheats:
    if 'pc' in c['src']:
        for e in c['e']:
            if e[0] == 'c': pcsig.setdefault(sig(e), []).append(c)
dupes = []
MASTERS = {('D8BAE4D94864DCE5', 'A86CDBA519BA49B3'), ('B749822BCE9BFAC1', 'A86CDBA519BA49B3')}
for c in cheats:
    if c['src'] != ['sc']: continue
    keep = []
    for e in c['e']:
        if e[0] == 'c' and sig(e) in pcsig and sig(e) not in MASTERS:
            for pc in pcsig[sig(e)]:
                if 'sc' not in pc['src']: pc['src'].append('sc')
            dupes.append((c['t'], e[1], ' / '.join(e[2]), pcsig[sig(e)][0]['t'])); continue
        keep.append(e)
    c['e'] = keep
cheats = [c for c in cheats if any(e[0] == 'c' for e in c['e'])]
# index of every master code the other cheats ask for (copied from those cheats; the cheats themselves keep their copy too)
idx = {}
for c in cheats:
    prev = None
    for e in c['e']:
        if e[0] == 'c' and (re.search(r'(?i)master ?code', e[1]) or (prev and prev[0] == 't' and re.search(r'(?i)master code', prev[1]))):
            g = idx.setdefault(sig(e), dict(lines=e[2], ty=e[3], used=[], src=set()))
            if c['t'] not in g['used']: g['used'].append(c['t'])
            g['src'].update(c['src'])
        prev = e
idx = [g for g in idx.values() if not any(u.startswith('Master code') for u in g['used']) or len(g['used']) > 1]
cheats.insert(1 if cheats[0]['cat'] == 'master' else 0, dict(t='Master codes used by other cheats', ty=None, src=sorted(set().union(*[g['src'] for g in idx])), st=None, cat='master', derived=True,
    e=[['t', 'Collected from the cheats below that say they need a master code. Use the one each cheat names; they are device-specific and not interchangeable.']] +
      [['c', 'Used by: ' + '; '.join(g['used']), g['lines'], g['ty'], {}] for g in idx]))
for i, c in enumerate(cheats): c['id'] = i
pt = open(os.path.join(RC, 'pokemoncoders.txt'), encoding='utf-8').read().split('\n')
k = [i for i, l in enumerate(pt) if l.strip() == 'Before You Use Any Pokemon Emerald Cheat'][-1]
warn = [l.strip() for l in pt[k + 1:k + 12] if '–' in l][:5]
SRC['pc']['verified'] = next((l.strip() for l in pt if l.startswith('Codes last verified')), None)
out = dict(sources=SRC, warn=warn, cats=[dict(k=k, n=n, ids=[c['id'] for c in cheats if c['cat'] == k]) for k, n in CATS], cheats=cheats)
json.dump(out, open(os.path.join(ROOT, 'site', 'data', 'cheats.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
groups = lambda c: sum(1 for e in c['e'] if e[0] == 'c')
for k, n in CATS:
    cs = [c for c in cheats if c['cat'] == k]; print(f"{n}: {len(cs)} cheats, {sum(groups(c) for c in cs)} code entries")
print('dupes removed from SuperCheats:', len(dupes)); [print('  ', d) for d in dupes[:30]]
unl = [(c['t'], e[2]) for c in cheats for e in c['e'] if e[0] == 'i' and not e[3]]
print('id rows without link:', len(unl), unl[:40])
print('bytes', os.path.getsize(os.path.join(ROOT, 'site', 'data', 'cheats.json')))
