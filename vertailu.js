/* Pilkkitutka – vertailu.js v1 (26.12.2026): kolmen kartalta napautetun paikan (A, B, C) vertailu ja järjestys.
 * Hannu 26.12.2026: "mahdollisuus asettaa 3 kpl poi pisteitä joiden tiedot nousisi esiin ja niitä voisi verrata ja laittaa
 *   järjestykseen". Valinnat: napautus kartalta; syvyys, matka + kulkuaika, virtauksen suunta; järjestys valitulla tiedolla tai käsin.
 * Virtauksella ei järjestetä: mallin ruutu on noin 3,7 × 2,8 km, joten "heikoin virta" ei kertoisi mitään salmen jäästä.
 * Virtapaikkavaroitus ei vaikuta järjestykseen, mutta näkyy aina paikan omassa sarakkeessa. Sovellus ei koskaan sano, että jää on turvallinen.
 * Puhtaat funktiot, testattavissa Nodessa (testit/testaa_vertailu.js). */
(function (root) {
  'use strict';
  const KIRJAIMET = ['A', 'B', 'C'];
  const PERUSTASOT = [3, 6, 10, 15, 20, 30, 50];        // Traficomin yleiset käyrävälit [T aineistosta 26.12.2026]
  const mx = lon => (lon + 180) / 360;
  const my = lat => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2; };
  const YMP = 40075016.7;
  const onPiste = p => !!p && Number.isFinite(p.lat) && Number.isFinite(p.lon);

  /** Aineisto, jonka reunoista piste on kauimpana sisäpuolella. Vain yksi: päällekkäiset aineistot sotkisivat ylitysten laskennan. */
  function syvyysalue(alueet, lat, lon) {
    let paras = null;
    for (const s of alueet || []) {
      const a = s && s.alue; if (!a) continue;
      const m = Math.min(lat - a.lat_min, a.lat_max - lat, (lon - a.lon_min) / 2, (a.lon_max - lon) / 2);
      if (m >= 0 && (!paras || m > paras.m)) paras = { m, s };
    }
    return paras ? paras.s : null;
  }

  /**
   * Syvyysväli pisteessä syvyyskäyristä [L]. Pisteestä lähtee säteitä eri suuntiin. Säteen ensimmäinen käyrä L1 kertoo rajan ja
   * ensimmäinen erisyvyinen käyrä sen, kummalla puolella ollaan: joka ylitys vaihtaa L1:n puolta, joten puoli saadaan
   * ylitysten parillisuudesta (toimii myös saaren yli). Säteet äänestävät.
   * S = PilkkiKartta.puraSyvyys -tulos. -> { min, max, lahinM, lahinTaso, varmuus (0–1), sateita } tai null.
   * min = 0: matalampi kuin matalin käyrä. max = null: syvempi kuin syvin perustaso.
   * ok = väliä voi näyttää: vähintään puolet säteistä osuu johonkin käyrään, kuudesosa ratkaisee puolen ja äänistä 70 % on samaa mieltä. Aineiston reunalla (esim. Norrskäretistä
   * itään, missä käyriä ei ole) säteet osuvat vain yhdelle puolelle, jolloin arvaus olisi väärä -> ok = false.
   */
  function syvyysKayrista(S, lat, lon, o) {
    if (!S || !S.tasot || !S.tasot.length) return null;
    const sadeM = (o && o.sadeM) || 3000, N = (o && o.sateita) || 36;
    const x0 = mx(lon), y0 = my(lat), mPer = YMP * Math.cos(lat * Math.PI / 180), R = sadeM / mPer;
    const dLat = sadeM / 111320, dLon = sadeM / (111320 * Math.cos(lat * Math.PI / 180));
    const sateet = [], osumat = [];
    for (let k = 0; k < N; k++) { const a = (k + 0.37) * 2 * Math.PI / N; sateet.push([Math.cos(a), Math.sin(a)]); osumat.push([]); }
    let lahin = Infinity, lahinTaso = null;
    for (const t of S.tasot) for (const v of t.viivat) {
      if (v.la1 < lat - dLat || v.la0 > lat + dLat || v.lo1 < lon - dLon || v.lo0 > lon + dLon) continue;
      const m = v.m;
      for (let i = 2; i < m.length; i += 2) {
        const ax = m[i - 2] - x0, ay = m[i - 1] - y0, bx = m[i] - x0, by = m[i + 1] - y0;
        if (Math.min(ax, bx) > R || Math.max(ax, bx) < -R || Math.min(ay, by) > R || Math.max(ay, by) < -R) continue;
        const ex = bx - ax, ey = by - ay, L = ex * ex + ey * ey, u0 = L ? Math.max(0, Math.min(1, -(ax * ex + ay * ey) / L)) : 0;
        const d = Math.hypot(ax + u0 * ex, ay + u0 * ey) * mPer;
        if (d < lahin) { lahin = d; lahinTaso = t.syvyys; }
        for (let k = 0; k < N; k++) {
          const [cx, cy] = sateet[k], pa = cx * ay - cy * ax, pb = cx * by - cy * bx;   // puoliavoin väli: yhteinen kärkipiste vain kerran
          if ((pa >= 0) === (pb >= 0)) continue;
          const w = pa / (pa - pb), s = (ax + w * ex) * cx + (ay + w * ey) * cy;
          if (s > 0 && s <= R) osumat[k].push([s, t.syvyys]);
        }
      }
    }
    // äänet: "syvempi kuin L" (alaraja) ja "matalampi kuin L" (yläraja)
    const ala = new Map(), yla = new Map(), lisaa = (M, k) => M.set(k, (M.get(k) || 0) + 1);
    let paatetty = 0, osuneita = 0;
    for (const lista of osumat) {
      if (!lista.length) continue;
      osuneita++;
      lista.sort((p, q) => p[0] - q[0]);
      const L1 = lista[0][1], k = lista.findIndex(q => q[1] !== L1);
      if (k < 0) continue;                                  // vain yhtä käyrää: puoli ei selviä tästä säteestä
      const syvempi = (lista[k][1] > L1) === (k % 2 === 0); // k ylitystä L1:n yli: pariton määrä -> lähtöpuoli on toinen kuin viimeinen väli
      lisaa(syvempi ? ala : yla, L1); paatetty++;
    }
    const pohja = { lahinM: isFinite(lahin) ? lahin : null, lahinTaso, sateita: paatetty };
    if (!paatetty) return lahinTaso == null ? null : Object.assign({ min: null, max: null, varmuus: 0, ok: false }, pohja);
    const eniten = M => [...M.entries()].sort((p, q) => q[1] - p[1])[0] || null;
    let a = eniten(ala), y = eniten(yla);
    if (a && y && a[0] >= y[0]) { if (a[1] >= y[1]) y = null; else a = null; }
    const varmuus = ((a ? a[1] : 0) + (y ? y[1] : 0)) / paatetty;
    const min = a ? a[0] : [0].concat(PERUSTASOT).filter(t => t < y[0]).pop();
    const max = y ? y[0] : (PERUSTASOT.find(t => t > a[0]) ?? null);
    return Object.assign({ min, max, varmuus, ok: osuneita >= N / 2 && paatetty >= N / 6 && varmuus >= 0.7 }, pohja);
  }

  // ------------------------------------------------------------ järjestys
  const TAVAT = { oma: 'Oma järjestys', lahin: 'Lähin ensin', matalin: 'Matalin ensin', syvin: 'Syvin ensin' };
  /** Oma järjestys: vain asetetut kirjaimet, puuttuvat perään. */
  function omaJarjestys(oma, asetetut) {
    const o = (oma || []).filter((k, i, a) => asetetut.includes(k) && a.indexOf(k) === i);
    return o.concat(asetetut.filter(k => !o.includes(k)));
  }
  /** rivit = [{ k, km, syv }] -> { jarjestys: ['B', …], tasan: [['A','B'], …], puuttuu: ['C'] }.
   *  Tasatilanteessa ja tiedon puuttuessa ratkaisee oma järjestys; puuttuvat viimeiseksi. */
  function jarjesta(rivit, tapa, oma) {
    const pohja = omaJarjestys(oma, rivit.map(r => r.k)), R = new Map(rivit.map(r => [r.k, r]));
    if (tapa === 'oma' || !TAVAT[tapa]) return { jarjestys: pohja, tasan: [], puuttuu: [] };
    const arvo = k => { const v = tapa === 'lahin' ? R.get(k).km : R.get(k).syv; return v == null || !isFinite(v) ? null : tapa === 'syvin' ? -v : v; };
    const eps = tapa === 'lahin' ? 0.01 : 0.05;            // 10 m ja 5 cm: pienempi ero ei ole järjestyksen peruste
    const on = pohja.filter(k => arvo(k) != null), puuttuu = pohja.filter(k => arvo(k) == null);
    on.sort((a, b) => Math.abs(arvo(a) - arvo(b)) <= eps ? pohja.indexOf(a) - pohja.indexOf(b) : arvo(a) - arvo(b));
    const tasan = []; for (let i = 1; i < on.length; i++) if (Math.abs(arvo(on[i]) - arvo(on[i - 1])) <= eps) tasan.push([on[i - 1], on[i]]);
    return { jarjestys: on.concat(puuttuu), tasan, puuttuu };
  }
  /** Siirtää kirjainta yhden sijan (suunta −1 = edemmäs, +1 = taaemmas). Palauttaa uuden listan. */
  function siirra(jarjestys, k, suunta) {
    const o = jarjestys.slice(), i = o.indexOf(k), j = i + suunta;
    if (i < 0 || j < 0 || j >= o.length) return o;
    [o[i], o[j]] = [o[j], o[i]]; return o;
  }

  // ------------------------------------------------------------ virtapaikat paikassa ja reitillä
  /** PilkkiRetki.reittiVaarat -tulos -> { taso: 0 ei merkintöjä | 1 lähellä | 3 osuu, rivit: [{ t, teksti }], lahto: [nimi] }.
   *  Lähdön oma virtapaikka (esim. Åminnen sataman edusta) on sama kaikille paikoille: erikseen, jotta punainen erottaa paikat toisistaan. */
  function vaaraRivit(rv, fmtM) {
    const rivit = [], lahto = [], nahty = new Set(); let taso = 0;
    for (const x of rv || []) {
      if (nahty.has(x.laji + x.nimi)) continue; nahty.add(x.laji + x.nimi);
      if (x.alussa) { lahto.push(x.nimi); if (!x.lopussa) continue; }
      let t = 3, teksti;
      if (x.lopussa) teksti = `paikka on virtapaikalla: ${x.nimi}`;
      else if (x.laji === 'salmi') teksti = `reitti ylittää mitatun salmen: ${x.nimi}`;
      else if (x.d <= 0) teksti = x.laji === 'piste' ? `reitti osuu omaan vaarapisteeseen: ${x.nimi}` : `reitti kulkee läpi: ${x.nimi}`;
      else { t = 1; teksti = `reitistä ${fmtM(Math.max(10, Math.round(x.d / 10) * 10))} m: ${x.nimi}`; }
      taso = Math.max(taso, t); rivit.push({ t, teksti });
    }
    rivit.sort((a, b) => b.t - a.t);
    return { taso, rivit, lahto };
  }

  /** Kirjainparit, joilla on sama malliruutu: [['A','B','C']] tai [['A','C']]. ruudut = { A: '43,23', … } */
  function samaRuutu(ruudut) {
    const R = new Map();
    for (const [k, r] of Object.entries(ruudut)) if (r != null) R.set(r, (R.get(r) || []).concat(k));
    return [...R.values()].filter(l => l.length > 1);
  }

  /** Tallennetun tilan siivous: tuntemattomat arvot pois, jotta vanha tai rikkinäinen tallenne ei kaada korttia. */
  function siivoa(v) {
    const o = { p: {}, oma: KIRJAIMET.slice(), tapa: 'oma', lahto: null, lahtoP: null };
    if (!v || typeof v !== 'object') return o;
    for (const k of KIRJAIMET) if (v.p && onPiste(v.p[k])) {
      o.p[k] = { lat: v.p[k].lat, lon: v.p[k].lon };
      if (Number.isFinite(v.p[k].syv) && v.p[k].syv > 0 && v.p[k].syv <= 80) o.p[k].syv = v.p[k].syv;
    }
    if (Array.isArray(v.oma)) o.oma = omaJarjestys(v.oma, KIRJAIMET);
    if (TAVAT[v.tapa]) o.tapa = v.tapa;
    if (typeof v.lahto === 'string') o.lahto = v.lahto;
    if (onPiste(v.lahtoP)) o.lahtoP = { lat: v.lahtoP.lat, lon: v.lahtoP.lon };
    return o;
  }

  const PilkkiVertailu = { KIRJAIMET, PERUSTASOT, TAVAT, syvyysalue, syvyysKayrista, omaJarjestys, jarjesta, siirra, vaaraRivit, samaRuutu, siivoa };
  if (typeof module !== 'undefined' && module.exports) module.exports = PilkkiVertailu;
  else root.PilkkiVertailu = PilkkiVertailu;
})(typeof window !== 'undefined' ? window : this);
