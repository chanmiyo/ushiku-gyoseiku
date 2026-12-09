import asyncio, json, time
from playwright.async_api import async_playwright
FC=json.load(open('gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':390,'height':780},device_scale_factor=2,locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        now=int(time.time()*1000); old=now-3*864e5
        vis={str(n):{'t':now-i*600000,'by':'auto'} for i,n in enumerate([53,54,55,35,44,43,42,47])}
        vis.update({str(n):{'t':old,'by':'auto'} for n in [1,2,3,4,7,13,14,15,11,12,22,23,19,21,30,48,50]})
        order=[53,54,55,35,44,43,42,47]
        seg={'t0':now//1000,'p':[[round(C[n][0]*1e5),round(C[n][1]*1e5),i*300] for i,n in enumerate(order)]}
        sp=[{'id':'a1','t':now,'lat':C[44][0],'lng':C[44][1],'no':44,'kind':'演説','memo':'公民館前'},{'id':'a2','t':now,'lat':C[54][0],'lng':C[54][1],'no':54,'kind':'あいさつ','memo':''}]
        seed="(function(){const v=%s,s=%s,sp=%s;const d=new Date(),k=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');if(localStorage.getItem('seeded'))return;localStorage.setItem('seeded','1');localStorage.setItem('gyoseiku.visits.v1',JSON.stringify({v:1,visits:v}));localStorage.setItem('gyoseiku.track.'+k,JSON.stringify({v:1,segs:[s]}));localStorage.setItem('gyoseiku.spots.v1',JSON.stringify({v:1,spots:sp}));})()"%(json.dumps(vis),json.dumps(seg),json.dumps(sp))
        await ctx.add_init_script(seed)
        await pg.reload(); await pg.wait_for_timeout(800)
        print(await pg.evaluate("()=>Object.keys(localStorage).map(k=>k+':'+localStorage.getItem(k).slice(0,90))"))
        await pg.click('#list'); await pg.wait_for_timeout(300)
        await pg.locator('#repImg').scroll_into_view_if_needed()
        async with pg.expect_download() as dl:
            await pg.click('#repImg')
        d=await dl.value; await d.save_as('/tmp/report.png')
        print('saved',d.suggested_filename,'errors',errs)
        await b.close()
asyncio.run(main())
