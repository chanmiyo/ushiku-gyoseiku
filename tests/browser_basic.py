import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
FC=json.load(open('gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(name,cond,info=''):
    (ok if cond else ng).append(name); print(('OK  ' if cond else 'NG  ')+name,info)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        c2=C[2]
        ctx=await b.new_context(viewport={'width':390,'height':780},device_scale_factor=2,geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':10},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block')
        pg=await ctx.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(600)
        await pg.click('#go'); await pg.wait_for_timeout(1200)
        nx=await pg.inner_text('#next'); chk('つぎ/いまここ が出る',len(nx)>0,nx.replace('\n',' | '))
        await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(400)
        chk('記録ボタンは固定の文言',(await pg.inner_text('#rec'))=='■ 記録中')
        # 下町(2)を 約40km/h相当の間隔（1回11m）で横切る
        for i in range(60):
            await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1]-0.0035+i*0.000123,'accuracy':10}); await pg.wait_for_timeout(250)
        st=await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')||'{\"visits\":{}}').visits")
        hd=await pg.inner_text('#res')
        chk('1本走りぬけただけでは済にならず、％が出る',len(st)==0 and '%' in hd,hd)
        await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1],'accuracy':10}); await pg.wait_for_timeout(700)
        await pg.click('#res'); await pg.wait_for_timeout(400); await pg.click('.pop button.pri'); await pg.wait_for_timeout(300)
        st=await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')).visits")
        chk('区名タップ→手で済にできる','2' in st and st['2'].get('by')=='manual')
        await pg.screenshot(path='/tmp/n1_drive.png')
        n0=await pg.inner_text('#list')
        # 再読みこみ → 記録が自動で再開
        await pg.reload(); await pg.wait_for_timeout(1500)
        chk('読み直しても記録が再開',(await pg.inner_text('#rec'))=='■ 記録中',await pg.inner_text('#toastT'))
        await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        # まだの区をタップ → メモ（種類メモ）→ 済は増えない
        await pg.wait_for_timeout(2500); await pg.screenshot(path='/tmp/dbg.png'); await pg.mouse.click(60,420); await pg.wait_for_timeout(500)
        pop=(await pg.inner_text('.leaflet-popup-content')).replace('\n',' / '); print('   popup:',pop)
        chk('吹き出しに世帯数','世帯' in pop)
        await pg.click('.pop button:has-text("地点メモ")'); await pg.wait_for_timeout(300)
        await pg.click('#kinds button[data-k=メモ]'); await pg.fill('#memo','道がせまい'); await pg.press('#memo','Enter'); await pg.wait_for_timeout(400)
        chk('メモだけでは済にならない',(await pg.inner_text('#list'))==n0,(await pg.inner_text('#list'))+' toast='+await pg.inner_text('#toastT'))
        # 一覧
        await pg.click('#list'); await pg.wait_for_timeout(400)
        print('   sheet:',await pg.inner_text('#shT'),'|',await pg.inner_text('#hTxt'),'|',await pg.inner_text('#ord'))
        first=(await pg.inner_text('#rows button >> nth=0')).replace('\n',' ')
        chk('のこり一覧に世帯と距離','世帯' in first and ('km' in first or 'm' in first),first)
        vis=await pg.evaluate("()=>{const r=document.getElementById('share').getBoundingClientRect();const s=document.querySelector('#sheet>div');return s.scrollHeight}")
        print('   sheet scrollHeight',vis)
        await pg.screenshot(path='/tmp/n2_list.png')
        # 全消去：すばやく2回では消えない → 1.6秒後なら消える → とりけす
        await pg.locator('#wipe').scroll_into_view_if_needed(); await pg.dblclick('#wipe'); await pg.wait_for_timeout(300)
        chk('ダブルタップでは消えない','2' in await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')||'{\"visits\":{}}').visits"))
        await pg.wait_for_timeout(1500); await pg.click('#wipe'); await pg.wait_for_timeout(300)
        chk('待ってから押すと消える',await pg.evaluate("()=>localStorage.getItem('gyoseiku.visits.v1')===null"))
        await pg.click('#toastB'); await pg.wait_for_timeout(300)
        chk('とりけすで戻る','2' in await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')||'{\"visits\":{}}').visits"))
        # こわれたバックアップ
        day=await pg.evaluate("()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}")
        bad={'app':'ushiku-gyoseiku','v':1,'data':{'gyoseiku.track.2020-01-01':{'segs':[{'t0':1}]},'gyoseiku.spots.v1':{'spots':[{'id':'x','t':1796776477171,'lat':35.98,'lng':140.15,'no':'toString','kind':'constructor','memo':'<img src=x onerror=alert(1)>'}]},'gyoseiku.visits.v1':{'visits':{'5':{'t':1796776477171,'by':'auto'},'toString':{'t':1796776477171}}}}}
        await pg.set_input_files('#imp',{'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()}); await pg.wait_for_timeout(500)
        t1=await pg.inner_text('#toastT')
        keys=await pg.evaluate("()=>Object.keys(localStorage)")
        chk('こわれたファイルは保存しない','読みこめません' in t1 and 'gyoseiku.track.2020-01-01' not in keys and '5' not in await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')).visits"),t1)
        good={'app':'ushiku-gyoseiku','v':1,'data':{'gyoseiku.spots.v1':{'spots':[{'id':'x','t':1796776477171,'lat':35.98,'lng':140.15,'no':'toString','kind':'constructor','memo':'<img src=x onerror=alert(1)>'}]},'gyoseiku.visits.v1':{'visits':{'5':{'t':1796776477171,'by':'auto'},'toString':{'t':1796776477171}}}}}
        await pg.set_input_files('#imp',{'name':'ok.json','mimeType':'application/json','buffer':json.dumps(good).encode()}); await pg.wait_for_timeout(500)
        v=await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')).visits")
        chk('正しい部分は足される・変なキーは捨てる','5' in v and 'toString' not in v,await pg.inner_text('#toastT'))
        await pg.reload(); await pg.wait_for_timeout(1200); await pg.click('#list'); await pg.wait_for_timeout(300)
        chk('読みこみ後も一覧が開く',await pg.locator('#sheet.open').count()==1)
        await pg.click('#sheet [data-close]')
        # 境目の道：下町(2)の境目に沿って走る（境界の頂点列をたどる）
        ring=[f for f in FC['features'] if f['properties']['no']==1][0]['geometry']['coordinates'][0][0]
        await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        before=set((await pg.evaluate("()=>JSON.parse(localStorage.getItem('gyoseiku.visits.v1')).visits")).keys())
        import math
        pts=[]; 
        for a,bb in zip(ring[:-1],ring[1:]):
            d=math.hypot((bb[0]-a[0])*90082,(bb[1]-a[1])*110950); n=max(1,int(d/12))
            for k in range(n): pts.append((a[1]+(bb[1]-a[1])*k/n,a[0]+(bb[0]-a[0])*k/n))
        for la,lo in pts[:70]:
            await ctx.set_geolocation({'latitude':la,'longitude':lo,'accuracy':10}); await pg.wait_for_timeout(180)
        await pg.evaluate("()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}"); await pg.wait_for_timeout(300)
        nck=await pg.evaluate("()=>localStorage.getItem('gyoseiku.cover.v2').length")
        chk('まわった範囲が保存される',nck>100,str(nck))
        await pg.screenshot(path='/tmp/n3_edge.png')
        chk('エラーなし',not errs,str(errs)[:300])
        await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng)
asyncio.run(main())
