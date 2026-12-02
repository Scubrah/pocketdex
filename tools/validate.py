"""Spot-check the built data against well-known Gen 3 facts (sources: Bulbapedia / in-game)."""
import json, os, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'data')
d = json.load(open(f'{D}/dex.json')); L = json.load(open(f'{D}/learn.json')); E = json.load(open(f'{D}/enc.json')); B = json.load(open(f'{D}/bp.json'))
P = {p['id']: p for p in d['pokemon']}; M = {m['n']: m for m in d['moves']}; T = {t['n']: i for i, t in enumerate(d['types'])}
TID = {t['n']: t['id'] for t in d['types']}; A = {a['n']: a['id'] for a in d['abilities']}
fails = []; n = 0
def check(name, cond):
    global n; n += 1
    if not cond: fails.append(name)
def types(i): return [d['types'][[t['id'] for t in d['types']].index(x)]['n'] for x in P[i]['t']]
def eff(a, b): return d['chart'][T[a]][T[b]] / 2
check('386 species', len([p for p in d['pokemon'] if 'form' not in p]) == 386)
check('alt forms = Deoxys x3 + Castform x3', sorted(p['id'] for p in d['pokemon'] if 'form' in p) == [10001,10002,10003,10013,10014,10015])
check('354 moves', len(d['moves']) == 354); check('76 abilities', len(d['abilities']) == 76); check('17 types, no Fairy', len(d['types']) == 17 and 'Fairy' not in T)
check('25 natures', len(d.get('natures') or []) == 25 and sum(1 for n in d['natures'] if n.get('neu')) == 5)
check('Gen 1–3 item catalog', len(d['items']) >= 340 and len(d.get('itemMeta') or {}) == len(d['items']))
check('Clefairy Normal', types(35) == ['Normal']); check('Jigglypuff Normal', types(39) == ['Normal']); check('Marill Water', types(183) == ['Water'])
check('Snubbull Normal', types(209) == ['Normal']); check('Ralts Psychic', types(280) == ['Psychic']); check('Magnemite Elec/Steel', types(81) == ['Electric', 'Steel'])
check('Butterfree SpA 80', P[12]['s'][3] == 80); check('Pikachu Def 30', P[25]['s'][2] == 30); check('Beedrill Atk 80', P[15]['s'][1] == 80)
check('Alakazam SpD 85', P[65]['s'][4] == 85); check('Pidgeot Spe 91', P[18]['s'][5] == 91)
check('Gengar Levitate only', P[94]['ab'] == [A['Levitate']]); check('Pidgey Keen Eye only', P[16]['ab'] == [A['Keen Eye']])
check('Bulbasaur Overgrow only', P[1]['ab'] == [A['Overgrow']]); check('Magnemite Magnet Pull/Sturdy', P[81]['ab'] == [A['Magnet Pull'], A['Sturdy']])
check('Bite Dark 60 special', (M['Bite']['t'], M['Bite']['p'], M['Bite']['c']) == (TID['Dark'], 60, 'special'))
check('Crabhammer 90/85 special', (M['Crabhammer']['p'], M['Crabhammer']['a'], M['Crabhammer']['c']) == (90, 85, 'special'))
check('Thunder acc 70', M['Thunder']['a'] == 70); check('Tackle 35/95', (M['Tackle']['p'], M['Tackle']['a']) == (35, 95))
check('Hypnosis acc 60', M['Hypnosis']['a'] == 60); check('Curse ??? type', M['Curse']['t'] == 0)
check('Shadow Ball physical', M['Shadow Ball']['c'] == 'physical'); check('Hidden Power physical (Normal)', M['Hidden Power']['c'] == 'physical')
check('Ghost->Steel 0.5', eff('Ghost', 'Steel') == .5); check('Dark->Steel 0.5', eff('Dark', 'Steel') == .5)
check('Bug->Poison 0.5', eff('Bug', 'Poison') == .5); check('Poison->Bug 1', eff('Poison', 'Bug') == 1)
check('Ghost->Psychic 2', eff('Ghost', 'Psychic') == 2); check('Ground->Flying 0', eff('Ground', 'Flying') == 0)
mv = {m['id']: m['n'] for m in d['moves']}
bl = [(mv[x[2]], x[1]) for x in L['1']['E'] if x[0] == 'L']
check('Bulbasaur E level-up', bl == [('Tackle',1),('Growl',4),('Leech Seed',7),('Vine Whip',10),('Poison Powder',15),('Sleep Powder',15),('Razor Leaf',20),('Sweet Scent',25),('Growth',32),('Synthesis',39),('Solar Beam',46)])
check('Bulbasaur TM06 Toxic', ['M', 6, M['Toxic']['id']] in L['1']['E'])
check('Every Pokémon has an Gen 3 learnset', all(('E' in v or 'RS' in v or 'FRLG' in v) for v in L.values()) and len(L) == 392)
check('Eevee evolutions Gen3 only', sorted(p['id'] for p in d['pokemon'] if p.get('fr') == 133) == [134, 135, 136, 196, 197])
check('Espeon day friendship', P[196]['ev'] == ['Level up with high friendship during the day'])
check('Milotic beauty', 'Beauty' in P[350]['ev'][0]); check('Shedinja special', 'Nincada' in P[292]['ev'][0])
check('Chansey not from Happiny', P[113].get('fr') is None)
def enc(loc, ver):
    out = {}
    for l in E['locations']:
        if l['n'] == loc:
            for a in l['a']:
                for e in a['e']:
                    if e[0] == ver and E['methods'][str(e[2])].startswith('Walking'): out[P[e[1]]['n']] = e[5]
    return out
check('Emerald Route 101 grass', enc('Route 101', 9) == {'Wurmple': 45, 'Poochyena': 45, 'Zigzagoon': 10})
check('FireRed Route 1 grass', enc('Route 1', 10) == {'Pidgey': 50, 'Rattata': 50})
check('Bulbapedia Gen3 ability text for all 76', len(B['abilityGen3']) == 76)
check('Bulbapedia event availability for 8 event Pokémon', len(B['availability']) == 8)
print(f'{n - len(fails)}/{n} checks passed'); [print('FAIL', f) for f in fails]
sys.exit(1 if fails else 0)
