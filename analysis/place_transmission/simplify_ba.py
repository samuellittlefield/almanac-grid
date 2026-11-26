"""Filter HIFLD Control Areas to the Southwest map extent and simplify (pure Python, no deps)."""
import json, sys, math
BBOX = (-121.5, 29.5, -101.5, 43.5)  # lon/lat extent around AZ, NV, NM, UT
TOL = 0.01  # degrees (~1 km) Douglas-Peucker tolerance

def rdp(pts, eps):
    if len(pts) < 3: return pts
    keep = [False]*len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts)-1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]; bx, by = pts[b]
        dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy)
        dmax, idx = 0.0, -1
        for i in range(a+1, b):
            px, py = pts[i]
            d = abs(dy*px - dx*py + bx*ay - by*ax)/L if L else math.hypot(px-ax, py-ay)
            if d > dmax: dmax, idx = d, i
        if dmax > eps:
            keep[idx] = True; stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]

def ring_bbox(r):
    xs=[p[0] for p in r]; ys=[p[1] for p in r]; return min(xs),min(ys),max(xs),max(ys)
def hits(bb): return not (bb[2]<BBOX[0] or bb[0]>BBOX[2] or bb[3]<BBOX[1] or bb[1]>BBOX[3])

def simplify(src_path):
    """HIFLD Control Areas -> the Southwest extent, simplified. Returns a FeatureCollection."""
    d = json.load(open(src_path))
    out = []
    for f in d['features']:
        g = f['geometry']; polys = g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        newpolys = []
        for poly in polys:
            outer = poly[0]
            if not hits(ring_bbox(outer)): continue
            rings = []
            for r in poly:
                s = [[round(x,3), round(y,3)] for x,y in rdp([tuple(p[:2]) for p in r], TOL)]
                if len(s) >= 4: rings.append(s)
            # drop slivers smaller than ~1 km2
            if rings:
                bb = ring_bbox(rings[0])
                if (bb[2]-bb[0])*(bb[3]-bb[1]) > 1e-4: newpolys.append(rings)
        if newpolys:
            p = f['properties']
            out.append({"type":"Feature","properties":{"ba_id":p['ID'],"name":p['NAME'],"sourcedate":p['SOURCEDATE'],"source":p['SOURCE']},
                        "geometry":{"type":"MultiPolygon","coordinates":newpolys}})
    return {"type": "FeatureCollection", "features": out}


if __name__ == "__main__":
    SRC, OUT = sys.argv[1], sys.argv[2]
    fc = simplify(SRC)
    json.dump(fc, open(OUT, 'w'), separators=(',', ':'))
    for f in fc['features']: print(f['properties']['ba_id'], f['properties']['name'], sum(len(r) for poly in f['geometry']['coordinates'] for r in poly))
