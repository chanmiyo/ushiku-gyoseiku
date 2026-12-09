import json, math, os, random, mapbox_vector_tile as mvt
FC=json.load(open('gyoseiku.geojson',encoding='utf-8'))
c=[f for f in FC['features'] if f['properties']['no']==2][0]['properties']['c']
N=2**16; tx0=int((c[1]+180)/360*N); ty0=int((1-math.asinh(math.tan(math.radians(c[0])))/math.pi)/2*N)
random.seed(1); n=0
for tx in range(tx0-5,tx0+6):
    for ty in range(ty0-5,ty0+6):
        feats=[]
        for gx in range(7):
            for gy in range(7):
                x=300+gx*520+random.randint(-60,60); y=300+gy*520+random.randint(-60,60); s=90  # 約11m四方
                feats.append({'geometry':'POLYGON((%d %d,%d %d,%d %d,%d %d,%d %d))'%(x,y,x+s,y,x+s,y+s,x,y+s,x,y),'properties':{'ftCode':3101}}); n+=1
        feats.append({'geometry':'POLYGON((10 10,25 10,25 25,10 25,10 10))','properties':{'ftCode':3101}})  # 物置（小さすぎ→数えない）
        d='/tmp/tiles/16/%d'%tx; os.makedirs(d,exist_ok=True)
        open('%s/%d.pbf'%(d,ty),'wb').write(mvt.encode([{'name':'RdCL','features':[{'geometry':'LINESTRING(0 0,4096 4096)','properties':{}}]},{'name':'BldA','features':feats}],default_options={'y_coord_down':True,'extents':4096}))
print('buildings',n)
