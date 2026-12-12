import asyncio, json, sys, base64
from playwright.async_api import async_playwright
FC=json.load(open('/home/claude/ushiku-gyoseiku/gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
K=base64.b64encode(bytes(range(16))).decode()
def init(dev,name): return "if(!localStorage.getItem('gyoseiku.dev')){localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf',gh:'http://localhost:8768'}));localStorage.setItem('gyk-team.cfg',JSON.stringify({o:'tester',r:'ushiku-gyoseiku-team',t:'github_pat_'+'t'.repeat(40),k:'%s',id:'%s',name:'%s',lead:0,dirty:1}));}"%(K,dev,name)
async def boot(b,errs,dev,name):
    c2=C[2]
    ctx=await b.new_context(viewport={'width':390,'height':780},geolocation={'latitude':c2[0],'longitude':c2[1],'accuracy':8},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block')
    await ctx.add_init_script(init(dev,name)); pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://localhost:8765/index.html')
    for i in range(40):
        await pg.wait_for_timeout(500)
        if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
    await pg.click('#go'); await pg.wait_for_timeout(1000)
    return ctx,pg
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        ctx,pg=await boot(b,errs,'d_aaaaaaaa','みよ'); ctx2,pg2=await boot(b,errs,'d_bbbbbbbb','たなか')
        chk('はじめは掲示場の印が出ていない',await pg.locator('.bdi').count()==0)
        await pg.click('#sBd'); await pg.wait_for_timeout(500)
        chk('「掲示場」を押すと171か所が出る',await pg.locator('.bdi').count()==171,await pg.inner_text('#toastT'))
        await pg.screenshot(path='/home/claude/test/bd1.png')
        xy=await pg.evaluate("()=>{const r=document.getElementById('map').getBoundingClientRect();for(const x of T.boards().b){const p=T.map().latLngToContainerPoint([x.la,x.lo]);if(p.x>40&&p.x<r.width-40&&p.y>120&&p.y<r.height-140)return [x.n,r.left+p.x,r.top+p.y];}return null}")
        print('近くの掲示場',xy); await pg.mouse.click(xy[1],xy[2]); await pg.wait_for_timeout(400)
        print('吹き出し:',(await pg.inner_text('.leaflet-popup-content')).replace('\n',' / ')[:140])
        await pg.click("text=✓ 貼った"); await pg.wait_for_timeout(400)
        chk('「貼った」を記録できる',await pg.evaluate("n=>T.bstat().m[n].st",xy[0])=='done' and await pg.locator('.bdi.done').count()==1,await pg.inner_text('#toastT'))
        await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(2500); await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(2500)
        chk('仲間にも「貼った」が届く',await pg2.evaluate("n=>(T.bstat().m[n]||{}).st",xy[0])=='done')
        await pg2.click('#list'); await pg2.wait_for_timeout(300); print('一覧:',await pg2.inner_text('#bdH'),'|',(await pg2.inner_text('#bdRows'))[:80].replace('\n',' / '))
        chk('一覧に数が出る','貼った 1 / 171' in await pg2.inner_text('#bdH'))
        # 仲間が、今回の選挙の一覧（KML）を読みこむ → 全員の地図が入れかわる
        open('/tmp/b.kml','w').write('<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Folder><name>北コース</name><Placemark><name>1-2 テスト公園</name><Point><coordinates>140.1500,35.9800,0</coordinates></Point></Placemark><Placemark><name>2-1 テスト会館</name><Point><coordinates>140.1520,35.9810,0</coordinates></Point></Placemark><Placemark><name>ルート</name><LineString><coordinates>140.1,35.9,0 140.2,35.9,0</coordinates></LineString></Placemark></Folder><Folder><name>南コース</name><Placemark><name>1-3 テスト神社</name><Point><coordinates>140.1540,35.9790,0</coordinates></Point></Placemark></Folder></Document></kml>')
        await pg2.set_input_files('#bdF','/tmp/b.kml'); await pg2.wait_for_timeout(800)
        b2=await pg2.evaluate('()=>T.boards().b'); chk('KMLを読みこむと、掲示場が入れかわる',len(b2)==3 and [x['n'] for x in b2]==[1,2,3] and b2[0]['nm']=='テスト会館' and b2[1]['c']=='北',b2[:2])
        chk('前の「貼った」は消える',await pg2.evaluate('()=>Object.keys(T.bstat().m).length')==0)
        await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(2500); await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(2500)
        chk('読みこんだ一覧が、仲間にも届く',await pg.evaluate('()=>T.boards().b.length')==3 and await pg.locator('.bdi').count()==3)
        await pg.reload(); await pg.wait_for_timeout(2500); chk('読み直しても残る',await pg.evaluate('()=>T.boards().b.length')==3 and await pg.locator('.bdi').count()==3)
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
