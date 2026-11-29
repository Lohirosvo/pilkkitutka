"""hae_purot.py v1: valepalvelin (OGC API Features), sivutus next-linkeillä, limit-varakeino, suut, 400 m verkostossa,
sivuhaara, toleranssi 20 m, saari-yhdysuoma, MultiLineString, ohitettu polygoni, paivita()-uudelleenkäyttö ja varatila."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import json, math, os, sys, tempfile, threading, urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, apu.JUURI)
import hae_purot as HP

virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1

ALUE = {"lat_min": 63.05, "lat_max": 63.15, "lon_min": 21.30, "lon_max": 21.50}
P = HP.Projektio(ALUE)
X0, Y0 = P.xy(21.40, 63.10)
def ll(x, y):           # paikalliset metrit (0,0 = ranta) -> [lon, lat]
    lat, lon = P.latlon(X0 + x, Y0 + y); return [lon, lat]
def viiva(*pts, n=1):   # välipisteitä n kpl per jana
    out = []
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        for k in range(n):
            out.append(ll(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n))
    out.append(ll(*pts[-1])); return out
def kohde(geom, tyyppi="Virtavesi alle 2 m"):
    return {"type": "Feature", "properties": {"localType": tyyppi, "InspireId_localId": 1}, "geometry": geom}
L = lambda *pts, n=1, t="Virtavesi alle 2 m": kohde({"type": "LineString", "coordinates": viiva(*pts, n=n)}, t)

VIRTA = [
    L((0, 0), (300, 0), n=3),                 # A: suu rannassa
    L((300, 0), (800, 0), n=5, t="Virtavesi 2-5 m"),
    L((300, 300), (300, 0), n=3),             # A:n sivuhaara (piirretty liittymää kohti)
    L((2000, 500), (2600, 500), n=2),         # C: sisämaan oja
    L((15, 1000), (415, 1000), n=4),          # D: pää 15 m rannasta
    L((35, 1500), (435, 1500), n=4),          # F: pää 35 m rannasta -> ei
    L((-500, -1000), (0, -1000), n=5),        # E: saaresta mantereelle, molemmat päät rannassa
    L((0, -1500), (1000, -1500), n=10),       # G: pitkä yksi viiva
    kohde({"type": "Polygon", "coordinates": [[ll(0, 0), ll(10, 0), ll(10, 10), ll(0, 0)]]}),
]
RANTA = [
    {"type": "Feature", "properties": {}, "geometry": {"type": "LineString", "coordinates": viiva((0, -2000), (0, 2000), n=40)}},
    {"type": "Feature", "properties": {}, "geometry": {"type": "MultiLineString", "coordinates": [viiva((-500, -1100), (-500, -900), n=2), viiva((-600, 0), (-550, 0))]}},
]
PYYNNOT = []

class Kasittelija(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        PYYNNOT.append((u.path, q))
        kokoelma = u.path.split("/")[-2]
        data = {"watercourse": VIRTA, "landwaterboundary": RANTA}.get(kokoelma)
        if data is None: self.send_response(404); self.end_headers(); return
        if int(q.get("limit", "10")) > 5000 or "bbox" not in q:
            self.send_response(400); self.end_headers(); self.wfile.write(b'{"error":"limit"}'); return
        alku = int(q.get("next", "0")); sivu = 3
        j = {"type": "FeatureCollection", "features": data[alku:alku + sivu], "numberReturned": len(data[alku:alku + sivu]), "links": []}
        if alku + sivu < len(data):
            j["links"].append({"rel": "next", "href": f"http://127.0.0.1:{self.server.server_port}{u.path}?next={alku + sivu}"})
        b = json.dumps(j).encode(); self.send_response(200); self.send_header("Content-Type", "application/geo+json"); self.end_headers(); self.wfile.write(b)

srv = ThreadingHTTPServer(("127.0.0.1", 0), Kasittelija); threading.Thread(target=srv.serve_forever, daemon=True).start()
API = f"http://127.0.0.1:{srv.server_port}/collections/"
loki = []
uusi, virhe = HP.hae_alue(ALUE, loki=loki.append, api=API)
for r in loki: print("     " + r[:220])
tarkista(uusi is not None and virhe is None, f"haku onnistui ({virhe})")
tarkista(any("limit=10000 hylättiin" in r for r in loki), "limit 10000 hylättiin -> pienempi sivukoko")
sivut = [q for p, q in PYYNNOT if "watercourse" in p]
tarkista(len([q for q in sivut if q.get("limit") == "5000"]) == 3, f"virtavedet 3 sivua next-linkeillä ({len(sivut)} pyyntöä)")
tarkista(all("bbox" in q and q.get("limit") == "5000" for q in sivut if "next" in q), "next-pyyntöihin lisätty bbox ja limit")
t = uusi["tilasto"]
tarkista(t["viivoja"] == 8 and t["ohitettu"] == {"Polygon": 1}, f"8 viivaa, polygoni ohitettu ({t['viivoja']}, {t['ohitettu']})")
tarkista(t["suita"] == 5, f"5 suuta (A, D, E×2, G): {t['suita']}")
tarkista(t["paat_rantaan"] == {"≤1 m": 4, "1–5 m": 0, "5–20 m": 1, "20–50 m": 1, "> 50 m": 7}, f"päiden jakauma {t['paat_rantaan']}")
tarkista(len(uusi["suut"]) == 10, f"suut pisteinä 5 kpl ({len(uusi['suut']) // 2})")
# puretaan viivat takaisin metreiksi
o, kk = uusi["origo"], uusi["kerroin"]
def pura(k):
    x = y = 0; out = []
    for i in range(0, len(k), 2):
        x += k[i]; y += k[i + 1]; lat, lon = o[0] + y / kk, o[1] + x / kk
        px, py = P.xy(lon, lat); out.append((px - X0, py - Y0))
    return out
pal = [(pura(l["k"]), l["l"]) for l in uusi["linjat"]]
def pituus(xy): return sum(math.hypot(xy[i + 1][0] - xy[i][0], xy[i + 1][1] - xy[i][1]) for i in range(len(xy) - 1))
def alueella(ehto): return sum(pituus(xy) for xy, _ in pal if all(ehto(x, y) for x, y in xy))
A = alueella(lambda x, y: -5 <= y <= 305 and -5 <= x <= 805)
tarkista(abs(A - 500) < 4, f"A: 300 + 100 (jatko) + 100 (sivuhaara) = {A:.1f} m")
jatko = [xy for xy, l in pal if l == 2]
tarkista(len(jatko) == 1 and abs(pituus(jatko[0]) - 100) < 3 and max(x for x, _ in jatko[0]) < 405, f"2–5 m jatko 100 m liittymästä ({[round(pituus(x)) for x in jatko]})")
tarkista(abs(alueella(lambda x, y: 995 <= y <= 1005) - 400) < 3, "D (15 m rannasta) mukana kokonaan 400 m")
tarkista(alueella(lambda x, y: 1495 <= y <= 1505) == 0, "F (35 m rannasta) ei mukana")
tarkista(alueella(lambda x, y: x > 1900) == 0, "sisämaan oja C ei mukana")
tarkista(abs(alueella(lambda x, y: -1005 <= y <= -995) - 500) < 3, "E saaresta mantereelle kokonaan 500 m")
G = alueella(lambda x, y: -1505 <= y <= -1495)
tarkista(abs(G - 400) < 3, f"G katkaistu 400 m:iin ({G:.1f})")
tarkista(uusi["alue"] == ALUE and uusi["versio"] == HP.VERSIO and uusi["lahde"].startswith("© Maanmittauslaitos"), "metatiedot")

# ---- paivita(): uudelleenkäyttö, versio, varatila
class Sivu(BaseHTTPRequestHandler):
    tiedosto = None
    def log_message(self, *a): pass
    def do_GET(self):
        if Sivu.tiedosto is None: self.send_response(404); self.end_headers(); return
        b = json.dumps(Sivu.tiedosto).encode(); self.send_response(200); self.end_headers(); self.wfile.write(b)
ss = ThreadingHTTPServer(("127.0.0.1", 0), Sivu); threading.Thread(target=ss.serve_forever, daemon=True).start()
SIVU = f"http://127.0.0.1:{ss.server_port}/data/purot/x/"
kansio = tempfile.mkdtemp()
tuore = dict(uusi, luotu=(datetime.now(timezone.utc) - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ"))
Sivu.tiedosto = tuore; PYYNNOT.clear()
r = HP.paivita(kansio, SIVU, loki=lambda s: None, alue=ALUE, api=API)
tarkista(r["tila"] == "ok" and r["luotu"] == tuore["luotu"] and not PYYNNOT, f"alle 30 vrk vanha käytetään, MML:ää ei kysytä ({r})")
Sivu.tiedosto = dict(tuore, versio=0); PYYNNOT.clear()
r = HP.paivita(kansio, SIVU, loki=lambda s: None, alue=ALUE, api=API)
tarkista(r["tila"] == "ok" and r["luotu"] != tuore["luotu"] and PYYNNOT, "vanha versio -> haetaan uudelleen")
Sivu.tiedosto = dict(tuore, luotu="2026-09-01T00:00:00Z")
r = HP.paivita(kansio, SIVU, loki=lambda s: None, alue=ALUE, api="http://127.0.0.1:9/collections/")
tarkista(r["tila"] == "vanha" and r["luotu"] == "2026-09-01T00:00:00Z" and os.path.exists(os.path.join(kansio, "purot.json")), f"haku kaatuu -> vanha tiedosto säilyy ({r.get('viesti', '')[:60]})")
Sivu.tiedosto = dict(tuore, alue={"lat_min": 1, "lat_max": 2, "lon_min": 3, "lon_max": 4})
r = HP.paivita(tempfile.mkdtemp(), SIVU, loki=lambda s: None, alue=ALUE, api="http://127.0.0.1:9/collections/")
tarkista(r["tila"] == "virhe", "eri alueen tiedostoa ei käytetä varalla")
koko = len(json.dumps(uusi, separators=(",", ":")))
print(f"     purot.json testialueelta {koko} tavua, {len(uusi['linjat'])} viivaa")
srv.shutdown(); ss.shutdown()
print("VIRHEITÄ:", virheita)
