"""Varpulan top 3 selaimessa (v1, 12.12.2026): kortti ja kuusi merkkiä vain Varpulassa, rivin napautus siirtää kartan
ja avaa paneelin, merkin napautus avaa saman paneelin, Top 3 -kerrosnappi vain Varpulassa, ei konsolivirheitä.
Kello 12.12.2026, testidata (lumi testit/data__pilkki.json). Ulkoiset osoitteet estetty."""
import os, shutil, sys, tempfile, threading
from datetime import datetime, timezone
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
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki", service_workers="block",
                            geolocation={"latitude": 62.79, "longitude": 22.84, "accuracy": 6}, permissions=["geolocation"])
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        s = ctx.new_page(); s.clock.set_fixed_time(datetime(2026, 12, 12, 10, tzinfo=timezone.utc))
        s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
        s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
        s.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); s.evaluate("localStorage.clear()"); s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000)
        s.click("[data-alue=meri]"); s.click("nav button[data-ruutu=kartta]"); s.wait_for_timeout(500)
        tarkista(s.evaluate("$('k-varpula').hidden && KARTTA.vinkit.length === 0") and s.locator("[data-kerros=vinkit]").count() == 0,
                 "merellä ei top 3 -korttia, merkkejä eikä kerrosnappia")
        s.click("[data-alue=varpula]"); s.wait_for_timeout(800)
        tarkista(not s.evaluate("$('k-varpula').hidden") and s.locator("#k-varpula li").count() == 6 and s.evaluate("KARTTA.vinkit.length") == 6
                 and s.locator("[data-kerros=vinkit]").count() == 1, "Varpulassa kortti 3 + 3 riviä, kuusi merkkiä ja Top 3 -nappi")
        teksti = s.inner_text("#k-varpula")
        tarkista("I1 Romukivien uomanpuoleinen reuna" in teksti and "P1" in teksti and "Lunta" in teksti and "ei saalistietoa" in teksti,
                 "joulukuussa I1 on Romukivien reuna; tilanne ja varaus näkyvät")
        s.click("#k-varpula li >> nth=0"); s.wait_for_timeout(400)
        k = s.evaluate("[KARTTA.lat, KARTTA.lon, KARTTA.z]")
        tarkista(abs(k[0] - 62.797483) < 1e-4 and abs(k[1] - 23.1437) < 1e-4 and k[2] >= 15 and "I1 · Ismete – arvaus" in s.inner_text("#karttapaneeli"),
                 f"rivin napautus siirtää kartan paikalle ja avaa paneelin {k}")
        s.click("#kohde-sulje")
        xy = s.evaluate("(() => { const v = KARTTA.vinkit.find(x => x.tunnus === 'P1'), [x, y] = KARTTA._vinkkiXY(v), r = $('kartta').getBoundingClientRect(); return [r.left + x, r.top + y]; })()")
        s.mouse.click(xy[0], xy[1]); s.wait_for_timeout(700)
        tarkista("P1 · Pilkki – arvaus" in s.inner_text("#karttapaneeli"), "merkin napautus avaa pilkkipaikan paneelin")
        s.click("[data-kerros=vinkit]"); s.wait_for_timeout(200)
        tarkista(s.evaluate("ASET.kerrokset.vinkit === false"), "Top 3 -nappi kytkee merkit pois")
        b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
