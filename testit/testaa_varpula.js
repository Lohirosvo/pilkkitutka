// varpula.js v1: Varpulan top 3 -arvaus kauden, vedenkorkeuden, lumen ja sään mukaan; paikat Hannun C-MAP-ruudukon vedessä.
const V = require(__dirname + '/../varpula.js'), K = require(__dirname + '/../kartta.js'), fs = require('fs');
let virheita = 0;
const ok = (e, v) => { console.log((e ? 'OK   ' : 'VIRHE ') + v); if (!e) virheita++; };
const ids = a => a.map(x => x.id);
// apufunktiot
ok(V.kausiPaiva('11-15') < V.kausiPaiva('12-31') && V.kausiPaiva('12-31') < V.kausiPaiva('01-01') && V.kausiPaiva('01-01') < V.kausiPaiva('04-30'), 'talvikauden päivät: marraskuu < joulukuu < tammikuu < huhtikuu');
ok(V.jaaArvio(V.kausiPaiva('11-20')) === 0.15 && Math.abs(V.jaaArvio(V.kausiPaiva('01-01')) - 0.30) < 1e-9 && V.jaaArvio(V.kausiPaiva('03-20')) === 0.5, 'jään arvio päivämäärästä 0,15 → 0,30 → 0,5 m');
const A = V.alennus([['2026-10-05', 9180], ['2026-11-20', 9190], ['2027-03-10', 9040]], new Date('2027-03-12T10:00:00'));
ok(A && Math.abs(A.m - 1.5) < 1e-9 && A.pvm === '2027-03-10', `alennus syksyn huipusta ${A && A.m} m`);
ok(V.alennus([], new Date()) === null && V.alennus([['2027-03-10', 9040]], new Date('2027-03-12T10:00:00')) === null, 'ilman syksyn arvoja ei alennusta');
const Lpohja = { pv: { '12-01': [2, 6, 12, 35], '01-16': [22, 35, 50, 35] }, kevatmax: { p25: 55, med: 72, p75: 95, n: 35 } };
const L1 = V.lumiTila(Object.assign({ viimeisin: ['2026-12-01', 3], kausi: [] }, Lpohja), new Date('2026-12-12T10:00:00'));
const L2 = V.lumiTila(Object.assign({ viimeisin: ['2027-01-16', 70], kausi: [] }, Lpohja), new Date('2027-01-20T10:00:00'));
const L3 = V.lumiTila(Object.assign({ viimeisin: ['2027-03-01', 40], kausi: [['2027-02-16', 44], ['2027-03-01', 40]] }, Lpohja), new Date('2027-03-05T10:00:00'));
ok(L1.luokka === 'tavallinen' && !L1.varma, `joulukuussa vähäinen vertailulumi -> tavallinen talvi, epävarma (${L1.teksti})`);
ok(L2.luokka === 'runsas' && Math.abs(L2.ennuste - 70 / 35 * 72) < 1e-9, `tammikuussa 200 % tavanomaisesta -> runsasluminen (${Math.round(L2.ennuste)} mm)`);
ok(L3.luokka === 'vaha' && L3.ennuste === 44 && Math.abs(L3.alennusArvio - 0.616) < 1e-9, `maaliskuussa kevään huippu tähän mennessä 44 mm -> vähäluminen, alennus ${L3.alennusArvio.toFixed(2)} m`);
ok(V.lumiTila(null, new Date()).luokka === 'tuntematon', 'ilman lumitietoa: tuntematon');
const saa = (t, T) => ({ ajat: Array.from({ length: 60 }, (_, h) => new Date(t.getTime() + h * 3600e3).toISOString()), T: Array.from({ length: 60 }, () => T) });
const t0 = new Date('2027-03-15T10:00:00');
ok(V.suojasaa(saa(t0, 2), t0).suoja && !V.suojasaa(saa(t0, -5), t0).suoja && V.suojasaa(null, t0) === null, 'suojasää: vähintään 12 h yli 0,5 °C 48 h:n sisällä');
// järjestys kauden mukaan
const runsas = Object.assign({ viimeisin: ['2027-03-01', 110], kausi: [['2027-02-16', 100], ['2027-03-01', 110]] }, Lpohja);
const vaha = Object.assign({ viimeisin: ['2027-03-01', 40], kausi: [['2027-02-16', 38], ['2027-03-01', 40]] }, Lpohja);
const jarvi = lasku => ({ paivat: [['2026-11-01', 9190], ['2026-12-01', 9188], ['2027-01-20', 9188 - lasku]] });
const aja = (pvm, lumi, lasku, T) => { const t = new Date(pvm); return V.top3({ t, lumi, jarvi: jarvi(lasku), saa: saa(t, T) }); };
let r = aja('2026-12-12T10:00:00', Object.assign({ viimeisin: ['2026-12-01', 3], kausi: [] }, Lpohja), 0, -5);
ok(r.ismete.length === 3 && r.pilkki.length === 3 && r.ismete[0].id === 'romu' && ids(r.pilkki).slice(0, 2).sort().join() === 'romu,uomasyva'
   && r.ismete.map(x => x.tunnus).join() === 'I1,I2,I3' && r.pilkki[0].tunnus === 'P1', `joulukuu: I ${ids(r.ismete)}, P ${ids(r.pilkki)}`);
ok(r.ismete[2].syyt[0].startsWith('kausi alkaa noin'), `joulukuu: kolmas paikka kertoo kauden alun (${r.ismete[2].syyt[0]})`);
r = aja('2027-02-20T10:00:00', Object.assign({ viimeisin: ['2027-02-16', 70], kausi: [['2027-02-16', 70]] }, Lpohja), 50, -5);
ok(ids(r.ismete).slice(0, 2).join() === 'salmi,penkka' && !ids(r.pilkki).includes('uomasyva'), `helmikuu: salmi ja penkka, uoman syvänne pois hapen takia (P ${ids(r.pilkki)})`);
r = aja('2027-03-15T10:00:00', runsas, 150, -5);
const rs = aja('2027-03-15T10:00:00', runsas, 150, 2), rv = aja('2027-03-15T10:00:00', vaha, 50, -5);
ok(r.ismete[0].id === 'haara' && ids(r.ismete).slice(0, 2).includes('luode') && ids(rv.ismete).slice(0, 2).join() === 'haara,salmi',
   `maaliskuu: runsasluminen I ${ids(r.ismete)}, vähäluminen I ${ids(rv.ismete)} (luoteissyvänne vain runsaslumisena)`);
const ph = x => x.pilkki.find(y => y.id === 'haara').paino;
ok(ph(rs) > ph(r) && rs.pilkki[0].syyt.some(s => s.startsWith('suojasää')), 'suojasää nostaa haaran suuta maaliskuussa');
r = aja('2027-04-05T10:00:00', runsas, 190, -5);
const salmi = r.ismete.concat(r.pilkki).find(x => x.id === 'salmi');
ok(r.ismete[0].id === 'haara' && r.ismete[0].vesi_m >= 0.4 && (!salmi || salmi.syyt.includes('jää lähes pohjassa')), `huhtikuu, 1,9 m alennus: haaran suussa ${r.ismete[0].vesi_m.toFixed(1)} m, matala salmi pois`);
// paikat vedessä Hannun C-MAP-ruudukolla ja Romukivet Hannun koordinaatista
const s = fs.readFileSync(__dirname + '/../jarvisyvyys.js', 'utf8'), J = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1));
const P = K.puraJarvi('varpula', J.varpula);
const luokat = V.PAIKAT.map(p => { const q = K.jarviSyvyys(P, p.lat, p.lon); return q ? q.luokka : null; });
ok(luokat.every(l => l !== null) && luokat[V.PAIKAT.findIndex(p => p.id === 'uomasyva')] === 2 && V.PAIKAT.every((p, i) => p.syv >= P.rajat[luokat[i]] && p.syv <= P.rajat[luokat[i] + 1]),
   `kaikki kuusi paikkaa vedessä, syvyys luokan sisällä (luokat ${luokat})`);
const romu = V.PAIKAT.find(p => p.id === 'romu'), rk = [62 + 47 / 60 + 53.16 / 3600, 23 + 8 / 60 + 38.45 / 3600];
ok(K.etaisyysM(romu.lat, romu.lon, rk[0], rk[1]) < 250, `Romukivien reuna ${Math.round(K.etaisyysM(romu.lat, romu.lon, rk[0], rk[1]))} m Hannun Romukivistä`);
console.log('VIRHEITÄ:', virheita); process.exit(virheita ? 1 : 0);
