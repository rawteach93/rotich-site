"""Kenya outline for the field map, from world-atlas countries-50m.json (Natural Earth, public domain; package ISC).
Run: python3 -I kenya.py /path/to/countries-50m.json
Writes kenya.json next to this script: an SVG path in a lon/lat equirectangular frame (Kenya straddles the equator,
so plain lon/lat is close to true shape), plus the frame so build.py can place pins with the same numbers."""
import json, sys
from pathlib import Path

src = Path(sys.argv[1])
topo = json.loads(src.read_text())
sx, sy = topo['transform']['scale']
tx, ty = topo['transform']['translate']

# decode delta-encoded, quantised arcs into lon/lat
arcs = []
for arc in topo['arcs']:
    x = y = 0
    pts = []
    for dx, dy in arc:
        x += dx; y += dy
        pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)

def ring(indices):
    out = []
    for i in indices:
        pts = arcs[i] if i >= 0 else list(reversed(arcs[~i]))
        out.extend(pts if not out else pts[1:])
    return out

geoms = topo['objects']['countries']['geometries']
kenya = next(g for g in geoms if str(g.get('id')) == '404')
polys = kenya['arcs'] if kenya['type'] == 'MultiPolygon' else [kenya['arcs']]
rings = [ring(r) for poly in polys for r in poly]

lons = [p[0] for r in rings for p in r]
lats = [p[1] for r in rings for p in r]
pad = 0.35
W0, E0, S0, N0 = min(lons) - pad, max(lons) + pad, min(lats) - pad, max(lats) + pad
K = 60  # px per degree
proj = lambda lon, lat: (round((lon - W0) * K, 1), round((N0 - lat) * K, 1))

def fmt(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s

d = []
for r in rings:
    pts = [proj(*p) for p in r]
    # drop consecutive duplicates after rounding
    clean = [pts[0]]
    for p in pts[1:]:
        if p != clean[-1]:
            clean.append(p)
    if len(clean) < 3:
        continue
    d.append('M' + ' '.join(f'{fmt(x)} {fmt(y)}' for x, y in clean) + 'Z')

out = dict(d=''.join(d), W=W0, N=N0, K=K, width=round((E0 - W0) * K), height=round((N0 - S0) * K),
           points=sum(len(r) for r in rings), bbox=[min(lons), min(lats), max(lons), max(lats)])
(Path(__file__).with_name('kenya.json')).write_text(json.dumps(out))
print('rings', len(rings), 'points', out['points'], 'viewBox', out['width'], out['height'], 'bbox', [round(v, 2) for v in out['bbox']], 'path chars', len(out['d']))
