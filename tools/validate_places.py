"""v4 spot checks for places.json against facts read from Bulbapedia (Lilycove Dept Store, Mauville Game Corner, Petalburg Gym, Move Tutor, Celadon Dept Store, Name Rater)."""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'data')
P = json.load(open(os.path.join(D, 'places.json'))); dex = json.load(open(os.path.join(D, 'dex.json'))); enc = json.load(open(os.path.join(D, 'enc.json')))
LID = {l['n']: str(l['id']) for l in enc['locations']}
MV = {m['n']: m['id'] for m in dex['moves']}; IT = {v: k for k, v in dex['items'].items()}
ok = 0; fails = []
def check(name, cond):
    global ok
    if cond: ok += 1
    else: fails.append(name)
def shop(lid, sub, v): return [s for s in P['shops'].get(LID[lid], []) if sub in s['n'] and v in s['v']]
lc = shop('Lilycove City', 'Fourth floor', 9)
check('Lilycove 4F sells TM38 Fire Blast 5500', any(r[0].startswith(f"m{MV['Fire Blast']}:") and r[1] == 5500 for s in lc for r in s['it']))
check('Lilycove 3F sells HP Up 9800', any(r[0] == IT['HP Up'] and r[1] == 9800 for s in shop('Lilycove City', 'Third floor', 9) for r in s['it']))
mg = shop('Mauville City', 'Game Corner', 9)
check('Mauville prize TM24 Thunderbolt 4000 coins', any(r[0].startswith(f"m{MV['Thunderbolt']}:") and r[1] == 4000 and r[2] == 'C' for s in mg for r in s['it']))
check('Mauville prize TM32 Double Team 1500 coins', any(r[0].startswith(f"m{MV['Double Team']}:") and r[1] == 1500 for s in mg for r in s['it']))
g = [b for gy in P['gyms'][LID['Petalburg City']] for b in gy['b'] if b['v'] == [9] and not b['lbl']]
check('Norman Emerald first battle: Spinda27 Vigoroth27 Linoone29 Slaking31', bool(g) and [(m[0], m[1]) for m in g[0]['mons']] == [(327, 27), (288, 27), (264, 29), (289, 31)])
check('Norman reward TM42 Facade', any(t[0].startswith(f"m{MV['Facade']}:") for gy in P['gyms'][LID['Petalburg City']] for t in gy['tm']))
fr_tut = [n for ns in P['npcs'].values() for n in ns if n['k'] == 'tutor' and n['v'] == [10, 11]]
check('FRLG has 15 normal + 3 special tutors', len(fr_tut) == 18)
check('FRLG Mega Punch tutor on Route 4', any(n['m'] == MV['Mega Punch'] for n in P['npcs'].get(LID['Route 4'], [])))
check('FRLG Celadon Dept 4F evolution stones 2100', any(r[0] == IT['Fire Stone'] and r[1] == 2100 for s in shop('Celadon City', '4F', 10) for r in s['it']))
check('Celadon Dept (RBY) sells TM07 Horn Drill', any(r[0].startswith(f"m{MV['Horn Drill']}:") for s in shop('Celadon City', 'Department', 1) for r in s['it']))
check('Goldenrod Name Rater (GSC)', any(n['t'] == 'Name Rater' and 4 in n['v'] for n in P['npcs'][LID['Goldenrod City']]))
check('Brock FRLG: Geodude12 Onix14', any(b['v'] == [10, 11] and [(m[0], m[1]) for m in b['mons']] == [(74, 12), (95, 14)] for gy in P['gyms'][LID['Pewter City']] for b in gy['b']))
check('Wallace is Emerald champion', any(x['who'] == 'Wallace' and x['b'][0]['v'] == [9] for x in P['league'][LID['Ever Grande City']]))
check('Route 2 FRLG trade Abra -> Mr. Mime', any(n['k'] == 'trade' and n['p'] == 63 and n['p2'] == 122 and 10 in n['v'] for n in P['npcs'][LID['Route 2']]))
check('Lapras gift at Silph Co. (Saffron, FRLG Lv25)', any(n['k'] == 'gift' and n['p'] == 131 and 10 in n['v'] for n in P['npcs'][LID['Saffron City']]))
print(f'{ok}/{ok + len(fails)} places checks passed'); [print('FAIL', f) for f in fails]
