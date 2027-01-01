"""Pilkkitutka – kaikki testit (v2, 29.11.2026; v2: karttakuvat ja kartta ilman kenttää). Ajo: python testit/aja.py   (GitHub Actions ajaa tämän ennen julkaisua)

Jokainen testi tulostaa rivit "OK …" / "VIRHE …" ja lopuksi "VIRHEITÄ: n". Testi on läpi, kun n = 0 ja paluuarvo 0.
Testit eivät käytä verkkoa (apu.esta_verkko) eivätkä omia tietoja: data__*.json on julkista dataa ja keksittyä testidataa.
"""
import os, re, subprocess, sys, time
T = os.path.dirname(os.path.abspath(__file__))
TESTIT = [  # (komento, tiedosto) – nopeimmat ensin
    ("node", "testaa_rajapinnat.js"), ("node", "testaa_tilanne.js"), ("node", "testaa_reiat.js"), ("node", "testaa_kartta.js"), ("node", "testaa_varpula.js"),
    ("node", "testaa_retki.js"), ("node", "testaa_vertailu.js"), ("node", "testaa_valimuisti.js"), ("node", "testaa_gpx.js"),
    ("python", "testaa_syvyysvaihe.py"), ("python", "testaa_vaylavaihe.py"), ("python", "testaa_jarvivaihe.py"),
    ("python", "testaa_jaahavaintovaihe.py"), ("python", "testaa_hazorvaihe.py"), ("python", "testaa_purovaihe.py"), ("python", "testaa_lumivaihe.py"),
    ("python", "testaa_karttakuvavaihe.py"),
    ("python", "testaa_savu_sivu.py"), ("python", "testaa_offline_kartta.py"), ("python", "testaa_seuranta.py"), ("python", "testaa_varpula_sivu.py"), ("python", "testaa_vertailu_sivu.py"), ("python", "testaa_jaatymishavainto.py"),
    ("python", "testaa_pilkit_sivu.py"), ("python", "testaa_jaatieto_sivu.py"),
]
kaatuneet = []
for kieli, f in TESTIT:
    t0 = time.time()
    cmd = ["node", os.path.join(T, f)] if kieli == "node" else [sys.executable, os.path.join(T, f)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, cwd=T)
        tuloste, koodi = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        tuloste, koodi = "aikakatkaisu 600 s", -1
    m = re.findall(r"VIRHEITÄ:\s*(\d+)", tuloste)
    n = int(m[-1]) if m else None
    ok = koodi == 0 and n == 0
    print(f"{'OK  ' if ok else 'VIKA'} {f:30} {time.time() - t0:5.1f} s  virheitä {n if n is not None else '?'}")
    if not ok:
        kaatuneet.append(f)
        for rivi in tuloste.splitlines():
            if rivi.startswith("VIRHE ") or "Traceback" in rivi or "Error" in rivi:
                print("     " + rivi[:300])
print(f"\n{len(TESTIT) - len(kaatuneet)}/{len(TESTIT)} testitiedostoa läpi" + (f"; kaatui: {', '.join(kaatuneet)}" if kaatuneet else ""))
sys.exit(1 if kaatuneet else 0)
