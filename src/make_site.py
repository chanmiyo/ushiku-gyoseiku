# 使い方: python3 src/make_site.py   （リポジトリの一番上で実行）
# src/template.html + gyoseiku.geojson -> index.html、src/sw.template.js -> sw.js
import hashlib, datetime, pathlib, json, sys
root=pathlib.Path(__file__).resolve().parent.parent
tpl=(root/'src/template.html').read_text(encoding='utf-8')
geo=(root/'gyoseiku.geojson').read_text(encoding='utf-8')
fc=json.loads(geo)
# ビルド時の検査
assert len(fc['features'])==67, '行政区は67のはず'
assert sorted(f['properties']['no'] for f in fc['features'])==list(range(1,68)), '番号が1〜67でそろっていない'
for f in fc['features']:
    for k in ('name','dp','c','h'): assert k in f['properties'], (f['properties'].get('name'),k)
cells=(root/'src/cells.json').read_text(encoding='utf-8')
boards=(root/'src/boards.json').read_text(encoding='utf-8')
bd=json.loads(boards); assert len(bd['b'])==171 and sorted(x['n'] for x in bd['b'])==list(range(1,172)), '掲示場は171か所・番号1〜171のはず'
assert tpl.count('__DATA__')==1 and tpl.count('__VER__')==2 and tpl.count('__CELLS__')==1 and tpl.count('__BOARDS__')==1
h=hashlib.sha256()
h.update(tpl.encode()); h.update(geo.encode()); h.update(cells.encode()); h.update(boards.encode())
for p in ('lib/leaflet.js','lib/leaflet.css','manifest.webmanifest','icon-192.png','apple-touch-icon.png'):
    assert (root/p).exists(), p
    h.update((root/p).read_bytes())
ver=datetime.date.today().isoformat()+'-'+h.hexdigest()[:8]
(root/'index.html').write_text(tpl.replace('__DATA__',geo).replace('__CELLS__',cells).replace('__BOARDS__',boards).replace('__VER__',ver),encoding='utf-8')
(root/'sw.js').write_text((root/'src/sw.template.js').read_text(encoding='utf-8').replace('__V__',ver),encoding='utf-8')
print('built',ver)
