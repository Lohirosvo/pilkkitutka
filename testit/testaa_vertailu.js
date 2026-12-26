// Kolmen paikan vertailu (v1, 26.12.2026): syvyysväli käyristä (puoli, saari, syvänne, aineiston reuna), järjestys, siirto, varoitusrivit.
const PK = require(__dirname + '/../kartta.js'), V = require(__dirname + '/../vertailu.js'), PR = require(__dirname + '/../retki.js');
let virheita = 0; const ok = (e, t) => { console.log((e ? 'OK   ' : 'VIRHE ') + t); if (!e) virheita++; };
const LA = 63, LO = 21, kx = 111320 * Math.cos(LA * Math.PI / 180), ky = 111320;
const P = (x, y) => ({ lat: LA + y / ky, lon: LO + x / kx });   // metreinä keskipisteestä
const viiva = pisteet => { const m = new Float64Array(pisteet.length * 2); let la0 = 90, la1 = -90, lo0 = 180, lo1 = -180;
  pisteet.forEach(([x, y], i) => { const q = P(x, y); m[2 * i] = PK.mx(q.lon); m[2 * i + 1] = PK.my(q.lat); la0 = Math.min(la0, q.lat); la1 = Math.max(la1, q.lat); lo0 = Math.min(lo0, q.lon); lo1 = Math.max(lo1, q.lon); });
  return { m, la0, la1, lo0, lo1 }; };
const rengas = (cx, cy, r, n = 60) => viiva([...Array(n + 1)].map((_, i) => [cx + r * Math.cos(i * 2 * Math.PI / n), cy + r * Math.sin(i * 2 * Math.PI / n)]));
const S = o => ({ tasot: Object.entries(o).map(([s, viivat]) => ({ syvyys: +s, viivat })) });
const vali = (s, x, y) => { const q = P(x, y); return V.syvyysKayrista(s, q.lat, q.lon); };
const on = (z, a, b) => !!z && z.ok && z.min === a && z.max === b;
const txt = z => z ? `${z.min}–${z.max} (${Math.round(z.varmuus * 100)} %, ok ${z.ok})` : 'null';

// matalikko: syvyys kasvaa keskeltä ulos (3 m r=200, 6 m r=500, 10 m r=900)
const matalikko = S({ 3: [rengas(0, 0, 200)], 6: [rengas(0, 0, 500)], 10: [rengas(0, 0, 900)] });
for (const [x, a, b] of [[50, 0, 3], [350, 3, 6], [700, 6, 10]]) ok(on(vali(matalikko, x, 10), a, b), `matalikko ${x} m keskeltä: ${a}–${b} m, saatu ${txt(vali(matalikko, x, 10))}`);
// syvänne: sama toisin päin
const syvanne = S({ 10: [rengas(0, 0, 200)], 6: [rengas(0, 0, 500)], 3: [rengas(0, 0, 900)] });
for (const [x, a, b] of [[50, 10, 15], [350, 6, 10], [700, 3, 6]]) ok(on(vali(syvanne, x, 10), a, b), `syvänne ${x} m keskeltä: ${a}–${b} m, saatu ${txt(vali(syvanne, x, 10))}`);
// kaksi saarta 3 m käyrineen 6 m käyrän sisällä: säde kulkee saaren yli (kaksi ylitystä samaa käyrää)
const saaret = S({ 3: [rengas(-300, 0, 150), rengas(300, 0, 150)], 6: [rengas(0, 0, 900)], 10: [rengas(0, 0, 1300)] });
ok(on(vali(saaret, 0, 0), 3, 6), `saarten välissä 3–6 m, saatu ${txt(vali(saaret, 0, 0))}`);
ok(on(vali(saaret, 300, 20), 0, 3), `saaren matalikolla 0–3 m, saatu ${txt(vali(saaret, 300, 20))}`);
ok(Math.abs(vali(saaret, 0, 0).lahinM - 150) < 3 && vali(saaret, 0, 0).lahinTaso === 3, 'lähin käyrä 3 m, 150 m päässä');
// aineiston reuna (Norrskäretistä itään): käyriä vain lännessä -> ei arvausta
const reuna = S({ 3: [viiva([[-900, -1500], [-900, 1500]])], 6: [viiva([[-1400, -1500], [-1400, 1500]])] });
const zr = vali(reuna, 0, 0); ok(!!zr && zr.ok === false, `käyriä vain yhdellä puolella: ei näytetä väliä (${txt(zr)})`);
ok(vali(S({ 3: [rengas(9000, 0, 100)] }), 0, 0) === null, 'ei käyriä 3 km säteellä: null');
ok(V.syvyysKayrista(null, 63, 21) === null && V.syvyysKayrista({ tasot: [] }, 63, 21) === null, 'ilman aineistoa null');
// päällekkäisistä aineistoista valitaan yksi, sisempi
const AL = [{ nimi: 'keski', alue: { lat_min: 62.6, lat_max: 63.05, lon_min: 20.75, lon_max: 21.8 } }, { nimi: 'pohjoinen', alue: { lat_min: 63, lat_max: 63.55, lon_min: 20.75, lon_max: 22.1 } }];
ok(V.syvyysalue(AL, 63.01, 21.3).nimi === 'keski' && V.syvyysalue(AL, 63.04, 21.3).nimi === 'pohjoinen' && V.syvyysalue(AL, 62.0, 21.3) === null, 'päällekkäisistä alueista sisempi, ulkopuolella null');

// järjestys
const R = [{ k: 'A', km: 2, syv: 4.5 }, { k: 'B', km: 1, syv: null }, { k: 'C', km: 3, syv: 1.5 }], j = (t, o, r = R) => V.jarjesta(r, t, o);
ok(j('oma', ['C', 'A', 'B']).jarjestys.join('') === 'CAB' && j('oma', null).jarjestys.join('') === 'ABC', 'oma järjestys ja oletus ABC');
ok(j('lahin').jarjestys.join('') === 'BAC', 'lähin ensin BAC');
ok(j('matalin').jarjestys.join('') === 'CAB' && j('matalin').puuttuu.join('') === 'B', 'matalin ensin CA, syvyydetön B viimeisenä ja kerrotaan');
ok(j('syvin').jarjestys.join('') === 'ACB', 'syvin ensin AC, syvyydetön B yhä viimeisenä');
const T = [{ k: 'A', km: 1, syv: 4.5 }, { k: 'B', km: 1.004, syv: 4.5 }, { k: 'C', km: 0.5, syv: 8 }];
ok(j('matalin', ['B', 'A', 'C'], T).jarjestys.join('') === 'BAC' && JSON.stringify(j('matalin', ['B', 'A', 'C'], T).tasan) === '[["B","A"]]', 'sama syvyysväli: oma järjestys ratkaisee ja tasatilanne kerrotaan');
ok(j('lahin', ['B', 'A', 'C'], T).jarjestys.join('') === 'CBA', 'alle 10 m ero matkassa ei ratkaise järjestystä');
ok(j('oma', ['C', 'B', 'A'], [R[0]]).jarjestys.join('') === 'A' && j('lahin', null, []).jarjestys.length === 0, 'yksi tai ei yhtään paikkaa');
ok(V.siirra(['A', 'B', 'C'], 'C', -1).join('') === 'ACB' && V.siirra(['A', 'B', 'C'], 'A', -1).join('') === 'ABC' && V.siirra(['A', 'B', 'C'], 'C', 1).join('') === 'ABC', 'siirto yhden sijan, reunasta ei yli');

// varoitusrivit oikealla vaara-aineistolla
global.window = {}; require(__dirname + '/../vaarat.js'); const VA = window.PILKKI_VAARAT, f = x => String(x);
const vr = (a, b) => V.vaaraRivit(PR.reittiVaarat(a, b, VA.alueet, [], [], 300), f);
const nh = VA.alueet.find(a => a.nimi === 'Norrskärshålet'), keski = { lat: nh.keski[0], lon: nh.keski[1] };
const paalla = vr({ lat: 62.96, lon: 21.45 }, keski); ok(paalla.taso === 3 && paalla.rivit.some(x => /paikka on virtapaikalla: Norrskärshålet/.test(x.teksti)), 'paikka virtapaikalla: ' + paalla.rivit[0].teksti);
const lapi = vr({ lat: 62.985, lon: 21.4055 }, { lat: 62.966, lon: 21.399 }); ok(lapi.taso === 3 && lapi.rivit.some(x => /reitti kulkee läpi: Norrskärshålet/.test(x.teksti)), 'reitti läpi: ' + lapi.rivit.map(x => x.teksti).join('; '));
const pelkka = vr(keski, keski); ok(pelkka.taso === 3 && pelkka.rivit.length === 1 && /paikka on/.test(pelkka.rivit[0].teksti), 'ilman lähtöä tarkistetaan vain paikka');
const am = vr({ lat: 62.972, lon: 21.488 }, { lat: 62.968, lon: 21.45 }); ok(am.taso === 0 && am.lahto.join('') === 'Åminnen sataman edusta', 'lähdön virtapaikka erikseen, ei punaista paikalle: ' + am.lahto);
const selka = vr({ lat: 62.968, lon: 21.45 }, { lat: 62.972, lon: 21.455 }); ok(selka.taso === 0 && !selka.rivit.length, 'Stenskärsfjärdenin selällä ei merkintöjä');
ok(V.vaaraRivit([{ laji: 'alue', nimi: 'X', d: 4 }, { laji: 'alue', nimi: 'Y', d: 0 }], f).rivit.map(x => x.t).join('') === '31', 'osuma ennen läheistä, alle 10 m näytetään 10 metrinä');

ok(JSON.stringify(V.samaRuutu({ A: '1,2', B: '1,2', C: '3,3' })) === '[["A","B"]]' && V.samaRuutu({ A: null, B: null }).length === 0, 'sama malliruutu tunnistetaan, puuttuvaa ei lasketa samaksi');
// tallenteen siivous
const s = V.siivoa({ p: { A: { lat: 63, lon: 21, syv: 4.2 }, B: { lat: 'x', lon: 21 }, C: { lat: 63, lon: 21, syv: -3 }, D: { lat: 1, lon: 1 } }, oma: ['C', 'C', 'Z'], tapa: 'höpö', lahto: 5, lahtoP: {} });
ok(Object.keys(s.p).join('') === 'AC' && s.p.A.syv === 4.2 && !('syv' in s.p.C) && s.oma.join('') === 'CAB' && s.tapa === 'oma' && s.lahto === null && s.lahtoP === null, 'rikkinäinen tallenne siivotaan');
ok(Object.keys(V.siivoa(null).p).length === 0 && V.siivoa('x').tapa === 'oma', 'tyhjä tallenne -> oletukset');
console.log('VIRHEITÄ:', virheita); process.exit(virheita ? 1 : 0);
