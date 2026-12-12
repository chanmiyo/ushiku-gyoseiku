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
        await pg.click('#spot'); await pg.wait_for_timeout(300); await pg.click('#kinds button[data-k="看板"]'); await pg.fill('#memo','鈴木さん宅の角'); await pg.click('#spSave'); await pg.wait_for_timeout(500)
        chk('立て看板を記録できる',await pg.evaluate('()=>T.signs().length')==1 and await pg.locator('.sgi').count()==1,await pg.inner_text('#toastT'))
        chk('地点メモには入らない',await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.spots.v1')||'{\"spots\":[]}').spots.length")==0)
        await pg.screenshot(path='/home/claude/test/sign1.png')
        await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(2500); await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(2500)
        chk('仲間の地図に看板が出る',await pg2.evaluate('()=>T.signs().length')==1 and await pg2.locator('.sgi').count()==1)
        await pg2.locator('.sgi').click(); await pg2.wait_for_timeout(400); tx=await pg2.inner_text('.leaflet-popup-content'); print('吹き出し:',tx.replace('\n',' / ')[:120])
        await pg2.click("text=「要なおし」にする"); await pg2.wait_for_timeout(500)
        chk('仲間が「要なおし」にできる',await pg2.evaluate("()=>T.signs()[0].st")=='bad' and await pg2.locator('.sgi.bad').count()==1)
        await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(2500); await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(2500)
        chk('直した状態が、作った人にも届く',await pg.evaluate("()=>T.signs()[0].st")=='bad')
        await pg.click('#list'); await pg.wait_for_timeout(300); h=await pg.inner_text('#sgH'); r=await pg.inner_text('#sgRows'); print('一覧:',h,'|',r[:60])
        chk('一覧に数と場所が出る','要なおし 1' in h and '鈴木さん宅の角' in r)
        await pg.click('#sgRows button'); await pg.wait_for_timeout(500); await pg.click("text=「外した」にする"); await pg.wait_for_timeout(500)
        chk('外したら地図の印が消える',await pg.locator('.sgi').count()==0 and await pg.evaluate("()=>T.signs()[0].st")=='off')
        await pg.reload(); await pg.wait_for_timeout(2500); chk('読み直しても残る',await pg.evaluate("()=>T.signs()[0].st")=='off')
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
