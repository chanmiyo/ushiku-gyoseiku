import asyncio, json
from playwright.async_api import async_playwright
ok=[];ng=[]
def chk(n,c,i=''):
    (ok if c else ng).append(n); print(('OK  ' if c else 'NG  ')+n,i)
async def diag(pg):
    await pg.click('#info'); await pg.wait_for_timeout(200); t=await pg.inner_text('#bdiag'); await pg.click('#infoSheet [data-close]'); return t
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        ctx=await b.new_context(viewport={'width':390,'height':780},locale='ja-JP',timezone_id='Asia/Tokyo',service_workers='block')
        await ctx.add_init_script("if(!localStorage.getItem('gyoseiku.dev'))localStorage.setItem('gyoseiku.dev',JSON.stringify({bld:'http://localhost:8767/{z}/{x}/{y}.pbf'}))")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        for i in range(40):
            await pg.wait_for_timeout(400)
            if '家のデータを読みこみました' in await pg.inner_text('#toastT'): break
        d1=await diag(pg); print('  1回目:',d1)
        chk('一部失敗しても使える状態になり、読めていない所を覚えている','まだ読めていない所' in d1)
        n1=await pg.evaluate("()=>new Promise(r=>{const q=indexedDB.open('gyoseiku',1);q.onsuccess=()=>{const g=q.result.transaction('kv').objectStore('kv').get('bld.v2');g.onsuccess=()=>r([g.result.no.length,g.result.miss.length,Array.from(g.result.ll.slice(0,6))]);};})")
        await pg.reload(); await pg.wait_for_timeout(4000)
        d2=await diag(pg); print('  2回目:',d2)
        n2=await pg.evaluate("()=>new Promise(r=>{const q=indexedDB.open('gyoseiku',1);q.onsuccess=()=>{const g=q.result.transaction('kv').objectStore('kv').get('bld.v2');g.onsuccess=()=>r([g.result.no.length,g.result.miss.length,Array.from(g.result.ll.slice(0,6))]);};})")
        chk('開き直すと、読めていなかった所だけ取り直して全部そろう',n1[1]>0 and n2[1]==0 and n2[0]>n1[0],'%s → %s'%(n1[:2],n2[:2]))
        srt=await pg.evaluate("()=>new Promise(r=>{const q=indexedDB.open('gyoseiku',1);q.onsuccess=()=>{const g=q.result.transaction('kv').objectStore('kv').get('bld.v2');g.onsuccess=()=>{const l=g.result.ll;let s=true;for(let i=2;i<l.length;i+=2)if(l[i]<l[i-2])s=false;r(s);};};})")
        chk('建物は場所の順にそろっている',srt)
        chk('エラーなし',not errs,str(errs)[:200])
        await b.close()
    print('RESULT ok=%d ng=%d'%(len(ok),len(ng)),ng)
asyncio.run(main())
