"""Kolmen paikan vertailu selaimessa (v1, 26.12.2026): paikat napauttamalla, taulukko, järjestys tiedolla ja nuolilla, lähtö kartalta,
oma syvyys, neulan napautus, piirtotilojen vuorottelu, tallennus sivun uudelleenlatauksen yli ja alueittain. Puhelimen koko 390 x 844.
Kello 12.12.2026, testidata. Ulkoiset osoitteet estetty."""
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
        s.on("dialog", lambda d: d.accept())
        s.click("[data-alue=meri]"); s.click("nav button[data-ruutu=kartta]"); s.wait_for_timeout(500)
        def napauta(lat, lon):
            xy = s.evaluate("([la, lo]) => { const [x, y] = KARTTA.ruutu(la, lo), r = $('kartta').getBoundingClientRect(); return [r.left + x, r.top + y]; }", [lat, lon])
            s.mouse.click(xy[0], xy[1]); s.wait_for_timeout(120)
        def jarj(): return s.evaluate("[...document.querySelectorAll('#k-vertailu .vt-neula')].map(x => x.textContent).join('')")
        def kortti(): return s.inner_text("#k-vertailu")
        tarkista("Aseta paikat kartalta" in kortti() and s.evaluate("KARTTA.vertailu.length === 0"), "tyhjä vertailu: ohje ja nappi")
        s.evaluate("KARTTA.keskita(62.973, 21.42, 12.6)")
        s.click("#vt-aseta"); s.wait_for_timeout(600)
        tarkista(s.evaluate("VT_PIIRTO === 'A' && KARTTA.vainNapautus") and "Napauta paikka A" in s.inner_text("#salmityokalu"), "nappi avaa napautustilan paikasta A")
        napauta(62.9731, 21.4019)                                  # Norrskärshålet
        tarkista(s.evaluate("VT_PIIRTO === 'B'") and "1/3" in s.inner_text("#salmityokalu"), "napautus asettaa A:n ja siirtyy B:hen")
        napauta(62.9680, 21.4500); napauta(62.9640, 21.4420); s.wait_for_timeout(500)
        tarkista(s.evaluate("VT_PIIRTO === null && !KARTTA.vainNapautus && $('salmityokalu').hidden") and jarj() == "ABC", "kolmas napautus päättää tilan, sarakkeet A, B, C")
        t = kortti()
        tarkista("paikka on virtapaikalla: Norrskärshålet" in t and s.locator("#k-vertailu .vt-paa.osuu").count() == 1 and s.evaluate("KARTTA.vertailu[0].osuu && !KARTTA.vertailu[1].osuu"),
                 "A on virtapaikalla: varoitus, punainen kehys ja punainen neula vain A:lla")
        tarkista("ei kerro, kantaako jää" in t and "Kulkuaika" in t and "min" in t and "Valittu paikka: Åminne" in t, "matka ja kulkuaika lähtöpaikasta, jäävaraus näkyy")
        tarkista("Lähtö on virtapaikalla: Åminnen sataman edusta" in t and t.count("Åminnen sataman edusta") == 1, "lähdön virtapaikka kerrotaan kerran, ei joka sarakkeessa")
        km = s.evaluate("vtLaske().rivit.map(r => [r.k, r.km])"); s.click("[data-vt-tapa=lahin]")
        tarkista(jarj() == "".join(k for k, _ in sorted(km, key=lambda x: x[1])) and jarj() != "ABC", f"lähin ensin: {jarj()} {[(k, round(x, 2)) for k, x in km]}")
        tarkista("⚠" in kortti() and s.evaluate("vtLaske().rivit.at(-1).k") == "A", "varoitus säilyy sarakkeessa järjestyksestä riippumatta")
        ed = jarj(); s.click(f"[data-vt-siirra={ed[2]}][data-vt-s='-1']")
        tarkista(jarj() == ed[0] + ed[2] + ed[1] and s.evaluate("vt().tapa === 'oma'"), f"nuoli siirtää näkyvästä järjestyksestä {ed} -> {jarj()} ja vaihtaa omaan järjestykseen")
        # oma syvyys paneelista
        s.click("[data-vt-avaa=B]"); s.wait_for_timeout(700)
        tarkista("Paikka B" in s.inner_text("#karttapaneeli"), "sarakkeen kirjain avaa paikan paneelin")
        s.fill("#vt-syv", "4.2"); s.click("#vt-tallenna"); s.wait_for_timeout(150)
        tarkista("4,2 m" in kortti() and "syötit itse" in kortti(), "käsin syötetty syvyys näkyy taulukossa")
        s.click("[data-vt-tapa=matalin]")
        tarkista(jarj()[0] == "B" and "Tieto puuttuu" in kortti(), "matalin ensin: B ensin, syvyydettömät viimeisenä ja kerrotaan")
        # neulan napautus (pää 21 px kärjen yläpuolella)
        xy = s.evaluate("(() => { const p = KARTTA.vertailu.find(x => x.k === 'C'), [x, y] = KARTTA.ruutu(p.lat, p.lon), r = $('kartta').getBoundingClientRect(); return [r.left + x, r.top + y - 21]; })()")
        s.evaluate("$('karttakehys').scrollIntoView({ block: 'start' })"); s.wait_for_timeout(100)
        xy = s.evaluate("(() => { const p = KARTTA.vertailu.find(x => x.k === 'C'), [x, y] = KARTTA.ruutu(p.lat, p.lon), r = $('kartta').getBoundingClientRect(); return [r.left + x, r.top + y - 21]; })()")
        s.mouse.click(xy[0], xy[1]); s.wait_for_timeout(700)
        tarkista("Paikka C" in s.inner_text("#karttapaneeli"), "neulan napautus avaa paikan C")
        ennen = s.evaluate("vt().p.C.lat"); s.click("#vt-uusi"); s.wait_for_timeout(600); napauta(62.9660, 21.4600); s.wait_for_timeout(300)
        tarkista(abs(s.evaluate("vt().p.C.lat") - 62.9660) < 2e-4 and ennen != s.evaluate("vt().p.C.lat") and s.evaluate("VT_PIIRTO === null"), "Vaihda kohtaa siirtää vain C:n")
        # lähtö kartalta
        s.select_option("#vt-lahto", "uusi"); s.wait_for_timeout(600)
        tarkista(s.evaluate("VT_PIIRTO === 'L'") and "Napauta lähtöpaikka" in s.inner_text("#salmityokalu"), "lähdön voi napauttaa kartalta")
        napauta(62.9640, 21.4500); s.wait_for_timeout(300)
        tarkista(s.evaluate("vt().lahto === 'kartta' && vtLaske().rivit.every(r => r.km < 3)") and "Kartalta napautettu lähtö" in kortti(), "matkat lasketaan napautetusta lähdöstä")
        # muut piirtotilat eivät jää päällekkäin
        s.click("#vt-tyhjenna"); s.wait_for_timeout(150); s.click("#vt-aseta"); s.wait_for_timeout(300); s.evaluate("aloitaSalmi()")
        tarkista(s.evaluate("VT_PIIRTO === null && !!SALMI_PIIRTO && KARTTA.vainNapautus"), "salmen mittaus päättää vertailun napautuksen")
        s.evaluate("aloitaVt()"); tarkista(s.evaluate("VT_PIIRTO === 'A' && !SALMI_PIIRTO && !!KARTTA.vainNapautus && !$('salmityokalu').hidden"), "ja päinvastoin")
        s.wait_for_timeout(500); napauta(62.9680, 21.4300); s.click("#vt-valmis"); s.wait_for_timeout(100)
        tarkista(jarj() == "A" and "Lisää paikka B" in kortti() and s.evaluate("!KARTTA.vainNapautus"), "Valmis kesken: yksi paikka jää, lisäys jatkuu B:stä")
        # GPS kotona (yli 30 km): ei kulkuaikaa
        s.wait_for_function("GPS !== null", timeout=8000); s.evaluate("korttiVertailu()"); s.select_option("#vt-lahto", "gps"); s.wait_for_timeout(150)
        tarkista("yli 30 km: valitse lähtö rannasta" in kortti(), "GPS kotona: ei harhaanjohtavaa kulkuaikaa")
        # järvi: omat paikat, syvyys ruudukosta, ei virtausta; tallennus
        s.click("[data-alue=varpula]"); s.wait_for_timeout(900)
        tarkista("Aseta paikat kartalta" in kortti(), "järvellä oma vertailu (tyhjä)")
        s.evaluate("KARTTA.keskita(62.7975, 23.1437, 15)"); s.click("#vt-aseta"); s.wait_for_timeout(600); napauta(62.7975, 23.1437); napauta(62.7985, 23.1450); s.click("#vt-valmis"); s.wait_for_timeout(200)
        t = kortti(); tarkista("Virtaus nyt" not in t and "ei ole virtausmallia" in t and s.evaluate("vtLaske().rivit.every(r => r.syv != null)") and "Valitse lähtö" in t,
                 "järvellä syvyys kartasta, ei virtausriviä, lähtö pyydetään: " + s.evaluate("vtLaske().rivit.map(r => r.syvyys.teksti).join(', ')"))
        s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000); s.click("nav button[data-ruutu=kartta]"); s.wait_for_timeout(700)
        tarkista(jarj() == "AB" and s.evaluate("Object.keys(VERTAILU.meri.p).join('') === 'A'"), "paikat säilyvät uudelleenlatauksessa, alueet erikseen")
        levea = s.evaluate("(() => { const k = $('k-vertailu'); return k.scrollWidth - k.clientWidth; })()"); tarkista(levea <= 0, f"kortti mahtuu 390 px:n näyttöön (yli {levea} px)")
        s.set_viewport_size({"width": 340, "height": 700}); s.wait_for_timeout(200)
        levea = s.evaluate("(() => { const k = $('k-vertailu'); return k.scrollWidth - k.clientWidth; })()"); tarkista(levea <= 0, f"ja 340 px:n näyttöön (yli {levea} px)")
        b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
