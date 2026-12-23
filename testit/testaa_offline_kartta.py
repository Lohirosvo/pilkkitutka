"""Kartta ilman kenttää (v1, 29.11.2026), selaimessa service workerin kanssa:
1) puhelimen laattalista (kartta.js laatatAlueelle) = palvelimen laattalista (hae_karttakuvat.laatat_alueelle) oikeilla alueilla,
2) hakuvaihe valepalvelimesta -> sivu, 3) "Lataa puhelimeen" tallentaa kaikki kuvat, 4) kartta piirtää omat kuvat (myös venytettynä),
5) sovelluspäivitys (uusi sw.js) poistaa vanhan version välimuistin mutta säilyttää kartan, 6) palvelin alas = ilman verkkoa:
sivu ja kartta toimivat välimuistista, 7) Poista tyhjentää alueen. Ulkoiset osoitteet (OSM, hazor) estetty."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
import json, os, shutil, struct, subprocess, sys, tempfile, threading, urllib.parse, zlib
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
TESTIT = os.path.dirname(os.path.abspath(__file__)); JUURI = apu.JUURI
sys.path.insert(0, JUURI)
import hae_karttakuvat as K
virheet, virheita = [], 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1

# 1. laattalistat Python = JS
A = K.alueet()
js = subprocess.run(["node", "-e", "const K=require(process.argv[1]);const A=JSON.parse(process.argv[2]);"
                     "console.log(JSON.stringify(A.map(a=>K.laatatAlueelle(a.alue,a.z[0],a.z[1]))))", os.path.join(JUURI, "kartta.js"),
                     json.dumps([{"alue": a["alue"], "z": list(a["z"])} for a in A])], capture_output=True, text=True)
L_js = json.loads(js.stdout)
erot = [a["nimi"] for a, l in zip(A, L_js) if [list(t) for t in K.laatat_alueelle(a["alue"], *a["z"])] != l]
tarkista(not erot and len(L_js) == 6, f"puhelimen ja palvelimen laattalistat samat kaikilla kuudella alueella {erot}")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("VIRHE playwright puuttuu (pip install playwright)"); print("VIRHEITÄ: 1"); sys.exit(1)
chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")

# 2. valepalvelin antaa magentan värisiä kuvia, osa kohdista ilman kuvaa (404)
def png(r, g, b):
    raaka = b"".join(b"\x00" + bytes([r, g, b]) * 256 for _ in range(256))
    pala = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return K.PNG + pala(b"IHDR", struct.pack(">IIBBBBB", 256, 256, 8, 2, 0, 0, 0)) + pala(b"IDAT", zlib.compress(raaka)) + pala(b"IEND", b"")
KUVA = png(255, 0, 255)
class Wmts(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
        if (int(q.get("TILECOL", 0)) + int(q.get("TILEROW", 0))) % 3 == 0 and int(q.get("TILEMATRIX", 0)) == 12:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "image/png"); self.end_headers(); self.wfile.write(KUVA)
wm = ThreadingHTTPServer(("127.0.0.1", 0), Wmts); threading.Thread(target=wm.serve_forever, daemon=True).start()
sivu = tempfile.mkdtemp()
for f in os.listdir(JUURI):
    if f.endswith((".html", ".js")) or f in ("manifest.json", "icon-192.png"):
        shutil.copy(os.path.join(JUURI, f), sivu)
for f in os.listdir(TESTIT):
    if f.startswith("data__"):
        kohde = os.path.join(sivu, *f.split("__")); os.makedirs(os.path.dirname(kohde), exist_ok=True)
        shutil.copy(os.path.join(TESTIT, f), kohde)
ALUE = [{"nimi": "testi", "otsikko": "Testialue", "alue": {"lat_min": 62.94, "lat_max": 63.00, "lon_min": 21.42, "lon_max": 21.56}, "z": (8, 12)}]
r = K.paivita(tempfile.mkdtemp(), sivu, api="testi", osoite=f"http://127.0.0.1:{wm.server_port}/wmts", vali=0, loki=lambda s: None, alue_lista=ALUE)
wm.shutdown()
KJ = json.load(open(os.path.join(sivu, "data", "kartta.json"))); a0 = KJ["alueet"][0]
tarkista(a0["valmiina"] > 10 and a0["ei_kuvaa"] > 0 and a0["valmiina"] + a0["ei_kuvaa"] == a0["tiilia"], f"sivulle {a0['valmiina']} kuvaa, {a0['ei_kuvaa']} ilman kuvaa")

class Hiljainen(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Hiljainen, directory=sivu)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://localhost:{srv.server_port}/index.html"   # service worker vain https:llä tai localhostissa
haettu = json.load(open(os.path.join(TESTIT, "data__pilkki.json")))["haettu"]
kello = datetime.strptime(haettu, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) + timedelta(hours=2)
MAGENTA = """(() => { const c = document.getElementById('kartta'), g = c.getContext('2d'), d = g.getImageData(0, 0, c.width, c.height).data;
  let n = 0, k = 0; for (let i = 0; i < d.length; i += 4 * 97) { k++; if (d[i] > 200 && d[i + 1] < 80 && d[i + 2] > 200) n++; } return n / k; })()"""
VM = "caches.keys()"
LUKU = "caches.open('pilkkitutka-kartta-v1').then(c => c.keys()).then(k => k.filter(q => q.url.includes('/kartta/taustakartta/')).length)"
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki",
                            geolocation={"latitude": 62.972, "longitude": 21.49, "accuracy": 6}, permissions=["geolocation"])
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("http://127.0.0.1", "http://localhost")) else r.abort())
        s = ctx.new_page(); s.clock.set_fixed_time(kello)
        s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
        s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
        s.on("dialog", lambda d: d.accept())
        s.goto(URL); s.evaluate("localStorage.clear()")
        s.evaluate("Promise.race([navigator.serviceWorker.ready.then(() => true), new Promise(r => setTimeout(() => r(false), 8000))])"); s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000)
        tarkista(s.evaluate("!!navigator.serviceWorker.controller"), "service worker hallitsee sivua")
        s.click("nav button[data-ruutu=kartta]")
        try:   # kartta.json ja välimuistin laskenta voivat viedä hetken, kun koneella on muuta kuormaa
            s.wait_for_function("document.querySelector('#k-offline').innerText.includes('Lataa puhelimeen')", timeout=10000)
        except Exception:
            pass
        teksti = s.inner_text("#k-offline")
        tarkista("Testialue" in teksti and "Lataa puhelimeen" in teksti and f"/ {a0['valmiina']} kuvaa" in teksti, "kortti näyttää alueen ja Lataa-napin")
        # 3. lataus
        s.click("[data-klataa=testi]")
        s.wait_for_function("!KLATAUS && KVIESTI.includes('valmis')", timeout=30000); s.wait_for_timeout(300)
        n = s.evaluate(LUKU)
        tarkista(n == a0["valmiina"] and s.evaluate("KLADATTU.testi") == n, f"kaikki {a0['valmiina']} kuvaa puhelimessa ({n}), {s.evaluate('KVIESTI')}")
        tarkista(s.evaluate("caches.open('pilkkitutka-kartta-v1').then(c => c.keys()).then(k => k.some(q => q.url.endsWith('.json')))"),
                 "alueen data-tiedostot (syvyys/väylät/purot) mukana")
        if os.environ.get("KUVA"): s.locator("#k-offline").screenshot(path=os.environ["KUVA"])
        tarkista("Poista" in s.inner_text("#k-offline") and "Puhelimessa " + str(n) in s.inner_text("#k-offline"), "kortissa Puhelimessa n / n ja Poista")
        # 4. kartta piirtää omat kuvat (z12 = tarkin) ja venytettynä (z16)
        s.evaluate("KARTTA.keskita(62.97, 21.49, 12)"); s.wait_for_timeout(1200)
        m12 = s.evaluate(MAGENTA)
        s.evaluate("KARTTA.keskita(62.97, 21.49, 16)"); s.wait_for_timeout(1200)
        m16 = s.evaluate(MAGENTA)
        tarkista(m12 > 0.4 and m16 > 0.4, f"omat kuvat piirtyvät (z12 {m12:.2f}, z16 venytettynä {m16:.2f} magentaa)")
        tarkista("Maanmittauslaitoksen Taustakarttasarjan" in s.inner_text("#karttaattr"), f"nimeäminen kartalla: {s.inner_text('#karttaattr')[:90]}")
        s.evaluate("KARTTA.keskita(64.5, 24.0, 12)"); s.wait_for_timeout(600)
        tarkista("Maanmittauslaitoksen" not in s.inner_text("#karttaattr") and s.evaluate(MAGENTA) < 0.05, "alueen ulkopuolella ei omia kuvia eikä MML-nimeämistä")
        # 5. sovelluspäivitys
        sw = open(os.path.join(sivu, "sw.js"), encoding="utf-8").read()
        vanha = sw.split("const VERSIO = '")[1].split("'")[0]
        open(os.path.join(sivu, "sw.js"), "w", encoding="utf-8").write(sw.replace(vanha, "pilkkitutka-v999"))
        s.evaluate("navigator.serviceWorker.getRegistration().then(r => r.update())")
        s.wait_for_function("caches.keys().then(k => k.includes('pilkkitutka-v999'))", timeout=15000); s.wait_for_timeout(1500)
        av = s.evaluate(VM)
        tarkista("pilkkitutka-kartta-v1" in av and vanha not in av and s.evaluate(LUKU) == n, f"päivitys säilytti kartan, poisti {vanha}: {av}")
        # 6. ilman verkkoa: palvelin alas
        srv.shutdown(); srv.server_close()
        s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000)
        s.click("nav button[data-ruutu=kartta]"); s.wait_for_timeout(500)
        s.evaluate("KARTTA.keskita(62.97, 21.49, 13)"); s.wait_for_timeout(1500)
        mo = s.evaluate(MAGENTA)
        tarkista(mo > 0.4, f"ilman verkkoa sivu aukeaa ja kartta piirtyy puhelimesta ({mo:.2f} magentaa)")
        tarkista("Puhelimessa " + str(n) in s.inner_text("#k-offline"), "ilman verkkoa kortti tuntee ladatun alueen")
        # 7. poisto
        s.click("[data-kpoista=testi]"); s.wait_for_function("KVIESTI.includes('poistettu')", timeout=15000)
        tarkista(s.evaluate(LUKU) == 0 and s.evaluate("KLADATTU.testi || 0") == 0, "Poista tyhjensi alueen kuvat puhelimesta")
        b.close()
finally:
    try: srv.shutdown()
    except Exception: pass
    shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
