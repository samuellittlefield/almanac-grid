"""Filter HIFLD retail service territories to the Southwest extent, tag each with its balancing authority, simplify. Pure Python."""
import json, sys, math, collections
BBOX = (-121.5, 29.5, -101.5, 43.5)
TOL = 0.008
def rdp(pts, eps):
    if len(pts) < 3: return pts
    keep=[False]*len(pts); keep[0]=keep[-1]=True; st=[(0,len(pts)-1)]
    while st:
        a,b=st.pop(); ax,ay=pts[a]; bx,by=pts[b]; dx,dy=bx-ax,by-ay; L=math.hypot(dx,dy); dm,ix=0.0,-1
        for i in range(a+1,b):
            px,py=pts[i]; d=abs(dy*px-dx*py+bx*ay-by*ax)/L if L else math.hypot(px-ax,py-ay)
            if d>dm: dm,ix=d,i
        if dm>eps: keep[ix]=True; st+= [(a,ix),(ix,b)]
    return [p for p,k in zip(pts,keep) if k]
def bb(r):
    xs=[p[0] for p in r]; ys=[p[1] for p in r]; return min(xs),min(ys),max(xs),max(ys)
def hit(b): return not (b[2]<BBOX[0] or b[0]>BBOX[2] or b[3]<BBOX[1] or b[1]>BBOX[3])
def simplify(src_path):
    """HIFLD retail service territories -> Southwest extent, tagged with balancing authority, simplified."""
    d=json.load(open(src_path)); out=[]; cnt=collections.Counter()
    for f in d['features']:
        g=f['geometry']
        if not g: continue
        polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        np_=[]
        for poly in polys:
            if not hit(bb(poly[0])): continue
            rings=[]
            for r in poly:
                s=[[round(x,3),round(y,3)] for x,y in rdp([tuple(p[:2]) for p in r],TOL)]
                if len(s)>=4: rings.append(s)
            if rings:
                b=bb(rings[0])
                if (b[2]-b[0])*(b[3]-b[1])>2e-5: np_.append(rings)
        if np_:
            p=f['properties']; ca=(p.get('CNTRL_AREA') or 'NOT AVAILABLE').split(',')[0].strip()
            cnt[ca]+=1
            out.append({"type":"Feature","properties":{"name":p['NAME'],"state":p.get('STATE'),"type":p.get('TYPE'),"ca":ca,"plan_area":p.get('PLAN_AREA'),"customers":p.get('CUSTOMERS')},"geometry":{"type":"MultiPolygon","coordinates":np_}})
    return {"type":"FeatureCollection","features":out}, cnt


if __name__ == "__main__":
    SRC, OUT = sys.argv[1], sys.argv[2]
    fc, cnt = simplify(SRC)
    json.dump(fc,open(OUT,'w'),separators=(',',':'))
    print(len(fc['features'])); print(cnt.most_common())
