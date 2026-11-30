"""v4: shops, gyms, Pokémon League, NPCs/services and places-of-interest text for Gen I-III locations, parsed from cached Bulbapedia pages.
Output site/data/places.json:
 shops  {lid: [{n: name, k: kind(mart|dept|prize|special), v: [versions], it: [[key, price, cur, note]]}]}   key: item key | 'p<pid>:<lv>' | 'n:<decoration>'
 gyms   {lid: [{g, leader, type, badge, eff, tm: [[key, [v]]], b: [{v, lbl, prize, mons: [[pid, lv, [moves], heldKey, ability]]}]}]}
 league {lid: [{who, cls, b: [...]}]}
 npcs   {lid: [{k: tutor|trade|gift|service, t: title, v: [v], d: detail, p: pid?, p2: pid?, m: moveId?}]}
 poi    {lid: [[heading, text]]}"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bp_common import *
from bp_parse import clean
OUT = os.path.join(ROOT, 'site', 'data')
stats = collections.Counter(); skipped = collections.Counter()
def gen_of(vs): return max({1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2}.get(v, 3) for v in vs)
def find_templates(text, name_rx):
    """yield (start, end, inner) for top-level {{name|...}} templates (brace-matched)"""
    for m in re.finditer(r'\{\{\s*(' + name_rx + r')\s*[|}\n]', text):
        i, depth = m.start(), 0
        j = i
        while j < len(text):
            if text.startswith('{{', j): depth += 1; j += 2; continue
            if text.startswith('}}', j):
                depth -= 1; j += 2
                if depth == 0: break
                continue
            j += 1
        yield m.start(), j, text[m.start() + 2:j - 2]
def args_of(inner):
    parts = split_top(inner, '|')[1:]
    pos = [p.strip() for p in parts if not re.match(r'^\s*[\w ]+\s*=', p)]
    kw = {p.split('=', 1)[0].strip(): p.split('=', 1)[1].strip() for p in parts if re.match(r'^\s*[\w ]+\s*=', p)}
    return pos, kw
def region_of(lid): return (LOCS.get(str(lid)) or {}).get('r')
def ctx_versions(text, pos, lid, extra='', default=False):
    r = region_of(lid)
    hm = list(re.finditer(r'^={2,6}[^=\n].*?=+\s*$', text[:pos], re.M))
    intro = text[hm[-1].end():pos] if hm else ''
    intro = re.sub(r'\{\{sign\|.*?\}\}|\{\{sup/\d\|[^}]*\}\}|\{\{shop.*', '', intro, flags=re.S).strip()
    intro = intro.split('\n\n')[0][:700]
    for t in [extra, intro] + list(reversed(headings_at(text, pos))):
        if not t: continue
        v = versions_in(t, r)
        if v is not None: return v
    return default_versions(lid) if default is False else default
PAGE_DEFAULT = {'Mauville Game Corner': [7, 8, 9], 'Trainer Hill': [9], 'Battle Tower (Generation III)': [9], 'Joyful Game Corner': [10, 11], 'Hoenn Battle Frontier': [9], 'Battle Frontier (Generation III)': [9]}
def shop_default(lid, pg):
    if pg in PAGE_DEFAULT: return PAGE_DEFAULT[pg]
    l = LOCS.get(str(lid)) or {}
    if l.get('n') in SEVII: return [10, 11]
    if l.get('r') == 11: return [19, 20]
    return None  # Hoenn/Johto/Kanto pages mix in HGSS/ORAS/LGPE content: require explicit context
new_items = set(); skipped_list = []
# ---------------- shops ----------------
shops = collections.defaultdict(list)
CUR = {'C': 'C', 'Coins': 'C', 'Coin': 'C', 'BP': 'BP', 'Dollars': '₽', 'PD': '₽', '': '₽'}
SHOP_SOURCES = [(lid, v['page'], '') for lid, v in PLAN.items() if v.get('page')] + [(PAGE2LID[p], p, p) for p in SUBPAGES if PAGE2LID.get(p) and 'Gym' not in p]
seen_pages = set()
for lid, pg, prefix in SHOP_SOURCES:
    if (lid, pg) in seen_pages: continue
    seen_pages.add((lid, pg)); c = page(pg)
    for s0, s1, inner in find_templates(c, r'[Ss]hop'):
        end = c.find('{{shopfooter', s1)
        if end < 0: end = c.find('{{Shopfooter', s1)
        if end < 0: continue
        body = c[s1:end]
        title = split_top(inner, '|')[1] if '|' in inner else ''
        vs = [4, 5, 6] if pg == 'Goldenrod Tunnel' else ctx_versions(c, s0, lid, title, shop_default(lid, pg))  # page lists GSC+HGSS shops; both sell the same
        if vs is None and 'Berry Powder' in title: vs = [10, 11]
        if vs is None and region_of(lid) == 1 and 'PE' not in title and pg in ('Celadon Department Store', 'Celadon Game Corner'): vs = REGION_GAMES[1]
        if vs is None: skipped['shop: no version context'] += 1; skipped_list.append(f'{pg}: {clean(title)}'); continue
        if not vs: continue
        g = gen_of(vs); its = []; bad = 0
        for _, _, ti in find_templates(body, r'[Ss]hop(?:item|mon|dec)'):
            kind = ti.split('|')[0].strip().lower(); pos, kw = args_of(ti)
            note = clean(kw.get('note', '')).strip('; ')
            if kind == 'shopitem':
                tgt = pos[0] if pos else ''
                price = re.sub(r'[^\d]', '', pos[1]) if len(pos) > 1 else ''
                cur = CUR.get(pos[2] if len(pos) > 2 else '', pos[2] if len(pos) > 2 else '₽')
                if re.match(r'^(TM|HM)\d+$', tgt) and len(pos) > 5: key, disp = item_key(f'{tgt} {pos[5]}')
                else:
                    key, disp = item_key(tgt.split('#')[-1])
                    if key.startswith('n:') and (kw.get('display') or kw.get('5')): key, disp = item_key(kw.get('5') or kw.get('display'))
                    if key.startswith('n:') and re.search(r'coin', tgt, re.I): key = 'n:Coins'; note = (clean(kw.get('display', '')) + ' ' + note).strip()
                if not key.startswith(('n:', 'm')):
                    if ITEM_GEN[key] > g: bad += 1; continue
                    new_items.add(key)
                its.append([key, int(price) if price else None, cur, note])
            elif kind == 'shopmon':
                pid = species_id(pos[0]) if pos else None
                if not pid: bad += 1; continue
                if pid > 386: bad += 1; continue
                price = re.sub(r'[^\d]', '', pos[2]) if len(pos) > 2 else ''
                its.append([f'p{pid}:{kw.get("lv", "")}', int(price) if price else None, 'C', note])
            else:
                price = re.sub(r'[^\d]', '', pos[2]) if len(pos) > 2 else ''
                cur = CUR.get(pos[3] if len(pos) > 3 else '', pos[3] if len(pos) > 3 else '₽')
                its.append([f'n:{clean(pos[0])}', int(price) if price else None, cur, note])
        if not its or bad > len(its): skipped['shop: later-gen stock'] += 1; continue
        hp = [h for h in headings_at(c, s0) if not re.search(r'Generation|^Pokémon (Red|Gold|Ruby|FireRed|Emerald|Crystal|Yellow)', clean(h)) and clean(h) not in ('In the core series games', 'Places of interest', 'Points of interest', 'Floors', 'Games', 'In the games')]
        tclean = re.sub(r'\s*\((Generations?|Gen\.?)[^)]*\)', '', clean(title)).strip()
        if versions_in(title, region_of(lid)) is not None and not re.search(r'cashier|woman|man|clerk|floor|counter|TM|shop|market|Berry|Dolls|Incense|Guru|Coins|Club', tclean, re.I): tclean = ''
        segs, SKIPSEG = [], {'shops', 'places of interest', 'other points of interest', 'ground floor', 'floors', 'geography', 'in the games', 'route description'}
        for x in [prefix] + [clean(h) for h in hp[-2:]] + [tclean]:
            x = (x or '').strip()
            if not x or x.lower() in SKIPSEG: continue
            if segs and x.lower() == segs[-1].lower(): continue
            x = re.sub(r'^Pokémon (Colosseum|XD: Gale of Darkness)$', '', x)
            if not x: continue
            segs.append(x)
        name = ' · '.join(segs) or 'Shop'
        name = re.sub(r'^(.*?) · \1', r'\1', name)
        low = (name + ' ' + pg).lower()
        k = 'prize' if ('game corner' in low or 'prize' in low or any(i[2] == 'C' for i in its)) else 'dept' if 'department store' in low else 'mart' if 'poké mart' in low or 'mart' in low else 'special'
        if k == 'mart' and not name: name = 'Poké Mart'
        shops[lid].append(dict(n=name or 'Shop', k=k, v=vs, it=its)); stats['shops'] += 1
# ---------------- gyms ----------------
GAMECODE = {'RGB': [1, 2], 'RB': [1, 2], 'Y': [3], 'GSC': [4, 5, 6], 'GS': [4, 5], 'C': [6], 'RS': [7, 8], 'E': [9], 'RSE': [7, 8, 9], 'FRLG': [10, 11], 'Colo': [19], 'XD': [20]}
ABN = {a['n'].lower(): a['id'] for a in DEX['abilities']}
def parties(c, want=None):
    out = []
    for m in re.finditer(r'\{\{Party\s*\n(.*?)\n\}\}(.*?)\{\{Party/end\}\}', c, re.S):
        hd = {}
        for x in m.group(1).split('\n|'):
            if '=' in x: k, v = x.split('=', 1); hd[k.strip().lstrip('|').strip()] = v.strip()
        vs = GAMECODE.get(hd.get('game', ''))
        if not vs: continue
        if want and not want(hd): continue
        mons = []
        for _, _, inner in find_templates(m.group(2), r'Pokémon'):
            d = {}
            for x in inner.split('\n|'):
                for y in x.split(' | '):
                    if '=' in y: k, v = y.split('=', 1); d[k.strip().lstrip('|').strip()] = v.strip()
            try: pid = int(re.sub(r'\D', '', d.get('ndex', '')) or 0)
            except ValueError: pid = 0
            if not pid or pid > 386: continue
            mv = [move_id(d[f'move{i}']) for i in range(1, 5) if d.get(f'move{i}')]
            held = item_key(d['held'])[0] if d.get('held') and d['held'].lower() not in ('none', '') else None
            if held and not held.startswith(('n:', 'm')): new_items.add(held)
            lv = re.sub(r'\D', '', d.get('level', '')[:3])
            mons.append([pid, int(lv) if lv else None, [x for x in mv if x], held, ABN.get(clean(d.get('ability', '')).lower())])
        hs = headings_at(c, m.start())
        lbl = next((clean(h) for h in reversed(hs) if re.search(r'rematch|Rematch|Round|after|After|Hall of Fame', h)), '')
        out.append(dict(v=vs, lbl=lbl, who=clean(hd.get('name', '')), cls=clean(hd.get('class', '')), loc=clean(hd.get('location', '')),
                        prize=clean(hd.get('prize', '')).replace('PDollar', '₽'), mons=mons, pos=m.start()))
    return out
# badge effects
badge_eff = {}
for _, _, inner in find_templates(page('Badge'), r'bdg'):
    pos, kw = args_of(inner)
    if len(pos) < 2: continue
    nm = pos[1] + ' Badge'; parts = []
    def keep(x): return clean(re.sub(r'\{\{sup/\d\|(HGSS|ORAS|PE|LGPE|DP|DPPt|BW)\}\}', '§', x))
    if kw.get('hm') and kw['hm'] != 'None':
        hm = ', '.join(p for p in (keep(x).strip() for x in re.split(r',(?![^{]*\}\})', kw['hm'])) if p and '§' not in p)
        if hm: parts.append('Allows ' + hm + ' outside battle')
    if kw.get('stat'): parts.append('Boosts ' + keep(kw['stat']).replace('§', '').strip(', ') + ' (×1.125)')
    if kw.get('lvl'):
        lv = keep(kw['lvl'])
        if '§' not in lv: parts.append('Traded Pokémon obey up to Lv. ' + lv)
    badge_eff[nm] = '; '.join(parts)
gyms = collections.defaultdict(list)
for pg, (town, rg) in SUBPAGES.items():
    if not pg.endswith('Gym'): continue
    c = page(pg); lid = PAGE2LID.get(pg)
    if not c or not lid: continue
    ib = re.search(r'\{\{GymInfobox(.*?)\n\}\}|\{\{GymInfobox(.*?)\}\}\n', c, re.S)
    info = {}
    if ib:
        for x in (ib.group(1) or ib.group(2)).split('\n|'):
            if '=' in x: k, v = x.split('=', 1); info[k.strip().lstrip('|')] = v.strip()
    leader = re.search(r'\[\[([^\]|]+)', info.get('leader', '')); leader = leader.group(1) if leader else clean(info.get('leader', ''))
    badge = clean(info.get('badge', ''))
    tms = []
    for _, _, inner in find_templates(c, r'[Ii]temlist'):
        a = split_top(inner, '|')
        if len(a) < 3 or 'defeat' not in a[2].lower(): continue
        kw = {x.split('=', 1)[0].strip(): x.split('=', 1)[1] for x in a[3:] if '=' in x}
        V = {'R': 1, 'B': 2, 'Y': 3, 'G': 4, 'S': 5, 'C': 6, 'Ru': 7, 'Sa': 8, 'E': 9, 'FR': 10, 'LG': 11}
        vs = sorted(V[k] for k, val in kw.items() if k in V and val.strip().lower() == 'yes')
        if not vs: continue
        tm = re.search(r'\{\{(TM|HM)\|(\d+)\|([^}|]+)', kw.get('display', ''))
        key = item_key(f'{tm.group(1)}{tm.group(2)} {tm.group(3)}')[0] if tm else item_key(a[1])[0]
        tms.append([key, vs])
    bs = parties(c, lambda hd: True)
    leaderish = [b for b in bs if (b['cls'] in ('Leader', 'Gym Leader', '') and leader.split(' (')[0].split()[0] in b['who']) or b['cls'] == 'Leader']
    for b in leaderish: b.pop('pos'); b.pop('loc')
    gyms[lid].append(dict(g=pg, leader=leader, type=clean(info.get('type', '')), badge=badge, eff=badge_eff.get(badge, ''), tm=tms, b=leaderish))
    stats['gyms'] += 1; stats['gym battles'] += len(leaderish)
# ---------------- league ----------------
league = collections.defaultdict(list)
E4 = ['Lorelei', 'Bruno', 'Agatha', 'Lance', 'Blue (game)', 'Will', 'Koga', 'Karen', 'Sidney', 'Phoebe', 'Glacia', 'Drake', 'Steven Stone', 'Wallace']
IND, EVG = lid_by_name('Indigo Plateau', 1), lid_by_name('Ever Grande City', 3)
for who in E4:
    for b in parties(page(who), lambda hd: re.search(r'Indigo Plateau|Pokémon League|Ever Grande', hd.get('location', '')) is not None):
        lid = EVG if any(v in (7, 8, 9) for v in b['v']) else IND
        if b['cls'] not in ('Elite Four', 'Champion', 'Pokémon Trainer', ''): continue
        b.pop('pos')
        league[lid].append(dict(who=b['who'] or who.split(' (')[0], cls=b['cls'] or ('Champion' if who in ('Blue (game)', 'Steven Stone', 'Wallace') else 'Elite Four'), b=[{k: b[k] for k in ('v', 'lbl', 'prize', 'mons')}]))
        stats['league battles'] += 1
PN = {p['id']: p['n'] for p in DEX['pokemon']}
for lid, L in league.items():
    cnt = collections.Counter((x['who'], tuple(x['b'][0]['v']), x['b'][0]['lbl']) for x in L)
    for x in L:
        b = x['b'][0]
        if cnt[(x['who'], tuple(b['v']), b['lbl'])] > 1 and b['mons']: b['lbl'] = ((b['lbl'] + ' · ') if b['lbl'] else '') + 'team with ' + PN[b['mons'][-1][0]]
# ---------------- NPCs ----------------
npcs = collections.defaultdict(list)
def add_npc(lid, **kw):
    if lid: npcs[str(lid)].append(kw); stats['npc ' + kw['k']] += 1
    else: skipped['npc unresolved location: ' + kw['k']] += 1
# tutors
mt = page('Move Tutor')
TUTOR_CTX = [('===Crystal===', [6], 'Goldenrod City', 'Move Tutor (Goldenrod Game Corner area; after the Hall of Fame, Wed & Sat) — 4,000 Coins per move'),
             ('====Normal Move Tutors====', [10, 11], None, 'Teaches once'), ('====Special Move Tutors====', [10, 11], 'Cape Brink', 'Only to fully evolved Kanto starters with max friendship'),
             ('====Free Move Tutors====', [9], None, 'Teaches once'), ('====Battle Frontier Move Tutors====', [9], 'Hoenn Battle Frontier', 'Battle Frontier tutor'),
             ('====General Move Tutor====', [20], 'Agate Village', 'Teacher Lady (each move once)')]
for hd, vs, defloc, note in TUTOR_CTX:
    i = mt.find(hd); j = mt.find('\n==', i + len(hd) + 1)
    while j > 0 and mt[j:j + 5] in ('\n====', '\n=====') and hd.startswith('===') and not hd.startswith('===='): j = mt.find('\n==', j + 3)
    sec = mt[i:j if j > 0 else None]
    for _, _, inner in find_templates(sec, r'tutormv'):
        if inner.startswith('tutormv/'): continue
        pos, kw = args_of(inner)
        mid = move_id(pos[0]) if pos else None
        if not mid: continue
        loc = kw.get('loc', '')
        lid = (resolve_loc(loc, 3 if 9 in vs else 1 if 10 in vs else None) if loc and vs != [20] else None) or (lid_by_name(defloc, 11 if vs == [20] else None) if defloc else None)
        d = note
        if kw.get('bp'): d = f"{kw['bp']} BP · {d}"
        if vs == [20] and loc: d = f'{d} · available: {clean(loc)}'
        add_npc(lid, k='tutor', t='Move Tutor', v=vs, m=mid, d=d)
# services (Bulbapedia: Name Rater, Move Deleter, Move Reminder, Pokémon Day Care — Locations tables, Gen I-III rows)
SERVICES = [('Name Rater', 'Lavender Town', 1, [1, 2, 3, 4, 5, 6, 10, 11], 'Rates and changes nicknames of Pokémon you caught'),
            ('Name Rater', 'Goldenrod City', 2, [4, 5, 6], 'House north of the Magnet Train station'),
            ('Name Rater', 'Slateport City', 3, [7, 8, 9], 'House south of the Contest Hall (RS) / Battle Tent (E)'),
            ('Name Rater', 'Agate Village', 11, [19, 20], 'Inside the Day Care'),
            ('Move Deleter', 'Fuchsia City', 1, [10, 11], 'House next to the Pokémon Center'),
            ('Move Deleter', 'Blackthorn City', 2, [4, 5, 6], 'House west of the Poké Mart'),
            ('Move Deleter', 'Lilycove City', 3, [7, 8, 9], 'House east of the Department Store'),
            ('Move Deleter', 'Mt. Battle', 11, [19, 20], 'Lobby, man on the top bench on the right'),
            ('Move Reminder', 'Two Island', 1, [10, 11], 'House next to the Joyful Game Corner · 2 Tiny Mushrooms or 1 Big Mushroom'),
            ('Move Reminder', 'Fallarbor Town', 3, [7, 8, 9], 'Northwestern-most house · 1 Heart Scale'),
            ('Move Reminder', 'Mt. Battle', 11, [20], 'Lobby, man on the bottom bench on the right · 1,000 Poké Coupons'),
            ('Pokémon Day Care', 'Route 5', 1, [1, 2, 3, 10, 11], 'Raises 1 Pokémon (no breeding)'),
            ('Pokémon Day Care', 'Four Island', 1, [10, 11], 'Raises 2 Pokémon · breeding'),
            ('Pokémon Day Care', 'Route 34', 2, [4, 5, 6], 'Raises 2 Pokémon · breeding'),
            ('Pokémon Day Care', 'Route 117', 3, [7, 8, 9], 'Raises 2 Pokémon · breeding'),
            ('Pokémon Day Care', 'Agate Village', 11, [19, 20], 'Raises 1 Pokémon')]
for t, town, rg, vs, d in SERVICES: add_npc(lid_by_name(town, rg), k='service', t=t, v=vs, d=d)
# in-game trades
tr = page('In-game trade'); i0 = tr.find('===Generation I==='); i1 = tr.find('===Generation IV===')
for start, grid in tables(tr):
    if not (i0 <= start < i1): continue
    hs = headings_at(tr, start)
    if any(re.search(r'Unused|Debug|Stadium', h) for h in hs): continue
    vs = None
    for h in reversed(hs):
        vs = versions_in(h)
        if vs is not None: break
    if not vs: continue
    rg = 3 if vs[0] in (7, 8, 9) else 11 if vs[0] in (19, 20) else 1 if vs[0] in (1, 2, 3, 10, 11) else 2
    for row in grid:
        if row['h'] or not row['cells']: continue
        if 'green color' in row['style'] and 'blue color' not in row['style'] and vs == [1, 2]: continue
        rvs = vs
        if vs == [10, 11]:
            if 'firered color' in row['style'] and 'leafgreen color' not in row['style']: rvs = [10]
            elif 'leafgreen color' in row['style'] and 'firered color' not in row['style']: rvs = [11]
        if vs == [4, 5, 6]:
            if 'crystal color' in row['style']: rvs = [6]
            elif 'gold color' in row['style'] or 'silver color' in row['style']: rvs = [4, 5]
        cells = row['cells']; text = ' '.join(cells)
        mons = []
        for cc in cells:
            mm = re.search(r'\{\{p\|([^}|]+)', cc) or re.search(r'link=([^|\]]+?) \(Pokémon\)', cc)
            if mm and '{{MSP' not in cc and 'File:' not in cc.split('{{p|')[0][-5:]:
                pid = species_id(mm.group(1))
                if pid and (not mons or mons[-1] != pid or len(mons) == 1): mons.append(pid)
        mons = [m for i_, m in enumerate(mons) if i_ == 0 or m != mons[i_ - 1]] if len(mons) > 2 else mons
        if len(mons) < 2: continue
        nick = next((clean(cc) for cc in cells if re.fullmatch(r"[A-Z][A-Z0-9.'♂♀ -]{1,11}", clean(cc).strip())), '')
        lid = resolve_loc(cells[0], rg)
        add_npc(lid, k='trade', t='In-game trade', v=rvs, p=mons[0], p2=mons[1], d=(f'Nickname {nick}' if nick else ''))
# gift Pokémon
gp = page('Gift Pokémon'); i0 = gp.find('===[[Generation I]]==='); i1 = gp.find('===[[Generation IV]]===')
for start, grid in tables(gp):
    if not (i0 <= start < i1): continue
    hs = headings_at(gp, start)
    if any('Stadium' in h for h in hs): continue
    vs = None
    for h in reversed(hs):
        vs = versions_in(h, None)
        if vs is not None: break
    if vs == [7, 8, 9, 10, 11]: vs = None
    if not vs: skipped['gift table without version'] += 1; continue
    rg = 3 if vs[0] in (7, 8, 9) else 11 if vs[0] in (19, 20) else 2 if vs == [4, 5, 6] else 1
    for row in grid:
        if row['h']: continue
        cells = row['cells']
        mm = next((re.search(r'\{\{p\|([^}|]+)', cc) for cc in cells if re.search(r'\{\{p\|', cc)), None)
        if not mm: continue
        pid = species_id(mm.group(1))
        if not pid: continue
        li = next((k for k, cc in enumerate(cells) if re.match(r'^\s*\d{1,3}\b', clean(cc)) and k >= 2), None)
        if li is None: continue
        loc = cells[li - 1]; giver = clean(cells[li - 2]) if li >= 3 and 'File:' not in cells[li - 2] else ''
        notes = cells[li + 1] if li + 1 < len(cells) else ''
        rvs = vs; nv = versions_in(re.split(r'<br', notes)[0], rg) if re.search(r'\bonly\b', notes) else None
        if nv: rvs = [v for v in vs if v in nv] or vs
        lid = resolve_loc(loc, rg) if region_of(resolve_loc(loc, rg) or 0) in (rg, None) or rg == 2 else None
        lid = lid or resolve_loc(loc, rg)
        d = ' · '.join(x for x in [('From ' + giver) if giver and giver != 'N/A' else '', 'Lv. ' + clean(cells[li]).split()[0], clean(notes).replace('; ', ' · ')] if x)
        add_npc(lid, k='gift', t='Gift Pokémon', v=rvs, p=pid, d=re.sub(r';(\s*·|$)', r'\1', d)[:220])
# ---------------- places of interest (prose) ----------------
poi = collections.defaultdict(list)
LATER_S = re.compile(LATER + r'|Generations? (IV|V|VI|VII|VIII|IX)\b|\{\{sup/[4-9]|anime|manga', re.I)
for lid, v in PLAN.items():
    c = page(v.get('page') or '')
    m = re.search(r'^==\s*(Places|Points) of interest\s*==\s*$', c, re.M)
    if not m: continue
    rest = c[m.end():]; e = re.search(r'^==[^=]', rest, re.M); sec = rest[:e.start()] if e else rest
    for part in re.split(r'^={3,5}\s*', sec, flags=re.M):
        hm = re.match(r'(.*?)\s*={3,5}\s*$', part.split('\n')[0]) if part.strip() else None
        raw = re.sub(r'Omega Ruby|Alpha Sapphire|HeartGold|SoulSilver|FireRed and LeafGreen|\(OR\)|\(AS\)', lambda m: 'FRLG' if 'Fire' in m.group(0) else '', part)
        if hm and not re.search(r'Generations? (I|II|III)\b|Generations? I,|\{\{gen\|(I|II|III)\}\}|\{\{sup/[123]|\b(RBY|GSC|RSE|FRLG|RS|Ruby|Sapphire|Emerald|Red|Blue|Yellow|Gold|Silver|Crystal|Colosseum|XD)\b', raw): continue
        head = clean(hm.group(1)) if hm else ''
        body = part.split('\n', 1)[1] if hm else part
        if re.search(r'Gym$', head) or LATER_S.search(head): continue
        MARK = r'Generations? (I|II|III)\b|Generations? I,|\{\{gen\|(I|II|III)\}\}|\{\{sup/[123]|\b(RBY|GSC|RSE|FRLG|RS|Ruby|Sapphire|Emerald|Red|Blue|Yellow|Gold|Silver|Crystal|Colosseum|XD)\b'
        strip_later = lambda p: re.sub(r'Omega Ruby|Alpha Sapphire|HeartGold|SoulSilver|\(OR\)|\(AS\)', '', p)
        paras = [p for p in body.split('\n\n') if p.strip() and not p.strip().startswith(('{|', '[[File', '{{main', '{{', '|', '!', '*', '<gallery', ':'))]
        paras = [p for p in paras if re.search(MARK, strip_later(p))] or (paras[:1] if not hm else [])
        text = clean(' '.join(paras[:2]))
        sents = [s for s in re.split(r'(?<=[.!?])\s+', text) if s and not re.search(LATER + r'|Generations? (IV|V|VI|VII|VIII|IX)\b|\((HGSS|ORAS|PE|LGPE|DP)\)|anime|manga', s)]
        out = ' '.join(sents).strip()
        if len(out) > 40: poi[lid].append([head or 'Overview', out[:600]]); stats['poi'] += 1
# ---------------- write ----------------
dex = json.load(open(os.path.join(OUT, 'dex.json')))
for k in new_items: dex['items'].setdefault(k, ITEM_NAMES[k]); dex.setdefault('itemDesc', {}).setdefault(k, ITEM_PROSE.get(k, ''))
json.dump(dex, open(os.path.join(OUT, 'dex.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
res = dict(shops=shops, gyms=gyms, league=league, npcs=npcs, poi=poi)
json.dump(res, open(os.path.join(OUT, 'places.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(dict(stats)); print('skipped:', dict(skipped)); print('places.json bytes', os.path.getsize(os.path.join(OUT, 'places.json')))
print('skipped shops:', skipped_list); print('locations with shops', len(shops), 'gyms', len(gyms), 'league', len(league), 'npcs', len(npcs), 'poi', len(poi))
