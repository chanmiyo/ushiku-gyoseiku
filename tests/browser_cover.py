import asyncio, json, time, math
from playwright.async_api import async_playwright
FC=json.load(open('gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        c2=C[2]
        ctx=await b.new_context(viewport={'width':390,'height':780},device_scale_factor=2,geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':10},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(500)
        await pg.click('#go'); await pg.wait_for_timeout(1000); await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        for i in range(60):
            await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1]-0.0035+i*0.000123,'accuracy':10}); await pg.wait_for_timeout(200)
        print('1本通過後:',await pg.inner_text('#res'),'|',await pg.inner_text('#list'),'| next:',(await pg.inner_text('#next')).replace('\n',' / '))
        st=await pg.evaluate("()=>({v:JSON.parse(localStorage.getItem('gyoseiku.visits.v1')||'{\"visits\":{}}').visits})")
        print('  済:',json.dumps(st['v']))
        await pg.screenshot(path='/tmp/c1.png')
        # 下町の中を横に何本も走る（南北に150mずつずらす）
        for r in range(-12,13):
            for i in range(0,60,2):
                await ctx.set_geolocation({'latitude':c2[0]+r*0.0006,'longitude':c2[1]-0.0035+i*0.000123,'accuracy':10}); await pg.wait_for_timeout(60)
        await pg.wait_for_timeout(500)
        print('何本も走った後:',await pg.inner_text('#res'),'|',await pg.inner_text('#list'),'| toast:',await pg.inner_text('#toastT'))
        await pg.screenshot(path='/tmp/c2.png')
        await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        ck=await pg.evaluate("()=>localStorage.getItem('gyoseiku.cover.v2').length"); print('保存されたマス:',ck)
        await pg.click('#list'); await pg.wait_for_timeout(300)
        print('一覧:',await pg.inner_text('#hTxt'),'|',(await pg.inner_text('#rows button >> nth=0')).replace('\n',' '))
        async with pg.expect_download() as dl:
            await pg.click('#repImg')
        d=await dl.value; await d.save_as('/tmp/report2.png')
        # 飛び地
        await pg.click('#sheet [data-close]')
        await ctx.set_geolocation({'latitude':35.94548,'longitude':140.17370,'accuracy':8}); await pg.wait_for_timeout(1200)
        print('飛び地:',await pg.inner_text('#res'),'|',await pg.inner_text('#note'))
        await pg.reload(); await pg.wait_for_timeout(1200)
        print('読み直し後:',await pg.inner_text('#list'),'マス',await pg.evaluate("()=>localStorage.getItem('gyoseiku.cover.v2').length"))
        print('errors',errs)
        await b.close()
asyncio.run(main())
