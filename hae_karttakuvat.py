"""Pilkkitutka – hae_karttakuvat.py (v1, 29.11.2026): Maanmittauslaitoksen taustakartta kartaksi ilman kenttää.

Hannu 29.11.2026: "Kartta ilman kenttää" -> vaihtoehto 2 (MML:n karttakuvat puhelimeen); "päivitetään vain kahden kuukauden
välein. Joskus kaadoin sen palvelimen niin annetaan vähän takaisin. Muuttuvat kovin harvoin."

Lähde: MML:n avoin karttakuvapalvelu (WMTS), taso taustakartta, WGS84_Pseudo-Mercator [T, MML:n tekninen kuvaus 29.11.2026].
  - avointa dataa, CC BY 4.0; lähde mainittava [T]
  - vaatii API-avaimen; avain vain GitHubin salaisuudessa MML_API_KEY, ei koskaan sivulle eikä lokiin [T: käyttöehdot,
    avaimen suojaaminen käyttäjän vastuulla]
  - "ei tarkoitettu suurivolyymiseen käyttöön" [T] -> hitaasti: enintään MAX_AJO kuvaa ajoa kohden, VALI s välein,
    pysähdys toistuviin virheisiin; kuva haetaan uudelleen vasta PAIVITYS_VRK päivän päästä.

Ajo työnkulussa:  python hae_karttakuvat.py VÄLIMUISTI SIVU
  VÄLIMUISTI = actions/cachen säilyttämä kansio (kuvat + index.json), SIVU = _site.
  Kirjoittaa SIVU/kartta/taustakartta/{z}/{x}/{y}.png ja SIVU/data/kartta.json. Ilman avainta julkaisee välimuistin sellaisenaan.
  GitHubin $GITHUB_OUTPUT: muuttui=true, jos välimuisti muuttui (tallennetaan vain silloin).
  KARTTA_MAX: kuvia enintään tässä ajossa (työnkulku: ajastettu ja käsiajo 1500, koodin lataus 0 = vain julkaisu).

Laattojen valinta (sama kaava kartta.js:n laatatAlueelle):
  x = floor((lon + 180) / 360 · 2^z), y = floor((1 − asinh(tan φ) / π) / 2 · 2^z); alueen kaikki x0..x1 × y0..y1.
"""
import json
import math
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

OSOITE = "https://avoin-karttakuva.maanmittauslaitos.fi/avoin/wmts"
KERROS = "taustakartta"
MATRIISI = "WGS84_Pseudo-Mercator"
MAX_AJO = 1500             # kuvaa ajoa kohden (4 ajoa/vrk -> koko alue muutamassa päivässä) [O]
VALI = 0.4                 # s pyyntöjen välillä, noin 2,5 pyyntöä/s [O]
PERAKKAISET_VIRHEET = 3    # näin monta palvelinvirhettä peräkkäin -> lopetetaan tältä ajolta
PAIVITYS_VRK = 60
AIKARAJA_S = 900       # 15 min/ajo
VALITALLENNUS = 500    # hakemisto talteen 500 kuvan välein (pitkä käsiajo)
# Pitkä käsiajo (Hannu 29.11.2026: "olisiko 1.5-2 s ok niin olisi noin 18:00 tienoolla jo pitkällä?"):
# KARTTA_AIKA_MIN enintään 300 min ja KARTTA_VALI vähintään 0,4 s (työnkulku: 300 min, 1,1 s -> n. 1,6 s/kuva).          # Hannu 29.11.2026: "kahden kuukauden välein"
VERSIO = 1
OTSAKE = {"User-Agent": "pilkkitutka/2 (github.com/Lohirosvo/pilkkitutka; taustakartta kerran 2 kk)"}
LAHDE = "© Maanmittauslaitos, taustakarttasarja (avoin karttakuvapalvelu)"
LISENSSI = "CC BY 4.0 (Maanmittauslaitoksen avoin data)"
# [T] MML:n CC BY 4.0 -ehdot: mainittava lisenssinantaja, aineiston nimi ja luovutusajankohta
#     ("sisältää Maanmittauslaitoksen Maastotietokannan 06/2014 aineistoa").
LISENSSI_URL = "https://www.maanmittauslaitos.fi/en/opendata-licence-cc40"
PNG = b"\x89PNG\r\n\x1a\n"

# Alueet ja tarkkuus: meri z8–14 (noin 4 m/px 63°:ssa [L]), järvet z8–15. Rajat samat kuin syvyyskäyrillä ja puroilla.
MERI_Z, JARVI_Z = (8, 14), (8, 15)


def alueet():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from hae_pilkki import SYVYYS_ALUEET, PURO_JARVI_ALUEET
    return ([dict(a, z=MERI_Z) for a in SYVYYS_ALUEET] + [dict(a, z=JARVI_Z) for a in PURO_JARVI_ALUEET])


def laatta(lat, lon, z):
    n = 2 ** z
    x = int(math.floor((lon + 180.0) / 360.0 * n))
    y = int(math.floor((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n))
    return max(0, min(n - 1, x)), max(0, min(n - 1, y))


def laatat_alueelle(alue, zmin, zmax):
    """[(z, x, y)] alueen rajaavan suorakulmion kaikki laatat."""
    out = []
    for z in range(zmin, zmax + 1):
        x0, y1 = laatta(alue["lat_min"], alue["lon_min"], z)
        x1, y0 = laatta(alue["lat_max"], alue["lon_max"], z)
        out += [(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    return out


def avain(t):
    return f"{t[0]}/{t[1]}/{t[2]}"


def polku(juuri, t):
    return os.path.join(juuri, KERROS, str(t[0]), str(t[1]), f"{t[2]}.png")


def _siisti(teksti, api, pituus=None):
    """Avain pois tekstistä (myös URL-koodattuna) ennen katkaisua, jotta avaimen alkuosakaan ei päädy lokiin."""
    t = str(teksti)
    if api:
        for muoto in {api, urllib.parse.quote(api, safe=""), urllib.parse.quote_plus(api)}:
            t = t.replace(muoto, "***")
    return t[:pituus] if pituus else t


def hae_kuva(t, api, osoite=OSOITE, aikaraja=30):
    """(tavut, None) | (None, 'puuttuu') | (None, 'virhe: …') | (None, 'avain: …')"""
    q = {"SERVICE": "WMTS", "REQUEST": "GetTile", "VERSION": "1.0.0", "LAYER": KERROS, "STYLE": "default",
         "FORMAT": "image/png", "TILEMATRIXSET": MATRIISI, "TILEMATRIX": str(t[0]), "TILEROW": str(t[2]), "TILECOL": str(t[1]),
         "api-key": api}
    try:
        with urllib.request.urlopen(urllib.request.Request(osoite + "?" + urllib.parse.urlencode(q), headers=OTSAKE),
                                    timeout=aikaraja) as r:
            data = r.read()
        if not data.startswith(PNG):
            return None, "virhe: vastaus ei ole PNG: " + _siisti(data[:65536].decode("utf-8", "replace"), api, 160)
        return data, None
    except urllib.error.HTTPError as e:
        try:
            runko = _siisti(e.read(65536).decode("utf-8", "replace"), api, 200)
        except Exception:  # noqa: BLE001
            runko = ""
        if e.code == 404:
            return None, "puuttuu"
        if e.code in (401, 403):
            return None, f"avain: HTTP {e.code} {runko}"
        return None, f"virhe: HTTP {e.code} {runko}"
    except Exception as e:  # noqa: BLE001
        return None, _siisti(f"virhe: {type(e).__name__}: {e}", api)


def lue_indeksi(valimuisti):
    p = os.path.join(valimuisti, "index.json")
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("versio") == VERSIO and d.get("kerros") == KERROS:
            return d
    except Exception:  # noqa: BLE001
        pass
    return {"versio": VERSIO, "kerros": KERROS, "tiilet": {}, "puuttuvat": {}}


def ika_vrk(pvm, nyt):
    try:
        return (nyt - datetime.strptime(pvm, "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
    except Exception:  # noqa: BLE001
        return 9999


def _kirjoita_indeksi(valimuisti, I):
    os.makedirs(valimuisti, exist_ok=True)
    tmp = os.path.join(valimuisti, "index.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(I, f, separators=(",", ":"))
    os.replace(tmp, os.path.join(valimuisti, "index.json"))


def paivita(valimuisti, sivu, api=None, loki=print, osoite=OSOITE, max_ajo=MAX_AJO, vali=VALI, nyt=None, alue_lista=None,
            aikaraja_s=AIKARAJA_S):
    """Hakee puuttuvat ja vanhentuneet kuvat (enintään max_ajo), kopioi kuvat sivulle ja kirjoittaa data/kartta.json.
    Palauttaa yhteenvedon {haettu, puuttuu, muuttui, pysahtyi}."""
    nyt = nyt or datetime.now(timezone.utc)
    paiva = nyt.strftime("%Y-%m-%d")
    A = alue_lista if alue_lista is not None else alueet()
    I = lue_indeksi(valimuisti)
    kaikki, nahty = [], set()
    for a in A:
        for t in laatat_alueelle(a["alue"], *a["z"]):
            if t not in nahty:
                nahty.add(t); kaikki.append(t)
    kaikki.sort(key=lambda t: t[0])          # pienet zoomit ensin: kartta toimii karkeana jo ensimmäisen ajon jälkeen

    def tarve(t):
        k = avain(t)
        if k in I["tiilet"]:
            return 2 if ika_vrk(I["tiilet"][k], nyt) >= PAIVITYS_VRK else None
        if k in I["puuttuvat"]:
            return 3 if ika_vrk(I["puuttuvat"][k], nyt) >= PAIVITYS_VRK else None
        return 1
    jono = sorted((x for x in ((tarve(t), t) for t in kaikki) if x[0] is not None), key=lambda x: (x[0], x[1][0]))
    haettu = puuttuvia = 0
    pysahtyi = None
    if not api:
        loki("::warning::karttakuvat: MML_API_KEY puuttuu GitHubin salaisuuksista – uusia kuvia ei haeta, julkaistaan välimuisti")
        jono = []
    perakkain = 0
    alku = time.monotonic()
    for i, (_, t) in enumerate(jono[:max_ajo]):
        if time.monotonic() - alku > aikaraja_s:   # hakemisto kirjoitetaan aina: työnkulun aikakatkaisu ei hukkaa haettuja
            pysahtyi = f"aikaraja {aikaraja_s // 60} min – jatketaan seuraavassa ajossa"; break
        data, virhe = hae_kuva(t, api, osoite)
        k = avain(t)
        if data:
            p = polku(valimuisti, t)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(data)
            I["tiilet"][k] = paiva; I["puuttuvat"].pop(k, None); haettu += 1; perakkain = 0
            if haettu % VALITALLENNUS == 0:   # pitkä ajo: hakemisto välillä talteen
                _kirjoita_indeksi(valimuisti, I)
        elif virhe == "puuttuu":
            I["puuttuvat"][k] = paiva; puuttuvia += 1; perakkain = 0
            if I["tiilet"].pop(k, None) and os.path.exists(polku(valimuisti, t)):
                os.remove(polku(valimuisti, t))
        else:
            perakkain += 1
            if i < 3 or perakkain == 1:
                loki(f"karttakuvat: {k}: {virhe}")
            if virhe.startswith("avain:"):
                pysahtyi = "avain ei kelpaa (tarkista MML_API_KEY)"; break
            if perakkain >= PERAKKAISET_VIRHEET:
                pysahtyi = f"{perakkain} virhettä peräkkäin – jatketaan seuraavassa ajossa"; break
        if vali:
            time.sleep(vali)
    muuttui = bool(haettu or puuttuvia)
    if muuttui:
        _kirjoita_indeksi(valimuisti, I)
    # julkaisu: kuvat ja kuvaus
    lahde = os.path.join(valimuisti, KERROS)
    if os.path.isdir(lahde):
        shutil.copytree(lahde, os.path.join(sivu, "kartta", KERROS), dirs_exist_ok=True)
    rivit, yht_puuttuu = [], 0
    for a in A:
        ts = laatat_alueelle(a["alue"], *a["z"])
        valmiit = [t for t in ts if avain(t) in I["tiilet"] and os.path.exists(polku(valimuisti, t))]
        kt = sum(os.path.getsize(polku(valimuisti, t)) for t in valmiit) / 1024
        ei = sum(1 for t in ts if avain(t) in I["puuttuvat"])
        yht_puuttuu += len(ts) - len(valmiit) - ei
        rivit.append({"nimi": a["nimi"], "otsikko": a["otsikko"], "alue": a["alue"], "zmin": a["z"][0], "zmax": a["z"][1],
                      "tiilia": len(ts), "valmiina": len(valmiit), "ei_kuvaa": ei, "kt": round(kt)})
    uusin = max(I["tiilet"].values(), default=None)
    kk = f"{uusin[5:7]}/{uusin[:4]}" if uusin else None
    kuvaus = {"versio": VERSIO, "luotu": nyt.strftime("%Y-%m-%dT%H:%M:%SZ"), "kerros": KERROS, "lahde": LAHDE,
              "lisenssi": LISENSSI, "lisenssi_url": LISENSSI_URL, "aineisto_kk": kk,
              "nimeaminen": f"Sisältää Maanmittauslaitoksen Taustakarttasarjan {kk} aineistoa" if kk else None, "polku": f"kartta/{KERROS}/{{z}}/{{x}}/{{y}}.png", "paivitys_vrk": PAIVITYS_VRK,
              "alueet": rivit, "haettu_ajossa": haettu, "kesken": yht_puuttuu}
    os.makedirs(os.path.join(sivu, "data"), exist_ok=True)
    with open(os.path.join(sivu, "data", "kartta.json"), "w", encoding="utf-8") as f:
        json.dump(kuvaus, f, ensure_ascii=False, separators=(",", ":"))
    loki(f"karttakuvat: haettu {haettu}, ei kuvaa {puuttuvia}, jonossa {len(jono)}, kesken yhteensä {yht_puuttuu}"
         + (f"; pysähtyi: {pysahtyi}" if pysahtyi else "")
         + " | " + ", ".join(f"{r['nimi']} {r['valmiina']}/{r['tiilia']} ({r['kt'] // 1024} Mt)" for r in rivit))
    return {"haettu": haettu, "puuttuu": puuttuvia, "muuttui": muuttui, "pysahtyi": pysahtyi, "kesken": yht_puuttuu}


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    valimuisti = a[0] if len(a) > 0 else "kartta_valimuisti"
    sivu = a[1] if len(a) > 1 else "_site"
    def luku(nimi, oletus, ala, yla, tyyppi=float):
        try:
            return max(ala, min(yla, tyyppi(os.environ.get(nimi, oletus))))
        except ValueError:
            return oletus
    enint = luku("KARTTA_MAX", MAX_AJO, 0, 20000, int)
    aika_s = int(luku("KARTTA_AIKA_MIN", AIKARAJA_S / 60, 1, 300) * 60)
    vali = luku("KARTTA_VALI", VALI, VALI, 10)          # ei koskaan nopeammin kuin 0,4 s
    print(f"karttakuvat: enintään {enint} kuvaa, {aika_s // 60} min, väli {vali} s")
    tulos = paivita(valimuisti, sivu, api=os.environ.get("MML_API_KEY") or None, max_ajo=enint, vali=vali, aikaraja_s=aika_s)
    ulos = os.environ.get("GITHUB_OUTPUT")
    if ulos:
        with open(ulos, "a", encoding="utf-8") as f:
            f.write(f"muuttui={'true' if tulos['muuttui'] else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
