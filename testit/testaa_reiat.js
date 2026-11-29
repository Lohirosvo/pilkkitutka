const K = require(__dirname + '/../kartta.js');
let v = 0; const ok = (e, t) => { console.log((e ? 'OK   ' : 'VIRHE ') + t); if (!e) v++; };
const nyt = Date.parse('2026-12-20T10:00:00Z');
const lat0 = 62.97, lon0 = 21.47, dLat = m => m / 111320;
const R1 = { id: 1, t: nyt - 2 * 3600e3, lat: lat0, lon: lon0, syvyys_m: 6.5, pilkki: 'tasapaino', saaliit: [
  { t: nyt - 100 * 60e3, laji: 'ahven', maara: 1 }, { t: nyt - 90 * 60e3, laji: 'ahven', maara: 1 }, { t: nyt - 80 * 60e3, laji: 'ahven', maara: 'muutama' },
  { t: nyt - 70 * 60e3, laji: 'siika', maara: 1 }] };
const R2 = { id: 2, t: nyt - 20 * 60e3, lat: lat0 + dLat(40), lon: lon0, syvyys_m: 9, pilkki: 'pommi', saaliit: [] };
const R3 = { id: 3, t: nyt - 5 * 3600e3, lat: lat0 + dLat(5), lon: lon0, syvyys_m: 4, saaliit: [{ t: nyt - 4.5 * 3600e3, laji: 'made', maara: 'monta' }] };
const reiat = [R1, R2, R3];
ok(K.aktiivinenReika(reiat, { lat: lat0 + dLat(3), lon: lon0 }, nyt) === R1, 'aktiivinen: lähin tuore reikä (R1, viimeisin kala 70 min sitten)');
ok(K.aktiivinenReika(reiat, { lat: lat0 + dLat(38), lon: lon0 }, nyt) === R2, 'aktiivinen vaihtuu R2:een, kun seisoo sen vieressä');
ok(K.aktiivinenReika(reiat, { lat: lat0 + dLat(200), lon: lon0 }, nyt) === null, '200 m päässä ei aktiivista');
ok(K.aktiivinenReika(reiat, null, nyt) === R2, 'ilman GPS:ää tuorein (R2)');
ok(K.aktiivinenReika([R3], { lat: lat0, lon: lon0 }, nyt) === null, 'yli 3 h vanha reikä ei ole aktiivinen');
const y = K.saalisYhteenveto(R1.saaliit);
ok(y.ahven.kpl === 2 && y.ahven.muutama === 1 && y.siika.kpl === 1, 'yhteenveto: ahven 2 + muutama, siika 1');
ok(K.yhteenvetoTeksti(y) === 'Ahven 2 + muutama · Siika 1', `teksti: ${K.yhteenvetoTeksti(y)}`);
ok(K.paalaji(y) === 'ahven' && K.paalaji(K.saalisYhteenveto(R3.saaliit)) === 'made' && K.paalaji({}) === null, 'pääkala');
const s = K.lajienSyvyydet(reiat);
ok(s.ahven.min === 6.5 && s.made.min === 4 && !s.kuha && s.ahven.reikia === 1, 'lajien syvyydet');
ok(K.syvTeksti(6.5) === '6,5' && K.syvTeksti(12.3) === '12' && K.syvTeksti(NaN) === '?', 'syvyysteksti');
console.log('VIRHEITÄ:', v); process.exit(v ? 1 : 0);
