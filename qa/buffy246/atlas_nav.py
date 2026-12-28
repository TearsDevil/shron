"""Check actual authored Buffy anchor positions against native room NavMesh.
Eight-direction atlas movement in screen coordinates uses diagonal-first
then axial octile path; stage camera izba is affine (y × 1.04). Validate
all ordered anchor pairs over a broad logical screen anisotropy interval;
point checks plus a conservative 12-unit paw clearance at sampled ratios.
This does not replace actual gameplay video/visual physical acceptance.
"""
import itertools,json,math,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH as nav
text=(ROOT/'frontend/src/game/buffy245Model.ts').read_text();body=re.search(r'buffyPoints245[^=]*=\{([^}]+)\}',text).group(1)
points={n:(int(x),int(y)) for n,x,y in re.findall(r'(\w+):\[(\d+),(\d+)\]',body)}
assert set(points)=={'bed','stove','chest','hatch','bench','floor'}

def corner(a,b,r):
    dx,dy=b[0]-a[0],(b[1]-a[1])*r;d=min(abs(dx),abs(dy))
    return (a[0]+math.copysign(d,dx),a[1]+math.copysign(d/r,dy))

pairs=list(itertools.permutations(points.items(),2));ratios=[x/100 for x in range(60,171,2)]
for (na,a),(nb,b) in pairs:
    for r in ratios:
        c=corner(a,b,r)
        assert nav.segment_clear(a,c) and nav.segment_clear(c,b),(na,nb,r)
        # In screen coords both segments must be one of the eight exact
        # orthogonal/diagonal orientations (no diagonal texture flip).
        for p,q in ((a,c),(c,b)):
            dx,dy=abs(q[0]-p[0]),abs(q[1]-p[1])*r
            assert min(dx,dy)<1e-8 or abs(dx-dy)<1e-8,(na,nb,r,dx,dy)
for (na,a),(nb,b) in pairs:
    for r in [.60,.8,1,1.2,1.4,1.7]:
        c=corner(a,b,r)
        for s,t in ((a,c),(c,b)):
            n=max(1,int(math.dist(s,t)/4))
            for i in range(n+1):
                x,y=(s[j]+(t[j]-s[j])*i/n for j in (0,1))
                assert all(nav.is_point_walkable((x+12*math.cos(k*math.pi/4),y+12*math.sin(k*math.pi/4))) for k in range(8)),(na,nb,r,x,y)
print(json.dumps({'status':'PASS','anchors':points,'directed_pairs':len(pairs),'ratio_min':ratios[0],'ratio_max':ratios[-1],'ratio_samples':len(ratios),'octile_paths':len(pairs)*len(ratios),'clearance_samples_per_pair':6,'clearance_logical_radius':12,'native_navmesh':True,'exact_8_screen_directions':True,'includes_stage_y_affine_ratio':True},ensure_ascii=False,indent=2))
