/* Pilkkitutka – varpula.js v4 (1.1.2027): jää omasta mittauksesta (mitattu + päivämääräkäyrän kasvu mittauksen jälkeen [O]),
 *   päivämääräarvio vain, jos tämän talven mittausta ei ole. 13.12.2026 arvio oli 21 cm, Hannu mittasi 10–14 cm.
 * v3 (12.12.2026): Varpulan tekojärven top 3 -arvaus ismeteelle ja pilkille erikseen.
 * v3 (Hannu 12.12.2026: "Voitto24 oli kisan paras paikka eli voittopaikka. Se vaeltaa veden korkeuden mukaan siinä
 *   alueella." "Tarkka reikä." "Pinta laskee niin kartalla syvemmälle." Kisa "24. maaliskuuta 2024 ja on samaan aikaan joka
 *   vuosi viikonloppuna"): eteläaltaan paikka vaeltaa rinteellä niin, että jään alla on aina sama vesi kuin voittoreiässä
 *   kisapäivänä. [T SYKE Vedenkorkeus, Paikka 2707 Varpulan tekojärvi] syksyn 2023 huippu 9189 cm (1.10.2023), 24.3.2024
 *   9029 cm -> alennus 1,60 m; jää arviona 0,5 m -> tavoite = 3,1 + 0,2 − 1,60 − 0,5 = 1,2 m [L].
 * v2 (Hannu 12.12.2026 illalla, Lowrance-kuvat "Varpulan Tekojärvi" -kartasta: "Mennään näillä. Vain viimmeinen
 *   'erityisen hyvä'"): Romukivet, uoman syvänne, penkka, haaran suu ja luoteissyvänne siirretty kuvien kursoreihin
 *   ja kalapisteiden ryppääseen [L kuvan ruudukosta ±5–15 m]; uudet ehdokkaat kumpare 1022 ja eteläaltaan rinne
 *   (VOITTO24, SUV24, 1025; kausi oletettu [O]); syvyydet Lowrancen kartasta. Luoteissyvänne = erityisen hyvä loppukaudella.
 * Hannu 12.12.2026: "Sijoita 3 top pistettä ismete ja pilkki arvausta kartalle pilkkitutkaan varpulan tekoaltaalla.
 *   Ne pitää päivittyä aina kauden mukaan. Jopa sään ja lumen määrän mukaan." Valinnat: paikat julkiseen koodiin,
 *   3 ismete + 3 pilkki erikseen, sää- ja lumitekijät Clauden harkinnalla ("Luotan claudeen").
 * Pohja: "Ison ahvenen ismetekalastus Varpulassa" (7.12.2026, viisi patterin paikkaa) ja "Ahvenen talvi Varpulassa"
 *   (6.12.2026). Paikat ovat arvioita; vain luoteissyvänne perustuu Hannun omiin saaliisiin (yksi piste ryppään kohdalla,
 *   ei yksittäisiä saalispisteitä).
 * Mitä järjestykseen vaikuttaa (Clauden valinta, perusteet tarinasta):
 *   1. kausi: paikkojen kausi-ikkunat ismetesuunnitelmasta; pilkille oma, liikkuvampi ikkuna ja uoman syvänne alkutalveen
 *   2. vettä jään alla nyt: kartan syvyys − toteutunut alennus (SYKE asema, syksyn huipusta) − jään paksuus päivämäärästä [O]
 *   3. happi: helmikuusta pohjan syvät kohdat heikkenevät, runsaslumisena talvena enemmän (Vesla: 22.3. jälkeen alle 4 mg/l)
 *   4. lumi: Kyrönjoen lumen vesiarvo -> kevään huippu-arvio -> runsasluminen (yli 85 mm) / tavallinen / vähäluminen
 *      (alle 50 mm); runsaslumisena keväänä luoteissyvänne nousee, vähälumisena laskee
 *   5. sää: suojasää (ennusteessa vähintään 12 h yli 0,5 °C seuraavan 48 h aikana) maaliskuusta alkaen nostaa haaran suuta
 * Painot ovat järjestystä varten, eivät todennäköisyyksiä; käyttäjälle näytetään järjestys ja perustelut, ei pisteitä.
 * Sovellus ei koskaan sano, että jää on turvallinen.
 */
(function (root) {
  'use strict';
  // Kartan syvyys (m) täydellä altaalla C-MAP-kartantekokorkeudesta 91,60 m [O: ruudukon luokasta].
  // kausi: [alku, huippu alkaa, huippu loppuu, loppu] KK-PP; hapekas: kärsiikö paikka pohjan happikadosta.
  const PAIKAT = [
    { id: 'romu', nimi: 'Romukivien uomanpuoleinen reuna', lat: 62.797483, lon: 23.143700, syv: 3.0, happi: 0.1,
      rakenne: 'Romukivien luotojen ja vanhan uoman välinen reuna; syksyn syönnösalueen ja talvehtimisuoman kynnys.',
      ismete: { kausi: ['11-15', '12-10', '01-20', '02-15'], ohje: 'Rivi matalikon reunalle ja toinen uoman puolelle, syötit 10/30/50 cm pohjasta.' },
      pilkki: { kausi: ['11-15', '12-05', '02-01', '02-20'], ohje: 'Kairaa linja matalikolta uomaan päin, kokeile pohjan tuntumasta 50 cm ylös.' } },
    { id: 'uomasyva', nimi: 'Vanhan uoman syvänne Romukivien länsipuolella', lat: 62.797483, lon: 23.141583, syv: 4.8, happi: 0.7,
      rakenne: 'Kiviluoman vanhan uoman 4,5–5 m:n syvänne noin 100 m Romukivistä; parvet talvehtivat uomassa vesien jäähdyttyä.',
      ismete: { kausi: ['11-15', '12-01', '01-05', '01-31'], kerroin: 0.8, ohje: 'Alkutalvella uoman pohjalle, syötti 10–30 cm pohjasta.' },
      pilkki: { kausi: ['11-15', '12-01', '01-15', '02-05'], ohje: 'Pohjan tuntumasta, luotaimella parvet näkyvät uomassa.' } },
    { id: 'penkka', nimi: 'Keskiosan vanhan uoman penkka', lat: 62.801833, lon: 23.129250, syv: 3.6, happi: 0.3,
      rakenne: 'Penkan päällinen 3,5–3,8 m, uoma vieressä 4,5–5 m; hapen vähetessä ahvenet nousevat penkkaa pitkin.',
      ismete: { kausi: ['12-20', '01-10', '02-20', '03-10'], ohje: 'Kaksi riviä penkan suuntaisesti: päälle ja juurelle.' },
      pilkki: { kausi: ['12-15', '01-05', '02-25', '03-15'], ohje: 'Liiku penkkaa pitkin; ahvenet harvoin yli 50 cm irti pohjasta.' } },
    { id: 'kumpu', nimi: 'Uoman koillisreunan kumpare (1022)', lat: 62.802367, lon: 23.131033, syv: 4.0, happi: 0.2,
      rakenne: 'Matala kumpare (noin 3,8 m) uoman koillispuolella; Hannun ismete- tai pilkkipaikka 1022.',
      ismete: { kausi: ['12-20', '01-10', '02-20', '03-10'], ohje: 'Rivi kumpareen reunalta uomaan päin.' },
      pilkki: { kausi: ['12-15', '01-05', '02-25', '03-15'], ohje: 'Kiertele kumpareen reuna; pohjan tuntuma.' } },
    { id: 'salmi', nimi: 'Romukivien ja Roomion välinen salmi', lat: 62.79683, lon: 23.14552, syv: 3.3, happi: 0.1,
      rakenne: 'Kapeikko ohjaa uoman virtausta ja kalojen liikettä kohti kaakkoishaaraa.',
      ismete: { kausi: ['01-25', '02-10', '03-15', '03-31'], ohje: 'Rivi salmen poikki, matalassa syötit 10–30 cm pohjasta.' },
      pilkki: { kausi: ['01-20', '02-05', '03-20', '04-05'], ohje: 'Kapeikon läpikulkijat: kairaa salmen keskeltä reunoille.' } },
    { id: 'etela', nimi: 'Eteläaltaan rinne (VOITTO24)', lat: 62.794967, lon: 23.143033, syv: 3.1, happi: 0,
      rakenne: 'Kisan 2024 voittoreikä VOITTO24. Paikka vaeltaa rinteellä vedenkorkeuden mukaan: pinnan laskiessa kartalla syvemmälle.',
      // rinne matalasta syvään [lat, lon, kartan syvyys m] Hannun Lowrance-kuvasta [L ±10–15 m]: 2,2 m, SUV24, VOITTO24, 3,5 m
      vaeltaa: { tavoite: 1.2, kisa: ['03-15', '03-31'], rinne: [[62.794450, 23.145367, 2.2], [62.794300, 23.143717, 2.5], [62.794967, 23.143033, 3.1], [62.795383, 23.143417, 3.5]] },
      ismete: { kausi: ['01-15', '02-20', '04-05', '04-20'], ohje: 'Rivi rinteen suuntaisesti, syötit 10–30 cm pohjasta.' },
      pilkki: { kausi: ['01-15', '02-20', '04-05', '04-20'], ohje: 'Rinne ylös ja alas tavoitesyvyyden ympärillä; kevyt pilkki.' } },
    { id: 'haara', nimi: 'Kaakkoishaaran suu', lat: 62.797350, lon: 23.151550, syv: 2.8, happi: 0, matala: true,
      rakenne: 'Kiviluoman kylmä, hapekas tulovesi leviää jään alle; runsaslumisena keväänä kalat pysähtyvät suulle.',
      varoitus: 'Älä mene haaran perälle: Kiviluoman virta heikentää jäätä.',
      ismete: { kausi: ['02-25', '03-10', '04-20', '04-30'], ohje: 'Syötti 30 cm pohjasta on matalassa samalla lähellä jäätä. Liiku hiljaa.' },
      pilkki: { kausi: ['02-25', '03-10', '04-20', '04-30'], ohje: 'Matala vesi: hiljaa, kevyt pilkki lähellä jään alapintaa ja pohjaa.' } },
    { id: 'luode', nimi: 'Luoteissyvänteen reuna', lat: 62.804850, lon: 23.131617, syv: 3.6, happi: 0.15, lumi: true, erityinen: true,
      rakenne: '4 m:n syvänteen reuna pienten kumpareiden vieressä; Hannun omien saaliiden rypäs, erityisen hyvä loppukaudella.',
      varoitus: 'Padon edustalla jää on heikkoa juoksutuksen takia – pysy etäällä padosta.',
      ismete: { kausi: ['02-15', '03-01', '04-20', '04-30'], ohje: 'Rivit syvänteen reunalle kumpareiden väliin, syötit 10/30/50 cm pohjasta.' },
      pilkki: { kausi: ['02-01', '03-01', '04-15', '04-30'], ohje: 'Kumpareiden reunat ja syvänteen rinne; pohjan tuntuma.' } },
  ];
  const POHJA = 0.08;             // kauden ulkopuolinenkin paikka pysyy listalla järjestyksen perässä
  const SYKSY_YLI_KARTAN = 0.2;   // [O] syksyn täysi allas (1.12.2026 91,80 m) noin 0,2 m kartantekokorkeuden 91,60 m yllä
  const RUNSAS_MM = 85, VAHA_MM = 50, ALENNUS_CM_PER_MM = 1.4;   // tarina: r = 0,76, 1,4 cm / mm (laskettu)

  /** Päivä talvikaudessa (1.8. = 0), jotta joulukuu < tammikuu. */
  function kausiPaiva(kkpp) {
    const [k, p] = kkpp.split('-').map(Number), alku = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    const vp = alku[k - 1] + p;               // vuoden päivä ilman karkauspäivää
    return (vp - 213 + 365) % 365;            // 1.8. = vuoden päivä 213
  }
  const pvmFi = kp => { const [k, p] = kp.split('-').map(Number); return `${p}.${k}.`; };
  const kkpp = t => `${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`;
  /** Trapetsi 0…1 kausi-ikkunasta. */
  function kausiPaino(kausi, d) {
    const [a, b, c, e] = kausi.map(kausiPaiva);
    if (d <= a || d >= e) return 0;
    if (d >= b && d <= c) return 1;
    return d < b ? (d - a) / (b - a) : (e - d) / (e - c);
  }
  /** Jään paksuus (m) päivämäärästä [O]: 1.12. 0,15 → 1.1. 0,30 → 1.2. 0,40 → 1.3. 0,50 (tarina: maaliskuussa noin 0,5 m). */
  function jaaArvio(d) {
    const P = [[kausiPaiva('12-01'), 0.15], [kausiPaiva('01-01'), 0.30], [kausiPaiva('02-01'), 0.40], [kausiPaiva('03-01'), 0.50]];
    if (d <= P[0][0]) return 0.15;
    for (let i = 1; i < P.length; i++) if (d <= P[i][0]) return P[i - 1][1] + (P[i][1] - P[i - 1][1]) * (d - P[i - 1][0]) / (P[i][0] - P[i - 1][0]);
    return 0.5;
  }
  /** Jään paksuus nyt: oma mittaus { t (ms), jaa_cm } samalta talvelta + käyrän kasvu sen jälkeen, muuten päivämääräarvio.
   *  -> { m, tapa: 'mitattu' (enintään 3 vrk vanha) | 'mittauksesta' | 'arvio', t, cm } */
  function jaaNyt(mittaus, t) {
    const d = kausiPaiva(kkpp(t)), arvio = jaaArvio(d);
    if (!mittaus || !(mittaus.jaa_cm >= 0) || !(mittaus.t <= t.getTime())) return { m: arvio, tapa: 'arvio' };
    const vrk = (t.getTime() - mittaus.t) / 864e5, dm = kausiPaiva(kkpp(new Date(mittaus.t)));
    if (vrk > 200 || dm > d) return { m: arvio, tapa: 'arvio' };   // edellisen talven mittaus
    const pohja = { t: mittaus.t, cm: mittaus.jaa_cm };
    if (vrk <= 3) return Object.assign({ m: mittaus.jaa_cm / 100, tapa: 'mitattu' }, pohja);
    return Object.assign({ m: mittaus.jaa_cm / 100 + Math.max(0, arvio - jaaArvio(dm)), tapa: 'mittauksesta' }, pohja);
  }
  /** Toteutunut alennus (m): syksyn huippu (1.10.–15.12.) − viimeisin. paivat = [[pvm, cm], …]. */
  function alennus(paivat, t) {
    if (!paivat || !paivat.length) return null;
    const v = paivat[paivat.length - 1], vuosi = t.getMonth() >= 7 ? t.getFullYear() : t.getFullYear() - 1;
    const syksy = paivat.filter(([d]) => d >= `${vuosi}-10-01` && d <= `${vuosi}-12-15`).map(x => x[1]);
    if (!syksy.length) return null;
    return { m: Math.max(0, (Math.max(...syksy) - v[1]) / 100), pvm: v[0] };
  }
  /** Lumi: viimeisin vesiarvo ja kevään huipun arvio -> luokka. L = pilkki.json "lumi". */
  function lumiTila(L, t) {
    if (!L || !L.viimeisin) return { luokka: 'tuntematon', teksti: 'Lumitieto puuttuu.' };
    const [pvm, mm] = L.viimeisin, md = pvm.slice(5), nyt = kkpp(t);
    const kevat = (L.kausi || []).filter(([d]) => d.slice(5) >= '02-01' && d.slice(5) <= '04-01').map(x => x[1]);
    let ennuste, peruste, varma = true;
    if (nyt >= '02-01' && nyt <= '05-31') { ennuste = Math.max(mm, ...kevat, 0); peruste = 'kevään lumi tähän mennessä'; }
    else {
      const h = L.pv && L.pv[md];
      if (h && h[1] >= 10 && L.kevatmax) {
        ennuste = mm / h[1] * L.kevatmax.med;
        peruste = `${Math.round(mm)} mm on ${Math.round(100 * mm / h[1])} % tavanomaisesta tähän aikaan`;
      } else if (L.kevatmax) { ennuste = L.kevatmax.med; peruste = 'alkutalvesta ei voi vielä päätellä – oletetaan tavallinen talvi'; varma = false; }
      else return { luokka: 'tuntematon', mm, pvm, teksti: 'Lumen vertailutieto puuttuu.' };
    }
    const luokka = !varma ? 'tavallinen' : ennuste >= RUNSAS_MM ? 'runsas' : ennuste <= VAHA_MM ? 'vaha' : 'tavallinen';
    const alennusArvio = Math.max(0.25, Math.min(2.0, ennuste * ALENNUS_CM_PER_MM / 100));
    const nimi = { runsas: 'runsasluminen', vaha: 'vähäluminen', tavallinen: 'tavallinen' }[luokka];
    return { luokka, mm, pvm, ennuste, varma, alennusArvio,
      teksti: `Lunta ${String(mm).replace('.', ',')} mm (Kyrönjoki, ${pvm.slice(8, 10).replace(/^0/, '')}.${pvm.slice(5, 7).replace(/^0/, '')}.): ${peruste}. ` +
        `Kevään arvio ${varma ? '' : 'epävarma, '}${nimi} talvi, alennus noin ${alennusArvio.toFixed(1).replace('.', ',')} m.` };
  }
  /** Suojasää ennusteesta: vähintään 12 h yli 0,5 °C seuraavan 48 h aikana. S = pilkki.json saa-rivi (ajat, T). */
  function suojasaa(S, t) {
    if (!S || !S.ajat || !S.T) return null;
    const t0 = t.getTime(), t1 = t0 + 48 * 3600e3;
    let h = 0, n = 0;
    S.ajat.forEach((a, i) => { const ms = Date.parse(a); if (ms >= t0 && ms <= t1 && S.T[i] != null) { n++; if (S.T[i] > 0.5) h++; } });
    return n ? { tunteja: h, suoja: h >= 12 } : null;
  }

  /** Vaeltava paikka: kohta rinteellä, jossa kartan syvyys = tavoite − syksyn ylitys + alennus + jää (ääripäissä rinteen pää). */
  function vaellus(V, alennusM, jaa) {
    const c = V.tavoite - SYKSY_YLI_KARTAN + alennusM + jaa, R = V.rinne;
    if (c <= R[0][2]) return { lat: R[0][0], lon: R[0][1], syv: R[0][2], paa: 'matala' };
    for (let i = 1; i < R.length; i++) if (c <= R[i][2]) {
      const f = (c - R[i - 1][2]) / (R[i][2] - R[i - 1][2]);
      return { lat: R[i - 1][0] + f * (R[i][0] - R[i - 1][0]), lon: R[i - 1][1] + f * (R[i][1] - R[i - 1][1]), syv: c, paa: null };
    }
    const L = R[R.length - 1];
    return { lat: L[0], lon: L[1], syv: L[2], paa: 'syva' };
  }

  /** Top 3 ismeteelle ja pilkille. syote: { t: Date, lumi, jarvi (pilkki.json jarvet-rivi), saa (saa-rivi), mittaus ({ t, jaa_cm } tai null) }. */
  function top3(syote) {
    const t = syote.t || new Date(), d = kausiPaiva(kkpp(t));
    const A = alennus(syote.jarvi && syote.jarvi.paivat, t), alennusM = A ? A.m : 0;
    const J = jaaNyt(syote.mittaus, t), jaa = J.m, L = lumiTila(syote.lumi, t), S = suojasaa(syote.saa, t);
    const happiAika = Math.max(0, Math.min(1, (d - kausiPaiva('02-01')) / (kausiPaiva('03-22') - kausiPaiva('02-01'))));
    const maalis = d >= kausiPaiva('03-01') && d <= kausiPaiva('05-15');
    function arvioi(P0, tapa) {
      let P = P0;
      const T = P[tapa], syyt = [];
      if (P0.vaeltaa) {
        const v = vaellus(P0.vaeltaa, alennusM, jaa);
        P = Object.assign({}, P0, { lat: v.lat, lon: v.lon, syv: v.syv });
        syyt.push(v.paa === 'matala' ? 'vaeltava paikka rinteen matalassa päässä (pinta vielä korkealla)'
          : v.paa === 'syva' ? 'vaeltava paikka rinteen syvässä päässä (pinta alhaalla)' : `vaeltava paikka nyt ${String(v.syv.toFixed(1)).replace('.', ',')} m:n kohdalla`);
        const K = P0.vaeltaa.kisa;
        if (K && d >= kausiPaiva(K[0]) && d <= kausiPaiva(K[1])) syyt.push('kisan aika: VOITTO24 voitti 24.3.2024');
      }
      const kp = kausiPaino(T.kausi, d), alku = kausiPaiva(T.kausi[0]);
      let k = kp * (T.kerroin || 1);
      if (kp >= 0.99) syyt.push('paras kausi nyt');
      else if (kp > 0) syyt.push(d < kausiPaiva(T.kausi[1]) ? 'kausi alkamassa' : 'kausi hiipumassa');
      else if (d < alku) { syyt.push(`kausi alkaa noin ${pvmFi(T.kausi[0])}`); k = POHJA * Math.max(0.1, 1 - (alku - d) / 120); }
      else { syyt.push('kausi ohi'); k = 0.005; }
      const vesi = P.syv + SYKSY_YLI_KARTAN - alennusM - jaa;
      if (vesi < 0.4) { k *= 0.05; syyt.push('jää lähes pohjassa'); }
      else if (vesi < 0.8 && !(P.matala && tapa === 'ismete')) { k *= tapa === 'pilkki' ? 0.6 : 0.8; syyt.push('vähän vettä jään alla'); }
      if (P.happi && happiAika > 0) {
        const h = 1 - P.happi * happiAika * (L.luokka === 'runsas' ? 1.2 : 1);
        k *= Math.max(0.2, h);
        if (h < 0.85) syyt.push('pohjan happi vähenee – ahvenet penkalle ylemmäs');
      }
      if (P.erityinen && kp > 0) { k *= 1.25; syyt.push('omat saaliit: erityisen hyvä loppukaudella'); }
      if (P.lumi && maalis) {
        const lk = P.erityinen ? { runsas: 1.3, tavallinen: 1, vaha: 0.9, tuntematon: 1 }[L.luokka]
          : { runsas: 1.3, tavallinen: 0.85, vaha: 0.55, tuntematon: 0.85 }[L.luokka];
        k *= lk; if (lk > 1) syyt.push('runsasluminen kevät: vesi ja kalat pakkautuvat syvänteeseen');
      }
      if (P.id === 'haara' && maalis) {
        if (L.luokka === 'runsas') syyt.push('runsaslumisena keväänä kalat pysähtyvät haaran suulle');
        if (S && S.suoja) { k *= 1.25; syyt.push(`suojasää (${S.tunteja} h yli 0 °C): tulovesi ja valo lisääntyvät`); }
      }
      const kuiva = vesi < 0.4;   // jäässä pohjaan tai lähes: ei nosteta pohja-arvolla
      return { id: P.id, nimi: P.nimi, lat: P.lat, lon: P.lon, tapa, paino: kuiva || kp === 0 ? k : Math.max(k, POHJA * 1.5),
        vesi_m: Math.max(0, vesi), syyt, ohje: T.ohje, rakenne: P.rakenne, varoitus: P.varoitus || null };
    }
    const tulos = {};
    for (const tapa of ['ismete', 'pilkki']) {
      tulos[tapa] = PAIKAT.map(P => arvioi(P, tapa)).sort((a, b) => b.paino - a.paino).slice(0, 3)
        .map((x, i) => Object.assign(x, { sija: i + 1, tunnus: (tapa === 'ismete' ? 'I' : 'P') + (i + 1) }));
    }
    tulos.tila = { pvm: kkpp(t), alennus: A, jaa_m: jaa, jaa: J, lumi: L, saa: S };
    return tulos;
  }

  const Varpula = { PAIKAT, kausiPaiva, kausiPaino, jaaArvio, jaaNyt, alennus, lumiTila, suojasaa, vaellus, top3 };
  if (typeof module !== 'undefined' && module.exports) module.exports = Varpula;
  else root.Varpula = Varpula;
})(typeof window !== 'undefined' ? window : this);
