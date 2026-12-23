"""hae_karttakuvat.py v1: valepalvelin (WMTS GetTile), ilman avainta, enintään max_ajo kuvaa, pienet zoomit ensin, 404 -> ei kuvaa,
väärä avain pysäyttää, palvelinvirheet pysäyttävät, 60 vrk päivitys, avain ei näy lokissa, julkaisu ja kartta.json."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import json, os, sys, tempfile, threading, urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, JUURI)
import hae_karttakuvat as K

virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1

AVAIN = "salainen-testiavain-123"
TILA = {"virhe500": False, "pyynnot": []}
class Vale(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query)); TILA["pyynnot"].append(q)
        def vastaa(koodi, runko, tyyppi="text/plain"):
            self.send_response(koodi); self.send_header("Content-Type", tyyppi); self.end_headers(); self.wfile.write(runko)
        if q.get("api-key") != AVAIN: return vastaa(403, ("Forbidden for " + self.path).encode())   # kaiuttaa pyynnön, avain mukana
        if TILA["virhe500"]: return vastaa(500, b"palvelin nurin")
        if q.get("LAYER") != "taustakartta" or q.get("TILEMATRIXSET") != "WGS84_Pseudo-Mercator" or q.get("REQUEST") != "GetTile":
            return vastaa(400, b"bad params")
        x, y = int(q["TILECOL"]), int(q["TILEROW"])
        if (x + y) % 7 == 0: return vastaa(404, b"no tile")
        vastaa(200, K.PNG + f"{q['TILEMATRIX']}/{x}/{y}".encode(), "image/png")
srv = ThreadingHTTPServer(("127.0.0.1", 0), Vale); threading.Thread(target=srv.serve_forever, daemon=True).start()
OS = f"http://127.0.0.1:{srv.server_port}/avoin/wmts"
ALUE = [{"nimi": "testi", "otsikko": "Testi", "alue": {"lat_min": 63.20, "lat_max": 63.30, "lon_min": 21.30, "lon_max": 21.45}, "z": (8, 11)}]
kaikki = K.laatat_alueelle(ALUE[0]["alue"], 8, 11)
odotetut_ei = sum(1 for t in kaikki if (t[1] + t[2]) % 7 == 0)
print(f"     testialueella {len(kaikki)} laattaa, joista {odotetut_ei} ilman kuvaa")
vm, sivu = tempfile.mkdtemp(), tempfile.mkdtemp()
loki = []
aja = lambda **k: K.paivita(vm, sivu, osoite=OS, vali=0, loki=loki.append, alue_lista=ALUE, **k)

# laattakaava
import math
riippumaton = lambda lat, lon, z: (int((lon + 180) / 360 * 2 ** z), int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * 2 ** z))
tarkista(K.laatta(63.10, 21.40, 14) == riippumaton(63.10, 21.40, 14) == (9165, 4461) and K.laatta(0.0, 0.0, 1) == (1, 1), f"laattakaava = OSM-wikin kaava {K.laatta(63.10, 21.40, 14)}")
# 1. ilman avainta
r = aja(api=None)
kj = json.load(open(os.path.join(sivu, "data", "kartta.json")))
tarkista(r["haettu"] == 0 and not r["muuttui"] and not TILA["pyynnot"] and any("MML_API_KEY puuttuu" in x for x in loki), "ilman avainta ei pyyntöjä, varoitus lokissa")
tarkista(kj["nimeaminen"] is None and kj["alueet"][0]["valmiina"] == 0 and kj["alueet"][0]["tiilia"] == len(kaikki) and kj["polku"] == "kartta/taustakartta/{z}/{x}/{y}.png", "kartta.json kirjoitetaan silti")
# 2. enintään max_ajo, pienet zoomit ensin
r = aja(api=AVAIN, max_ajo=5)
zt = [int(q["TILEMATRIX"]) for q in TILA["pyynnot"]]
tarkista(len(TILA["pyynnot"]) == 5 and zt == sorted(zt) and zt[0] == 8, f"5 pyyntöä, zoomit nousevasti {zt}")
tarkista(r["muuttui"] and os.path.exists(os.path.join(vm, "index.json")), "index.json kirjoitettu")
ens = K.laatat_alueelle(ALUE[0]["alue"], 8, 8)[0]
tarkista(open(os.path.join(sivu, "kartta", "taustakartta", str(ens[0]), str(ens[1]), f"{ens[2]}.png"), "rb").read().startswith(K.PNG), "kuva julkaistu sivulle oikeaan polkuun z/x/y.png")
tarkista(all(q.get("STYLE") == "default" and q.get("FORMAT") == "image/png" for q in TILA["pyynnot"]), "GetTile-parametrit")
# 3. loput
r = aja(api=AVAIN, max_ajo=1000)
kj = json.load(open(os.path.join(sivu, "data", "kartta.json"))); a = kj["alueet"][0]
kk = datetime.now(timezone.utc).strftime("%m/%Y")
tarkista(kj["aineisto_kk"] == kk and kj["nimeaminen"] == f"Sisältää Maanmittauslaitoksen Taustakarttasarjan {kk} aineistoa" and kj["lisenssi_url"].startswith("https://www.maanmittauslaitos.fi/"), f"nimeäminen MML:n ehtojen mukaan: {kj['nimeaminen']}")
tarkista(a["valmiina"] + a["ei_kuvaa"] == len(kaikki) and a["ei_kuvaa"] == odotetut_ei and kj["kesken"] == 0, f"kaikki haettu: {a['valmiina']} kuvaa + {a['ei_kuvaa']} ilman kuvaa, kesken {kj['kesken']}")
n0 = len(TILA["pyynnot"]); r = aja(api=AVAIN)
tarkista(len(TILA["pyynnot"]) == n0 and not r["muuttui"], "valmiilla alueella ei pyyntöjä eikä välimuistin tallennusta")
# 4. 60 vrk
r = aja(api=AVAIN, max_ajo=3, nyt=datetime.now(timezone.utc) + timedelta(days=59))
tarkista(len(TILA["pyynnot"]) == n0, "59 vrk: ei uusintaa")
r = aja(api=AVAIN, max_ajo=3, nyt=datetime.now(timezone.utc) + timedelta(days=61))
tarkista(len(TILA["pyynnot"]) == n0 + 3 and r["haettu"] == 3, "61 vrk: vanhimmat haetaan uudelleen, enintään max_ajo")
# 5. väärä avain
loki.clear(); n1 = len(TILA["pyynnot"])
r = aja(api="vaara-avain", max_ajo=50, nyt=datetime.now(timezone.utc) + timedelta(days=200))
tarkista(len(TILA["pyynnot"]) == n1 + 1 and "avain ei kelpaa" in (r["pysahtyi"] or ""), f"väärä avain pysäyttää heti ({r['pysahtyi']})")
# 6. avain ei lokissa vaikka palvelin kaiuttaa pyynnön
loki.clear(); TILA["virhe500"] = False
vm2 = tempfile.mkdtemp()
K.paivita(vm2, sivu, osoite=OS.replace("/avoin/wmts", "/x"), vali=0, loki=loki.append, alue_lista=ALUE, api="vaara-" + AVAIN, max_ajo=2)
tarkista(loki and not any(AVAIN[:8] in x for x in loki) and any("***" in x for x in loki), f"avain (eikä sen alkuosa) ei näy lokissa ({[x[-60:] for x in loki][:1]})")
# 7. palvelinvirheet
TILA["virhe500"] = True; n2 = len(TILA["pyynnot"])
r = K.paivita(tempfile.mkdtemp(), sivu, osoite=OS, vali=0, loki=lambda s: None, alue_lista=ALUE, api=AVAIN, max_ajo=50)
tarkista(len(TILA["pyynnot"]) == n2 + K.PERAKKAISET_VIRHEET and "peräkkäin" in (r["pysahtyi"] or ""), f"{K.PERAKKAISET_VIRHEET} palvelinvirhettä peräkkäin pysäyttää ajon")
TILA["virhe500"] = False
# 7b. aikaraja: pysähtyy, mutta hakemisto kirjoitetaan
vm3 = tempfile.mkdtemp(); n3 = len(TILA["pyynnot"])
r = K.paivita(vm3, sivu, osoite=OS, vali=0, loki=lambda s: None, alue_lista=ALUE, api=AVAIN, max_ajo=50, aikaraja_s=-1)
tarkista(len(TILA["pyynnot"]) == n3 and "aikaraja" in (r["pysahtyi"] or ""), "aikaraja ylittyy -> ei pyyntöjä, syy kerrotaan")
import time as _t
_alku = [0.0]
def _kello():
    _alku[0] += 0.4; return _alku[0]
_orig_m = K.time.monotonic; K.time.monotonic = _kello
r = K.paivita(vm3, sivu, osoite=OS, vali=0, loki=lambda s: None, alue_lista=ALUE, api=AVAIN, max_ajo=50, aikaraja_s=1)
K.time.monotonic = _orig_m
tarkista(r["haettu"] + r["puuttuu"] == 2 and r["muuttui"] and os.path.exists(os.path.join(vm3, "index.json")), f"aikarajaan asti haetut tallentuvat hakemistoon ({r['haettu']}+{r['puuttuu']})")
# 8. main ja GITHUB_OUTPUT
ulos = tempfile.mktemp(); os.environ["GITHUB_OUTPUT"] = ulos; os.environ.pop("MML_API_KEY", None)
_orig = K.alueet; K.alueet = lambda: ALUE
K.main([vm, tempfile.mkdtemp()]); K.alueet = _orig
tarkista(open(ulos).read().strip() == "muuttui=false", "main(): ilman avainta muuttui=false GITHUB_OUTPUTiin")
# 8b. pitkä ajo: ympäristömuuttujat ja välitallennus
_kutsut = []
_orig_p = K.paivita; K.paivita = lambda *a, **k: (_kutsut.append(k), {"muuttui": False})[1]
os.environ.update({"KARTTA_MAX": "20000", "KARTTA_AIKA_MIN": "300", "KARTTA_VALI": "1.1"}); K.main([tempfile.mkdtemp(), tempfile.mkdtemp()])
os.environ.update({"KARTTA_MAX": "x", "KARTTA_AIKA_MIN": "9999", "KARTTA_VALI": "0.01"}); K.main([tempfile.mkdtemp(), tempfile.mkdtemp()])
K.paivita = _orig_p
for k in ("KARTTA_MAX", "KARTTA_AIKA_MIN", "KARTTA_VALI"): os.environ.pop(k)
tarkista((_kutsut[0]["max_ajo"], _kutsut[0]["aikaraja_s"], _kutsut[0]["vali"]) == (20000, 18000, 1.1)
         and (_kutsut[1]["max_ajo"], _kutsut[1]["aikaraja_s"], _kutsut[1]["vali"]) == (K.MAX_AJO, 18000, 0.4),
         f"pitkä ajo 300 min / 1,1 s; rajat: aika enintään 300 min, väli vähintään 0,4 s ({[(x['max_ajo'], x['aikaraja_s'], x['vali']) for x in _kutsut]})")
_orig_v = K.VALITALLENNUS; K.VALITALLENNUS = 3; vm4 = tempfile.mkdtemp(); _kirj = []
_orig_k = K._kirjoita_indeksi; K._kirjoita_indeksi = lambda v, I: (_kirj.append(len(I["tiilet"])), _orig_k(v, I))
K.paivita(vm4, sivu, osoite=OS, vali=0, loki=lambda s: None, alue_lista=ALUE, api=AVAIN, max_ajo=8)
K._kirjoita_indeksi = _orig_k; K.VALITALLENNUS = _orig_v
tarkista(_kirj[:2] == [3, 6] and json.load(open(os.path.join(vm4, "index.json")))["tiilet"], f"välitallennus kuvamäärin {_kirj}")
# 9. oikeat alueet: tarkkuus ja määrä
A = K.alueet(); kaikki_oikeat = set()
for x in A: kaikki_oikeat |= set(K.laatat_alueelle(x["alue"], *x["z"]))
tarkista([(x["nimi"], x["z"]) for x in A] == [("etela", (8, 14)), ("keski", (8, 14)), ("pohjoinen", (8, 14)), ("lappajarvi", (8, 15)), ("hirvijarvi_varpula", (8, 15)), ("kyrkosjarvi", (8, 15))]
         and 11000 < len(kaikki_oikeat) < 13000, f"oikeat alueet: meri z8–14, järvet z8–15, {len(kaikki_oikeat)} eri laattaa")
srv.shutdown()
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
