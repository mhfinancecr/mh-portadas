/* MH Portadas · funcionar sin internet (desde 2.2)
   - La página (index.html): primero internet (siempre la versión más nueva); si no hay señal o tarda más de 4 s, la copia guardada.
   - Otros archivos de esta app (canción, PDF): la copia guardada al instante y se actualiza por detrás.
   - Letras de Google Fonts: se guardan la primera vez y después salen del aparato.
   - Todo lo demás (GitHub, fichas, respaldos, sincronización) pasa directo a internet y nunca se guarda aquí. */
const PREFIX='mh-portadas-', C=PREFIX+'v1', FONTS=PREFIX+'fonts';
const BASE=new URL('./',self.location).pathname;
self.addEventListener('install',e=>{ self.skipWaiting(); e.waitUntil(caches.open(C).then(c=>c.addAll(['./index.html'])).catch(()=>{})); });
self.addEventListener('activate',e=>{ e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.indexOf(PREFIX)===0&&k!==C&&k!==FONTS).map(k=>caches.delete(k)))).then(()=>self.clients.claim())); });
function page(req){
  const key=new Request(new URL('./index.html',self.location).href);
  const net=fetch(req.mode==='navigate'?new Request(key.url,{cache:'no-cache',credentials:'same-origin'}):new Request(req,{cache:'no-cache'}))
    .then(r=>{ if(r&&r.ok){ const cp=r.clone(); caches.open(C).then(c=>c.put(key,cp)); } return r; });
  const late=new Promise(res=>setTimeout(res,4000)).then(()=>caches.match(key)).then(r=>r||net);
  return Promise.race([net.catch(()=>caches.match(key).then(r=>r||Response.error())), late]);
}
function fresh(req){ return caches.open(C).then(c=>c.match(req,{ignoreSearch:true}).then(hit=>{ const net=fetch(req).then(r=>{ if(r&&r.ok) c.put(req,r.clone()); return r; }); return hit?(net.catch(()=>{}),hit):net; })); }
function font(req){ return caches.open(FONTS).then(c=>c.match(req).then(hit=>hit||fetch(req).then(r=>{ if(r&&(r.ok||r.type==='opaque')) c.put(req,r.clone()); return r; }))); }
self.addEventListener('fetch',e=>{
  const req=e.request; if(req.method!=='GET') return;
  const u=new URL(req.url);
  if(u.origin===self.location.origin&&u.pathname.indexOf(BASE)===0){
    if(req.mode==='navigate'||u.pathname===BASE||u.pathname===BASE+'index.html') return e.respondWith(page(req));
    if(u.pathname.endsWith('sw.js')) return;
    return e.respondWith(fresh(req));
  }
  if(u.hostname==='fonts.googleapis.com'||u.hostname==='fonts.gstatic.com') return e.respondWith(font(req));
});
