import asyncio, json, sys
from playwright.async_api import async_playwright
FC=json.load(open('/home/claude/ushiku-gyoseiku/gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
N="()=>{const s=JSON.parse(localStorage.getItem('gyoseiku.bcov.v3')||'null');return s?atob(s.k).length/8:-1}"
INIT="if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf'}))"
async def boot(b,errs):
    c2=C[2]
    ctx=await b.new_context(viewport={'width':390,'height':780},geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':8},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
    await ctx.add_init_script(INIT); pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://localhost:8765/index.html')
    for i in range(40):
        await pg.wait_for_timeout(500)
        if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
    return ctx,pg
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]; c2=C[2]
        ctx,pg=await boot(b,errs)
        await pg.click('#go'); await pg.wait_for_timeout(800); await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        for i in range(75):
            await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1]-0.0035+i*0.000123,'accuracy':8}); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(800); await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        n1=await pg.evaluate(N); chk('通った家が場所で保存される',n1>0,n1)
        chk('前の形式の控えは残さない',await pg.evaluate("()=>localStorage.getItem('gyoseiku.bcov.v2')")is None)
        await pg.reload(); await pg.wait_for_timeout(2500); n2=await pg.evaluate(N); chk('読み直しても数が変わらない',n1==n2,(n1,n2))
        # 14日より前の走行を想定：走った線を消しても、通った家は残る
        await pg.evaluate("()=>Object.keys(localStorage).filter(k=>k.indexOf('gyoseiku.track.')===0).forEach(k=>localStorage.removeItem(k))")
        await pg.reload(); await pg.wait_for_timeout(2500); n3=await pg.evaluate(N); chk('走った線がなくなっても、通った家は残る',n3==n1,(n1,n3))
        # バックアップ → まっさらな別の端末で読みこむ
        await pg.click('#list'); await pg.wait_for_timeout(300)
        async with pg.expect_download() as dl: await pg.click('#exp')
        d=await dl.value; await d.save_as('/tmp/bk.json')
        ctx2,pg2=await boot(b,errs); await pg2.click('#list'); await pg2.wait_for_timeout(300)
        await pg2.set_input_files('#imp','/tmp/bk.json'); await pg2.wait_for_timeout(1500)
        n4=await pg2.evaluate(N); chk('別の端末で読みこむと、通った家が引きつがれる',n4==n1,(n1,n4)); await ctx2.close()
        # 手で外した済が、次の起動で勝手に戻らない
        await pg.evaluate("()=>{const v=JSON.parse(localStorage.getItem('gyoseiku.visits.v1')||'{\"v\":1,\"visits\":{}}');v.visits['2']={t:Date.now()-2*864e5,off:true,c:0.99};localStorage.setItem('gyoseiku.visits.v1',JSON.stringify(v));}")
        await pg.reload(); await pg.wait_for_timeout(2500)
        v=await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')).visits['2']"); chk('きのう手で外した区は外れたまま',bool(v and v.get('off')),v)
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
