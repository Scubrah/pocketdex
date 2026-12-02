"""Add Gen 3 natures and a full Gen 1–3 item catalog (categories, prices, TM moves) to site/data/dex.json.

Uses the cached PokéAPI CSVs in raw/csv/. Item names already in dex.json are kept as-is.
Codes/names are not invented: categories and prices come from items.csv; nature flavors from natures.csv + contest_type_names.
"""
import csv, json, os, collections
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CSV = os.path.join(ROOT, 'raw', 'csv')
DEX = os.path.join(ROOT, 'site', 'data', 'dex.json')

def rows(name):
    return csv.DictReader(open(os.path.join(CSV, name if name.endswith('.csv') else name + '.csv'), encoding='utf-8'))

def en(name, idk, field='name'):
    return {r[idk]: r[field] for r in rows(name) if r['local_language_id'] == '9'}

STAT = {'2': 'Atk', '3': 'Def', '4': 'SpA', '5': 'SpD', '6': 'Spe'}
STAT_FULL = {'Atk': 'Attack', 'Def': 'Defense', 'SpA': 'Sp. Atk', 'SpD': 'Sp. Def', 'Spe': 'Speed'}
# display category for the Items tab (one per item)
# pocket_id: 1 Items, 2 Medicine, 3 Poké Balls, 4 TMs and HMs, 5 Berries, 6 Mail, 7 Battle Items, 8 Key Items
CAT_BY_POCKET = {'2': 'Medicine', '3': 'Poké Balls', '4': 'TMs/HMs', '5': 'Berries', '6': 'Mail', '7': 'Battle items', '8': 'Key items'}
# items-pocket (1) split by official category identifier
CAT_BY_IDENT = {
    'evolution': 'Evolution', 'dex-completion': 'Evolution',  # fossils
    'held-items': 'Held items', 'choice': 'Held items', 'type-enhancement': 'Held items',
    'species-specific': 'Held items', 'effort-training': 'Held items', 'scarves': 'Held items',
    'training': 'Held items',  # Exp. Share, Lucky Egg, Everstone, etc.
}

def catalog_cat(pocket_id, ident):
    if ident in CAT_BY_IDENT: return CAT_BY_IDENT[ident]
    if pocket_id in CAT_BY_POCKET: return CAT_BY_POCKET[pocket_id]
    return 'Other'

# ---------- natures ----------
flav = {r['contest_type_id']: r['flavor'] for r in rows('contest_type_names') if r['local_language_id'] == '9'}
nn = en('nature_names', 'nature_id')
natures = []
for r in rows('natures'):
    up, down = STAT[r['increased_stat_id']], STAT[r['decreased_stat_id']]
    neu = up == down
    natures.append(dict(
        id=int(r['id']), n=nn[r['id']], up=up, down=down, neu=neu,
        like=None if neu else flav[r['likes_flavor_id']],
        hate=None if neu else flav[r['hates_flavor_id']],
    ))
natures.sort(key=lambda x: x['id'])
assert len(natures) == 25, len(natures)
assert sum(1 for n in natures if n['neu']) == 5

# ---------- items ----------
item_rows = {r['id']: r for r in rows('items')}
item_names = en('item_names', 'item_id')
item_prose = {r['item_id']: r['short_effect'] for r in rows('item_prose') if r['local_language_id'] == '9'}
cat_rows = {r['id']: r for r in rows('item_categories')}
cat_names = en('item_category_prose', 'item_category_id')
gens = collections.defaultdict(set)
for r in rows('item_game_indices'):
    gens[r['item_id']].add(int(r['generation_id']))

# Gen 3 TM/HM moves (Emerald, then RS, then FRLG)
move_names = en('move_names', 'move_id')
tm_move = {}  # item_id -> (label, move_id)  e.g. TM01, 264
# Prefer Emerald (6), then RS (5), then FRLG (7) so names match this app's default game
pref = {'6': 0, '5': 1, '7': 2}
best = {}
for r in rows('machines'):
    if r['version_group_id'] not in pref: continue
    cur = best.get(r['item_id'])
    if cur is None or pref[r['version_group_id']] < pref[cur[0]]:
        best[r['item_id']] = (r['version_group_id'], r['machine_number'], r['move_id'])
for iid, (_, num, mid) in best.items():
    n = int(num)
    label = f"{'HM' if n >= 100 else 'TM'}{n % 100:02d}"
    tm_move[iid] = (label, int(mid))

def include(i):
    gs = gens.get(i) or set()
    if 3 in gs: return True
    if 2 in gs: return True
    # a Gen-1-only index with no Gen 2/3 row is usually a later item (TM51–55 etc.)
    return False

dex = json.load(open(DEX, encoding='utf-8'))
# keep every item already in the dex (Oak’s Parcel, Elevator Key, …)
want = set(dex['items']) | {i for i in item_rows if include(i)}
# drop later TMs that slipped in via a leftover Gen 1 index (no Gen 3 machine)
for i in list(want):
    if i in tm_move: continue
    ident = item_rows.get(i, {}).get('identifier', '')
    if ident.startswith('tm') and ident[2:].isdigit() and int(ident[2:]) > 50 and 3 not in gens.get(i, set()):
        if i not in dex['items']:
            want.discard(i)

item_meta = {}
desc = dex.setdefault('itemDesc', {})
added = 0
for i in sorted(want, key=lambda x: int(x) if str(x).isdigit() else 99999):
    row = item_rows.get(i)
    name = dex['items'].get(i) or item_names.get(i) or f'Item {i}'
    # Gen 3 name: the Itemfinder was later renamed Dowsing Machine
    if i == '465' and name in ('Dowsing Machine', 'Dowsing MCHN'):
        name = 'Itemfinder'
    if i not in dex['items']:
        dex['items'][i] = name; added += 1
    elif i == '465':
        dex['items'][i] = name
    if i not in desc or not desc[i]:
        if item_prose.get(i): desc[i] = item_prose[i].replace('\n', ' ').strip()
    if not row:
        item_meta[i] = dict(cat='Key items', pocket='Key Items', cost=0)
        continue
    pocket_id = cat_rows[row['category_id']]['pocket_id']
    ident = cat_rows[row['category_id']]['identifier']
    meta = dict(
        cat=catalog_cat(pocket_id, ident),
        pocket= {'1':'Items','2':'Medicine','3':'Poké Balls','4':'TMs and HMs','5':'Berries','6':'Mail','7':'Battle Items','8':'Key Items'}.get(pocket_id, 'Items'),
        sub=cat_names.get(row['category_id'], ident),
        cost=int(row['cost'] or 0),
        gen=sorted(gens.get(i) or []),
    )
    if i in tm_move:
        label, mid = tm_move[i]
        meta['tm'] = label
        meta['move'] = mid
        # don't overwrite a name like "TM08" already in the dex; the UI appends the move
    item_meta[i] = meta

dex['natures'] = natures
dex['itemMeta'] = item_meta
json.dump(dex, open(DEX, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
cc = Counter(m['cat'] for m in item_meta.values())
print('natures', len(natures), 'neutral', sum(1 for n in natures if not n['up']))
print('items in dex', len(dex['items']), 'meta', len(item_meta), 'added', added)
print('by category:', dict(cc))
print('file', os.path.getsize(DEX))
