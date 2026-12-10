import asyncio, json
from playwright.async_api import async_playwright
FC=json.load(open('gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]; c2=C[2]
        ctx=await b.new_context(viewport={'width':390,'height':780},device_scale_factor=2,geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':8},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
        await ctx.add_init_script("if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf'}))")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        for i in range(40):
            await pg.wait_for_timeout(500)
            if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
        print('読みこみ:',await pg.inner_text('#toastT'),'| footer:',(await pg.inner_text('footer'))[:30])
        await pg.click('#go'); await pg.wait_for_timeout(1000); await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        for i in range(75):
            await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1]-0.0035+i*0.000123,'accuracy':8}); await pg.wait_for_timeout(150)
        await pg.wait_for_timeout(1500)
        print('1本通過後:',await pg.inner_text('#res'),'| next:',(await pg.inner_text('#next')).replace('\n',' / '))
        await pg.screenshot(path='/tmp/h1.png')
        await pg.mouse.click(200,300); await pg.wait_for_timeout(500)
        print('popup:',(await pg.inner_text('.leaflet-popup-content')).replace('\n',' / ')[:120])
        await pg.keyboard.press('Escape'); await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}")
        bk=await pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('gyoseiku.bcov.v2'));return [s.c.length]}"); print('建物 合計/通った:',bk)
        await pg.click('#list'); await pg.wait_for_timeout(300); print('一覧:',await pg.inner_text('#hTxt'))
        async with pg.expect_download() as dl: await pg.click('#repImg')
        d=await dl.value; await d.save_as('/tmp/report3.png')
        await pg.reload(); await pg.wait_for_timeout(2500)
        print('読み直し後（端末の控えから）:',await pg.inner_text('#res'),'| toast:',await pg.inner_text('#toastT'))
        print('errors',errs); await b.close()
asyncio.run(main())
