"""Convert downloaded Bulbapedia maps to webp under site/maps/ and write site/data/maps.json."""
import json, os
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RM = os.path.join(ROOT, 'raw-maps'); OUT = os.path.join(ROOT, 'site', 'maps'); os.makedirs(OUT, exist_ok=True)
plan = json.load(open(os.path.join(RM, 'plan.json')))
pick = json.load(open(os.path.join(RM, 'annotated_pick.json'))) if os.path.exists(os.path.join(RM, 'annotated_pick.json')) else {}
MAXW = 640
def conv(src, dst, lossless):
    if os.path.exists(dst) and os.path.getmtime(dst) > os.path.getmtime(src):
        with Image.open(dst) as d: return d.size
    im = Image.open(src); im.load()
    im = im.convert('RGBA') if im.mode in ('P', 'LA', 'RGBA') or 'transparency' in im.info else im.convert('RGB')
    if im.width > MAXW:  # nearest keeps pixel art crisp
        im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.NEAREST)
    if lossless: im.save(dst, 'WEBP', lossless=True, method=6, quality=100)
    else: im.save(dst, 'WEBP', quality=82, method=6)
    # keep the smaller of lossless/lossy for big images
    if lossless and os.path.getsize(dst) > 140_000:
        tmp = dst + '.q.webp'; im.save(tmp, 'WEBP', quality=85, method=6)
        if os.path.getsize(tmp) < os.path.getsize(dst): os.replace(tmp, dst)
        else: os.remove(tmp)
    return im.size
out, total = {}, 0
for lid, v in plan.items():
    rec = {}
    if v.get('main'):
        f = os.path.join(RM, 'files', v['main'].replace('/', '_'))
        if os.path.exists(f):
            w, h = conv(f, os.path.join(OUT, f'{lid}.webp'), True)
            rec.update(m=f'maps/{lid}.webp', mw=w, mh=h, mc=os.path.splitext(v['main'])[0])
    if v.get('region'):
        f = os.path.join(RM, 'files', v['region'].replace('/', '_'))
        if os.path.exists(f):
            conv(f, os.path.join(OUT, f'r{lid}.webp'), True); rec['r'] = f'maps/r{lid}.webp'
    ann = pick.get(lid)
    if ann and os.path.exists(os.path.join(RM, 'files', ann)):
        w, h = conv(os.path.join(RM, 'files', ann), os.path.join(OUT, f'{lid}a.webp'), True)
        rec.update(a=f'maps/{lid}a.webp', ac=os.path.splitext(ann)[0])
    if rec:
        rec['src'] = v.get('page'); out[lid] = rec
json.dump(out, open(os.path.join(ROOT, 'site', 'data', 'maps.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
print('locations with map:', sum(1 for r in out.values() if 'm' in r), 'with region map:', sum(1 for r in out.values() if 'r' in r), 'of', len(plan), '| maps dir bytes:', total)
