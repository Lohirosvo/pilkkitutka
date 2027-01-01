// Pilkkitutka v010: retki.js – jään vaatimus massasta (FMI), hyytävyys kulkiessa, paluu ennusteella, lähtöikkuna
const R = require(__dirname + '/../retki.js');
let virheita = 0; const ok = (e, t) => { console.log((e ? 'OK   ' : 'VIRHE ') + t); if (!e) virheita++; };
const near = (a, b, d) => Math.abs(a - b) <= d, V0 = id => R.VALINEET.find(v => v.id === id);
ok(R.vaadittuJaa(100) === 5 && near(R.vaadittuJaa(530), 10.3, 0.05) && near(R.vaadittuJaa(2000), 20, 1e-9) && near(R.vaadittuJaa(3000), 25, 1e-9) && near(R.vaadittuJaa(2500), 22.5, 1e-9) && R.vaadittuJaa(60000) === null,
  `vaadittu jää: 100 kg ${R.vaadittuJaa(100)} cm (SUH 5), 530 kg ${R.vaadittuJaa(530).toFixed(1)} cm, 2 t 20 cm, 3 t 25 cm (FMI-taulukko)`);
// v013 (1.1.2027): kelkka ja mönkijä vähintään 15 cm (Kotitapaturma.fi / SUH), raskaampi massa taulukosta, jalan ja pyörällä ennallaan
ok(R.VALINEET.filter(v => v.moottori).every(v => R.vaadittuJaaValineelle(v, v.massa) === 15) && R.vaadittuJaaValineelle(V0('monkija'), 2500) === 22.5
   && near(R.vaadittuJaaValineelle(V0('pyora'), 170), 5.83, 0.01) && R.arvioi(V0('kelkka_kevyt'), { km: 2, jaaCm: 14, lumi: 3, sohjo: 0, lahtoMs: 0, tunnit: 1 }).jaaTila === 'ei',
  'moottorivälineet vähintään 15 cm; 14 cm -> ohje ei täyty; sähköpyörä 5,8 cm ennallaan');
ok(R.tehollinenJaa(20, 10) === 25, 'tehollinen = teräsjää + ½ tummaa kohvajäätä');
ok(near(R.hyytavyys(-15, 10), -26.9, 0.3) && R.hyytavyys(-15, 1) === -15 && R.hyytavyys(12, 10) === 12, `purevuus −15 °C, 10 m/s: ${R.hyytavyys(-15, 10).toFixed(1)} °C (Yle/FMI: "lähes −30")`);
ok(near(R.kulkuTuuli(0, 0, 0, 36), 15, 1e-9) && near(R.kulkuTuuli(6, 0, 0, 36), 21, 1e-9) && near(R.kulkuTuuli(6, 0, 180, 36), 9, 1e-9),
  'kulkijan tuuli: tyyni 36 km/h -> 15 m/s (10 m vastaava), vastatuuli 6 m/s -> 21, myötätuuli -> 9');
ok(R.hyyTaso(-24) === 0 && R.hyyTaso(-25) === 1 && R.hyyTaso(-36) === 2 && R.hyyTaso(-41) === 3, 'FMI:n tasot −25 / −35 / −40');
ok(near(R.suunta({ lat: 62, lon: 21 }, { lat: 62.1, lon: 21 }), 0, 1e-6) && near(R.suunta({ lat: 62, lon: 21 }, { lat: 62, lon: 21.1 }), 90, 0.1), 'suuntakulma');
// synteettinen ennuste: 24.11. klo 8–19 UTC, −12 °C, tuuli 6 m/s etelästä, lumisadetta klo 12–14 2 mm/h, klo 16 lähtien +1 °C ja vesisadetta
const t0 = Date.UTC(2026, 10, 25, 6), ajat = [], T = [], ws = [], wg = [], wd = [], sade = [];
for (let h = 0; h < 30; h++) { const t = t0 + h * 3600e3; ajat.push(new Date(t).toISOString()); const uh = new Date(t).getUTCHours();
  T.push(uh >= 16 && h < 24 ? 1 : -12); ws.push(6); wg.push(uh >= 16 && h < 24 ? 16 : 9); wd.push(180); sade.push(uh >= 12 && uh < 14 ? 2 : uh >= 16 && h < 24 ? 1.5 : 0); }
const S = { ajat, T, ws, wg, wd, sade };
const V = id => R.VALINEET.find(v => v.id === id);
const pohja = { km: 6, suunta: 0, jaaCm: 22, lumi: 5, sohjo: 0, kohvaRaja: 18, kuorma: 'keski', laji: 'ahven', syvyys: 5, saa: S, tunnit: 6,
  aurinko: (a, b) => [{ alku: Date.UTC(2026, 10, 25, 13, 30), loppu: Date.UTC(2026, 10, 26, 5, 30) }].filter(p => p.loppu > a && p.alku < b),
  auto: { km: 140, kulutus: 6.0, hinta: 1.75, karry: 'kuomu' }, bensa: 1.85 };
const aamu = R.arvioi(V('monkija'), Object.assign({}, pohja, { lahtoMs: Date.UTC(2026, 10, 25, 7) }));
ok(aamu.jaaTila === 'täyttyy' && aamu.vaad === 15 && near(aamu.vaadHalkeama, 21.2, 0.1), `mönkijä 530 kg: vaatii ${aamu.vaad.toFixed(1)} cm, halkeamalla ${aamu.vaadHalkeama.toFixed(1)} cm; 22 cm -> ${aamu.jaaTila}`);
ok(near(aamu.sade.lumiCm, 4, 1e-9) && aamu.lumiPaluu === 9 && aamu.paluuMin > aamu.menoMin && aamu.huom.some(h => /4 cm uutta lunta/.test(h.teksti)),
  `pyynnin aikana 4 cm uutta lunta: paluu ${aamu.paluuMin.toFixed(0)} min vs meno ${aamu.menoMin.toFixed(0)} min`);
ok(aamu.hyyMeno > aamu.hyyPaluu + 2,
  `tuuli etelästä: meno pohjoiseen myötätuuleen ${aamu.hyyMeno.toFixed(0)} °C, paluu etelään vastatuuleen ${aamu.hyyPaluu.toFixed(0)} °C`);
const lyhyt = R.arvioi(V('monkija'), Object.assign({}, pohja, { tunnit: 4, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
ok(!lyhyt.pimeaPaluu && aamu.pimeaPaluu, `4 h: paluu valoisalla (${new Date(lyhyt.paluuLoppu).toISOString().slice(11, 16)} UTC), 6 h: pimeässä`);
const ilta = R.arvioi(V('monkija'), Object.assign({}, pohja, { lahtoMs: Date.UTC(2026, 10, 25, 11) }));
ok(ilta.pimeaPaluu && ilta.huom.some(h => /vesi- tai räntäsadetta/.test(h.teksti)) && ilta.huom.some(h => /paluu pimeässä/.test(h.teksti)) && ilta.puuska >= 15 && ilta.haitta >= 2,
  `myöhäinen lähtö: paluu pimeässä, vesisade ${ilta.sade.vesiMm} mm, puuskat ${ilta.puuska} m/s, haitta ${ilta.haitta}`);
const kohva = R.arvioi(V('jalka'), Object.assign({}, pohja, { lumi: 15, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
ok(kohva.huom.some(h => /kohvaraja/.test(h.teksti)), 'uusi lumi ylittää kohvarajan: varoitus (15 + 4 > 18)');
const ohut = R.arvioi(V('kelkka_iso'), Object.assign({}, pohja, { jaaCm: 9, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
const niukka = R.arvioi(V('monkija'), Object.assign({}, pohja, { jaaCm: 16, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
ok(ohut.jaaTila === 'ei' && niukka.jaaTila === 'niukka' && R.arvioi(V('jalka'), Object.assign({}, pohja, { jaaCm: null, lahtoMs: t0 })).jaaTila === 'tuntematon', 'jää: ei / niukka / tuntematon');
const potk = R.arvioi(V('potkuri'), Object.assign({}, pohja, { lumi: 12, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
ok(!potk.huom.some(h => /menossa/.test(h.teksti)) && /paluulla uppoaa lumeen/.test(potk.huom.map(h => h.teksti).join()), 'potkukelkka: menee 12 cm lumessa, paluulla 16 cm -> uppoaa');
const kaikki = R.jarjesta(R.VALINEET.map(v => R.arvioi(v, Object.assign({}, pohja, { lahtoMs: Date.UTC(2026, 10, 25, 7) }))));
ok(R.kelpaa(kaikki[0]) && !kaikki.slice(0, kaikki.findIndex(r => !R.kelpaa(r)) === -1 ? kaikki.length : kaikki.findIndex(r => !R.kelpaa(r))).some(r => !R.kelpaa(r))
   && kaikki[0].menoMin + kaikki[0].paluuMin <= Math.min(...kaikki.filter(R.kelpaa).map(r => r.menoMin + r.paluuMin)) + 1e-9,
  `järjestys: ${kaikki.map(r => r.v.id + (R.kelpaa(r) ? '' : '×')).join(', ')}`);
ok(aamu.pys >= 50 && aamu.pys % 50 === 0 && R.arvioi(V('jalka'), Object.assign({}, pohja, { lahtoMs: t0 })).pys === 0, `pysäköinti mönkijällä ${aamu.pys} m (kokemussääntö), kävellen 0`);
ok(aamu.kulut && near(aamu.kulut.karry, 140 / 100 * 6 * 1.75 * 0.35, 0.01), `kulut: kärryn lisä ${aamu.kulut.karry.toFixed(2)} €, jäällä ${aamu.kulut.jaalla.toFixed(2)} €`);
const ik = R.lahtoikkuna(V('monkija'), pohja, Date.UTC(2026, 10, 25, 6), Date.UTC(2026, 10, 26, 10));
ok(ik.length === 29 && ik[0].haitta != null && ik[ik.length - 1].haitta === null && ik.some(x => x.haitta === 0 || x.haitta === 1) && ik.some(x => x.haitta >= 2),
  `lähtöikkuna ${ik.length} tuntia: ${ik.map(x => x.haitta == null ? '·' : x.haitta).join('')}`);
const tuntematon = R.arvioi(V('monkija'), Object.assign({}, pohja, { suunta: null, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
ok(tuntematon.hyyMeno <= aamu.hyyPaluu + 0.01 && tuntematon.hyyPaluu <= aamu.hyyPaluu + 0.5, `suunta tuntematon: pahin tapaus vastatuuleen molempiin (${tuntematon.hyyMeno.toFixed(0)} / ${tuntematon.hyyPaluu.toFixed(0)} °C)`);
ok(JSON.stringify(R.OLETUS_KAYTOSSA) === '["jalka","potkuri","pyora"]' && V('jalka').kap === 2 && V('pyora').kap === 2 && /ahkio/.test(V('pyora').nimi), 'Hannun välineet oletuksena: nastakengät + ahkio, potkuri, sähköpyörä + ahkio');
const ilmanKarrya = R.arvioi(V('pyora'), Object.assign({}, pohja, { auto: { km: 140, kulutus: 6, hinta: 1.75 }, lahtoMs: t0 }));
ok(ilmanKarrya.kulut.karry === 0 && aamu.kulut.karry > 5, 'kuomukärry vain, kun valittu');
// reitti ja Petolahden vaara-alueet
global.window = {}; require(__dirname + '/../vaarat.js'); const VA = window.PILKKI_VAARAT;
const bock = VA.lahtopaikat.find(l => /Bockör/.test(l.nimi)), paa = VA.alueet[0];
const lapi = R.reittiVaarat(bock, { lat: 62.905, lon: 21.355 }, VA.alueet, [], []);
ok(lapi.length && lapi[0].d === 0 && /päävirtaus/.test(lapi[0].nimi), `Bockör -> länsi: reitti kulkee päävirtauksen läpi (${lapi.map(x => x.nimi + ' ' + Math.round(x.d)).join('; ')})`);
const etela = R.reittiVaarat(bock, { lat: 62.885, lon: 21.40 }, VA.alueet, [], []);
ok(!etela.some(x => /päävirtaus/.test(x.nimi)), `Bockör -> etelä: ei päävirtausta (${etela.map(x => x.nimi + ' ' + Math.round(x.d) + ' m').join('; ') || 'ei mitään'})`);
const sis = R.reittiVaarat({ lat: paa.keski[0], lon: paa.keski[1] }, { lat: 62.86, lon: 21.30 }, VA.alueet, [], []);
ok(sis[0].alussa === true, 'lähtöpiste vaara-alueen sisällä tunnistetaan');
const om = R.reittiVaarat({ lat: 62.95, lon: 21.30 }, { lat: 62.95, lon: 21.32 }, [], [{ lat: 62.9505, lon: 21.31, nimi: 'Oma railo' }], [{ a: [62.949, 21.305], b: [62.951, 21.305], nimi: 'Kapea salmi' }]);
ok(om.length === 2 && om.some(x => x.laji === 'piste' && x.d === 0) && om.some(x => x.laji === 'salmi'), 'oma vaarapiste (100 m) ja mitatun salmen ylitys');
// v5 Kyrkösjärvi: reitti Kurkun yli ja Puutosenlahdelle osuu virta-alueeseen, Rengonselän poikki länteen ei
const kV = VA.alueet.filter(a => a.alue === 'kyrkosjarvi'), yliK = R.reittiVaarat({ lat: 62.7517, lon: 22.806 }, { lat: 62.7517, lon: 22.8135 }, VA.alueet, [], []), lansiK = R.reittiVaarat({ lat: 62.7415, lon: 22.786 }, { lat: 62.735, lon: 22.800 }, VA.alueet, [], []);
ok(kV.length === 4 && kV.every(a => VA.lahteet[a.lahde] && a.reuna.length > 8) && yliK.some(x => x.d === 0 && /Kurkku/.test(x.nimi)) && !lansiK.length, `Kyrkösjärvi: ${kV.length} virta-aluetta, Kurkun ylitys osuu (${yliK.map(x => x.nimi).join('; ')}), länsipuoli vapaa`);
ok(VA.alueet.length === 59 && VA.alueet.filter(a => a.lahde === 'malax').length === 4 && VA.alueet.filter(a => a.lahde === 'aminne').length === 29 && VA.alueet.filter(a => a.lahde === 'hannu').length === 2 && VA.lahtopaikat.length === 4 && VA.ilmanSijaintia.length === 19 && VA.ilmanSijaintia.every(x => !x.keski && !x.reuna), 'vaarat.js v6: 20 + 29 + 4 (Malax) + 2 (Hannu) + 4 (Kyrkösjärvi) kohdistettua aluetta, 4 lähtöpaikkaa, 19 ilman sijaintia');
// v6 Malskärshålet koko pituudeltaan: Sillgrundin ja Algrundetin välin ylitys osuu (v5:ssä alue loppui noin kilometrin luoteeseen)
const yliM = R.reittiVaarat({ lat: 62.9990, lon: 21.3170 }, { lat: 63.0035, lon: 21.3270 }, VA.alueet, [], []);
ok(yliM.some(x => x.d === 0 && /Malskärshålet/.test(x.nimi)), `Sillgrund -> Algrundet: reitti osuu Malskärshåletiin (${yliM.map(x => x.nimi + ' ' + Math.round(x.d) + ' m').join('; ') || 'ei mitään'})`);
// Åminne: Hannun kolme GPS-pistettä osuvat alueiden lähelle (luiska on sataman vaara-alueen reunalla)
const dms = (d, m, x) => d + m / 60 + x / 3600, luiska = { lat: dms(62, 58, 28.50), lon: dms(21, 29, 5.22) };
const sat = VA.alueet.find(a => a.nimi === 'Åminnen sataman edusta');
const dSat = R.reittiVaarat(luiska, { lat: luiska.lat + 1e-6, lon: luiska.lon }, [sat], [], [], 1000)[0];
ok(sat && dSat && dSat.d < 150, `Åminnen luiska ${dSat ? Math.round(dSat.d) : '?'} m sataman edustan vaara-alueesta`);
const hog = { lat: dms(62, 58, 57.59), lon: dms(21, 23, 39.20) }, med = { lat: dms(62, 57, 48.78), lon: dms(21, 21, 57.91) };
const lHog = R.reittiVaarat(hog, { lat: hog.lat, lon: hog.lon + 1e-6 }, VA.alueet.filter(a => a.lahde === 'aminne'), [], [], 500), lMed = R.reittiVaarat(med, { lat: med.lat, lon: med.lon + 1e-6 }, VA.alueet.filter(a => a.lahde === 'aminne'), [], [], 500);
ok(lHog.length && lHog[0].d < 120 && lMed.length && lMed[0].d < 120, `Högskäretin kärki ${Math.round(lHog[0].d)} m ja Medalskäretin kärki ${Math.round(lMed[0].d)} m lähimmästä alueesta (kartassa kärjissä on virta-alueet)`);
// v012 (Hannu 29.11.2026): eteneminen 30 / 60 min saapumisesta = purku vähennetty + matkaMin:n käänteisarvo
for (const id of ['jalka', 'pyora', 'monkija']) {
  const r = R.arvioi(V(id), Object.assign({}, pohja, { lahtoMs: Date.UTC(2026, 10, 25, 7) })), v = V(id);
  const t60 = v.purku + R.matkaMin(v, r.etenema60, r.nMeno, r.pys), t30 = v.purku + R.matkaMin(v, r.etenema30, r.nMeno, r.pys);
  ok(r.etenema30 > 0 && r.etenema60 > r.etenema30 && near(t60, 60, 0.1) && near(t30, 30, 0.1),
    `${id}: 30 min ${r.etenema30.toFixed(2)} km, 60 min ${r.etenema60.toFixed(2)} km; takaisin laskettuna ${t30.toFixed(1)} / ${t60.toFixed(1)} min (purku ${v.purku})`);
  const r2 = R.arvioi(V(id), Object.assign({}, pohja, { km: r.etenema60, lahtoMs: Date.UTC(2026, 10, 25, 7) }));
  ok(near(r2.menoMin, 60, 0.2), `${id}: menomatka ${r.etenema60.toFixed(2)} km kestää ${r2.menoMin.toFixed(1)} min = 60 min`);
}
{ const v = V('monkija'), s = 30, pys = 150, ilman = (60 - v.purku - pys / 1000 / 3.8 * 60) / 60 * s + pys / 1000;
  ok(R.etenema(v, 60, s, pys) < ilman - 0.05, `mönkijä: rannan 20 km/h -vyöhyke lyhentää 60 min etenemää (${R.etenema(v, 60, s, pys).toFixed(2)} < ${ilman.toFixed(2)} km)`);
  ok(R.etenema(v, 10, s, pys) === 0, 'purkua lyhyempi aika -> 0 km'); }
console.log('VIRHEITÄ: ' + virheita); process.exit(virheita ? 1 : 0);
