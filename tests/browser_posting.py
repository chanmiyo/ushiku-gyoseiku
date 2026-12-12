import asyncio, json, sys
from playwright.async_api import async_playwright
FC=json.load(open('/home/claude/ushiku-gyoseiku/gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
NP="()=>{const s=JSON.parse(localStorage.getItem('gyoseiku.post.v1')||'null');return s?atob(s.k).length/12:0}"
NB="()=>{const s=JSON.parse(localStorage.getItem('gyoseiku.bcov.v3')||'null');return s?atob(s.k).length/8:0}"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]; c2=C[2]
        ctx=await b.new_context(viewport={'width':390,'height':780},geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':8},permissions=['geolocation'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
        await ctx.add_init_script("if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf'}))")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        for i in range(40):
            await pg.wait_for_timeout(500)
            if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
        await pg.click('#go'); await pg.wait_for_timeout(800)
        await pg.click('#rec'); await pg.wait_for_timeout(300)
        chk('記録するを押すと、えらぶ画面が出る',await pg.is_visible('#mPost'))
        await pg.click('#mPost'); await pg.wait_for_timeout(500)
        chk('ボタンが配布の記録中になる','配布' in await pg.inner_text('#rec'),await pg.inner_text('#rec'))
        h=await pg.evaluate("()=>{const B=T.B();let best=0,bn=-1;for(let i=0;i<B.no.length;i+=7){let n=0;for(let j=Math.max(0,i-40);j<Math.min(B.no.length,i+40);j++)if(Math.abs(B.ll[2*j]-B.ll[2*i])<40&&Math.abs(B.ll[2*j+1]-B.ll[2*i+1])<120)n++;if(n>bn){bn=n;best=i;}}return [B.ll[2*best]/1e5,B.ll[2*best+1]/1e5,bn]}")
        print('家の多い所:',h)
        for i in range(50):
            await ctx.set_geolocation({'latitude':h[0]-0.00007,'longitude':h[1]-0.0006+i*0.000025,'accuracy':6}); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(800)
        t=await pg.inner_text('#pAll'); vis=await pg.is_visible('#pAll'); chk('候補（輪）が出て、まとめボタンが出る',vis,t)
        chk('歩いただけでは数えない',await pg.evaluate(NP)==0)
        chk('遊説の「通った家」は増えない',await pg.evaluate(NB)==0,await pg.evaluate(NB))
        await pg.screenshot(path='/home/claude/test/post1.png')
        # 輪の家を1けんタップ
        pos=await pg.evaluate("()=>{const m=document.getElementById('map').getBoundingClientRect();return [m.left,m.top,m.width,m.height]}")
        n0=0
        if vis:
            await pg.click('#pAll'); await pg.wait_for_timeout(500); n0=await pg.evaluate(NP); chk('まとめて配った家にできる',n0>0,n0)
            chk('まとめボタンが消える',not await pg.is_visible('#pAll'))
            await pg.click('#toastB'); await pg.wait_for_timeout(400); chk('とりけすで戻る',await pg.evaluate(NP)==0 and await pg.is_visible('#pAll'))
            await pg.click('#pAll'); await pg.wait_for_timeout(400)
        # 配った家を1けんタップ → とりけし、もう一度タップ → 配った
        xy=await pg.evaluate("()=>{const B=T.B(),r=document.getElementById('map').getBoundingClientRect();for(const i of T.post().keys()){const p=T.map().latLngToContainerPoint([B.ll[2*i]/1e5,B.ll[2*i+1]/1e5]);if(p.x>20&&p.x<r.width-20&&p.y>80&&p.y<r.height-90)return [r.left+p.x,r.top+p.y];}return [0,0]}")
        print('xy',xy,await pg.evaluate('()=>[T.map().getZoom(),String((document.elementFromPoint(%f,%f)||{}).tagName)+(document.elementFromPoint(%f,%f)||{}).id]'%(xy[0],xy[1],xy[0],xy[1]))); await pg.mouse.click(xy[0],xy[1]); await pg.wait_for_timeout(400); chk('配った家をタップすると取り消せる',await pg.evaluate(NP)==n0-1,await pg.inner_text('#toastT'))
        await pg.mouse.click(xy[0],xy[1]); await pg.wait_for_timeout(400); chk('もう一度タップすると配った家になる',await pg.evaluate(NP)==n0)
        await pg.screenshot(path='/home/claude/test/post2.png')
        print('next:',(await pg.inner_text('#next')).replace('\n',' / '))
        await pg.click('#rec'); await pg.wait_for_timeout(300)
        await pg.click('#list'); await pg.wait_for_timeout(300); print('一覧:',await pg.inner_text('#hTxt'))
        chk('一覧がポスティングの数字になる','配った家' in await pg.inner_text('#hTxt'))
        async with pg.expect_download() as dl: await pg.click('#repImg')
        d=await dl.value; await d.save_as('/home/claude/test/post_report.png')
        await pg.click('#sheet [data-close]'); await pg.click('#sCar'); await pg.wait_for_timeout(300); await pg.click('#list'); await pg.wait_for_timeout(300); chk('地図の上の切りかえで、遊説の表示にもどせる','まわった範囲' in await pg.inner_text('#hTxt'))
        await pg.reload(); await pg.wait_for_timeout(2500); chk('読み直しても配った家が残る',await pg.evaluate(NP)==n0 and n0>0,(n0,await pg.evaluate(NP)))
        chk('読み直しても遊説の家は増えない（歩いた線を数えない）',await pg.evaluate(NB)==0)
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
