// Guarda la app para abrir rápido; videos.json siempre busca la versión nueva primero.
const V="v1";
const BASE=["./","index.html","acceso.js","manifest.webmanifest","iconos/icono-192.png","iconos/icono-512.png"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(BASE)));self.skipWaiting();});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k))))); self.clients.claim();});
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin)return; // videos, Firebase, fuentes: directo a la red
  e.respondWith(fetch(e.request).then(r=>{
    if(r.ok){const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));}
    return r;
  }).catch(()=>caches.match(e.request,{ignoreSearch:true})));
});
