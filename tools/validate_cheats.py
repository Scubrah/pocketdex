"""Check site/data/cheats.json against the cached source pages: every code line must appear verbatim in its source(s)."""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
d = json.load(open(os.path.join(ROOT, 'site', 'data', 'cheats.json')))
txt = {k: re.sub(r'\s+', ' ', open(os.path.join(ROOT, 'raw-cheats', f), encoding='utf-8').read()) for k, f in [('pc', 'pokemoncoders.txt'), ('sc', 'supercheats.txt')]}
bad, n, fails = [], 0, 0
for c in d['cheats']:
    for e in c['e']:
        if e[0] != 'c': continue
        for l in e[2]:
            n += 1
            if not any(l in txt[s] for s in c['src']): bad.append((c['t'], l))
checks = [('every code line found verbatim in a credited source', not bad, bad[:5]),
          ('categories cover every cheat once', sorted(i for k in d['cats'] for i in k['ids']) == list(range(len(d['cheats']))), ''),
          ('both sources credited with URLs', all(s['url'].startswith('https://') for s in d['sources'].values()), ''),
          ('safety warnings present', len(d['warn']) >= 3, '')]
for name, ok, x in checks: print('PASS' if ok else 'FAIL', name, x if not ok else ''); fails += not ok
print(f'{n} code lines checked; {len(checks) - fails}/{len(checks)} cheat checks passed'); sys.exit(1 if fails else 0)
