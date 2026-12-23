// Service workerin siivous (v1, 23.12.2026): sw.js poistaa vain omat vanhat välimuistinsa.
// Cache Storage on yhteinen kaikille lohirosvo.github.io-sovelluksille: ennen v035:tä jokainen päivitys tyhjensi muidenkin offline-tiedostot.
const fs = require('fs'), path = require('path'), vm = require('vm');
let virheita = 0; const ok = (e, t) => { console.log((e ? 'OK   ' : 'VIRHE ') + t); if (!e) virheita++; };
const koodi = fs.readFileSync(path.join(__dirname, '..', 'sw.js'), 'utf8');
const nyky = (koodi.match(/const VERSIO = '([^']+)'/) || [])[1];
const MUUT = ['uistelututka-v247', 'merilohitutka-v26', 'mlt-meri-1', 'trollingpro-v2', 'matikkaraketti-v1', 'kipina-1'];
const varasto = new Set(['pilkkitutka-v001', nyky, 'pilkkitutka-kartta-v1', ...MUUT]), kuuntelijat = {};
const caches = { keys: async () => [...varasto], delete: async k => varasto.delete(k), open: async () => ({ addAll: async () => {} }), match: async () => undefined };
const self = { addEventListener: (n, f) => { kuuntelijat[n] = f; }, skipWaiting: () => {}, clients: { claim: async () => {} } };
vm.runInNewContext(koodi, { self, caches, location: { origin: 'https://lohirosvo.github.io' }, URL, Response: class {}, fetch: async () => ({}), Promise, console });
(async () => {
  let p; kuuntelijat.activate({ waitUntil: x => { p = x; } }); await p;
  ok(MUUT.every(k => varasto.has(k)), `muiden sovellusten välimuistit säilyvät (${MUUT.filter(k => !varasto.has(k)).join(', ') || 'kaikki'})`);
  ok(!varasto.has('pilkkitutka-v001') && varasto.has(nyky) && varasto.has('pilkkitutka-kartta-v1'), 'oma vanha versio poistuu, nykyinen ja ladattu kartta säilyvät');
  console.log('VIRHEITÄ:', virheita); process.exit(virheita ? 1 : 0);
})();
