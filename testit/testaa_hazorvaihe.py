"""v008/v009-hakuajo: hazor-tiedustelu valeverkolla (sivu -> skripti -> data-ehdokkaat), uudelleenkäyttö 30 vrk."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import sys, json, os, io, tempfile, datetime as dt
sys.path.insert(0, apu.JUURI)
import hae_pilkki as hp
virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1
SIVU = '<html data-juuri="/ice/"><head><title>Vaaralliset jääalueet</title><link href="leaflet.css" rel="stylesheet"><script src="app.js?v=3"></script></head><body><div id="kartta" data-heikotjaat="h7" data-rannit="r3"></div></body></html>'
JS = 'const t=L.tileLayer("https://hazor.iki.fi/ice/tiles/{z}/{x}/{y}.png",{maxZoom:15});fetch("data/heikot.geojson").then(r=>r.json());const r2="/ice/ranni.pmtiles";'
kutsut = []
def vale_get(url, yrityksia=3, aikaraja=90, otsakkeet=None):
    kutsut.append(url)
    if url == hp.HAZOR_SIVU: return SIVU.encode()
    if url.startswith("https://hazor.iki.fi/ice/app.js"): return JS.encode()
    if url.endswith("data/hazor/tiedustelu.json"): return b'{"vanha": true}'
    raise RuntimeError("HTTP 404")
class Vastaus(io.BytesIO):
    status = 206
    headers = {"Content-Type": "application/geo+json", "Content-Range": "bytes 0-511/123456"}
class Png(Vastaus):
    status = 200
    headers = {"Content-Type": "image/png", "Access-Control-Allow-Origin": "*"}
pyynnot = []
def vale_urlopen(req, timeout=30):
    pyynnot.append((req.full_url, dict(req.header_items())))
    if req.full_url.endswith(".png") and "/ice/heikot-jaat/" in req.full_url: return Png(b"\x89PNG\r\n\x1a\n" + b"0" * 50)
    if "/api/heikko-jaa" in req.full_url: return Png(b'{"luokka":4,"paivia":"20-39","ranni":false}')
    return Vastaus(b'{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"paivia":25}')
    def __enter__(self): return self
    def __exit__(self, *a): return False
hp.http_get = vale_get
hp.urllib.request.urlopen = vale_urlopen
hp.time.sleep = lambda s: None
with tempfile.TemporaryDirectory() as d:
    r = hp.hae_hazor_tiedustelu(d, None)
    T = json.load(open(os.path.join(d, "hazor", "tiedustelu.json")))
    urlit = [e["url"] for e in T["ehdokkaat"]]
    tarkista(T["otsikko"] == "Vaaralliset jääalueet" and "https://hazor.iki.fi/ice/app.js?v=3" in T["skriptit"], f"sivu ja skripti: {T['skriptit']}")
    tarkista("https://hazor.iki.fi/ice/tiles/{z}/{x}/{y}.png" in urlit and "https://hazor.iki.fi/ice/data/heikot.geojson" in urlit and "https://hazor.iki.fi/ice/ranni.pmtiles" in urlit,
             f"ehdokkaat: {urlit}")
    g = next(e for e in T["ehdokkaat"] if e["url"].endswith(".geojson"))
    tarkista(g.get("tila") == 206 and "geo+json" in g.get("tyyppi", "") and "FeatureCollection" in g.get("alku", "") and "fetch(" in g["konteksti"], "ehdokkaan otsakkeet, alku ja konteksti talteen")
    tarkista(r["ok"] and r["ehdokkaita"] == len(T["ehdokkaat"]) and r["polku"] == "data/hazor/tiedustelu.json", f"yhteenveto pilkki.json:iin: {r}")
    K = T["koetus"]; ko = {k["nimi"]: k for k in K["kohteet"]}
    tarkista(K["data_juuri"] == "/ice/" and K["data_heikotjaat"] == "h7" and K["data_rannit"] == "r3", f"sivun attribuutit: {K['data_juuri']} {K['data_heikotjaat']} {K['data_rannit']}")
    tarkista(ko["heikot-jaat"]["url"] == "https://hazor.iki.fi/ice/heikot-jaat/12/2291/1120.png" and ko["heikot-jaat"]["png"] is True and ko["heikot-jaat"]["acao"] == "*",
             f"laattakoe Petolahden kohdalta: {ko['heikot-jaat']}")
    tarkista("luokka" in ko["api"]["vastaus"] and ko["vaylarannit"]["png"] is False, "api-vastaus talteen, ei-PNG tunnistetaan")
    tarkista(all(h.get("Origin") == "https://lohirosvo.github.io" for u, h in pyynnot if "/ice/api/" in u or "/heikot-jaat/" in u), "Origin-otsake mukana (CORS-koe)")
    tarkista(r["kv"] == 2 and r["acao"]["heikot-jaat"] == "*", f"yhteenvedossa kv ja acao: {r.get('acao')}")
    kutsut.clear()
    r2 = hp.hae_hazor_tiedustelu(d, r)
    tarkista(r2 is r and kutsut == [hp.SIVU + "data/hazor/tiedustelu.json"], f"alle 30 vrk: ei kutsuja hazoriin, tiedosto julkaisusta ({kutsut})")
    vanha = dict(r, haettu=hp.iso(hp.nyt_utc() - dt.timedelta(days=31))); kutsut.clear()
    hp.hae_hazor_tiedustelu(d, vanha)
    tarkista(kutsut[0] == hp.HAZOR_SIVU, "yli 30 vrk: uusi tiedustelu")
    kutsut.clear(); vanha_kv1 = {k: v for k, v in r.items() if k != "kv"}
    hp.hae_hazor_tiedustelu(d, vanha_kv1)
    tarkista(kutsut and kutsut[0] == hp.HAZOR_SIVU, "v008:n tiedustelu (ei kv:tä) tehdään uudelleen koetuksen kanssa")
print("VIRHEITÄ:", virheita)
