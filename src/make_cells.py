# 行政区を約125mのマス目に分ける（「まわった範囲」を数えるため）。shapely が必要。
# マス目は国の地域メッシュ（250m）を縦横2つに割った大きさ：緯度1/960度 × 経度1/640度。
# 使い方: python3 src/make_cells.py  → src/cells.json
import json, math, pathlib
from shapely.geometry import shape, Point
from shapely.prepared import prep
root=pathlib.Path(__file__).resolve().parent.parent
fc=json.loads((root/'gyoseiku.geojson').read_text(encoding='utf-8'))
CY,CX=960,640
G=sorted([(f['properties']['no'],shape(f['geometry']).buffer(0)) for f in fc['features']],key=lambda x:x[1].area)  # 小さい区を先に
P=[(no,g,prep(g)) for no,g in G]
minx=min(g.bounds[0] for _,g in G); miny=min(g.bounds[1] for _,g in G); maxx=max(g.bounds[2] for _,g in G); maxy=max(g.bounds[3] for _,g in G)
y0,y1=math.floor(miny*CY),math.floor(maxy*CY); x0,x1=math.floor(minx*CX),math.floor(maxx*CX); w=x1-x0+1
KX=111320*math.cos(math.radians(35.98)); KY=110950
cells={}
for iy in range(y0,y1+1):
    for ix in range(x0,x1+1):
        pt=Point((ix+.5)/CX,(iy+.5)/CY); no=None
        for n,g,pg in P:
            if pg.contains(pt): no=n; break
        if no is None:  # 区と区のすきま（線の太さ分）は、近い区に入れる
            best=min(((g.distance(pt),n) for n,g,_ in P))
            if best[0]*((KX+KY)/2)<12: no=best[1]
        if no is not None: cells[(iy-y0,ix-x0)]=no
have={}
for v in cells.values(): have[v]=have.get(v,0)+1
for f in fc['features']:  # マスが1つも無い小さい区は、代表点のマスを割りあてる
    n=f['properties']['no']
    if n not in have:
        c=f['properties']['c']; cells[(math.floor(c[0]*CY)-y0,math.floor(c[1]*CX)-x0)]=n; have[n]=1
flat=[]
for (dy,dx),n in sorted(cells.items()): flat+= [dy,dx,n]
(root/'src/cells.json').write_text(json.dumps({'y0':y0,'x0':x0,'w':w,'c':flat},separators=(',',':')),encoding='utf-8')
print('cells',len(cells),'w',w,'少ない区',sorted((v,k) for k,v in have.items())[:6])
