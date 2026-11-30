"""Build compact Gen 1-3 JSON from PokeAPI CSV dump (raw/csv). Output: site/data/*.json"""
import csv, json, re, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..', 'raw', 'csv') + '/'
OUT = os.path.join(HERE, '..', 'site', 'data') + '/'
EN = '9'
def rows(n): return list(csv.DictReader(open(R + n + '.csv', encoding='utf-8')))
def en(n, idcol, namecol='name'):
    return {r[idcol]: r[namecol] for r in rows(n) if r.get('local_language_id', r.get('language_id')) == EN}
def num(x): return int(x) if x not in ('', None) else None
def clean(t):
    return re.sub(r'\s+', ' ', t.replace('\f', ' ').replace('\u00ad', '')).strip()

MAXDEX = 386
vgs = {r['id']: r for r in rows('version_groups')}
vg_gen = {k: int(v['generation_id']) for k, v in vgs.items()}
versions = {r['id']: r for r in rows('versions')}
version_names = en('version_names', 'version_id')
GEN3_VERSIONS = ['1','2','3','4','5','6','7','8','9','10','11','19','20']  # R B Y G S C Ru Sa E FR LG Colo XD

# ---------- types (Gen 3: no Fairy) ----------
type_names = en('type_names', 'type_id')
types = [r for r in rows('types') if int(r['id']) <= 17]  # 1..17 ; 18 = fairy excluded
TYPE_IDS = [int(r['id']) for r in types]
eff = {(int(r['damage_type_id']), int(r['target_type_id'])): int(r['damage_factor']) for r in rows('type_efficacy')}
past = collections.defaultdict(list)
for r in rows('type_efficacy_past'):
    past[(int(r['damage_type_id']), int(r['target_type_id']))].append((int(r['generation_id']), int(r['damage_factor'])))
for k, lst in past.items():
    c = [x for x in lst if x[0] >= 3]
    if c: eff[k] = min(c)[1]
chart = [[eff.get((a, d), 100) // 50 for d in TYPE_IDS] for a in TYPE_IDS]  # 0,1,2,4 => x0, x0.5, x1, x2
PHYS_TYPES = {'normal','fighting','flying','poison','ground','rock','bug','ghost','steel'}
type_ident = {int(r['id']): r['identifier'] for r in rows('types')}

# ---------- species / pokemon ----------
sp_names = en('pokemon_species_names', 'pokemon_species_id')
genus = en('pokemon_species_names', 'pokemon_species_id', 'genus')
species = {r['id']: r for r in rows('pokemon_species') if int(r['id']) <= MAXDEX}
pk_rows = [r for r in rows('pokemon') if int(r['species_id']) <= MAXDEX]
forms = {r['pokemon_id']: r for r in rows('pokemon_forms') if r['is_default'] == '1'}
form_names = en('pokemon_form_names', 'pokemon_form_id', 'form_name')
# keep default pokemon + alt forms introduced in Gen 3 or earlier (Deoxys, Castform)
pokemon_ids = []
for r in pk_rows:
    f = forms.get(r['id'])
    if r['is_default'] == '1' or (f and vg_gen[f['introduced_in_version_group_id']] <= 3):
        pokemon_ids.append(r['id'])
pk = {r['id']: r for r in pk_rows}

ptypes = collections.defaultdict(list)
for r in rows('pokemon_types'): ptypes[r['pokemon_id']].append((int(r['slot']), int(r['type_id'])))
tpast = collections.defaultdict(list)
for r in rows('pokemon_types_past'): tpast[r['pokemon_id']].append((int(r['generation_id']), int(r['slot']), int(r['type_id'])))
def gen3_types(pid):
    c = [x for x in tpast.get(pid, []) if x[0] >= 3]
    if c:
        g = min(x[0] for x in c)
        return [t for _, s, t in sorted((x for x in c if x[0] == g), key=lambda x: x[1])]
    return [t for s, t in sorted(ptypes[pid])]

STAT_ORDER = [1,2,3,4,5,6]
pstats = collections.defaultdict(dict)
for r in rows('pokemon_stats'): pstats[r['pokemon_id']][int(r['stat_id'])] = int(r['base_stat'])
spast = collections.defaultdict(list)
for r in rows('pokemon_stats_past'): spast[r['pokemon_id']].append((int(r['generation_id']), int(r['stat_id']), int(r['base_stat'])))
peff = collections.defaultdict(dict)
for r in rows('pokemon_stats'): peff[r['pokemon_id']][int(r['stat_id'])] = int(r['effort'])
for r in rows('pokemon_stats_past'):
    pass  # past rows carry effort too, but Gen I-II 'special' rows only; Gen III EV yields equal current except where listed
evpast = collections.defaultdict(list)
for r in rows('pokemon_stats_past'):
    if int(r['generation_id']) >= 3: evpast[r['pokemon_id']].append((int(r['generation_id']), int(r['stat_id']), int(r['effort'])))
def gen3_ev(pid):
    e = dict(peff[pid]); per = {}
    for g, st, v in sorted(evpast.get(pid, [])): per.setdefault(st, v)
    e.update(per); return [e.get(x, 0) for x in STAT_ORDER]
shape_names = en('pokemon_shape_prose', 'pokemon_shape_id')
color_names = en('pokemon_color_names', 'pokemon_color_id')
held = collections.defaultdict(lambda: collections.defaultdict(list))
held_items_used = set()
for r in rows('pokemon_items'):
    if r['version_id'] in GEN3_VERSIONS:
        held[r['pokemon_id']][r['version_id']].append([int(r['item_id']), int(r['rarity'])]); held_items_used.add(r['item_id'])
def gen3_stats(pid):
    st = dict(pstats[pid])
    c = [x for x in spast.get(pid, []) if x[0] >= 3]
    if c:
        # for each stat, the earliest "valid through" generation >= 3 applies
        per = {}
        for g, s, v in sorted(c):
            per.setdefault(s, v)
        st.update(per)
    return [st[s] for s in STAT_ORDER]

ab_rows = {r['id']: r for r in rows('abilities')}
GEN3_ABILITIES = {k for k, r in ab_rows.items() if int(r['generation_id']) <= 3 and r['is_main_series'] == '1'}
pab = collections.defaultdict(dict)
for r in rows('pokemon_abilities'):
    if r['is_hidden'] == '0': pab[r['pokemon_id']][int(r['slot'])] = r['ability_id']
apast = collections.defaultdict(list)
for r in rows('pokemon_abilities_past'):
    if r['is_hidden'] == '0': apast[r['pokemon_id']].append((int(r['generation_id']), int(r['slot']), r['ability_id']))
def gen3_abilities(pid):
    a = dict(pab[pid])
    per = {}
    for g, s, v in sorted(x for x in apast.get(pid, []) if x[0] >= 3):
        per.setdefault(s, v)
    for s, v in per.items():
        if v: a[s] = v
        else: a.pop(s, None)
    out = [int(v) for s, v in sorted(a.items()) if v in GEN3_ABILITIES]
    return list(dict.fromkeys(out))

# flavor text: one entry per Gen1-3 version (English), deduped in UI
flav = collections.defaultdict(dict)
for r in rows('pokemon_species_flavor_text'):
    if r['language_id'] == EN and r['version_id'] in GEN3_VERSIONS and int(r['species_id']) <= MAXDEX:
        flav[r['species_id']][r['version_id']] = clean(r['flavor_text'])
egg_names = en('egg_group_prose', 'egg_group_id')
eggs = collections.defaultdict(list)
for r in rows('pokemon_egg_groups'): eggs[r['species_id']].append(egg_names[r['egg_group_id']])
growth = en('growth_rate_prose', 'growth_rate_id')
form_desc = en('pokemon_species_prose', 'pokemon_species_id', 'form_description')

# ---------- items ----------
item_names = en('item_names', 'item_id')
item_gen = collections.defaultdict(lambda: 99)
for r in rows('item_game_indices'): item_gen[r['item_id']] = min(item_gen[r['item_id']], int(r['generation_id']))

# ---------- evolutions ----------
loc_names = en('location_names', 'location_id')
locations = {r['id']: r for r in rows('locations')}
move_names = en('move_names', 'move_id')
evo_ok, evo_dropped = [], []
for r in rows('pokemon_evolution'):
    if int(r['evolved_species_id']) > MAXDEX: continue
    vg = r['version_group_id']
    if vg and vg_gen[vg] > 3: evo_dropped.append(r); continue
    if any(r[k] and item_gen[r[k]] > 3 for k in ('trigger_item_id', 'held_item_id')): evo_dropped.append(r); continue
    evo_ok.append(r)
def evo_desc(r):
    t = r['evolution_trigger_id']; p = []
    if t == '1':
        p.append(f"Level {r['minimum_level']}" if r['minimum_level'] else 'Level up')
    elif t == '2': p.append('Trade')
    elif t == '3': p.append(f"Use {item_names[r['trigger_item_id']]}")
    elif t == '4': p.append('Empty slot + spare Poké Ball when Nincada evolves (Lv. 20)')
    else: p.append('Special')
    if r['held_item_id']: p.append(f"holding {item_names[r['held_item_id']]}")
    if r['minimum_happiness']: p.append('with high friendship')
    if r['minimum_beauty']: p.append(f"with Beauty ≥ {r['minimum_beauty']}")
    if r['time_of_day']: p.append({'day': 'during the day', 'night': 'at night'}.get(r['time_of_day'], r['time_of_day']))
    if r['gender_id']: p.append('(female)' if r['gender_id'] == '1' else '(male)')
    rs = r['relative_physical_stats']
    if rs: p.append({'1': 'if Attack > Defense', '-1': 'if Attack < Defense', '0': 'if Attack = Defense'}[rs])
    if r['known_move_id']: p.append(f"knowing {move_names[r['known_move_id']]}")
    if r['location_id']: p.append(f"at {loc_names.get(r['location_id'], '?')}")
    if r['percentage_chance'] and r['evolved_species_id'] in ('266', '268'):
        p.append('(random, based on personality value)')
    return ' '.join(p)
evo_by_species = collections.defaultdict(list)
for r in evo_ok:
    d = evo_desc(r)
    if d not in evo_by_species[r['evolved_species_id']]: evo_by_species[r['evolved_species_id']].append(d)

# ---------- moves (Gen 3 values) ----------
dmg_class = {'1': 'status', '2': 'physical', '3': 'special'}
mv_rows = {r['id']: r for r in rows('moves') if int(r['generation_id']) <= 3 and int(r['id']) < 10000}
eff_prose = {r['move_effect_id']: r for r in rows('move_effect_prose') if r['local_language_id'] == EN}
mchg = collections.defaultdict(list)
for r in rows('move_changelog'): mchg[r['move_id']].append(r)
def vg_order(v): return int(vgs[v]['order'])
def link_markup(s):
    # [label]{kind:slug} -> label or Title Slug
    return re.sub(r'\[([^\]]*)\]\{[a-z]+:([a-z0-9\-]+)\}', lambda m: m.group(1) or m.group(2).replace('-', ' ').title(), s)
moves = []
move_flav = {}
for r in rows('move_flavor_text'):
    if r['language_id'] == EN and r['version_group_id'] in ('6', '7', '5') and r['move_id'] in mv_rows:
        if r['version_group_id'] == '6' or r['move_id'] not in move_flav:
            move_flav[r['move_id']] = clean(r['flavor_text'])
UNKNOWN_TYPE = 0
for mid, r in sorted(mv_rows.items(), key=lambda x: int(x[0])):
    cur = dict(type_id=r['type_id'], power=r['power'], pp=r['pp'], accuracy=r['accuracy'], priority=r['priority'], effect_id=r['effect_id'], effect_chance=r['effect_chance'])
    # changelog row = values that applied BEFORE changed_in_version_group. Gen3 value = earliest change made in gen>=4.
    later = sorted((c for c in mchg.get(mid, []) if vg_gen[c['changed_in_version_group_id']] >= 4), key=lambda c: vg_order(c['changed_in_version_group_id']))
    g3 = dict(cur)
    for k in cur:
        for c in later:
            if c.get(k):
                g3[k] = c[k]; break
    tid = int(g3['type_id'])
    tname = type_ident.get(tid, 'unknown')
    if r['damage_class_id'] == '1': cat = 'status'
    else: cat = 'physical' if tname in PHYS_TYPES else ('special' if tid <= 17 else 'status')
    ep = eff_prose.get(g3['effect_id'], {})
    short = link_markup(ep.get('short_effect', '')).replace('$effect_chance', g3['effect_chance'] or '?')
    moves.append(dict(id=int(mid), n=move_names[mid], t=tid if tid <= 17 else UNKNOWN_TYPE, c=cat,
        p=num(g3['power']), a=num(g3['accuracy']), pp=num(g3['pp']), pr=int(g3['priority']),
        e=short, f=move_flav.get(mid, ''), g=int(r['generation_id']), modern=dmg_class[r['damage_class_id']]))

# ---------- learnsets (Gen 3) ----------
LS_VG = {'5': 'RS', '6': 'E', '7': 'FRLG', '12': 'Colo', '13': 'XD'}
METH = {'1': 'L', '2': 'E', '3': 'T', '4': 'M'}
machines = {}
for r in rows('machines'):
    if r['version_group_id'] in LS_VG: machines[(r['version_group_id'], r['move_id'])] = int(r['machine_number'])
learn = collections.defaultdict(lambda: collections.defaultdict(list))
pids = set(pokemon_ids)
for r in rows('pokemon_moves'):
    if r['pokemon_id'] in pids and r['version_group_id'] in LS_VG and r['pokemon_move_method_id'] in METH and r['move_id'] in mv_rows:
        m = METH[r['pokemon_move_method_id']]
        x = int(r['level'] or 0) if m == 'L' else (machines.get((r['version_group_id'], r['move_id'])) if m == 'M' else 0)
        e = [m, x, int(r['move_id'])]
        L = learn[r['pokemon_id']][LS_VG[r['version_group_id']]]
        if e not in L: L.append(e)
# keep Emerald + FRLG; RS only where Emerald data is missing (Deoxys forms); XD only for its unique tutor moves
for pid_, p in learn.items():
    if 'E' in p: p.pop('RS', None)
    p.pop('Colo', None)
    if 'XD' in p: p['XD'] = [e for e in p['XD'] if e[0] == 'T'] or None
    if p.get('XD') is None: p.pop('XD', None)
for p in learn.values():
    for k, L in p.items():
        L.sort(key=lambda e: ('LMTE'.index(e[0]), e[1] or 0, move_names[str(e[2])]))

# ---------- assemble pokemon ----------
out_pk = []
for pid in pokemon_ids:
    r = pk[pid]; sid = r['species_id']; s = species[sid]
    is_default = r['is_default'] == '1'
    name = sp_names[sid]
    fname = None
    o = dict(id=int(pid), sid=int(sid), n=name, t=gen3_types(pid), s=gen3_stats(pid), ab=gen3_abilities(pid),
             h=int(r['height']), w=int(r['weight']), evy=gen3_ev(pid))
    if held.get(pid): o['hi'] = {v: x for v, x in held[pid].items()}
    if is_default:
        o.update(g=int(s['generation_id']), ge=genus.get(sid, ''), ch=int(s['evolution_chain_id']),
                 fr=(num(s['evolves_from_species_id']) if num(s['evolves_from_species_id']) and num(s['evolves_from_species_id'])<=MAXDEX else None), ev=evo_by_species.get(sid, []), gr=int(s['gender_rate']),
                 cr=int(s['capture_rate']), bh=int(s['base_happiness']), hc=int(s['hatch_counter']),
                 eg=eggs.get(sid, []), gw=growth.get(s['growth_rate_id'], '').replace('-', ' ').title(), sh=shape_names.get(s['shape_id'], ''), co=color_names.get(s['color_id'], ''), bx=num(r['base_experience']),
                 lg=int(s['is_legendary']), my=int(s['is_mythical']), bb=int(s['is_baby']),
                 fl={versions[v]['identifier']: t for v, t in sorted(flav[sid].items(), key=lambda x: int(x[0]))})
        if form_desc.get(sid): o['fd'] = clean(form_desc[sid])
    else:
        o['form'] = r['identifier'].split('-', 1)[1].title()
    out_pk.append(o)
# form names from pokemon_form_names
fnm = {}
for f in rows('pokemon_forms'):
    if f['pokemon_id'] in pids and f['is_default'] == '1' and form_names.get(f['id']): fnm[f['pokemon_id']] = form_names[f['id']]
for o in out_pk:
    if 'form' in o and fnm.get(str(o['id'])): o['form'] = fnm[str(o['id'])]

# ---------- abilities ----------
ab_names = en('ability_names', 'ability_id')
ab_prose = {r['ability_id']: r for r in rows('ability_prose') if r['local_language_id'] == EN}
ab_flav = {}
for r in rows('ability_flavor_text'):
    if r['language_id'] == EN and r['version_group_id'] in ('6', '5', '7') and r['ability_id'] in GEN3_ABILITIES:
        if r['version_group_id'] == '6' or r['ability_id'] not in ab_flav: ab_flav[r['ability_id']] = clean(r['flavor_text'])
abilities = [dict(id=int(a), n=ab_names[a], f=ab_flav.get(a, ''), e=link_markup(ab_prose.get(a, {}).get('short_effect', '')),
                  d=link_markup(ab_prose.get(a, {}).get('effect', ''))) for a in sorted(GEN3_ABILITIES, key=int)]

# ---------- encounters ----------
slots = {r['id']: r for r in rows('encounter_slots')}
meth_names = {r['encounter_method_id']: r['name'] for r in rows('encounter_method_prose') if r['local_language_id'] == EN}
meth_ident = {r['id']: r['identifier'] for r in rows('encounter_methods')}
cond_names = en('encounter_condition_value_prose', 'encounter_condition_value_id')
cond_ident = {r['id']: r for r in rows('encounter_condition_values')}
emap = collections.defaultdict(list)
for r in rows('encounter_condition_value_map'): emap[r['encounter_id']].append(r['encounter_condition_value_id'])
areas = {r['id']: r for r in rows('location_areas')}
area_names = en('location_area_prose', 'location_area_id')
region_names = en('region_names', 'region_id')
def area_label(ident):
    # PokeAPI's English area prose is unreliable ("Road 1"); humanize the identifier instead
    if not ident: return ''
    out = []
    for w in ident.split('-'):
        if re.fullmatch(r'bf\d+', w): out.append('B' + w[2:] + 'F')
        elif re.fullmatch(r'b?\d+f|\d+r', w): out.append(w.upper())
        elif w.endswith('s') and w[:-1] in ('bill','manias','duking','mayor','miror'): out.append(w[:-1].capitalize() + "'s")
        elif w in ('of', 'the', 'to', 'towards', 'from', 'and', 'in', 'on'): out.append(w)
        else: out.append(w.capitalize())
    s = ' '.join(out)
    return AREA_FIX.get(s, s)
AREA_FIX = {'Area': '', '1fsmall Room': '1F (small room)', 'Backsmall Room': 'Back (small room)', "Manias House": "Mania's House",
    'Stevens House': "Steven's House", 'Neacro Bike Area': 'NE (Acro Bike area)', 'Nwmach Bike Area': 'NW (Mach Bike area)',
    'Se': 'SE', 'Sw': 'SW', 'Tv Studio': 'TV Studio', 'Ss Anne Dock': 'S.S. Anne dock', 'Silph Co 7F': 'Silph Co. 7F',
    'Pokemon Center': 'Pokémon Center', 'North towards Pewter City': 'North (towards Pewter City)',
    'South towards Viridian City': 'South (towards Viridian City)', '1F Cave Behind Team Rocket': '1F (cave behind Team Rocket)',
    'B1F Post Sewers': 'B1F (past the sewers)', 'Card E Room': 'Card Key room', 'Item Rooms': 'Item rooms'}
LOC_FIX = {'Pokemon Hq Lab': 'Pokémon HQ Lab', 'Pokespot': 'Poké Spot'}
# methods where 'rarity' is a slot percentage; for the rest (gift, static, roaming...) rate is meaningless
SLOT_METHODS = {'walk','old-rod','good-rod','super-rod','surf','rock-smash','headbutt-low','headbutt-normal','headbutt-high','seaweed','dark-grass','super-rod-spots','surf-spots','grass-spots','cave-spots','pokespot'}
agg = {}
for r in rows('encounters'):
    if r['version_id'] not in GEN3_VERSIONS or int(r['pokemon_id']) > MAXDEX and r['pokemon_id'] not in pids: continue
    sl = slots[r['encounter_slot_id']]
    conds = tuple(sorted(c for c in emap.get(r['id'], []) if cond_ident[c]['is_default'] == '0' or cond_ident[c]['encounter_condition_id'] == '2'))
    key = (r['version_id'], r['location_area_id'], int(r['pokemon_id']), sl['encounter_method_id'], conds)
    a = agg.setdefault(key, [99, 0, 0 if meth_ident[sl['encounter_method_id']] in SLOT_METHODS else None])
    a[0] = min(a[0], int(r['min_level'])); a[1] = max(a[1], int(r['max_level']))
    a[2] = (a[2] + int(sl['rarity'] or 0)) if meth_ident[sl['encounter_method_id']] in SLOT_METHODS else None
used_methods, used_conds = set(), set()
loc_out = {}
for (v, area, pid, m, conds), (lo, hi, rate) in agg.items():
    ar = areas[area]; lid = ar['location_id']; L = locations[lid]
    if lid not in loc_out:
        _ln = loc_names.get(lid, L['identifier'].replace('-', ' ').title())
        loc_out[lid] = dict(id=int(lid), n=LOC_FIX.get(_ln, _ln),
                            r=int(L['region_id']) if L['region_id'] else 0, a={})
    an = area_label(ar['identifier'])
    A = loc_out[lid]['a'].setdefault(area, dict(id=int(area), n=an, e=[]))
    used_methods.add(m); used_conds.update(conds)
    A['e'].append([int(v), pid, int(m), lo, hi, rate, [int(c) for c in conds]])
# v4: towns/places with no wild Pokémon (shops, gyms, NPCs come from Bulbapedia in bp_places.py)
EXTRA_LOC = ['230', '232', '233', '568', '570', '571', '572', '805', '806', '808', '809']
for lid in EXTRA_LOC:
    if lid not in loc_out:
        L = locations[lid]; _ln = loc_names.get(lid, L['identifier'].replace('-', ' ').title())
        loc_out[lid] = dict(id=int(lid), n=LOC_FIX.get(_ln, _ln), r=int(L['region_id']), a={})
locs = []
for L in loc_out.values():
    L['a'] = sorted(L['a'].values(), key=lambda a: a['id'])
    for A in L['a']: A['e'].sort(key=lambda e: (e[0], e[2], -(e[5] or 0), e[1]))
    locs.append(L)
locs.sort(key=lambda L: (L['r'], L['n']))

dex = dict(
    types=[dict(id=i, n=type_names[str(i)]) for i in TYPE_IDS], chart=chart,
    pokemon=out_pk, moves=moves, abilities=abilities,
    versions={v: dict(n=version_names[v], k=versions[v]['identifier']) for v in GEN3_VERSIONS},
    items={i: item_names[i] for i in sorted(held_items_used | {r[k] for r in evo_ok for k in ('trigger_item_id', 'held_item_id') if r[k]}, key=int)},
    regions={k: v for k, v in region_names.items() if int(k) in (1, 2, 3, 11)},
)
enc = dict(locations=locs, methods={m: meth_names.get(m, meth_ident[m].replace('-', ' ').title()) for m in used_methods},
           conds={c: cond_names.get(c, cond_ident[c]['identifier']) for c in used_conds})
os.makedirs(OUT, exist_ok=True)
for name, obj in (('dex', dex), ('learn', {k: v for k, v in learn.items()}), ('enc', enc)):
    json.dump(obj, open(OUT + name + '.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(name, os.path.getsize(OUT + name + '.json'))
print('pokemon', len(out_pk), 'moves', len(moves), 'abilities', len(abilities), 'locations', len(locs), 'evo rows kept', len(evo_ok), 'dropped', len(evo_dropped))
missing_evo = [o['n'] for o in out_pk if o.get('fr') and not o.get('ev')]
print('evolved species lacking a Gen<=3 method:', missing_evo)
print('no learnset:', [o['n'] + str(o.get('form', '')) for o in out_pk if str(o['id']) not in learn])
print('learnset games missing E:', [o['id'] for o in out_pk if 'E' not in learn.get(str(o['id']), {})][:50])
haveenc = {e[1] for L in locs for A in L['a'] for e in A['e']}
print('species with no encounter:', [(o['id'], o['n']) for o in out_pk if o['id'] not in haveenc and 'form' not in o])
