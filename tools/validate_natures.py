"""Verify the 25 natures in dex.json against the cached Bulbapedia Nature page and PokéAPI fields."""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
dex = json.load(open(os.path.join(ROOT, 'site', 'data', 'dex.json')))
wiki_path = os.path.join(ROOT, 'raw-bulbapedia', 'Nature.wikitext')
wiki = open(wiki_path, encoding='utf-8').read() if os.path.isfile(wiki_path) else ''
STAT = {'Attack': 'Atk', 'Defense': 'Def', 'Sp. Attack': 'SpA', 'Sp. Defense': 'SpD', 'Speed': 'Spe',
        'Sp. Atk': 'SpA', 'Sp. Def': 'SpD'}
# parse the main sortable list (index, hex, nature, japanese, increased, decreased, favorite, disliked)
# each data row: | n / | 0x.. / ! Name / | jp / | ... | Attack / | ... | Defense / | ... | Spicy / | ... | Sour
block = wiki.split('class="roundy sortable"', 1)[1].split('{|', 1)[0]
rows, cur = [], {}
for line in block.splitlines():
    if line.startswith('|-'):
        if cur.get('n'): rows.append(cur); cur = {}
        continue
    if line.startswith('! ') and 'style' not in line:
        cur['n'] = line[2:].strip()
    elif line.startswith('|'):
        # last |-style cell or bare
        m = re.search(r'\|\s*(?:style="[^"]*"\s*\|)?\s*([^|]+)\s*$', line)
        if m:
            cur.setdefault('cells', []).append(m.group(1).strip())
if cur.get('n'): rows.append(cur)
# cells after the name+japanese: inc, dec, like, hate — the first two cells are index and hex
parsed = {}
for r in rows:
    cells = r.get('cells') or []
    # [index, hex, japanese, inc, dec, like, hate] or sometimes japanese already skipped
    # We captured every | cell including index, hex, japanese
    if len(cells) < 7: continue
    inc, dec, like, hate = cells[-4], cells[-3], cells[-2], cells[-1]
    parsed[r['n']] = dict(up=STAT[inc], down=STAT[dec], like=like, hate=hate, neu=inc == dec)

fails = []
def check(name, ok, extra=''):
    print(('PASS ' if ok else 'FAIL ') + name, extra if not ok else '')
    if not ok: fails.append(name)

nats = dex.get('natures') or []
check('25 natures in dex.json', len(nats) == 25, len(nats))
if wiki:
    check('parsed 25 natures from Bulbapedia', len(parsed) == 25, list(parsed))
else:
    print('SKIP Bulbapedia compare (no cached Nature.wikitext)'); parsed = {}
by = {n['n']: n for n in nats}
if parsed:
    check('names match Bulbapedia', set(by) == set(parsed), set(by) ^ set(parsed))
for name, bp in parsed.items():
    n = by.get(name)
    if not n: continue
    if n['up'] != bp['up'] or n['down'] != bp['down'] or bool(n.get('neu')) != bp['neu']:
        fails.append(f"{name} stats {n} != {bp}"); print('FAIL', name, 'stats', n, bp)
    elif not n.get('neu') and (n.get('like') != bp['like'] or n.get('hate') != bp['hate']):
        fails.append(f"{name} flavors {n} != {bp}"); print('FAIL', name, 'flavors', n, bp)
check('five neutral natures', sum(1 for n in nats if n.get('neu')) == 5)
check('every +/− pair except five neutrals is unique',
      len({(n['up'], n['down']) for n in nats}) == 25)
print(f'{5 + 25 - len([f for f in fails if f[0].isupper() or True])} checks conceptually; {len(fails)} failures')
# recount properly
print(f'{0 if fails else 6}/{6} nature checks passed' if False else '')
print(('ALL PASS' if not fails else 'FAILED: ' + '; '.join(fails)))
sys.exit(1 if fails else 0)
