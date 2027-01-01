// varpula.js v2: Varpulan top 3 -arvaus kauden, vedenkorkeuden, lumen ja sään mukaan; paikat Hannun Lowrance-kuvista.
// v2: luoteissyvänne = Hannun "erityisen hyvä" loppukaudella -> kärjessä maaliskuusta, lumesta riippumatta top 3:ssa.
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
ok(ids(r.ismete).includes('salmi') && !ids(r.ismete).includes('uomasyva') && !ids(r.pilkki).includes('uomasyva') && !ids(r.ismete).includes('romu'),
   `helmikuu: salmi mukana, uoman syvänne pois hapen takia ja Romukivien kausi ohi (I ${ids(r.ismete)}, P ${ids(r.pilkki)})`);
r = aja('2027-03-15T10:00:00', runsas, 150, -5);
const rs = aja('2027-03-15T10:00:00', runsas, 150, 2), rv = aja('2027-03-15T10:00:00', vaha, 50, -5);
ok(r.ismete[0].id === 'luode' && [r, rv].every(x => ['luode', 'haara', 'etela'].every(id => ids(x.ismete).includes(id)))
   && ids(rv.pilkki).includes('luode') && r.ismete[0].syyt.includes('omat saaliit: erityisen hyvä loppukaudella'),
   `maaliskuu: runsasluminen I ${ids(r.ismete)}, vähäluminen I ${ids(rv.ismete)} P ${ids(rv.pilkki)} (luoteissyvänne, haaran suu ja VOITTO24)`);
const ph = x => x.pilkki.find(y => y.id === 'haara').paino;
ok(ph(rs) > ph(r) && rs.pilkki.find(y => y.id === 'haara').syyt.some(s => s.startsWith('suojasää')), 'suojasää nostaa haaran suuta maaliskuussa');
r = aja('2027-04-05T10:00:00', runsas, 190, -5);
const salmi = r.ismete.concat(r.pilkki).find(x => x.id === 'salmi');
const haara = r.ismete.find(x => x.id === 'haara');
ok(r.ismete[0].id === 'luode' && haara && haara.vesi_m >= 0.4, `huhtikuu, 1,9 m alennus: luoteissyvänne kärjessä, haaran suussa ${haara && haara.vesi_m.toFixed(1)} m`);
// v3: VOITTO24 vaeltaa rinteellä vedenkorkeuden mukaan (Hannu: "Pinta laskee niin kartalla syvemmälle"); tavoite kisasta 24.3.2024
const E = V.PAIKAT.find(p => p.id === 'etela'), v0 = V.vaellus(E.vaeltaa, 0, 0.2), v1 = V.vaellus(E.vaeltaa, 1.6, 0.5), v2 = V.vaellus(E.vaeltaa, 2.1, 0.5);
ok(E.vaeltaa.tavoite === 1.2 && v0.paa === 'matala' && v2.paa === 'syva' && K.etaisyysM(v1.lat, v1.lon, E.lat, E.lon) < 15 && Math.abs(v1.syv - 3.1) < 1e-9,
   `vaeltava paikka: täysi allas matala pää, kisan vedenkorkeudella (alennus 1,6 m) VOITTO24:ssä (${Math.round(K.etaisyysM(v1.lat, v1.lon, E.lat, E.lon))} m), 2,1 m syvä pää`);
const kisa = V.top3({ t: new Date('2027-03-24T10:00:00'), lumi: runsas, jarvi: jarvi(160), saa: saa(new Date('2027-03-24T10:00:00'), -5) });
const ek = kisa.pilkki.find(x => x.id === 'etela');
ok(ek && Math.abs(ek.vesi_m - 1.2) < 0.01 && ek.syyt.includes('kisan aika: VOITTO24 voitti 24.3.2024'),
   `kisaviikonloppuna pinta 1,6 m alhaalla: VOITTO24 pilkin top 3:ssa, vettä ${ek && ek.vesi_m.toFixed(2)} m (P ${ids(kisa.pilkki)})`);
r = aja('2027-02-20T10:00:00', Object.assign({ viimeisin: ['2027-02-16', 70], kausi: [['2027-02-16', 70]] }, Lpohja), 50, -5);
const ev = r.ismete.concat(r.pilkki).find(x => x.id === 'etela');
ok(!ev || ev.syyt[0].startsWith('vaeltava paikka rinteen matalassa'), `helmikuu 0,5 m alennus: eteläallas rinteen matalassa päässä (${ev ? ev.syyt[0] : 'ei top 3:ssa'})`);
// paikat vedessä Hannun C-MAP-ruudukolla ja Romukivet Hannun koordinaatista
const s = fs.readFileSync(__dirname + '/../jarvisyvyys.js', 'utf8'), J = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1));
const P = K.puraJarvi('varpula', J.varpula);
// Sovelluksen 50 m:n ruudukko on karkeampi kuin Lowrancen kartta: paikat tarkistetaan altaan ikkunaan ja syvyysväliin
const ikkuna = p => p.lat > 62.755 && p.lat < 62.852 && p.lon > 23.02 && p.lon < 23.20;
ok(V.PAIKAT.length === 8 && V.PAIKAT.every(p => ikkuna(p) && p.syv >= 2 && p.syv <= 5) && new Set(V.PAIKAT.map(p => p.id)).size === 8 && P.W > 0,
   `kahdeksan paikkaa Varpulan ikkunassa, syvyydet 2–5 m (${V.PAIKAT.map(p => p.id + ' ' + p.syv).join(', ')})`);
const uoma = V.PAIKAT.find(p => p.id === 'uomasyva'), du = K.etaisyysM(uoma.lat, uoma.lon, V.PAIKAT[0].lat, V.PAIKAT[0].lon);
ok(du > 80 && du < 150, `uoman syvänne ${Math.round(du)} m Romukivien reunasta (tarina: noin 100–110 m)`);
const romu = V.PAIKAT.find(p => p.id === 'romu'), rk = [62 + 47 / 60 + 53.16 / 3600, 23 + 8 / 60 + 38.45 / 3600];
ok(K.etaisyysM(romu.lat, romu.lon, rk[0], rk[1]) < 100, `Romukivien reuna ${Math.round(K.etaisyysM(romu.lat, romu.lon, rk[0], rk[1]))} m Hannun Romukivistä`);
// v4 (1.1.2027): jää omasta mittauksesta, muuten päivämääräarvio
const t1 = new Date('2027-01-01T12:00:00+02:00'), ms = s => Date.parse(s + 'T10:00:00+02:00');
const j0 = V.jaaNyt(null, t1), j1 = V.jaaNyt({ t: ms('2026-12-13'), jaa_cm: 14 }, t1), j2 = V.jaaNyt({ t: ms('2026-12-31'), jaa_cm: 17 }, t1), j3 = V.jaaNyt({ t: ms('2026-03-20'), jaa_cm: 55 }, t1);
ok(j0.tapa === 'arvio' && Math.abs(j0.m - 0.30) < 1e-9 && j1.tapa === 'mittauksesta' && Math.abs(j1.m - 0.232) < 0.003 && j2.tapa === 'mitattu' && j2.m === 0.17 && j3.tapa === 'arvio',
   `jää 1.1.: arvio ${j0.m.toFixed(2)} m, mittauksesta 14 cm 13.12. -> ${j1.m.toFixed(2)} m, eilinen 17 cm sellaisenaan, viime talven mittaus ohitetaan`);
const ym = V.top3({ t: t1, lumi: null, jarvi: null, saa: null, mittaus: { t: ms('2026-12-31'), jaa_cm: 17 } }), yi = V.top3({ t: t1, lumi: null, jarvi: null, saa: null });
ok(Math.abs(ym.pilkki.find(x => x.id === 'romu').vesi_m - yi.pilkki.find(x => x.id === 'romu').vesi_m - 0.13) < 1e-9, 'mitattu jää muuttaa veden määrää jään alla');
console.log('VIRHEITÄ:', virheita); process.exit(virheita ? 1 : 0);
