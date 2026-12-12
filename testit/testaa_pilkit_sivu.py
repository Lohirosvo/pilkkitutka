"""Pilkkilista selaimessa (v1, 12.12.2026, sovellus v030): uuden reiän oletus Pilkkipajan Pommi, morrin paino 1–5 g
(oletus 5 g), valinta tallentuu reikään ja muistiin, vanhat avaimet näkyvät oikein ja asetusten kertasiirto
('tasapaino' -> 'pommi', 'morri' -> 'morri5') tehdään vain kerran. Ulkoiset osoitteet estetty, ei konsolivirheitä."""
import json, os, shutil, sys, tempfile, threading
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
VALITTU = "[...document.querySelectorAll('#k-reika [data-%s].valittu')].map(b => b.textContent)"
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki", service_workers="block")
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        s = ctx.new_page(); s.clock.set_fixed_time(datetime(2026, 12, 12, 10, tzinfo=timezone.utc))
        s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
        s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
        osoite = f"http://127.0.0.1:{srv.server_port}/index.html"
        s.goto(osoite); s.evaluate("localStorage.clear()"); s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000)
        s.click("nav button[data-ruutu=kartta]"); s.wait_for_timeout(300)

        # 1. uusi reikä tyhjällä puhelimella: Pommi ensin ja valittuna, painorivi piilossa
        s.evaluate("avaaReikaDialogi({ lat: 62.3, lon: 21.3, t: Date.now() })")
        napit = s.evaluate("[...document.querySelectorAll('#k-reika [data-pilkki]')].map(b => b.textContent)")
        tarkista(napit[:2] == ["Pilkkipajan Pommi", "Muu tasapainopilkki"] and s.evaluate(VALITTU % "pilkki") == ["Pilkkipajan Pommi"]
                 and s.evaluate("$('r-morri').hidden"), f"oletus Pilkkipajan Pommi, painorivi piilossa: {napit}")
        # 2. Morri -> painorivi näkyviin, 5 g valittuna; 2 g -> tallennus
        s.click("#k-reika [data-pilkki=morri]")
        painot = s.evaluate("[...document.querySelectorAll('#k-reika [data-morri]')].map(b => b.textContent)")
        tarkista(s.is_visible("#r-morri") and painot == ["1 g", "2 g", "3 g", "4 g", "5 g"] and s.evaluate(VALITTU % "morri") == ["5 g"],
                 f"Morri avaa painorivin 1–5 g, oletus 5 g: {painot}")
        s.click("#k-reika [data-morri='2']")
        s.fill("#r-syv", "6.5"); s.click("#r-tallenna"); s.wait_for_timeout(300)
        r = s.evaluate("REIAT[REIAT.length - 1]")
        aset = json.loads(s.evaluate("localStorage.getItem('pilkki_asetukset')"))
        tarkista(r["pilkki"] == "morri2" and r["syvyys_m"] == 6.5 and aset["pilkki"] == "morri2" and aset["pilkitV"] == 1,
                 f"reikään ja muistiin morri2: {r['pilkki']}, {aset['pilkki']}")
        tarkista("Morri 2 g" in s.inner_text("#k-reika"), "reikäkortissa näkyy Morri 2 g")
        # 3. seuraava reikä aukeaa viimeksi käytetyllä; Morri-napin uusi painallus ei nollaa painoa; vaihto pois piilottaa rivin
        s.evaluate("avaaReikaDialogi({ lat: 62.3001, lon: 21.3, t: Date.now() })")
        tarkista(s.evaluate(VALITTU % "pilkki") == ["Morri"] and s.evaluate(VALITTU % "morri") == ["2 g"], "seuraava reikä: Morri 2 g muistista")
        s.click("#k-reika [data-pilkki=morri]")
        tarkista(s.evaluate(VALITTU % "morri") == ["2 g"], "Morri-napin painallus säilyttää valitun painon")
        s.click("#k-reika [data-pilkki=pommi]")
        tarkista(s.evaluate("$('r-morri').hidden") and s.evaluate(VALITTU % "pilkki") == ["Pilkkipajan Pommi"], "Pommiin vaihto piilottaa painorivin")
        s.click("#r-peruuta")
        # 4. vanhat avaimet: painoton morri muokkauksessa, nimet listassa
        nimet = s.evaluate("['pommi', 'tasapaino', 'morri', 'morri5', 'siika', 'outo', null].map(pilkkiNimi)")
        tarkista(nimet == ["Pilkkipajan Pommi", "Muu tasapainopilkki", "Morri", "Morri 5 g", "Siikapilkki + toukka", "outo", ""], f"näyttönimet: {nimet}")
        s.evaluate("REIAT.push({ id: 7, t: Date.now() - 3600e3, lat: 62.31, lon: 21.31, syvyys_m: 4, pilkki: 'morri', saaliit: [] }); avaaReikaDialogi({ muokattava: REIAT[REIAT.length - 1] })")
        tarkista(s.evaluate(VALITTU % "pilkki") == ["Morri"] and s.evaluate(VALITTU % "morri") == [] and s.is_visible("#r-morri"),
                 "vanha painoton morri: Morri valittuna, painoa ei arvata")
        s.click("#r-tallenna"); s.wait_for_timeout(200)
        tarkista(s.evaluate("REIAT.find(x => x.id === 7).pilkki") == "morri", "tallennus ilman painon valintaa säilyttää 'morri'")

        # 5. asetusten kertasiirto
        def siirto(tallennettu):
            s.evaluate(f"localStorage.setItem('pilkki_asetukset', {json.dumps(json.dumps(tallennettu))})"); s.reload()
            s.wait_for_selector("#k-briiffi li", timeout=15000)
            return s.evaluate("[ASET.pilkki, ASET.pilkitV]")
        tarkista(siirto({"pilkki": "tasapaino"}) == ["pommi", 1], "vanha oletus tasapaino -> pommi")
        tarkista(siirto({"pilkki": "morri"}) == ["morri5", 1], "vanha painoton morri -> morri5")
        tarkista(siirto({"pilkki": "pysty"}) == ["pysty", 1], "muu valinta säilyy")
        tarkista(siirto({"pilkki": "tasapaino", "pilkitV": 1}) == ["tasapaino", 1], "siirron jälkeen itse valittu tasapaino säilyy")
        b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR" not in x]   # testidata on osajoukko
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print(f"VIRHEITÄ: {virheita}")
sys.exit(1 if virheita else 0)
