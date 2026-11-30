"""Targeted Bulbapedia gap-fill (from cached wikitext only; run bp_fetch.py first).
- Gen III ability effects (PokeAPI only has the modern effect text)
- Gen I-III 'Game locations' summary for event/mythical Pokémon (PokeAPI has no event data)
Writes site/data/bp.json and prints a discrepancy report."""
import json, glob, re, os
HERE = os.path.dirname(os.path.abspath(__file__))
pages = {}
for f in glob.glob(os.path.join(HERE, '..', 'raw-bulbapedia', 'pages', '*.json')):
    r = json.load(open(f)); pages[r['requested']] = r
ROM = {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9}
def strip_tpl(s, fn):
    # repeatedly replace innermost {{...}}
    pat = re.compile(r'\{\{([^{}]*)\}\}')
    for _ in range(20):
        n = pat.sub(lambda m: fn(m.group(1).split('|')), s)
        if n == s: break
        s = n
    return s
def tpl_text(parts):
    name = parts[0].strip().lower(); args = [p for p in parts[1:] if '=' not in p or p.startswith('http')]
    if name in ('tt',): return parts[1] if len(parts) > 1 else ''
    if name in ('rt', 'rtn') and args: return 'Route ' + args[0]
    if name == 'ci' and args: return args[0] + ' City'
    if name == 'player': return 'player'
    if name in ('2v2', '3v2', 'v2', 'game2', '4v2') and args: return '/'.join(a for a in args if a and not a.isdigit())
    if name == 'badge' and args: return args[0] + ' Badge'
    if name in ('tm', 'hm', 'tr') and len(args) >= 2: return f'{name.upper()}{args[0]} {args[1]}'
    if name in ('i', 'bag', 'item', 'key', 'ball') and args: return args[-1] if len(args) == 1 else args[0]
    if name in ('steven',): return 'Steven'
    if name in ('tc', 'tcb') and args: return args[0]
    if name in ('a','m','p','i','type','status','stat','weather','g','game','dl','obp','color2','pkmn','cat','mdl','ga','gdis','tc','gen','ka','badge','key','gameabbrev3'):
        return args[-1] if args else ''
    if args and (name == 'sup' or name.startswith('sup/')): return ' (' + args[-1] + ')'
    if len(args) >= 1 and name in ('ab','sc'): return args[-1]
    return args[-1] if len(args) == 1 else ''
def clean(s):
    s = re.sub(r'<ref[^>]*/>', '', s); s = re.sub(r'<ref.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'<br\s*/?>', '; ', s); s = re.sub(r'<[^>]+>', '', s)
    s = strip_tpl(s, tpl_text)
    s = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r"'''?", '', s)
    s = re.sub(r'\[https?://\S+ ([^\]]*)\]', r'\1', s)
    return re.sub(r'[ \t]+', ' ', s).strip()
def gens_in(h):
    m = re.search(r'Generations? ([IVX]+)(?:\s*(?:and|to|-|–|through)\s*([IVX]+)|\s+(onward|onwards|on))?', h)
    if not m: return None
    a = ROM.get(m.group(1), 0)
    if m.group(3): return range(a, 10)
    b = ROM.get(m.group(2), a) if m.group(2) else a
    if ' and ' in h and m.group(2) and b != a + 1:  # "III and V"
        return [a, b]
    return range(a, b + 1)
def ability_gen3(content):
    m = re.search(r'^==\s*Effect\s*==\s*$(.*?)(?=^==[^=])', content, flags=re.S | re.M)
    if not m: return None, False
    body = m.group(1)
    parts = re.split(r'^(={3,5})\s*(.*?)\s*\1\s*$', body, flags=re.M)
    out = []; genspecific = False
    ctx = ''
    blocks = [(None, None, parts[0])] + [(parts[i], parts[i+1], parts[i+2]) for i in range(1, len(parts), 3)]
    for lvl, h, txt in blocks:
        g = gens_in(h) if h else None
        if h and g is None:
            ctx = h; include = True
        elif g is not None:
            genspecific = True; include = 3 in g
        else: include = True
        t = clean(txt).strip()
        if include and t:
            label = ctx if (ctx and ctx.lower() not in ('effect',)) else ''
            out.append((label, t))
    if not out: return None, genspecific
    res, last = [], None
    for label, t in out:
        if label and label != last: res.append(f'{label}: {t}'); last = label
        else: res.append(t)
    return '\n'.join(res), genspecific
def main():
    dex = json.load(open(os.path.join(HERE, '..', 'site', 'data', 'dex.json')))
    ab_out, rep = {}, {'abilities_checked': 0, 'abilities_with_gen_specific_text': 0, 'abilities_parse_failed': []}
    for a in dex['abilities']:
        p = pages.get(a['n'] + ' (Ability)')
        if not p or p['missing']: rep['abilities_parse_failed'].append(a['n']); continue
        rep['abilities_checked'] += 1
        txt, gs = ability_gen3(p['content'])
        if not txt: rep['abilities_parse_failed'].append(a['n']); continue
        if gs: rep['abilities_with_gen_specific_text'] += 1
        ab_out[a['id']] = txt[:1500]
    # Game locations (Gen I-III main series) for event Pokémon
    VMAP = {'Red':'red','Blue':'blue','Yellow':'yellow','Gold':'gold','Silver':'silver','Crystal':'crystal','Ruby':'ruby','Sapphire':'sapphire',
            'Emerald':'emerald','FireRed':'firered','LeafGreen':'leafgreen','Colosseum':'colosseum','XD':'xd'}
    EVENT_IDS = {151, 249, 250, 251, 380, 381, 385, 386}  # targeted: event/mythical availability PokeAPI lacks
    avail = {}
    for p in dex['pokemon']:
        if 'form' in p or p['id'] not in EVENT_IDS: continue
        pg = pages.get(p['n'] + ' (Pokémon)')
        if not pg or pg['missing']: continue
        c = pg['content']
        m = re.search(r'Game locations\s*=+(.*?)Availability/Footer', c, flags=re.S)
        if not m: continue
        rows = []
        gen = 0
        for line in m.group(1).splitlines():
            g = re.match(r'\{\{Availability/Gen\|gen=([IVX]+)', line)
            if g: gen = ROM[g.group(1)]; continue
            if gen > 3 or not line.startswith('{{Availability/Entry'): continue
            inner = line[2:-2]
            args = {}
            depth = 0; cur = ''; items = []
            for ch in inner:
                if ch in '{[': depth += 1
                if ch in '}]': depth -= 1
                if ch == '|' and depth == 0: items.append(cur); cur = ''
                else: cur += ch
            items.append(cur)
            for it in items[1:]:
                if '=' in it: k, v = it.split('=', 1); args[k.strip()] = v
            vs = [VMAP[args[k]] for k in ('v', 'v2', 'v3') if args.get(k) in VMAP]
            if not vs or 'ex' in args: continue
            area = clean(args.get('area', 'Unobtainable')) or 'Unobtainable'
            rows.append([vs, area])
        if rows: avail[p['id']] = rows
    json.dump({'abilityGen3': ab_out, 'availability': avail,
               'sources': {k: v.get('timestamp') for k, v in pages.items() if not v['missing']}},
              open(os.path.join(HERE, '..', 'site', 'data', 'bp.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    rep['availability_pokemon'] = sorted(avail)
    print(json.dumps(rep, indent=1))

if __name__ == '__main__':
    main()
