import asyncio, json, sys
from playwright.async_api import async_playwright
FC=json.load(open('/home/claude/ushiku-gyoseiku/gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
REC='''()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]; c2=C[2]
        ctx=await b.new_context(viewport={'width':390,'height':780},geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':8},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True,has_touch=True)
        await ctx.add_init_script("if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf'}))")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        for i in range(40):
            await pg.wait_for_timeout(500)
            if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
        await pg.click('#go'); await pg.wait_for_timeout(800)
        chk('はじめは北が上','北が上' in await pg.inner_text('#north') and '現在地' in await pg.inner_text('#go'),await pg.inner_text('#north'))
        chk('ズームのボタンが効く',await pg.evaluate("()=>{const z=T.map().getZoom();document.getElementById('zin').click();return new Promise(r=>setTimeout(()=>r(T.map().getZoom()>z),600));}"))
        await pg.evaluate(REC); await pg.wait_for_timeout(300)
        await pg.click('#north'); await pg.wait_for_timeout(500)
        chk('右上の印を押すと、進む向きが上','進む向き' in await pg.inner_text('#north') and '現在地' in await pg.inner_text('#go'),await pg.inner_text('#north'))
        for i in range(40):  # 東へ走る
            await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1]-0.0035+i*0.000123,'accuracy':8}); await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(900); r=await pg.evaluate('()=>T.rot()'); chk('東へ走ると、地図が左に90度回る（東が上）',abs(r+90)<8,r)
        box=await pg.evaluate("()=>{const m=document.getElementById('map').getBoundingClientRect(),w=document.getElementById('mapWrap').getBoundingClientRect();return [m.left<=w.left+1,m.top<=w.top+1,m.right>=w.right-1,m.bottom>=w.bottom-1]}")
        chk('回しても、画面のすみまで地図がある',all(box),box)
        # 画面の上のほうをタップした点は、現在地より東（進む向き）にあるはず
        d=await pg.evaluate("()=>{const w=document.getElementById('mapWrap').getBoundingClientRect(),cx=w.left+w.width/2,cy=w.top+w.height/2;const up=T.map().containerPointToLatLng(T.map().mouseEventToContainerPoint({clientX:cx,clientY:cy-100})),c=T.map().containerPointToLatLng(T.map().mouseEventToContainerPoint({clientX:cx,clientY:cy}));return [up.lng-c.lng,up.lat-c.lat]}")
        chk('回していても、タップの場所が正しい（上＝東）',d[0]>0 and abs(d[1])<abs(d[0])*0.2,d)
        await pg.screenshot(path='/home/claude/test/rot1.png')
        for i in range(25):  # 北へ曲がる
            await ctx.set_geolocation({'latitude':c2[0]+i*0.0001,'longitude':c2[1]-0.0035+39*0.000123,'accuracy':8}); await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(900); r=await pg.evaluate('()=>T.rot()'); chk('北へ曲がると、北が上にもどる',abs(r)<8,r)
        # 地図をなぞると北が上にもどって、動かせる
        for i in range(12):
            await ctx.set_geolocation({'latitude':c2[0]+24*0.0001,'longitude':c2[1]-0.0035+39*0.000123+i*0.000123,'accuracy':8}); await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(700)
        await pg.evaluate("()=>{const m=document.querySelector('#map .leaflet-pane')||document.getElementById('map');const mk=(t,x,y)=>{const to=new Touch({identifier:1,target:m,clientX:x,clientY:y});m.dispatchEvent(new TouchEvent(t,{touches:t==='touchend'?[]:[to],changedTouches:[to],bubbles:true,cancelable:true}));};mk('touchstart',200,400);mk('touchmove',240,440);mk('touchend',240,440);}")
        await pg.wait_for_timeout(500); chk('なぞると北が上にもどる',await pg.evaluate('()=>T.rot()')==0 and '現在地へ' in await pg.inner_text('#go'),(await pg.evaluate('()=>T.rot()'),await pg.inner_text('#go')))
        await pg.click('#go'); await pg.wait_for_timeout(400); chk('現在地へを押すと、進む向きが上のまま追いかける','進む向き' in await pg.inner_text('#north') and '現在地へ' not in await pg.inner_text('#go'))
        await pg.click('#north'); await pg.wait_for_timeout(400); chk('方位の印を押すと、北が上で固定','北が上' in await pg.inner_text('#north') and await pg.evaluate('()=>T.rot()')==0)
        await pg.evaluate(REC); await pg.wait_for_timeout(300)
        await pg.click('#list'); await pg.wait_for_timeout(300)
        async with pg.expect_download() as dl: await pg.click('#repImg')
        d=await dl.value; await d.save_as('/home/claude/test/car_report.png')
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
