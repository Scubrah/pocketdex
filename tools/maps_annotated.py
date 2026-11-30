"""Download Bulbapedia 'annotated' (item-marker) maps picked by bp_items.py (raw-maps/annotated_pick.json). Polite + cached."""
import json, os, sys, time, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bp_fetch
RM = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw-maps')
pick = json.load(open(os.path.join(RM, 'annotated_pick.json')))
infop = os.path.join(RM, 'imageinfo.json'); info = json.load(open(infop))
todo = [f for f in set(pick.values()) if f not in info]
for i in range(0, len(todo), 20):
    b = todo[i:i + 20]
    q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'formatversion': '2', 'prop': 'imageinfo', 'iiprop': 'url|size', 'titles': '|'.join('File:' + f for f in b)})
    d = json.load(urllib.request.urlopen(urllib.request.Request('https://archives.bulbagarden.net/w/api.php?' + q, headers={'User-Agent': bp_fetch.UA}), timeout=60))
    norm = {n['to']: n['from'] for n in d['query'].get('normalized', [])}
    for pg in d['query']['pages']:
        src = norm.get(pg['title'], pg['title']); info[src[5:]] = (pg.get('imageinfo') or [None])[0]
    json.dump(info, open(infop, 'w'), indent=1); time.sleep(1.3)
for f in sorted(set(pick.values())):
    out = os.path.join(RM, 'files', f)
    if os.path.exists(out) or not info.get(f): continue
    open(out, 'wb').write(urllib.request.urlopen(urllib.request.Request(info[f]['url'], headers={'User-Agent': bp_fetch.UA}), timeout=60).read())
    print('got', f, flush=True); time.sleep(1.3)
print('DONE')
