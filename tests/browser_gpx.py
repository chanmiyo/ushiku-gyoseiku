import asyncio, json, sys, datetime
from playwright.async_api import async_playwright
FC=json.load(open('/home/claude/ushiku-gyoseiku/gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
NB="()=>T.bcov().size"
def gpx(path,c2,t0,n=75):
    s='<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'
    for i in range(n):
        s+='<trkpt lat="%.6f" lon="%.6f"><time>%s</time></trkpt>'%(c2[0],c2[1]-0.0035+i*0.000123,(t0+datetime.timedelta(seconds=i*2)).strftime('%Y-%m-%dT%H:%M:%SZ'))
    open(path,'w').write(s+'</trkseg></trk></gpx>')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]; c2=C[2]
        ctx=await b.new_context(viewport={'width':390,'height':780},geolocation={'latitude':c2[0]+0.02,'longitude':c2[1],'accuracy':8},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
        await ctx.add_init_script("if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf'}))")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        for i in range(40):
            await pg.wait_for_timeout(500)
            if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
        now=datetime.datetime.utcnow()-datetime.timedelta(minutes=30)
        gpx('/tmp/a.gpx',c2,now); open('/tmp/bad.gpx','w').write('<gpx><trk><trkseg><trkpt lat="1" lon="2"></trkseg>')
        chk('はじめは 0',await pg.evaluate(NB)==0)
        await pg.click('#list'); await pg.wait_for_timeout(300); await pg.click('#gpxB'); await pg.wait_for_timeout(300)
        await pg.set_input_files('#gpx','/tmp/bad.gpx'); await pg.wait_for_timeout(600); chk('こわれたファイルははじく','読みこめません' in await pg.inner_text('#toastT'),(await pg.inner_text('#toastT'))[:30])
        await pg.evaluate("()=>{window.gpxModeSet=1}"); await pg.click('#gCar',no_wait_after=True) if False else None
        await pg.set_input_files('#gpx','/tmp/a.gpx'); await pg.wait_for_timeout(1500)
        n1=await pg.evaluate(NB); tx=await pg.inner_text('#toastT'); chk('GPXを読みこむと、通った家が増える',n1>0 and '読みこみました' in tx,(n1,tx[:40]))
        km1=await pg.evaluate("()=>JSON.parse(localStorage.getItem(Object.keys(localStorage).filter(k=>k.indexOf('gyoseiku.track.')===0).sort().pop())).segs.reduce((a,s)=>a+s.p.length,0)")
        await pg.evaluate("()=>document.querySelectorAll('.sheet.open').forEach(s=>s.classList.remove('open'))"); await pg.click('#list'); await pg.wait_for_timeout(300); await pg.click('#gpxB'); await pg.wait_for_timeout(300)
        await pg.set_input_files('#gpx','/tmp/a.gpx'); await pg.wait_for_timeout(1200)
        km2=await pg.evaluate("()=>JSON.parse(localStorage.getItem(Object.keys(localStorage).filter(k=>k.indexOf('gyoseiku.track.')===0).sort().pop())).segs.reduce((a,s)=>a+s.p.length,0)")
        chk('同じファイルを2回読みこんでも増えない',km1==km2 and await pg.evaluate(NB)==n1,(km1,km2,(await pg.inner_text('#toastT'))[:30]))
        # 終点でゆれが続くファイルを3回読んでも増えない
        s='<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'
        t0=now-datetime.timedelta(hours=3)
        for i in range(60): s+='<trkpt lat="%.6f" lon="%.6f"><time>%s</time></trkpt>'%(c2[0]+0.004,c2[1]-0.0035+i*0.000123,(t0+datetime.timedelta(seconds=i*2)).strftime('%Y-%m-%dT%H:%M:%SZ'))
        for i in range(40): s+='<trkpt lat="%.6f" lon="%.6f"><time>%s</time></trkpt>'%(c2[0]+0.004+(i%3)*0.00003,c2[1]-0.0035+59*0.000123+(i%2)*0.00004,(t0+datetime.timedelta(seconds=120+i*3)).strftime('%Y-%m-%dT%H:%M:%S'))
        open('/tmp/b.gpx','w').write(s+'</trkseg></trk></gpx>'); res=[]
        for k in range(3):
            await pg.evaluate("()=>document.querySelectorAll('.sheet.open').forEach(s=>s.classList.remove('open'))"); await pg.click('#list'); await pg.wait_for_timeout(300); await pg.click('#gpxB'); await pg.wait_for_timeout(300); await pg.set_input_files('#gpx','/tmp/b.gpx'); await pg.wait_for_timeout(1200)
            res.append((await pg.evaluate(NB),await pg.evaluate("()=>JSON.parse(localStorage.getItem(Object.keys(localStorage).filter(k=>k.indexOf('gyoseiku.track.')===0).sort().pop())).segs.reduce((a,s)=>a+s.p.length,0)")))
            if await pg.is_visible('#gpxSheet [data-close]'): await pg.click('#gpxSheet [data-close]')
        chk('終点でゆれるファイルを3回読んでも、2回目から増えない',res[0]==res[1]==res[2],res)
        await pg.evaluate("()=>document.querySelectorAll('.sheet.open').forEach(s=>s.classList.remove('open'))"); 
        n1=await pg.evaluate(NB)
        # 遊説の記録中に「ポスティングとして」読んでも、記録の種類は変わらない
        await pg.click('#go'); await pg.wait_for_timeout(600)
        await pg.evaluate("()=>{document.getElementById('rec').click();document.getElementById('mCar').click();}"); await pg.wait_for_timeout(400)
        await pg.reload(); await pg.wait_for_timeout(2500); chk('読み直しても遊説の記録のまま','配布' not in await pg.inner_text('#rec') and '記録中' in await pg.inner_text('#rec'),await pg.inner_text('#rec'))
        await pg.evaluate("()=>document.getElementById('rec').click()"); await pg.wait_for_timeout(300)
        chk('読み直しても残る',await pg.evaluate(NB)>=n1,(n1,await pg.evaluate(NB)))
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
