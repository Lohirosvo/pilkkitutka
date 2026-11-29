"""Seuranta ja mittajana selaimessa (v1, 29.11.2026; Hannu: "Saisi pysyä piste paikalla ja kartta liikkua", "mittajana").
1) jäällä (sijainti näkyvällä kartalla) seuranta alkaa itsestään ja kartta liikkuu sijainnin mukana,
2) lähennys napista ei katkaise seurantaa, 3) yhden sormen veto katkaisee, ⌖ palauttaa,
4) mittajana näkyy ja koordinaatit eivät jää lähdetekstin alle, 5) kotona (sijainti kartan ulkopuolella) kartta ei hyppää.
Kello lukitaan testidatan hetkeen. Ulkoiset osoitteet estetty."""
import json, os, shutil, sys, tempfile, threading
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
TESTIT = os.path.dirname(os.path.abspath(__file__)); JUURI = os.path.dirname(TESTIT)
virheet, virheita = [], 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("VIRHE playwright puuttuu (pip install playwright)"); print("VIRHEITÄ: 1"); sys.exit(1)
chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
sivu = tempfile.mkdtemp()
for f in os.listdir(JUURI):
    if f.endswith((".html", ".js")) or f in ("manifest.json", "icon-192.png"):
        shutil.copy(os.path.join(JUURI, f), sivu)
for f in os.listdir(TESTIT):
    if f.startswith("data__"):
        kohde = os.path.join(sivu, *f.split("__")); os.makedirs(os.path.dirname(kohde), exist_ok=True)
        shutil.copy(os.path.join(TESTIT, f), kohde)
class Hiljainen(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Hiljainen, directory=sivu)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/index.html"
haettu = json.load(open(os.path.join(TESTIT, "data__pilkki.json")))["haettu"]
kello = datetime.strptime(haettu, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) + timedelta(hours=2)
KESKI = "[KARTTA.lat, KARTTA.lon]"
lahella = lambda a, b, tol=2e-4: abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

def avaa(b, lat, lon):
    ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki", service_workers="block",
                        geolocation={"latitude": lat, "longitude": lon, "accuracy": 6}, permissions=["geolocation"])
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    s = ctx.new_page(); s.clock.set_fixed_time(kello)
    s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
    s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
    s.goto(URL); s.evaluate("localStorage.clear()"); s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000)
    s.click("[data-alue=meri]"); s.click("nav button[data-ruutu=kartta]")
    s.wait_for_function("KARTTA && GPS", timeout=10000); s.wait_for_timeout(400)
    return ctx, s

try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        # 1. jäällä Raippaluodon edustalla, meren aloitusnäkymän sisällä
        ctx, s = avaa(b, 62.975, 21.50)
        tarkista(s.evaluate("KARTTA.seuraa") and lahella(s.evaluate(KESKI), (62.975, 21.50)), f"sijainti näkyvällä kartalla -> seuranta päälle, kartta keskellä {s.evaluate(KESKI)}")
        ctx.set_geolocation({"latitude": 62.980, "longitude": 21.52, "accuracy": 6}); s.wait_for_timeout(1200)
        tarkista(lahella(s.evaluate(KESKI), (62.980, 21.52)), f"liikut -> kartta liikkuu, piste pysyy keskellä {s.evaluate(KESKI)}")
        # 2. lähennys
        z0 = s.evaluate("KARTTA.z"); s.click("#k-plus"); s.wait_for_timeout(200)
        tarkista(s.evaluate("KARTTA.seuraa") and s.evaluate("KARTTA.z") == z0 + 1 and lahella(s.evaluate(KESKI), (62.980, 21.52)),
                 "lähennys ei katkaise seurantaa, piste pysyy keskellä")
        # 3. veto katkaisee, ⌖ palauttaa
        r = s.locator("#kartta").bounding_box(); cx, cy = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
        s.mouse.move(cx, cy); s.mouse.down(); s.mouse.move(cx + 60, cy + 40, steps=6); s.mouse.up(); s.wait_for_timeout(200)
        tarkista(not s.evaluate("KARTTA.seuraa") and not lahella(s.evaluate(KESKI), (62.980, 21.52), 1e-5), "yhden sormen veto katkaisee seurannan")
        s.click("#k-minuun"); s.wait_for_timeout(200)
        tarkista(s.evaluate("KARTTA.seuraa") and lahella(s.evaluate(KESKI), (62.980, 21.52)) and "paalla" in (s.get_attribute("#k-minuun", "class") or ""),
                 "⌖ palauttaa seurannan ja nappi on korostettu")
        # 4. mittajana ja alaosan pino
        mj = s.inner_text("#mittajana").strip(); lev = s.evaluate("document.querySelector('#mittajana span').getBoundingClientRect().width")
        tarkista(mj.endswith((" m", " km")) and 40 <= lev <= 112, f"mittajana näkyy: {mj}, {lev:.0f} px")
        laatikot = s.evaluate("['mittajana','karttakoord','karttaattr'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
        pk = lambda a, b: not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
        kk = s.evaluate("(() => { const r = document.getElementById('karttakehys').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()")
        tarkista(not pk(laatikot[0], laatikot[2]) and not pk(laatikot[1], laatikot[2]) and not pk(laatikot[0], laatikot[1])
                 and all(l[3] <= kk[3] + 0.5 and l[1] >= kk[1] for l in laatikot), "mittajana, koordinaatit ja lähdeteksti eivät peitä toisiaan")
        if os.environ.get("KUVA"): s.locator("#karttakehys").screenshot(path=os.environ["KUVA"])
        ctx.close()
        # 5. kotona Seinäjoella: kartta pysyy meren näkymässä
        ctx, s = avaa(b, 62.79, 22.84)
        tarkista(not s.evaluate("KARTTA.seuraa") and lahella(s.evaluate(KESKI), (62.972, 21.488), 1e-3), f"kotona kartta ei hyppää sijaintiin {s.evaluate(KESKI)}")
        ctx.close(); b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
