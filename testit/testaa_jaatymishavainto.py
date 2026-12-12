"""Jäätymishavainto (v034, 12.12.2026; Hannu: Båtskäret "jäätyminen alkanut"): koordinaattien tulkinta (DMS, DM, desimaali),
tallennus vain puhelimeen, havainto valittavaksi paikaksi, jään kasvu nollasta havaintopäivästä (yläraja, ei kalibrointia),
poisto. Kello testidatan hetkeen, ulkoiset osoitteet estetty."""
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
haettu = json.load(open(os.path.join(TESTIT, "data__pilkki.json")))["haettu"]
kello = datetime.strptime(haettu, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) + timedelta(hours=2)
jaatyi = (kello - timedelta(days=3)).strftime("%Y-%m-%d")
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki", service_workers="block")
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        s = ctx.new_page(); s.clock.set_fixed_time(kello)
        s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
        s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
        s.on("dialog", lambda d: d.accept())
        s.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); s.evaluate("localStorage.clear()"); s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000)
        s.click("[data-alue=meri]"); s.click("nav button[data-ruutu=jaaturva]"); s.wait_for_timeout(300)
        # koordinaattien tulkinta
        k = s.evaluate("""[lueKoordinaatit("63°02'43.76'' N, 21°23'01.68'' E"), lueKoordinaatit("N 62°48.110' E 23°07.755'"),
                           lueKoordinaatit("63,0455 21,3838"), lueKoordinaatit("63.0455, 21.3838"), lueKoordinaatit("21.3838, 63.0455"), lueKoordinaatit("ei koordinaatteja")]""")
        oikein = lambda x, la, lo: x and abs(x["lat"] - la) < 1e-4 and abs(x["lon"] - lo) < 1e-4
        tarkista(oikein(k[0], 63.045489, 21.383800) and oikein(k[1], 62.801833, 23.129250) and oikein(k[2], 63.0455, 21.3838)
                 and oikein(k[3], 63.0455, 21.3838) and oikein(k[4], 63.0455, 21.3838) and k[5] is None, "koordinaatit: DMS, DM, desimaali pilkulla ja pisteellä, käänteinen järjestys")
        teksti = s.inner_text("#k-kasvu")
        tarkista("Jäätymishavainnot (0)" in teksti and "Tallenna jäätymishavainto" in s.inner_html("#k-kasvu"), "jään kasvu -kortissa jäätymishavainnon lomake")
        s.fill("#jh-nimi", "Båtskäret"); s.fill("#jh-pvm", jaatyi); s.fill("#jh-koord", "63°02'43.76'' N, 21°23'01.68'' E")
        s.click("#jh-tallenna"); s.wait_for_timeout(500)
        L = s.evaluate("JSON.parse(localStorage.getItem('pilkki_jaatymiset'))")
        tarkista(len(L) == 1 and L[0]["nimi"] == "Båtskäret" and abs(L[0]["lat"] - 63.045489) < 1e-5, "havainto tallentui puhelimeen (localStorage)")
        tarkista(s.evaluate("ASET.paikka") == "jh:" + str(L[0]["id"]) and s.evaluate("SIJ.nimi") == "Båtskäret"
                 and "Båtskäret (jäätyi" in s.inner_text("#paikka"), "havainnosta tuli valittu paikka")
        teksti = s.inner_text("#k-kasvu")
        if os.environ.get("KUVA"): s.locator("#k-kasvu").screenshot(path=os.environ["KUVA"])
        tarkista("Lähtö: jäätymishavainto Båtskäret" in teksti and "0 cm" in teksti and "yläraja" in teksti and "≤" in teksti,
                 f"kasvu lasketaan nollasta ylärajana: {teksti[:160]!r}")
        s.click("#k-kasvu summary"); s.click("[data-jh-poista]"); s.wait_for_timeout(400)
        tarkista(s.evaluate("JSON.parse(localStorage.getItem('pilkki_jaatymiset'))") == [] and s.evaluate("ASET.paikka") == "Åminne", "poisto palauttaa paikaksi Åminnen")
        b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
