// Pilkkitutka – service worker v037
// Verkko ensin, välimuisti varalla: jäällä ilman kenttää näkyy viimeksi haettu sivu ja data.
// v027: karttakuvat (kartta/taustakartta/…) omassa välimuistissa KARTTA, välimuisti ensin. Sitä ei tyhjennetä päivityksessä,
//       koska puhelimeen ladattu kartta (satoja megatavuja) halutaan säilyttää. Poisto: sovelluksen "Kartta ilman kenttää" -kortti.
// v035 (23.12.2026): poistetaan vain omat pilkkitutka-alkuiset välimuistit. Cache Storage on yhteinen koko lohirosvo.github.io:lle:
//       aiemmin jokainen päivitys poisti myös uistelututkan, merilohitutkan ja muiden sovellusten offline-tiedostot.
const ETULIITE = 'pilkkitutka-';
const VERSIO = 'pilkkitutka-v037';
const KARTTA = 'pilkkitutka-kartta-v1';
const KUORI = ['./', './index.html', './kartta.js', './tilanne.js', './luotaus.js', './retki.js', './vertailu.js', './vaarat.js', './jarvisyvyys.js', './varpula.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSIO).then(c => c.addAll(KUORI)));
  self.skipWaiting();
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(avaimet =>
    Promise.all(avaimet.filter(k => k.startsWith(ETULIITE) && k !== VERSIO && k !== KARTTA).map(k => caches.delete(k)))));
  self.clients.claim();
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname.includes('/kartta/taustakartta/')) {
    if (url.search) return;   // sivun lataus (?lataus=1) tallentaa itse
    e.respondWith(caches.open(KARTTA).then(c => c.match(e.request, { ignoreVary: true }).then(m => m || fetch(e.request).then(r => {
      if (r.ok) c.put(e.request, r.clone());   // verkossa katsotut kuvat jäävät myös puhelimeen
      return r;
    }).catch(() => new Response('', { status: 504 })))));
    return;
  }
  e.respondWith(
    fetch(e.request).then(r => {
      if (r.ok) {
        const kopio = r.clone();
        // datan avain ilman ?t=-kyselyä, ettei välimuisti kasva joka haulla
        const avain = url.pathname.endsWith('.json') ? url.origin + url.pathname : e.request;
        caches.open(VERSIO).then(c => c.put(avain, kopio));
      }
      return r;
    }).catch(() =>
      // ensin tämän version välimuisti (uusin data), sitten muut (puhelimeen ladatun kartta-alueen syvyys-, väylä- ja purotiedostot)
      caches.open(VERSIO).then(c => c.match(e.request, { ignoreSearch: true })).then(m => m || caches.match(e.request, { ignoreSearch: true })).then(m => m || (
        url.pathname.endsWith('.json') ? new Response('', { status: 504 }) : caches.match('./index.html'))))
  );
});
