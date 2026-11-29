const T = require(__dirname + '/../tilanne.js');
let v = 0; const ok = (e, t) => { console.log((e ? 'OK   ' : 'VIRHE ') + t); if (!e) v++; };
// 1. Vaasa talvipäivänseisaus: keskipäivän korkeus ≈ 90 − 63,1 − 23,44 = 3,5° [L]
const lat = 63.1, lon = 21.6;
let maxH = -90, maxT = 0;
for (let t = Date.parse('2026-12-21T06:00:00Z'); t < Date.parse('2026-12-21T16:00:00Z'); t += 60e3) { const h = T.auringonKorkeus(lat, lon, t); if (h > maxH) { maxH = h; maxT = t; } }
ok(Math.abs(maxH - 3.46) < 0.4, `keskipäivän korkeus 21.12. ${maxH.toFixed(2)}° (odotus ~3,5°)`);
ok(Math.abs(new Date(maxT).getUTCHours() + new Date(maxT).getUTCMinutes() / 60 - 10.6) < 0.25, `paikallinen keskipäivä ${new Date(maxT).toISOString().slice(11, 16)} UTC (odotus ~10.35)`);
// 2. Tapahtumat 21.12.: nousu ja lasku, hämärät
const tap = T.aurinkoTapahtumat(lat, lon, Date.parse('2026-12-21T00:00:00Z'), Date.parse('2026-12-21T23:59:00Z'));
const n = tap.find(x => x.laji === 'nousu'), l = tap.find(x => x.laji === 'lasku');
ok(n && l && (l.t - n.t) / 3600e3 > 3.5 && (l.t - n.t) / 3600e3 < 5.5, `päivän pituus 21.12. ${((l.t - n.t) / 3600e3).toFixed(2)} h (Vaasa noin 4,5–5 h)`);
const ham = T.hamarat(tap);
ok(ham.length === 2 && ham[0].laji === 'aamu' && ham[1].laji === 'ilta', `hämäräikkunat: ${ham.map(h => h.laji + ' ' + Math.round((h.loppu - h.alku) / 60e3) + ' min').join(', ')}`);
// 3. 1.3.: päivä pidempi (noin 10 h)
const tap3 = T.aurinkoTapahtumat(lat, lon, Date.parse('2027-03-01T00:00:00Z'), Date.parse('2027-03-01T23:59:00Z'));
const n3 = tap3.find(x => x.laji === 'nousu'), l3 = tap3.find(x => x.laji === 'lasku');
ok(n3 && l3 && Math.abs((l3.t - n3.t) / 3600e3 - 10) < 0.8, `päivän pituus 1.3. ${((l3.t - n3.t) / 3600e3).toFixed(2)} h`);
// 4. läpäisy
ok(Math.abs(T.lapaisy(0, 0) - 0.5) < 1e-9, 'paljas ohut jää: 50 % (albedo 0,5)');
const p1 = T.lapaisy(9, 28), p2 = T.lapaisy(30, 28);
ok(p1 > 0.01 && p1 < 0.05 && p2 < 0.001, `9 cm lunta 28 cm jäällä ${(p1 * 100).toFixed(2)} %, 30 cm lunta ${(p2 * 100).toFixed(3)} %`);
// 5. vedenkorkeuden muutos ja tulkinta
const t0 = Date.parse('2026-12-20T00:00:00Z');
const sarja = [[t0, -10], [t0 + 3600e3, -8], [t0 + 7200e3, -5], [t0 + 10800e3, -4]];
ok(Math.abs(T.vkMuutos(sarja, t0, 3) - 2) < 1e-9, 'muutos 6 cm / 3 h = 2 cm/h');
ok(Math.abs(T.interpoloi(sarja, t0 + 1800e3) + 9) < 1e-9, 'interpolointi');
ok(T.vkMuutos(sarja, t0 + 7200e3, 3) === null, 'ennusteen yli ei arvoa');
const tu = T.virtausTulkinta(2);
ok(tu.suunta === 'sisäänpäin lahtiin' && tu.voima === 'erittäin voimakas' && T.virtausTulkinta(-0.5).suunta === 'ulospäin merelle' && T.virtausTulkinta(0.1).voima === 'heikko', 'tulkinta');
// 6. virtausvektori: u = itään, v = pohjoiseen
const vv = T.virtausVektori(0, 5), vi = T.virtausVektori(3, 0), vlo = T.virtausVektori(-2, -2);
ok(vv.suunta === 0 && vv.ilmansuunta === 'P' && vi.ilmansuunta === 'I' && vlo.ilmansuunta === 'LO' && Math.abs(vlo.nopeus - 2.828) < 0.01, 'virtauksen suunta (kohti) ja nopeus');
// 7. lähin ruutu ohittaa maan (null)
const r = T.lahinRuutu([62.96, 62.98], [21.46, 21.50], [[null, 5], [3, 4]], { lat: 62.961, lon: 21.461 }, 8);
ok(r && !(r.y === 0 && r.x === 0), `lähin meriruutu ohittaa maan (${r && r.y},${r && r.x})`);

// 8. salmet
const L = 0.009;   // noin 1 km leveysasteina
const nelio = [[63.0, 21.4], [63.0 + L, 21.4], [63.0 + L, 21.4 + L / Math.cos(63.0045 * Math.PI / 180) * 110574 / 111320], [63.0, 21.4 + L / Math.cos(63.0045 * Math.PI / 180) * 110574 / 111320]];
ok(Math.abs(T.alaKm2(nelio) - 0.99523 ** 2) < 0.001, `ala 995 m × 995 m: ${T.alaKm2(nelio).toFixed(4)}`);
// salmi lahden eteläpuolella, itä–länsi-suuntainen 50 m viiva
const sa = { a: [62.999, 21.405], b: [62.999, 21.405 + 50 / (111320 * Math.cos(62.999 * Math.PI / 180))], lahti: nelio };
const g = T.salmiGeometria(sa);
ok(Math.abs(g.leveysM - 50) < 0.2 && Math.abs(g.sisaanSuunta - 0) < 1, `leveys ${g.leveysM.toFixed(1)} m, suunta lahteen ${g.sisaanSuunta.toFixed(1)}° (pohjoiseen)`);
const sb = Object.assign({}, sa, { lahti: nelio.map(p => [p[0] - 0.02, p[1]]) });
ok(Math.abs(T.salmiGeometria(sb).sisaanSuunta - 180) < 1, 'lahti etelässä -> suunta 180°');
const sv = T.salmiVirta(Object.assign({}, g, { alaKm2: 2 }), 2, 100, 1.9, 28);
ok(Math.abs(sv.v * 100 - 2e6 * 1.9 / 100 / 3600 / (50 * 1.72) * 100) < 1e-9 && sv.sisaan && sv.suunta === g.sisaanSuunta, `2 km², +1,9 cm/h, 50 m × 2 m, jää 28 cm -> ${(sv.v * 100).toFixed(1)} cm/s sisään`);
const v2 = T.salmiVirta(Object.assign({}, g, { alaKm2: 2 }), 2, 50, -1.9, 28);
ok(Math.abs(v2.v - sv.v / 2) < 1e-12 && !v2.sisaan && Math.abs(v2.suunta - 180) < 1, 'osuus 50 % puolittaa, lasku -> ulos (180°)');
ok(T.salmiVirta(g, 0.25, 100, 1, 28).umpi === true && T.salmiVirta(g, 2, 100, null, 0) === null, 'jäässä pohjaan / ei dataa');
// muutosnopeus ajalla: mitattu ennen, ennuste jälkeen
const t1 = Date.parse('2026-12-20T00:00:00Z');
const hav = [[t1 - 6 * 3600e3, 0], [t1, 6]], enn = [[t1 - 3600e3, 100], [t1 + 6 * 3600e3, 88]];
ok(Math.abs(T.vkNopeusAjalla(hav, enn, t1 - 3 * 3600e3) - 1) < 1e-9 && Math.abs(T.vkNopeusAjalla(hav, enn, t1 + 3 * 3600e3) + 12 / 7) < 1e-9, 'mitattu ennen, ennuste jälkeen');
// kenttä
const kv = T.kenttaArvo([63, 63.1], [21, 21.2], [[0, 10], [0, 10]], [[2, 2], [4, 4]], 63.05, 21.1);
ok(kv && Math.abs(kv[0] - 5) < 1e-9 && Math.abs(kv[1] - 3) < 1e-9 && T.kenttaArvo([63, 63.1], [21, 21.2], [[0, null], [0, 10]], [[2, 2], [4, 4]], 63.05, 21.1) === null, 'bilineaarinen kenttä, maa -> null');
ok(Math.abs(T.kenttaArvo([63.1, 63], [21, 21.2], [[0, 10], [0, 10]], [[4, 4], [2, 2]], 63.075, 21.1)[1] - 3.5) < 1e-9, 'laskeva leveysakseli');
console.log('VIRHEITÄ:', v); process.exit(v ? 1 : 0);
