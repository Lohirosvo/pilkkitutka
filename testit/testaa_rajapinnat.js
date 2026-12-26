// Rajapinnat ja versiot (v1, 29.11.2026): index.html:n käyttämät moduulien funktiot löytyvät moduuleista, sw.js:n versio ja
// välimuistilista täsmäävät tiedostoihin. Tarkoitus: huomata, jos varastoon on ladattu index.html ja moduulit eri versioista.
const fs = require('fs'), path = require('path');
const J = path.join(__dirname, '..');
let virheita = 0; const ok = (e, t) => { console.log((e ? 'OK   ' : 'VIRHE ') + t); if (!e) virheita++; };
const html = fs.readFileSync(path.join(J, 'index.html'), 'utf8'), sw = fs.readFileSync(path.join(J, 'sw.js'), 'utf8');
const MODUULIT = { PilkkiKartta: 'kartta.js', PilkkiTilanne: 'tilanne.js', PilkkiLuotaus: 'luotaus.js', PilkkiRetki: 'retki.js', PilkkiVertailu: 'vertailu.js' };
// moduulien omat <script>-lataukset
for (const src of [...html.matchAll(/<script src="([^"]+)"/g)].map(m => m[1])) ok(fs.existsSync(path.join(J, src)), `index.html lataa ${src}: tiedosto on varastossa`);
// aliakset kuten const PK = window.PilkkiKartta
const aliakset = {};
for (const m of html.matchAll(/\b(?:const|let|var)\s+(\w+)\s*=\s*window\.(Pilkki\w+)/g)) aliakset[m[1]] = m[2];
ok(Object.keys(aliakset).length >= 4, `aliakset ${JSON.stringify(aliakset)}`);
for (const [a, nimi] of Object.entries(aliakset)) {
  const tiedosto = MODUULIT[nimi]; if (!tiedosto) { ok(false, `${a}: tuntematon moduuli ${nimi}`); continue; }
  const M = require(path.join(J, tiedosto));
  const kaytetyt = new Set([...html.matchAll(new RegExp('\\b' + a + '\\.(\\w+)', 'g'))].map(m => m[1]));
  const puuttuu = [...kaytetyt].filter(k => !(k in M));
  ok(!puuttuu.length, `${a} = ${nimi} (${tiedosto}): ${kaytetyt.size} käytettyä nimeä${puuttuu.length ? ', PUUTTUU ' + puuttuu.join(', ') : ''}`);
}
// versio: index.html VERSIO 'vNNN' ja sw.js 'pilkkitutka-vNNN'
const v = (html.match(/const VERSIO = '(v\d+)'/) || [])[1], vs = (sw.match(/const VERSIO = 'pilkkitutka-(v\d+)'/) || [])[1];
ok(v && v === vs, `versio index.html ${v} = sw.js ${vs}`);
// sw.js:n välimuistilista
const kuori = (sw.match(/const KUORI = \[([^\]]*)\]/) || [])[1] || '';
for (const f of [...kuori.matchAll(/'\.\/([^']*)'/g)].map(m => m[1]).filter(Boolean)) ok(fs.existsSync(path.join(J, f)), `sw.js välimuistissa ${f}: tiedosto on varastossa`);
for (const f of Object.values(MODUULIT)) ok(kuori.includes(`'./${f}'`), `${f} on sw.js:n välimuistilistassa (toimii ilman kenttää)`);
console.log('VIRHEITÄ:', virheita); process.exit(virheita ? 1 : 0);
