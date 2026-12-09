# 行政区を約30mのマス目に分ける（「まわった範囲」を数えるため）。shapely が必要。
# マス目は国の地域メッシュ（250m）を縦横8つに割った大きさ：緯度1/3840度 × 経度1/2560度（約29m×35m）。
# 使い方: python3 src/make_cells.py  → src/cells.json   形式：{y0,x0,w,h,r:[行,はじまりの列,長さ,区の番号,…]}
import json, math, pathlib
from shapely.geometry import shape, Point, box
from shapely.prepared import prep
from shapely.ops import unary_union
root=pathlib.Path(__file__).resolve().parent.parent
fc=json.loads((root/'gyoseiku.geojson').read_text(encoding='utf-8'))
CY,CX=3840,2560
G=sorted([(f['properties']['no'],shape(f['geometry']).buffer(0)) for f in fc['features']],key=lambda x:x[1].area)  # 小さい区を先に
P=[(no,g,prep(g),g.bounds) for no,g in G]
KX=111320*math.cos(math.radians(35.98)); KY=110950; M=12/((KX+KY)/2)   # 12m を度に
near=prep(unary_union([g for _,g in G]).buffer(M))
minx=min(b[0] for *_,b in P); miny=min(b[1] for *_,b in P); maxx=max(b[2] for *_,b in P); maxy=max(b[3] for *_,b in P)
y0,y1=math.floor(miny*CY),math.floor(maxy*CY); x0,x1=math.floor(minx*CX),math.floor(maxx*CX); w=x1-x0+1; h=y1-y0+1
grid=[[0]*w for _ in range(h)]; have={}
for iy in range(y0,y1+1):
    la=(iy+.5)/CY
    row=[(n,g,pg) for n,g,pg,b in P if b[1]-M<=la<=b[3]+M]
    for ix in range(x0,x1+1):
        lo=(ix+.5)/CX; pt=Point(lo,la); no=0
        for n,g,pg in row:
            if pg.contains(pt): no=n; break
        if not no and near.contains(pt):  # 区と区のすきま（線の太さ分）は、近い区に入れる
            no=min(((g.distance(pt),n) for n,g,_ in row))[1]
        if no: grid[iy-y0][ix-x0]=no; have[no]=have.get(no,0)+1
for f in fc['features']:  # マスが1つも無い小さい区は、代表点のマスを割りあてる
    n=f['properties']['no']
    if n not in have:
        c=f['properties']['c']; grid[math.floor(c[0]*CY)-y0][math.floor(c[1]*CX)-x0]=n; have[n]=1
runs=[]
for dy,row in enumerate(grid):
    dx=0
    while dx<w:
        n=row[dx]
        if not n: dx+=1; continue
        e=dx
        while e<w and row[e]==n: e+=1
        runs+=[dy,dx,e-dx,n]; dx=e
(root/'src/cells.json').write_text(json.dumps({'y0':y0,'x0':x0,'w':w,'h':h,'r':runs},separators=(',',':')),encoding='utf-8')
print('cells',sum(have.values()),'w',w,'h',h,'runs',len(runs)//4,'少ない区',sorted((v,k) for k,v in have.items())[:6])
