// 圏外でも開けるように、アプリ本体を端末に控えておく（地図の画像は控えない）
// このファイルは src/make_site.py が作る。V は中身が変わると自動で変わる。
const V='gyoseiku-2026-12-12-7533533e';
const CORE=['./','index.html','lib/leaflet.js','lib/leaflet.css','manifest.webmanifest','icon-192.png','apple-touch-icon.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.indexOf('gyoseiku-')===0&&k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('message',e=>{if(e.data==='v'&&e.source)e.source.postMessage(V);}); // ページに版を知らせる
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin)return;
  const page=e.request.mode==='navigate'||u.pathname.endsWith('/')||u.pathname.endsWith('index.html');
  if(page){ // 本体は新しいものを優先。3.5秒待ってもだめなら控えを使う。おかしな応答は控えに入れない
    const net=fetch(e.request.url,{cache:'no-cache'}).then(r=>{if(r.ok&&r.type==='basic'&&(r.headers.get('content-type')||'').indexOf('text/html')>=0){const cp=r.clone();caches.open(V).then(c=>c.put('index.html',cp));return r;}return null;}).catch(()=>null);
    const late=new Promise(res=>setTimeout(res,3500)).then(()=>caches.match('index.html'));
    e.respondWith(Promise.race([net.then(r=>r||caches.match('index.html')),late]).then(r=>r||net).then(r=>r||new Response('オフラインです。電波のある場所でもう一度ひらいてください。',{status:503,headers:{'Content-Type':'text/plain; charset=utf-8'}})));
  }else{
    e.respondWith(caches.match(e.request).then(h=>h||fetch(e.request).then(r=>{if(r.ok&&r.type==='basic'){const cp=r.clone();caches.open(V).then(c=>c.put(e.request,cp));}return r;})));
  }
});
