// Pilkkitutka – GPX-tuonnin testi (v038, 30.12.2026). Ajo: node testit/testaa_gpx.js
const K = require(__dirname + '/../kartta.js');
let virheita = 0;
const ok = (e, v) => { console.log((e ? 'OK   ' : 'VIRHE ') + v); if (!e) virheita++; };
const gpx = `<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="Lowrance HDS" xmlns="http://www.topografix.com/GPX/1/1" xmlns:lowr="http://www.lowrance.com">
<metadata><name>Testi</name></metadata>
<wpt lat="62.732833" lon="22.812767"><time>2026-10-24T12:53:14Z</time><name>VENEVARO</name><desc>Vene &amp; keula &lt;pinnassa&gt;</desc><sym>Danger</sym><extensions><lowr:name>ext</lowr:name></extensions></wpt>
<wpt lon='22.8198' lat='62.7342'><name><![CDATA[Risukko <1>]]></name><sym>Fishing Area</sym></wpt>
<wpt lat="62.73" lon="22.82"/>
<wpt lat="0" lon="0"><name>nolla</name></wpt>
<wpt lat="95" lon="22"><name>huono</name></wpt>
<rte><name>reitti</name><rtept lat="62.74" lon="22.83"><name>Made 3 &#228;&#xF6;</name></rtept></rte>
<trk><trkseg><trkpt lat="62.75" lon="22.84"><ele>80</ele></trkpt></trkseg></trk>
</gpx>`;
const L = K.gpxPisteet(gpx);
ok(L.length === 4, 'neljä kelvollista pistettä (wpt ×3, rtept ×1); nolla, yli 90° ja jälki ohitetaan');
ok(L[0].nimi === 'VENEVARO' && L[0].sym === 'Danger' && L[0].kuvaus === 'Vene & keula <pinnassa>', 'nimi, symboli ja kuvaus (entiteetit puretaan)');
ok(L[0].aika === Date.parse('2026-10-24T12:53:14Z'), 'aika luetaan');
ok(L[1].lat === 62.7342 && L[1].lon === 22.8198 && L[1].nimi === 'Risukko <1>', 'yksinkertaiset lainausmerkit ja CDATA');
ok(L[2].nimi === '' && L[2].lat === 62.73, 'itsestään sulkeutuva wpt ilman nimeä');
ok(L[3].nimi === 'Made 3 äö', 'numeeriset merkkiviittaukset');
ok(!L.some(p => p.nimi === 'ext'), 'extensions-kentät ohitetaan');
ok(K.gpxMerkki('Danger', 'VENEVARO') === 'vaara' && K.gpxMerkki('', 'venevaro') === 'vaara', 'vaara symbolista ja nimestä');
ok(K.gpxMerkki('', 'MADE1') === 'made' && K.gpxMerkki('', 'Kuhalahti') === 'kuha' && K.gpxMerkki('', 'iso ahven') === 'ahven', 'laji nimestä');
ok(K.gpxMerkki('', 'Romukivet') === 'muu' && K.gpxMerkki('Waypoint', 'RH-0224') === 'muu', 'kivet eivät ole vaara; oletus Muu');
ok(K.gpxMerkki('Fishing Area', 'RISUKKO-1') === 'hyva' && K.gpxMerkki('Car', 'Parkki') === 'jaatie', 'kala-symboli Hyvä paikka, auto Jäätie');
ok(K.MERKIT[K.gpxMerkki('', '')], 'merkki löytyy aina MERKIT-listasta');
ok(K.gpxAvain(62.1, 22.2, ' A ') === K.gpxAvain(62.100001, 22.200001, 'a'), 'sama piste tunnistetaan (5 desimaalia, nimi ilman kokoa)');
let virhe = false; try { K.gpxPisteet('{"pisteet":[]}'); } catch (e) { virhe = true; }
ok(virhe, 'JSON ei ole GPX: virhe (varmuuskopion tuonti ei sekoitu)');
console.log('VIRHEITÄ: ' + virheita);
process.exit(virheita ? 1 : 0);
