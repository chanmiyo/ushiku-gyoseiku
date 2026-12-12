import asyncio, json, sys, urllib.request
from playwright.async_api import async_playwright
FC=json.load(open('/home/claude/ushiku-gyoseiku/gyoseiku.geojson',encoding='utf-8'))
C={f['properties']['no']:f['properties']['c'] for f in FC['features']}
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
INIT="if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8766/{z}/{x}/{y}.pbf',gh:'http://localhost:8768'}))"
REC='''()=>{document.getElementById('rec').click();if(document.getElementById('modeSheet').classList.contains('open'))document.getElementById('mCar').click();}'''
async def boot(b,errs,url='http://localhost:8765/index.html'):
    c2=C[2]
    ctx=await b.new_context(viewport={'width':390,'height':780},geolocation={'latitude':c2[0],'longitude':c2[1]-0.0035,'accuracy':8},permissions=['geolocation','clipboard-read','clipboard-write'],locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block',accept_downloads=True)
    await ctx.add_init_script(INIT); pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(url)
    for i in range(40):
        await pg.wait_for_timeout(500)
        if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
    return ctx,pg
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]; c2=C[2]
        ctx,pg=await boot(b,errs)
        await pg.click('#go'); await pg.wait_for_timeout(800); await pg.evaluate(REC); await pg.wait_for_timeout(300)
        for i in range(75):
            await ctx.set_geolocation({'latitude':c2[0],'longitude':c2[1]-0.0035+i*0.000123,'accuracy':8}); await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(600); await pg.evaluate(REC); await pg.wait_for_timeout(300)
        nA=await pg.evaluate('()=>T.bcov().size'); print('A 通った家',nA)
        # リーダー：チームを作る
        await pg.click('#list'); await pg.wait_for_timeout(300); await pg.click('#teamCard'); await pg.wait_for_timeout(300)
        await pg.click('#teamBody summary'); await pg.wait_for_timeout(200)
        await pg.fill('#teamBody details input[type=password]','github_pat_'+'w'*40); await pg.fill('#teamBody details input[type=text]','みよ')
        await pg.click('#teamBody details button'); await pg.wait_for_timeout(1500)
        chk('ほかの置き場所もあけられるカギは、注意を出して止める','ほかの非公開の置き場所' in await pg.inner_text('#toastT'),(await pg.inner_text('#toastT'))[:40])
        chk('まだチームはできていない',await pg.evaluate('()=>!T.team()'))
        await pg.fill('#teamBody details input[type=password]','github_pat_'+'x'*40); await pg.click('#teamBody details button'); await pg.wait_for_timeout(1200)
        chk('使えないカギははじく','使えません' in await pg.inner_text('#toastT'),(await pg.inner_text('#toastT'))[:30])
        await pg.reload(); await pg.wait_for_timeout(3000); chk('読み直すと、チームづくりの続きが自動で出る',await pg.is_visible('#teamBody details input[type=password]'))
        await pg.fill('#teamBody details input[type=password]','github_pat_'+'t'*40); await pg.fill('#teamBody details input[type=text]','みよ')
        await pg.click('#teamBody details button'); await pg.wait_for_timeout(3000)
        chk('チームを作れる',await pg.evaluate('()=>!!T.team()&&T.team().lead===1'),await pg.inner_text('#toastT'))
        st=json.load(urllib.request.urlopen('http://localhost:8768/_state')); chk('自分の記録が置き場所に送られる',len(st['files'])==1,st)
        code=await pg.evaluate('()=>T.invite()')
        # バックアップに合いカギが入らない
        await pg.click('#teamSheet [data-close]'); await pg.click('#list'); await pg.wait_for_timeout(300)
        async with pg.expect_download() as dl: await pg.click('#exp')
        d=await dl.value; await d.save_as('/tmp/bk2.json'); s=open('/tmp/bk2.json',encoding='utf-8').read()
        chk('バックアップに合いカギが入らない',('t'*40) not in s and 'gyk-team' not in s)
        # メンバー：招待のリンクから入る
        ctx2,pg2=await boot(b,errs,'http://localhost:8765/index.html?openExternalBrowser=1#join='+code)
        await pg2.wait_for_timeout(800)
        chk('招待のリンクで、入る画面が出る',await pg2.is_visible('#teamBody'),'')
        chk('リンクから合いカギが消される','join' not in pg2.url,pg2.url[-40:])
        await pg2.fill('#teamBody > input[type=text]:nth-of-type(2)','たなか')
        await pg2.click("#teamBody button:has-text('チームに入る')"); await pg2.wait_for_timeout(3500)
        chk('チームに入れる',await pg2.evaluate('()=>!!T.team()'),await pg2.inner_text('#toastT'))
        nT=await pg2.evaluate('()=>T.tcov().size'); chk('仲間が通った家が、自分の地図に重なる',nT==nA and nA>0,(nA,nT))
        await pg2.click('#teamSheet [data-close]'); await pg2.wait_for_timeout(200); await pg2.click('#list'); await pg2.wait_for_timeout(300)
        print('B 一覧:',await pg2.inner_text('#teamCard'),'|',await pg2.inner_text('#hTxt'))
        chk('世帯のめやすが合算になる','みんなで' in await pg2.inner_text('#hTxt') and '（0 /' not in await pg2.inner_text('#hTxt'))
        await pg2.click('#sheet [data-close]')
        # B がべつの所でポスティング → A に届く
        h=await pg2.evaluate("()=>{const B=T.B();let best=0,bn=-1;for(let i=0;i<B.no.length;i+=7){let n=0;for(let j=Math.max(0,i-40);j<Math.min(B.no.length,i+40);j++)if(Math.abs(B.ll[2*j]-B.ll[2*i])<40&&Math.abs(B.ll[2*j+1]-B.ll[2*i+1])<120)n++;if(n>bn){bn=n;best=i;}}return [B.ll[2*best]/1e5,B.ll[2*best+1]/1e5]}")
        await ctx2.set_geolocation({'latitude':h[0]-0.00007,'longitude':h[1]-0.0006,'accuracy':6}); await pg2.click('#go'); await pg2.wait_for_timeout(800)
        await pg2.click('#rec'); await pg2.wait_for_timeout(200); await pg2.click('#mPost'); await pg2.wait_for_timeout(300)
        for i in range(50):
            await ctx2.set_geolocation({'latitude':h[0]-0.00007,'longitude':h[1]-0.0006+i*0.000025,'accuracy':6}); await pg2.wait_for_timeout(100)
        await pg2.wait_for_timeout(500); await pg2.click('#pAll'); await pg2.wait_for_timeout(300); await pg2.click('#rec'); await pg2.wait_for_timeout(3500)
        nP=await pg2.evaluate('()=>T.post().size'); print('B 配った家',nP)
        await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(3000)
        chk('仲間が配った家が、リーダーに届く',await pg.evaluate('()=>T.tpost().size')==nP and nP>0,(nP,await pg.evaluate('()=>T.tpost().size')))
        await pg.click('#sheet [data-close]'); await pg.click('#list'); await pg.wait_for_timeout(200); await pg.click('#teamCard'); await pg.wait_for_timeout(300)
        tx=await pg.inner_text('#teamBody'); print('A チーム画面:',tx[:170].replace('\n',' / '))
        chk('メンバー一覧に2人出る','みよ' in tx and 'たなか' in tx)
        await pg.click("#teamBody button:has-text('名前を変える')"); await pg.fill('#teamBody div input.tin','みよ2'); await pg.click("#teamBody button:has-text('保存')"); await pg.wait_for_timeout(2500)
        chk('名前を変えられる','みよ2（じぶん）' in await pg.inner_text('#teamBody'))
        await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(2500); await pg2.click('#list'); await pg2.wait_for_timeout(200); await pg2.click('#teamCard'); await pg2.wait_for_timeout(300)
        chk('変えた名前が仲間に届く','みよ2' in await pg2.inner_text('#teamBody')); await pg2.click('#teamSheet [data-close]')
        await pg.screenshot(path='/home/claude/test/team1.png')
        # 変化がなければ送り直さない・読み直しても残る
        p0=json.load(urllib.request.urlopen('http://localhost:8768/_state'))['puts']
        await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(1500); await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(1500)
        p1=json.load(urllib.request.urlopen('http://localhost:8768/_state'))['puts']; chk('変化がなければ送り直さない',p0==p1,(p0,p1))
        await pg2.reload(); await pg2.wait_for_timeout(3000); chk('読み直しても、仲間の家が残る',await pg2.evaluate('()=>T.tcov().size')==nA)
        # 全消去しても、チームの設定と仲間の記録は残る
        # 送信が通信で落ちても、あとで送り直す
        await pg2.click('#sheet [data-close]') if await pg2.is_visible('#sheet [data-close]') else None
        await ctx2.route('**/contents/members/d_*',lambda r: r.abort() if r.request.method=='PUT' else r.continue_())
        h2=await pg2.evaluate("()=>{const B=T.B();return [B.ll[0]/1e5,B.ll[1]/1e5]}")
        await pg2.evaluate(REC); await pg2.wait_for_timeout(300)
        for i in range(30):
            await ctx2.set_geolocation({'latitude':C[2][0],'longitude':C[2][1]-0.0035+i*0.000123,'accuracy':8}); await pg2.wait_for_timeout(100)
        await pg2.evaluate(REC); await pg2.wait_for_timeout(2500)
        nb=await pg2.evaluate('()=>T.bcov().size'); await ctx2.unroute('**/contents/members/d_*')
        await pg2.evaluate('()=>T.sync(2)'); await pg2.wait_for_timeout(2500); await pg.evaluate('()=>T.sync(2)'); await pg.wait_for_timeout(2500)
        tx=await pg.inner_text('#teamBody') if await pg.is_visible('#teamBody') else ''
        got=await pg.evaluate("()=>{const p=T.peers();return Object.values(p).map(x=>x.pass.length/2)}"); chk('送信が落ちても、あとで送り直される',nb>0 and nb in got,(nb,got))
        # 仲間の分で、自分の携帯の「済」は保存されない
        dn=await pg.evaluate("()=>Object.values(JSON.parse(localStorage.getItem('gyoseiku.visits.v1')||'{\"visits\":{}}').visits).filter(v=>v&&!v.off&&v.by==='auto').length")
        chk('仲間の分だけでは、済が保存されない',dn==0,dn)
        # 抜けると、置き場所の自分の分も消える
        await pg2.evaluate("()=>document.querySelectorAll('.sheet.open').forEach(s=>s.classList.remove('open'))"); await pg2.click('#list'); await pg2.wait_for_timeout(200); await pg2.click('#teamCard'); await pg2.wait_for_timeout(300)
        print('B sheet:',await pg2.evaluate("()=>[...document.querySelectorAll('.sheet.open')].map(s=>s.id).join(',')+' | '+document.getElementById('teamBody').innerText.slice(0,120)"),errs)
        lv=pg2.locator("#teamBody button:has-text('チームから抜ける')"); await lv.click(); await pg2.wait_for_timeout(300); await pg2.locator("#teamBody button.danger").click(); await pg2.wait_for_timeout(2500)
        st=json.load(urllib.request.urlopen('http://localhost:8768/_state')); chk('抜けると、置き場所の自分の分も消える',len(st['files'])==1,st['files'])
        chk('エラーなし',not errs,errs); await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng); sys.exit(1 if ng else 0)
asyncio.run(main())
