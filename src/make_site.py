# template.html + gyoseiku.geojson -> 公開用 index.html
import sys
tpl,geo,out=sys.argv[1:4]
t=open(tpl,encoding='utf-8').read(); d=open(geo,encoding='utf-8').read()
assert '__DATA__' in t
open(out,'w',encoding='utf-8').write(t.replace('__DATA__',d))
