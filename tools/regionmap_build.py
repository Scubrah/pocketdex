"""Build clickable region maps from the Gen-III-era town-map highlight images (raw-maps/regionrev/).
Each location's image is the region map with that location highlighted. Images are clustered by base map,
the base is the per-pixel median of the cluster, and each location's hotspot rectangles are the connected
components where its image differs from the base. Output: site/maps/region-*.webp + site/data/rmaps.json."""
import json, os
import numpy as np
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RR = os.path.join(ROOT, 'raw-maps', 'regionrev')
picked = json.load(open(os.path.join(RR, 'picked.json')))
enc = json.load(open(os.path.join(ROOT, 'site', 'data', 'enc.json')))
LOC = {str(l['id']): l for l in enc['locations']}
plan = json.load(open(os.path.join(ROOT, 'raw-maps', 'plan.json')))
def load(lid):
    # Kanto mainland: Archives only kept FRLG-style revisions for ~13 places, so use the current (HGSS-style)
    # Kanto town map, which exists for every place, to keep hotspots pixel-accurate and complete.
    cur = os.path.join(ROOT, 'raw-maps', 'files', (plan.get(lid, {}).get('region') or '').replace('/', '_'))
    if LOC[lid]['r'] == 1 and os.path.isfile(cur):
        a = Image.open(cur)
        if a.size == (192, 145): return np.asarray(a.convert('RGB')).astype(np.int16)
    return np.asarray(Image.open(os.path.join(RR, f'{lid}.png')).convert('RGB')).astype(np.int16)
imgs = {lid: load(lid) for lid in picked if os.path.exists(os.path.join(RR, f'{lid}.png'))}
# cluster by size + similarity
clusters = []
for lid, a in sorted(imgs.items(), key=lambda x: int(x[0])):
    for c in clusters:
        b = imgs[c[0]]
        if b.shape == a.shape and (np.abs(a - b).max(axis=2) > 40).mean() < 0.05: c.append(lid); break
    else: clusters.append([lid])
def components(mask):
    h, w = mask.shape; seen = np.zeros_like(mask, bool); out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]: continue
        st = [(y0, x0)]; seen[y0, x0] = True; pts = []
        while st:
            y, x = st.pop(); pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]: seen[ny, nx] = True; st.append((ny, nx))
        p = np.array(pts); out.append([p[:, 1].min(), p[:, 0].min(), p[:, 1].max() + 1, p[:, 0].max() + 1, len(pts)])
    return out
def merge(rects, gap=2):
    rects = [r[:4] for r in rects]; changed = True
    while changed:
        changed = False
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                a, b = rects[i], rects[j]
                if a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]:
                    rects[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; rects.pop(j); changed = True; break
            if changed: break
    return rects
def mode_base(c):
    uniq = {}; [uniq.setdefault(imgs[x].tobytes(), imgs[x]) for x in c]   # identical highlights (e.g. 7 Tanoby chambers) count once
    stack = np.stack(list(uniq.values())).astype(np.int32)
    code = (stack[..., 0] << 16) | (stack[..., 1] << 8) | stack[..., 2]   # per-pixel most common colour
    srt = np.sort(code, axis=0); n = srt.shape[0]
    best = srt[0].copy(); bestc = np.zeros(best.shape, np.int32); run = np.ones(best.shape, np.int32)
    for i in range(1, n + 1):
        if i < n: same = srt[i] == srt[i - 1]
        end = np.ones(best.shape, bool) if i == n else ~same
        upd = end & (run > bestc); best[upd] = srt[i - 1][upd]; bestc[upd] = run[upd]
        if i < n: run = np.where(same, run + 1, 1)
    return np.stack([(best >> 16) & 255, (best >> 8) & 255, best & 255], axis=-1).astype(np.int16)
shifts = {}
def blocks(d, comps, B=4):
    # follow the highlight's real shape: 4px blocks -> horizontal runs -> merge runs with equal x-extent vertically
    keep = np.zeros_like(d)
    for c in comps: keep[c[1]:c[3], c[0]:c[2]] |= d[c[1]:c[3], c[0]:c[2]]
    h, w = d.shape; bh, bw = (h + B - 1) // B, (w + B - 1) // B
    bm = np.zeros((bh, bw), bool)
    for by in range(bh):
        for bx in range(bw): bm[by, bx] = keep[by*B:(by+1)*B, bx*B:(bx+1)*B].sum() >= 2
    runs = []
    for by in range(bh):
        bx = 0
        while bx < bw:
            if bm[by, bx]:
                x0 = bx
                while bx < bw and bm[by, bx]: bx += 1
                runs.append([x0, by, bx, by + 1])
            else: bx += 1
    out = []
    for r in runs:
        m = next((o for o in out if o[0] == r[0] and o[2] == r[2] and o[3] == r[1]), None)
        if m: m[3] = r[3]
        else: out.append(r)
    # tight-crop each rect to the actual diff pixels
    res = []
    for x0, y0, x1, y1 in out:
        sub = keep[y0*B:y1*B, x0*B:x1*B]; ys, xs = np.nonzero(sub)
        if len(xs): res.append([x0*B + xs.min(), y0*B + ys.min(), x0*B + xs.max() + 1, y0*B + ys.max() + 1])
    return res
NAMES = {'Pallet Town': ('kanto', 1, 'Kanto'), 'One Island': ('sevii123', 1, 'Sevii 1–3'), 'Four Island': ('sevii45', 1, 'Sevii 4–5'),
         'Six Island': ('sevii67', 1, 'Sevii 6–7'), 'New Bark Town': ('johto', 2, 'Johto'), 'Littleroot Town': ('hoenn', 3, 'Hoenn'),
         'Route 101': ('hoenn', 3, 'Hoenn'), 'Route 29': ('johto', 2, 'Johto')}
for n in ['Tanoby Ruins', 'Canyon Entrance', 'Sevault Canyon', 'Seven Island']: NAMES[n] = ('sevii67', 1, 'Sevii 6–7')
# merge clusters that resolve to the same map
byk = {}
for c in clusters:
    names = {LOC[x]['n'] for x in c}; key = next((NAMES[n] for n in NAMES if n in names), None)
    if key and len(c) >= 2: byk.setdefault(key, []).extend(c)
    else: byk.setdefault(('?', tuple(c)), []).extend(c)
clusters = list(byk.values())
out = []; report = []
os.makedirs(os.path.join(ROOT, 'site', 'maps'), exist_ok=True)
for c in clusters:
    if len(c) < 3: report.append(('skipped small cluster', [LOC[x]['n'] for x in c])); continue
    # some revisions are drawn a few pixels offset: align every member to the cluster's first image
    ref = imgs[c[0]]
    for x in c[1:]:
        a = imgs[x]; best = (2.0, 0, 0)
        for dy in range(-8, 9):
            for dx in range(-8, 9):
                f = (np.abs(np.roll(a, (dy, dx), (0, 1)) - ref).max(axis=2) > 40).mean()
                if f < best[0]: best = (f, dy, dx)
        if best[1] or best[2]: imgs[x] = np.roll(a, (best[1], best[2]), (0, 1)); shifts[x] = (best[1], best[2]); report.append(('aligned', LOC[x]['n'], best[1], best[2]))
    base = mode_base(c); shift_of = {x: shifts.get(x, (0, 0)) for x in c}
    sub = {}
    for x in c: sub.setdefault(shift_of[x], []).append(x)
    base_for = {}
    for sh, xs in sub.items():
        b = mode_base(xs) if len(xs) < len(c) and len({imgs[x].tobytes() for x in xs}) >= 3 else base
        for x in xs: base_for[x] = b
    if False:
        stack = None
    names = {LOC[x]['n'] for x in c}
    key = next((NAMES[n] for n in NAMES if n in names), None)
    if not key: report.append(('unnamed cluster', sorted(names)[:6])); continue
    k, reg, title = key
    if any(o['key'] == k for o in out): k = k + str(len(out)); title += ' (alt)'
    h, w = base.shape[:2]; hs = []
    for lid in c:
        d = np.abs(imgs[lid] - base_for[lid]).max(axis=2) > 40
        comps = [r for r in components(d) if r[4] >= 3]
        if not comps: report.append(('no diff', LOC[lid]['n'])); continue
        if LOC[lid]['n'] in ('Birth Island',):  # stray marker-icon change elsewhere on this revision: keep the island itself
            big = max(comps, key=lambda r: r[4]); comps = [r for r in comps if abs(r[0] - big[0]) < 20 and abs(r[1] - big[1]) < 20]
        rects = blocks(d, comps)
        if len(rects) > 10:  # noisy (map revision differs): keep only the red highlight-cursor pixels
            a = imgs[lid]; d2 = d & (a[:, :, 0] > 180) & (a[:, :, 1] < 110)
            c2 = [r for r in components(d2) if r[4] >= 3]
            if c2: rects = blocks(d2, c2); report.append(('highlight-colour only', LOC[lid]['n'], len(rects)))
        if sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects) > 0.25 * w * h: report.append(('diff too large', LOC[lid]['n'])); continue
        hs.append([int(lid), [[round(100 * (r[0] - 1) / w, 2), round(100 * (r[1] - 1) / h, 2), round(100 * (r[2] - r[0] + 2) / w, 2), round(100 * (r[3] - r[1] + 2) / h, 2)] for r in rects]])
    if k == 'kanto':  # places with no HGSS-era highlight, placed from neighbouring hotspots
        H = {LOC[str(l)]['n']: rs for l, rs in hs}
        if 'Indigo Plateau' in H and 'Route 22' in H:
            ip, r22 = H['Indigo Plateau'][0], H['Route 22'][0]
            y0 = ip[1] + ip[3]; hs.append([int(next(i for i, l in LOC.items() if l['n'] == 'Route 23' and l['r'] == 1)), [[ip[0], y0, ip[2], round(max(2.0, r22[1] - y0 + 1), 2)]]])
        if 'Fuchsia City' in H:
            hs.append([int(next(i for i, l in LOC.items() if l['n'] == 'Safari Zone' and l['r'] == 1)), H['Fuchsia City']])
        r23 = next((x for x in hs if LOC[str(x[0])]['n'] == 'Route 23'), None)
        if r23:
            for i, l in LOC.items():
                if l['n'] == 'Victory Road' and l['r'] == 1: hs.append([int(i), r23[1]])
        report.append(('kanto manual', 'Route 23 (between Indigo Plateau and Route 22), Safari Zone (= Fuchsia City)'))
    fn = f'maps/region-{k}.webp'
    Image.fromarray(base.astype(np.uint8)).save(os.path.join(ROOT, 'site', fn), 'WEBP', lossless=True)
    out.append(dict(key=k, r=reg, title=title, img=fn, w=w, h=h, hs=hs))
    report.append((k, len(c), 'hotspots', len(hs)))
ORDER = ['kanto', 'sevii123', 'sevii45', 'sevii67', 'johto', 'hoenn']
out.sort(key=lambda m: ORDER.index(m['key']) if m['key'] in ORDER else 99)
json.dump(out, open(os.path.join(ROOT, 'site', 'data', 'rmaps.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
for r in report: print(*r)
