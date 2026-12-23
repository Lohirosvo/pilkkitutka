"""Savutesti selaimessa (v1, 29.11.2026): sivu latautuu testidatalla (data__*.json, julkista dataa 28.11.2026 + keksityt purot),
kaikki alueet × välilehdet ja viisi teemaa ilman konsolivirheitä, hätäkortti alimpana, kartta piirtyy.
Kello lukitaan testidatan hetkeen + 2 h, joten tulos ei riipu ajopäivästä. Ulkoiset osoitteet estetty.
Chrome: ympäristömuuttuja CHROME tai google-chrome / chromium polusta."""
import json, os, shutil, socket, subprocess, sys, tempfile, threading, time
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
# sivusto: varaston *.html, *.js, manifest ja kuvake + testidata
sivu = tempfile.mkdtemp()
for f in os.listdir(JUURI):
    if f.endswith((".html", ".js")) or f in ("manifest.json", "icon-192.png"):
        shutil.copy(os.path.join(JUURI, f), sivu)
# testidata on litteänä (data__purot__keski__purot.json -> data/purot/keski/purot.json), jotta testit/-kansion voi ladata
# GitHubin selainkäyttöliittymällä yhdellä kertaa ilman alikansioita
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
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki", service_workers="block",
                            geolocation={"latitude": 62.972, "longitude": 21.49, "accuracy": 6}, permissions=["geolocation"])
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        s = ctx.new_page(); s.clock.set_fixed_time(kello)
        s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
        s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
        s.goto(URL); s.evaluate("localStorage.clear()"); s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000); s.wait_for_timeout(500)
        v = s.evaluate("VERSIO"); tarkista(bool(v), f"sivu latautui, versio {v}")
        tyhjat = []
        for alue in ["meri", "lappajarvi", "varpula", "hirvijarvi", "kyrkosjarvi"]:
            s.evaluate("window.scrollTo(0, 0)"); s.click(f"[data-alue={alue}]"); s.wait_for_timeout(300)
            for ruutu in ["tilanne", "jaaturva", "kartta", "raportit"]:
                s.click(f"nav button[data-ruutu={ruutu}]"); s.wait_for_timeout(300)
                n = s.evaluate(f"document.getElementById('ruutu-{ruutu}').innerText.trim().length")
                if n < 80: tyhjat.append(f"{alue}/{ruutu} ({n})")
            tarkista(s.evaluate("KARTTA && document.getElementById('kartta').width > 0"), f"{alue}: kartta piirtyy")
        tarkista(not tyhjat, f"kaikilla alueilla ja välilehdillä sisältöä {tyhjat}")
        s.click("[data-alue=meri]"); s.click("nav button[data-ruutu=tilanne]"); s.wait_for_timeout(300)
        tarkista(s.evaluate("[...document.querySelectorAll('#ruutu-tilanne > .kortti')].pop().id") == "k-hata"
                 and "112" in s.inner_text("#k-hata") and "0294 1000" in s.inner_text("#k-hata"), "hätäkortti etusivun alimpana, meripelastus ja 112")
        teemat = []
        for t in ["eramaa", "neon", "kuura", "aurinko", "perus"]:
            s.evaluate(f"valitseTeema('{t}')"); s.wait_for_timeout(100); teemat.append(s.evaluate("document.body.dataset.teema"))
        tarkista(teemat == ["eramaa", "neon", "kuura", "aurinko", "perus"], f"teemat vaihtuvat {teemat}")
        tarkista("turvallinen" not in s.inner_text("body").lower(), "sovellus ei sano 'turvallinen'")
        b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR_FAILED" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
