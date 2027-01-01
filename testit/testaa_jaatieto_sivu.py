"""Jäätiedon tuoreus ja alue (v039, 1.1.2027, tarkastuksen löydökset): Retkeen käsin syötetty jää vain samalla alueella ja 24 h,
"Mittauksesta" nollaa myös tumman kohvan, teräsjää ja kohvajää erikseen, edellisen talven mittaus ei ole kasvun lähtö, Varpulan jää
omasta mittauksesta ja alennus koko syksyn sarjasta, Kyrkösjärven vertailutaso 81,60 m N2000 = 81,07 m N43. Ulkoiset osoitteet estetty."""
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

RETKI = """() => { korttiRetki(konteksti()); const t = document.getElementById('k-retki').innerText, J = retkiJaa(null, retkiLahdot()[0]);
  return { jaa: J.jaa, teho: J.teho, lahde: J.lahde, eiEroteltu: J.eiEroteltu, tumma: document.getElementById('rt-tumma').value, teksti: t, nollaa: !!document.getElementById('rt-nollaa') }; }"""
ASETA = "([i, v]) => { const e = document.getElementById(i); e.value = v; e.dispatchEvent(new Event('change', { bubbles: true })); }"
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="fi-FI", timezone_id="Europe/Helsinki", service_workers="block",
                            geolocation={"latitude": 62.972, "longitude": 21.488, "accuracy": 6}, permissions=["geolocation"])
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        s = ctx.new_page(); s.clock.set_fixed_time(kello)
        s.on("console", lambda m: virheet.append(m.text) if m.type == "error" else None)
        s.on("pageerror", lambda e: virheet.append("PAGEERROR " + str(e)))
        s.on("dialog", lambda d: d.accept())
        def lataa():
            s.reload(); s.wait_for_selector("#k-briiffi li", timeout=15000); s.wait_for_timeout(300)
        s.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); s.evaluate("localStorage.clear()"); lataa()
        # käsin syötetty jää: sama alue ja 24 h
        s.click("[data-alue=hirvijarvi]"); s.wait_for_timeout(200); s.evaluate(RETKI)
        s.evaluate(ASETA, ["rt-jaa", "40"]); s.evaluate(ASETA, ["rt-tumma", "20"]); r = s.evaluate(RETKI)
        tarkista(r["jaa"] == 40 and r["teho"] == 50 and "syötit itse" in r["lahde"], f"Hirvijärvi: syötetty 40 + ½·20 = {r['teho']} cm")
        s.clock.set_fixed_time(kello + timedelta(hours=23)); r = s.evaluate(RETKI)
        tarkista(r["jaa"] == 40, "23 h myöhemmin samalla alueella yhä voimassa")
        s.clock.set_fixed_time(kello + timedelta(hours=25)); r = s.evaluate(RETKI)
        tarkista(r["jaa"] is None and r["tumma"] == "" and "poistettiin" in r["teksti"], "25 h: poistettu ja kerrottu")
        s.clock.set_fixed_time(kello); s.evaluate(ASETA, ["rt-jaa", "40"]); s.click("[data-alue=meri]"); s.wait_for_timeout(200); r = s.evaluate(RETKI)
        tarkista(r["jaa"] != 40 and "Hirvijärvi" in r["teksti"], f"alueen vaihto merelle: Hirvijärven 40 cm ei seuraa mukana (nyt {r['jaa']})")
        # v038:n pysyvä syöttö ilman aikaleimaa
        s.evaluate("localStorage.setItem('pilkki_asetukset', JSON.stringify(Object.assign({}, ASET, { retki: Object.assign({}, ASET.retki, { jaa: 40, tumma: 20, jaaT: null, jaaAlue: null }) })))")
        lataa(); r = s.evaluate(RETKI); tarkista(r["jaa"] != 40 and r["tumma"] == "", "vanhan version pysyvä 40 cm poistuu")
        # oma mittaus: teräsjää ja kohvajää
        s.evaluate("() => { document.getElementById('m-jaa').value = 8; document.getElementById('m-kohvajaa').value = 5; document.getElementById('m-lumi').value = 2; document.getElementById('m-tallenna').click(); }")
        s.wait_for_function("MITTAUKSET.length === 1"); m = s.evaluate("MITTAUKSET[0]"); r = s.evaluate(RETKI)
        tarkista(m["teras_cm"] == 8 and m["jaa_cm"] == 13 and r["jaa"] == 8 and not r["eiEroteltu"], f"mittaus 8 + 5 cm: koko {m['jaa_cm']}, Retki laskee teräsjäällä {r['jaa']} cm")
        s.evaluate(ASETA, ["rt-tumma", "20"]); s.evaluate(RETKI); s.click("nav button[data-ruutu=tilanne]"); s.evaluate("document.getElementById('rt-nollaa').click()"); r = s.evaluate(RETKI)
        tarkista(r["teho"] == 8 and r["tumma"] == "" and not r["nollaa"], f"Mittauksesta nollaa myös tumman kohvan: {r['teho']} cm")
        s.evaluate("() => { MITTAUKSET = [{ t: Date.now() - 3600e3, jaa_cm: 12, lumi_cm: 0, lumi_laatu: 'tiivis', kohva: false, lat: 62.972, lon: 21.488 }]; }"); r = s.evaluate(RETKI)
        tarkista(r["jaa"] == 12 and r["eiEroteltu"] and "ei eroteltu teräsjäätä" in r["teksti"], "vanha mittaus ilman teräsjäätä: varoitus")
        # edellisen talven mittaus
        s.evaluate("() => { MITTAUKSET = [{ t: Date.parse('2026-03-10T10:00:00Z'), jaa_cm: 45, teras_cm: 45, lumi_cm: 5, lumi_laatu: 'tiivis', kohva: false, lat: 62.972, lon: 21.488 }]; piirra(); }")
        tarkista("45 cm" not in s.inner_text("#k-kasvu") if s.is_visible("#k-kasvu") else "45 cm" not in s.evaluate("document.getElementById('k-kasvu').textContent"), "viime talven 45 cm ei ole jään kasvun lähtö")
        # Varpula: oma mittaus ja koko syksyn sarja
        s.click("[data-alue=varpula]"); s.wait_for_timeout(300)
        t = s.evaluate("document.getElementById('k-varpula').textContent"); tarkista("pelkkä arvio päivämäärästä" in t, "Varpula ilman mittausta: kerrotaan, että jää on arvio")
        s.evaluate("() => { MITTAUKSET = [{ t: Date.now() - 864e5, jaa_cm: 9, teras_cm: 9, lumi_cm: 0, lat: 62.7975, lon: 23.1437 }]; piirra(); }")
        t = s.evaluate("document.getElementById('k-varpula').textContent"); tarkista("jää 9 cm (oma mittaus" in t, "Varpula: oma mittaus 9 cm käytössä")
        s.evaluate("() => { MITTAUKSET = [{ t: Date.now() - 864e5, jaa_cm: 9, teras_cm: 9, lumi_cm: 0, lat: 62.8049, lon: 23.0947 }]; piirra(); }")
        t = s.evaluate("document.getElementById('k-varpula').textContent"); tarkista("pelkkä arvio" in t, "Hirvijärven mittaus ei ole Varpulan mittaus")
        # kevät 2024 SYKE:n luvuilla: 120 vrk:n ikkunassa ei ole syksyä
        s.clock.set_fixed_time(datetime(2024, 4, 15, 9, 0, tzinfo=timezone.utc))
        a = s.evaluate("""() => { const J = DATA.jarvet.find(j => j.tunnus === 'varpula'), cm = []; for (let i = 0; i < 190; i++) cm.push(i < 20 ? 9189 : 9180);
          J.historia = Object.assign({}, J.historia, { sarja: { alku: '2023-10-01', cm } }); J.paivat = [['2024-04-10', 9040], ['2024-04-15', 9134]];
          const P = varpulaJarvi().paivat; return { n: P.length, A: Varpula.alennus(P, new Date()), vain: Varpula.alennus(J.paivat, new Date()) }; }""")
        tarkista(a["vain"] is None and a["A"] and abs(a["A"]["m"] - 0.55) < 1e-9, f"15.4.2024: alennus {a['A'] and a['A']['m']} m (pelkkä 120 vrk: {a['vain']})")
        k = s.evaluate("() => { const J = { tunnus: 'kyrkosjarvi', paivat: [['2026-12-31', 8122]] }; return jarviPainuma(J); }")
        tarkista(abs(k + 0.15) < 1e-9, f"Kyrkösjärvi 31.12.2026 81,22 m (N43): vesi {-k:.2f} m maastokartan tason 81,60 m N2000 yllä")
        b.close()
finally:
    srv.shutdown(); shutil.rmtree(sivu, ignore_errors=True)
virheet[:] = [x for x in virheet if "Failed to load resource" not in x and "net::ERR_FAILED" not in x]
tarkista(not virheet, f"ei konsolivirheitä: {virheet[:3]}")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
