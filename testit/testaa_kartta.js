const K = require(__dirname + '/../kartta.js');
let virheita = 0;
const ok = (e, v) => { console.log((e ? 'OK   ' : 'VIRHE ') + v); if (!e) virheita++; };
const t0 = Date.parse('2026-11-23T08:00:00Z');
const lat0 = 62.9700, lon0 = 21.4900;
const dLat = m => m / 111320, dLon = m => m / (111320 * Math.cos(lat0 * Math.PI / 180));
// 1. lisäys: tarkkuus, minimisiirtymä, syke
let J = [], r;
r = K.jalkiLisaa(J, { t: t0, lat: lat0, lon: lon0, tarkkuus: 50 }, t0); ok(!r.lisatty, 'huono tarkkuus (50 m) hylätään');
r = K.jalkiLisaa(J, { t: t0, lat: lat0, lon: lon0, tarkkuus: 5 }, t0); ok(r.lisatty, 'ensimmäinen piste lisätään'); J = r.jalki;
r = K.jalkiLisaa(J, { t: t0 + 10e3, lat: lat0 + dLat(3), lon: lon0, tarkkuus: 5 }, t0 + 10e3); ok(!r.lisatty, '3 m siirtymä 10 s jälkeen ei lisää');
r = K.jalkiLisaa(J, { t: t0 + 61e3, lat: lat0 + dLat(3), lon: lon0, tarkkuus: 5 }, t0 + 61e3); ok(r.lisatty, 'syke: 61 s jälkeen lisätään paikallaankin'); J = r.jalki;
r = K.jalkiLisaa(J, { t: t0 + 70e3, lat: lat0 + dLat(15), lon: lon0, tarkkuus: 5 }, t0 + 70e3); ok(r.lisatty, '12 m siirtymä lisätään'); J = r.jalki;
r = K.jalkiLisaa(J, { t: t0 + 69e3, lat: lat0 + dLat(40), lon: lon0, tarkkuus: 5 }, t0 + 69e3); ok(!r.lisatty, 'aika taaksepäin hylätään');
// 2. 10 vrk karsinta
const vanha = [[Math.floor((t0 - 11 * 864e5) / 1000), 6297000, 2149000, 5], ...J];
r = K.jalkiLisaa(vanha, null, t0 + 80e3); ok(r.poistettu === 1 && r.jalki.length === J.length, 'yli 10 vrk vanha piste karsitaan');
// 3. pysähdykset: kävely – 10 min paikallaan (heilunta 6 m) – kävely – 2 min (ei) – kävely – katkollinen 30 min (näyttö pois)
function rakennaJalki() {
  const P = []; let t = t0 / 1000, y = 0;
  const lisaa = (ym, xm) => P.push([Math.round(t), Math.round((lat0 + dLat(ym)) * 1e5), Math.round((lon0 + dLon(xm || 0)) * 1e5), 5]);
  for (let i = 0; i < 10; i++) { y += 15; t += 12; lisaa(y); }                 // kävely
  for (let i = 0; i < 10; i++) { t += 60; lisaa(y + (i % 2 ? 6 : -6), (i % 3) * 3); } // 10 min reiällä
  for (let i = 0; i < 10; i++) { y += 15; t += 12; lisaa(y); }
  for (let i = 0; i < 2; i++) { t += 60; lisaa(y); }                             // 2 min
  for (let i = 0; i < 10; i++) { y += 15; t += 12; lisaa(y); }
  t += 1800; lisaa(y + 4);                                                        // 30 min ilman pisteitä, sama kohta
  for (let i = 0; i < 5; i++) { y += 15; t += 12; lisaa(y); }
  return P;
}
const P = rakennaJalki();
const S = K.pysahdykset(P);
ok(S.length === 2, `pysähdyksiä 2 (oli ${S.length}): ${S.map(s => Math.round(s.kestoS / 60) + ' min' + (s.katko ? ' katko' : '')).join(', ')}`);
ok(S[0] && Math.round(S[0].kestoS / 60) >= 9 && !S[0].katko, '1. pysähdys ~10 min, ei katkoa');
ok(S[1] && S[1].katko && S[1].kestoS >= 1800, '2. pysähdys 30 min näyttö pois -> katko');
const S2 = K.pysahdykset(P, { minKestoS: 60 });
ok(S2.length === 3, `1 min rajalla myös 2 min pysähdys (oli ${S2.length})`);
// 4. kirkkaus
ok(Math.abs(K.jalkiAlfa(0) - 1) < 1e-9 && Math.abs(K.jalkiAlfa(10 * 86400) - 0.15) < 1e-9 && K.jalkiAlfa(86400) > 0.8 && K.jalkiAlfa(5 * 86400) < 0.4,
   `kirkkaus: nyt 1, 1 vrk ${K.jalkiAlfa(86400).toFixed(2)}, 5 vrk ${K.jalkiAlfa(5 * 86400).toFixed(2)}, 10 vrk 0,15`);
// 5. osat: katko näytön ollessa pois ja hyppy
const osat = K.jalkiOsat(P);
ok(osat.length === 1, `yhtenäinen jälki, kun aukon yli siirtymä < 50 m (osia ${osat.length})`);
const P2 = P.slice(); P2.push([P2[P2.length - 1][0] + 900, P2[P2.length - 1][1] + 300, P2[P2.length - 1][2], 5]);
P2.push([P2[P2.length - 1][0] + 12, P2[P2.length - 1][1] + 15, P2[P2.length - 1][2], 5]);
ok(K.jalkiOsat(P2).length === 2, '15 min aukko ja 330 m hyppy katkaisee viivan');
// 6. projektio edestakaisin
ok(Math.abs(K.mLat(K.my(62.97)) - 62.97) < 1e-9 && Math.abs(K.mLon(K.mx(21.49)) - 21.49) < 1e-9, 'Mercator edestakaisin');

// 7. väylät (v005): delta-koodaus kuten hae_vaylat.py
const vj = { origo: [62.9, 21.3], kerroin: 100000, luotu: 'x',
  linjat: [{ s: 9, h: 10.5, k: [10000, 5000, 1000, 0, 1000, 0] }],       // 62.95 N, 21.40 -> 21.42 E
  alueet: [{ s: 9, h: null, k: [10000, 5200, 2000, 0] }],
  merkit: [{ p: [62.951, 21.41], k: 'tl', u: 1, n: 'Testi', t: 'Viitta', a: 'KELLUVA', l: 3, s: 'f', v: 'E' }, { p: ['x', 1] }] };
const V = K.puraVaylat(vj);
ok(V && V.linjat.length === 1 && Math.abs(V.linjat[0].ll[0] - 62.95) < 1e-9 && Math.abs(V.linjat[0].ll[5] - 21.42) < 1e-9 && V.merkit.length === 1, 'väylien purku ja virheellisen merkin hylkäys');
const lv = K.lahinVayla([V], 62.951, 21.41, 1500);
ok(lv && Math.abs(lv.m - 110.6) < 2 && lv.syvyys === 9, `lähin väylä ${lv && lv.m.toFixed(1)} m, 9 m`);
ok(K.lahinVayla([V], 63.2, 21.41, 1500) === null, 'kaukana ei väylää');
const ty = K.merkkiTyyli(vj.merkit[0]);
ok(ty.muoto === 'kardinaali' && ty.huippu === 'N' && K.merkkiKuvaus(vj.merkit[0]).startsWith('Pohjoisviitta, kelluva · Testi (nro 1)'), 'pohjoisviitta: tyyli ja kuvaus');
ok(K.merkkiTyyli({ t: 'Linjamerkki', l: 99, s: 's' }).muoto === 'linja' && K.merkkiTyyli({ l: 2 }).huippu === 'oikea', 'linjamerkki ja oikea lateraali');
// 8. syvyyskäyrät janalla
const sy = K.puraSyvyys({ origo: [62.9, 21.3], kerroin: 100000, kayrat: { '3': [[10000, 4000, 0, 2000]], '6': [[20000, 4000, 0, 2000]] } });
const kj = K.kayratJanalla([sy], [62.95, 21.38], [62.95, 21.45]);
ok(kj.length === 1 && kj[0] === 3, `jana ylittää 3 m:n käyrän: ${JSON.stringify(kj)}`);
// 9. pohjan lämmön väri ja kenttä
ok(K.lampoVari(0, 1) === 'rgba(30,90,220,1)' && K.lampoVari(null) === null && K.lampoVari(2.5, 0.5) === 'rgba(105,210,105,0.5)', 'lämpöväri interpoloituu');
const kk = K.kentta([63, 63.1], [21, 21.2], [[0, 10], [0, 10]], [[2, 2], [4, 4]], 63.05, 21.1); ok(Math.abs(kk[0] - 5) < 1e-9 && Math.abs(kk[1] - 3) < 1e-9, 'kenttä kartta.js:ssä');

// 10. järvien syvyysruudukot (jarvisyvyys.js)
global.window = global.window || {}; require(__dirname + '/../jarvisyvyys.js');
const JS = global.window.PILKKI_JARVISYVYYS;
ok(JSON.stringify(K.luokkaRajat([0.75, 2.25, 4.5, 8, 12.5])) === '[0,1.5,3,6,10,15]' && JSON.stringify(K.luokkaRajat([1, 3, 5, 7])) === '[0,2,4,6,8]', 'luokkarajat keskisyvyyksistä');
const LJ = K.puraJarvi('lappajarvi', JS.lappajarvi), HJ = K.puraJarvi('hirvijarvi', JS.hirvijarvi);
let vesi = 0; for (let q = 0; q < LJ.W * LJ.H; q++) vesi += LJ.maski[q];
ok(Math.abs(vesi * 0.0025 - 145.2) < 1.5, `Lappajärven vesiala ${(vesi * 0.0025).toFixed(1)} km² (uistelututka 145,2)`);
// ruudun keskipiste takaisin: valitaan vesiruutu, jonka luokka 3 (6–10 m)
let qq = -1; for (let q = 0; q < LJ.W * LJ.H; q++) if (LJ.maski[q] && LJ.luokka[q] === 3) { qq = q; break; }
const jj = Math.floor(qq / LJ.W), ii = qq % LJ.W, laQ = LJ.pohjoisLat - (jj + 0.5) * LJ.ruutu / 111320, loQ = LJ.lansiLon + (ii + 0.5) * LJ.ruutu / (111320 * Math.cos(laQ * Math.PI / 180));
const kp = K.jarviSyvyys(LJ, laQ, loQ);
ok(kp && kp.luokka === 3 && kp.min === 6 && kp.max === 10, `ruudun keskipiste ${laQ.toFixed(5)}, ${loQ.toFixed(5)} -> ${kp && kp.min}–${kp && kp.max} m`);
ok(K.jarviSyvyys(LJ, JS.lappajarvi.lat, JS.lappajarvi.lon) === null, 'Lappajärven keskipiste on Kärnänsaarella (maa) -> null');
ok(K.jarviSyvyys(LJ, 63.0, 23.0) === null && K.jarviSyvyys(LJ, 63.26, 23.545) === null, 'ruudukon ulkopuolella / maalla null');
// Hirvijärvi ja Varpula C-MAP-kuvasta (24.11.2026): luokat 0–2, 2–4, 4–6 m; anturikorjaus jo C-MAP-kartassa (12.12.2026: ei +0,25 m)
const VJ = K.puraJarvi('varpula', JS.varpula);
const ala = P => { let n = 0; for (let q = 0; q < P.W * P.H; q++) n += P.maski[q]; return n * P.ruutu * P.ruutu / 1e6; };
ok(JSON.stringify(HJ.rajat) === '[0,2,4,6]' && HJ.ruutu === 50 && Math.abs(ala(HJ) - 11.72) < 0.05 && Math.abs(ala(VJ) - 3.14) < 0.05, `Hirvijärvi ${ala(HJ).toFixed(2)} km², Varpula ${ala(VJ).toFixed(2)} km², rajat 0/2/4/6`);
const keski = (P, l) => { for (let q = 0; q < P.W * P.H; q++) if (P.maski[q] && P.luokka[q] === l) { const j = Math.floor(q / P.W), i = q % P.W, la = P.pohjoisLat - (j + 0.5) * P.ruutu / 111320;
  return [la, P.lansiLon + (i + 0.5) * P.ruutu / (111320 * Math.cos(la * Math.PI / 180))]; } };
const hv = K.jarviSyvyys(HJ, ...keski(HJ, 2)), vv = K.jarviSyvyys(VJ, ...keski(VJ, 1));
ok(hv.min === 4 && hv.max === 6 && vv.min === 2 && vv.max === 4 && HJ.anturiM === 0 && VJ.anturiM === 0, `ruudun syvyys kartan arvoin (ei tuplaanturia): Hirvijärvi ${hv.min}–${hv.max}, Varpula ${vv.min}–${vv.max}`);
const vk = keski(VJ, 0), hvk = K.jarviSyvyys(HJ, ...vk);
ok(hvk === null && vk[1] > 23.11, `Varpulan ruutu (${vk[0].toFixed(4)}, ${vk[1].toFixed(4)}) ei ole Hirvijärven ruudukossa`);
// v034 Kyrkösjärvi (Matikkaraketin 25 m ruudut): luokat 1 m välein, vesiala, tunnetut paikat
const KJ = K.puraJarvi('kyrkosjarvi', JS.kyrkosjarvi);
ok(JSON.stringify(KJ.rajat) === '[0,1,2,3,4,5,6]' && KJ.ruutu === 25 && KJ.anturiM === 0 && Math.abs(ala(KJ) - 5.54) < 0.05, `Kyrkösjärvi ${ala(KJ).toFixed(2)} km² (Järviwiki 5,91; kartan ulkopuolelle jää rantaa), rajat ${KJ.rajat.join('/')}`);
const kSyv = K.jarviSyvyys(KJ, 62.735055, 22.815091), kLansi = K.jarviSyvyys(KJ, 62.736637, 22.790905), kMaa = K.jarviSyvyys(KJ, 62.745, 22.83);
ok(kSyv && kSyv.min >= 3 && kLansi && kLansi.max <= 2 && kMaa === null, `itäpenkan syvä vyö ${kSyv && kSyv.min}–${kSyv && kSyv.max} m, matala länsiranta ${kLansi && kLansi.min}–${kLansi && kLansi.max} m, penkereen takana maata`);
let syvin = 0; for (let q = 0; q < LJ.W * LJ.H; q++) if (LJ.maski[q] && LJ.luokka[q] < 13) syvin = Math.max(syvin, LJ.luokka[q]);
ok(LJ.rajat[syvin + 1] >= 35 && LJ.rajat[syvin] <= 38, `Lappajärven syvin luokka ${LJ.rajat[syvin]}–${LJ.rajat[syvin + 1]} m (Järviwiki 38 m)`);
// järvien syvyyskäyrät (v007): hae_syvyys.py-muoto, tasot = luokkarajat, viivat ruudukon sisällä
for (const [k, P, odotus] of [['hirvijarvi', HJ, [2, 4]], ['varpula', VJ, [2, 4]], ['kyrkosjarvi', KJ, [1, 2, 3, 4, 5]], ['lappajarvi', LJ, [1.5, 3, 6, 10, 15, 20, 25, 30, 35]]]) {
  const S = K.puraSyvyys(JS[k].kayrat);
  const tasot = S ? S.tasot.map(t => t.syvyys) : [];
  let ulkona = 0, viivoja = 0, osuu = 0, n = 0;
  for (const t of S ? S.tasot : []) for (const v of t.viivat) {
    viivoja++;
    if (v.la0 < P.latEtela - 0.001 || v.la1 > P.pohjoisLat + 0.001 || v.lo0 < P.lansiLon - 0.002 || v.lo1 > P.lonIta + 0.002) ulkona++;
    // käyrän keskipiste on vedessä (tai ruudun päässä rannasta)
    const i = (v.m.length >> 2) << 1, lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * v.m[i + 1]))) * 180 / Math.PI, lon = v.m[i] * 360 - 180;
    if ((v.la1 - v.la0) * 111320 < 60 && (v.lo1 - v.lo0) * 55000 < 60) continue;   // alle 60 m saarten/kivien ympäryskäyrät: ruudukossa maata
    // C-MAP-käyrät ovat tarkempia kuin 50 m ruudukko (kapeat salmet): vettä 100 m:n säteellä riittää
    n++; let lahella = false;
    for (let dj = -2; dj <= 2 && !lahella; dj++) for (let di = -2; di <= 2 && !lahella; di++) lahella = !!K.jarviSyvyys(P, lat + dj * 0.00045, lon + di * 0.00098);
    if (lahella) osuu++;
  }
  ok(JSON.stringify(tasot) === JSON.stringify(odotus) && ulkona === 0 && osuu / n > 0.97,
    `${k}: käyrät ${tasot.join('/')} m, ${viivoja} viivaa, ulkona ${ulkona}, vedessä ${(100 * osuu / n).toFixed(0)} %`);
}
const syvaKeski = P => { let paras = -1, pq = 0;   // luokan 2 ruutu, jonka 7×7-ympäristössä on eniten luokkaa 2
  for (let q = 0; q < P.W * P.H; q++) { if (!P.maski[q] || P.luokka[q] !== 2) continue; const j = Math.floor(q / P.W), i = q % P.W; let n = 0;
    for (let dj = -3; dj <= 3; dj++) for (let di = -3; di <= 3; di++) { const jj = j + dj, ii = i + di; if (jj >= 0 && ii >= 0 && jj < P.H && ii < P.W && P.maski[jj * P.W + ii] && P.luokka[jj * P.W + ii] === 2) n++; }
    if (n > paras) { paras = n; pq = q; } }
  const j = Math.floor(pq / P.W), i = pq % P.W, la = P.pohjoisLat - (j + 0.5) * P.ruutu / 111320;
  return [la, P.lansiLon + (i + 0.5) * P.ruutu / (111320 * Math.cos(la * Math.PI / 180))]; };
const SH = K.puraSyvyys(JS.hirvijarvi.kayrat), syvaH = syvaKeski(HJ);
ok(K.kayratJanalla([SH], [syvaH[0], syvaH[1] - 0.012], [syvaH[0], syvaH[1] + 0.012]).length >= 1, 'salmityökalu: Hirvijärven syvänteen läpi kulkeva jana ylittää käyrän');
// v014: mittajana (Web Mercator m/px = 40 075 017·cos(lat)/(256·2^z); 63° z14 = 4,34 m/px [L])
const M14 = K.mittajana(63, 14, 110), M12 = K.mittajana(63, 12, 110), M18 = K.mittajana(63, 18, 110);
ok(M14.teksti === '200 m' && Math.abs(M14.px - 200 / 4.3426) < 0.5 && M12.teksti === '1 km' && M18.teksti === '20 m'
   && [M14, M12, M18].every(m => m.px <= 110 && m.px > 40), `mittajana: z14 ${M14.teksti} ${M14.px.toFixed(1)} px, z12 ${M12.teksti}, z18 ${M18.teksti}`);
// v014: seurannassa zoom pitää keskipisteen (oma sijainti) paikallaan, ilman seurantaa ankkuri pysyy sormen alla
const kangas = { getContext: () => ({}), style: {}, addEventListener: () => {}, getBoundingClientRect: () => ({ left: 0, top: 0 }) };
const KS = new K.Kartta(kangas, { lat: 62.97, lon: 21.49, z: 14 }); KS.w = 400; KS.h = 600; KS.piirra = () => {};
KS.seuraa = true; KS.zoomaa(2, 10, 10);
const kesk1 = [KS.lat, KS.lon];
KS.seuraa = false; KS.zoomaa(2, 10, 10);
ok(Math.abs(kesk1[0] - 62.97) < 1e-9 && Math.abs(kesk1[1] - 21.49) < 1e-9 && KS.z === 16 && Math.abs(KS.lat - 62.97) > 1e-5,
   'seurannassa lähennys pitää oman sijainnin keskellä; ilman seurantaa sormen kohta pysyy');
// v014: kuollut alue – 5 m heilunta z16:ssa (~4,6 px) ei siirrä karttaa, 30 m siirtää pisteen keskelle
const KD = new K.Kartta(kangas, { lat: 62.97, lon: 21.49, z: 16 }); KD.w = 400; KD.h = 600; KD.piirra = () => {};
KD.seuraaSijaintia(62.97 + 5 / 111320, 21.49);
const eiSiirtoa = KD.lat === 62.97;
KD.seuraaSijaintia(62.97 + 30 / 111320, 21.49);
ok(eiSiirtoa && Math.abs(KD.lat - (62.97 + 30 / 111320)) < 1e-9, 'seuranta: 5 m GPS-heilunta ei nyi karttaa, 30 m siirtymä keskittää');
console.log('VIRHEITÄ:', virheita); process.exit(virheita ? 1 : 0);
