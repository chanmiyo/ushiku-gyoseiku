import asyncio, json, time
from playwright.async_api import async_playwright
FC=json.load(open('gyoseiku.geojson',encoding='utf-8'))
c2=[f for f in FC['features'] if f['properties']['no']==2][0]['properties']['c']
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        ctx=await b.new_context(viewport={'width':390,'height':780},device_scale_factor=2,locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
        now=int(time.time()); segs=[]
        for r in range(-5,6):
            pts=[[round((c2[0]+r*0.0011)*1e5),round((c2[1]-0.006+i*0.0003)*1e5),i*3] for i in range(40)]
            if r%2: pts=pts[::-1]
            segs.append({'t0':now+r*200,'p':pts})
        seed="(function(){if(localStorage.getItem('seeded'))return;localStorage.setItem('seeded','1');localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf'}));const d=new Date(),k=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');localStorage.setItem('gyoseiku.track.'+k,JSON.stringify({v:1,segs:%s}));})()"%json.dumps(segs)
        await ctx.add_init_script(seed)
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        for i in range(40):
            await pg.wait_for_timeout(400)
            if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
        await pg.wait_for_timeout(1500)
        print('toast:',await pg.inner_text('#toastT'),'| list:',await pg.inner_text('#list'))
        await pg.click('#list'); await pg.wait_for_timeout(300); print('一覧:',await pg.inner_text('#hTxt'))
        async with pg.expect_download() as dl: await pg.click('#repImg')
        d=await dl.value; await d.save_as('/tmp/report4.png'); print('errors',errs); await b.close()
asyncio.run(main())
