# Pilkkitutka

Pilkintäsovellus puhelimen selaimeen (PWA, toimii myös ilman kenttää). Meri Kaskinen–Mikkelinsaaret (Åminne,
Raippaluoto) sekä järvi-ikkunat Lappajärvi, Varpula, Hirvijärvi ja Kyrkösjärvi. Sivu: https://lohirosvo.github.io/pilkkitutka/

**Ei navigointiin.** Sovellus ei koskaan sano, että jää on turvallinen: oma mittaus ratkaisee.

## Osat

| Tiedosto | Tehtävä |
|---|---|
| `index.html` | Käyttöliittymä, tyylit ja sovelluslogiikka (kortit, varoitukset, säännöt, reikäloki, teemat) |
| `kartta.js` | Kartta: laatat, syvyydet, väylät, purot, heikot jäät, jälki, reiät (`window.PilkkiKartta`) |
| `tilanne.js` | Aurinko, valo, salmien virtaus, interpolointi (`window.PilkkiTilanne`) |
| `luotaus.js` | Lowrance-tallenteiden jäsennys ja omat syvyyskäyrät (`window.PilkkiLuotaus`) |
| `retki.js` | Retken suunnittelu: kuorma, reitti, vaara-alueet (`window.PilkkiRetki`) |
| `vertailu.js` | Kolmen paikan vertailu: syvyysväli merikartan käyristä, järjestys, virtapaikkarivit (`window.PilkkiVertailu`) |
| `vaarat.js`, `jarvisyvyys.js` | Data: tunnetut vaarapaikat, järvien syvyysruudukot |
| `varpula.js` | Varpulan top 3 -arvaus ismeteelle ja pilkille: kausi, vedenkorkeus, lumi ja suojasää (`window.Varpula`) |
| `sw.js` | Välimuisti: verkko ensin, viimeksi haettu sivu ja data varalla; puhelimeen ladattu kartta omassa välimuistissaan |
| `hae_pilkki.py` | Hakuajo: jokainen lähde omana vaiheenaan, kaatuva lähde ei kaada muita, vanha data säilyy |
| `hae_syvyys.py`, `hae_vaylat.py`, `hae_purot.py` | Traficomin syvyyskäyrät, Väyläviraston väylät, MML:n purot (kerran kuussa) |
| `hae_karttakuvat.py` | MML:n taustakartan kuvat kartaksi ilman kenttää (hitaasti, kuva uudelleen 60 vrk välein) |
| `.github/workflows/pilkkitutka.yml` | Testit, hakuajo neljästi vuorokaudessa ja julkaisu GitHub Pagesiin |
| `testit/` | Testit (`python testit/aja.py`) |

## Datan kulku

GitHub Actions ajaa `hae_pilkki.py`:n → `data/*.json` (julkista dataa) → GitHub Pages → selain.
Lähteet: Ilmatieteen laitos, Copernicus Marine (tunnukset vain GitHubin secreteissä), Traficom, Väylävirasto,
Maanmittauslaitos, SYKE ja heikot jäät T. Lahtonen / hazor.iki.fi (luvalla, laattoina).
Data haetaan valmiiksi Actionsissa, koska puhelimen selain ei saa lukea monia rajapintoja suoraan (CORS).

**Kartta ilman kenttää** (Hannu 29.11.2026, "päivitetään vain kahden kuukauden välein"): `hae_karttakuvat.py` hakee
Maanmittauslaitoksen avoimesta karttakuvapalvelusta taustakartan kuvat merialueille (tasot 8–14, n. 4 m/pikseli) ja
järville (8–15), yhteensä noin 12 100 kuvaa. Avain on vain GitHubin salaisuutena `MML_API_KEY`, ei koodissa eikä lokissa.
Kuormaa säästetään: vain ajastetuissa ja käsin käynnistetyissä ajoissa (ei koodin latauksissa), enintään 1 500 kuvaa ja 15 min ajossa, 0,4 s väli, kuva haetaan uudelleen
aikaisintaan 60 vrk kuluttua, ja kuvat säilyvät ajosta toiseen (actions/cache). Kuvat julkaistaan sivulle
(`kartta/taustakartta/z/x/y.png`, kuvaus `data/kartta.json`), ja puhelin lataa ne sieltä alueittain kortista
"Kartta ilman kenttää". OpenStreetMapin kuvia ei saa ladata ilman verkkoa käytettäväksi eikä hazorin kuvia tallenneta.
Nimeäminen MML:n CC BY 4.0 -ehtojen mukaan: "Sisältää Maanmittauslaitoksen Taustakarttasarjan KK/VVVV aineistoa".

**Omat tiedot ovat vain puhelimessa** (selaimen localStorage): mittaukset, reiät, pisteet, jälki, salmet,
pilkkipaikat, ottipaikat ja Lowrance-tallenteet. Varmuuskopio tallentuu puhelimeen – ei GitHubiin eikä sähköpostiin.
Poikkeus Hannun päätöksellä 29.11.2026: `pilkkitutka_raippaluoto_tuonti.json` (Erä-lehden julkiset paikat) saa olla varastossa.

## Testit ja julkaisu

`python testit/aja.py` ajaa kaikki testit (noin minuutti). Testit eivät käytä verkkoa eivätkä omia tietoja.
- `testaa_rajapinnat.js`: index.html:n käyttämät moduulien funktiot löytyvät, versio index.html = sw.js,
  välimuistilistan tiedostot ovat olemassa (huomaa eri versioista ladatut tiedostot)
- moduulien yksikkötestit (`testaa_*.js`) ja hakuvaiheet valepalvelimilla (`testaa_*vaihe.py`)
- `testaa_savu_sivu.py`: sivu selaimessa testidatalla (`testit/data__*.json`), kaikki alueet, välilehdet ja teemat
- `testaa_karttakuvavaihe.py`: karttakuvien haku valepalvelimesta (raja, järjestys, 60 vrk, virheet, avain ei lokissa)
- `testaa_offline_kartta.py`: lataus puhelimeen, piirto, sovelluspäivitys ja sivu ilman verkkoa service workerin kanssa
- `testaa_seuranta.py`: seuranta (piste keskellä, kartta liikkuu), mittajana ja kartan alaosan asettelu
- `testaa_varpula.js`, `testaa_varpula_sivu.py`: Varpulan top 3 kauden, lumen ja sään mukaan; paikat C-MAP-ruudukon vedessä; kortti ja merkit
- `testaa_valimuisti.js`: service worker poistaa vain omat välimuistinsa (Cache Storage on yhteinen koko lohirosvo.github.io:lle)
- `testaa_vertailu.js`, `testaa_vertailu_sivu.py`: syvyysvälin puoli (matalikko, syvänne, saari, aineiston reuna), järjestys, varoitukset; napautus, siirto ja tallennus selaimessa
- `testaa_lumivaihe.py`: lumen aluevesiarvo (SYKE LumiAlue, Kyrönjoki) valerajapinnalla
- `testaa_jaatieto_sivu.py`: jäätiedon tuoreus ja alue (Retken käsin syötetty jää 24 h ja sama alue, teräsjää erikseen, Varpulan jää mittauksesta)
- `testaa_jaatymishavainto.py`: jäätymishavainto (koordinaatit, tallennus puhelimeen, paikka, jään kasvu nollasta)

Koodin lataus (push) → testit → haku → julkaisu. Kaatuneet testit = ei julkaisua (punainen ajo).
Ajastetut haut eivät aja testejä, jotta data pysyy tuoreena; ne julkaisevat varaston koodin sellaisenaan, joten
punainen ajo korjataan ennen seuraavaa ajastettua ajoa (enintään 6 h).

## Käytännöt

- Versio: `VERSIO` index.html:ssä ja `sw.js`:ssä samat. Muutokset tiedostojen alun kommenteissa (miksi, kenen pyynnöstä).
- Merkinnät koodissa ja teksteissä: [T] tarkistettu lähteestä, [L] laskettu, [O] oletus/arvio.
- Korkeusjärjestelmät: SYKE:n tekojärvien lukemat ovat N43 (tasokorjaus N2000: Kyrkösjärvi +53, Hirvijärvi ja Varpula +54 cm, Hydrologiarajapinta
  VedenkTasoTieto 1.1.2027), MML:n nykyinen maastokartta N2000. Kartan lukemaa ei verrata suoraan SYKE:n lukemaan.
- Salasanoja tai avaimia ei kirjoiteta koodiin eikä keskusteluihin.
- Muutokset tehdään pieninä, testattuina versioina; toimivaa koodia ei siivota erikseen, vaan silloin kun kohtaa muutenkin muutetaan.
