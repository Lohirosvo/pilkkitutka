"""Väylävaihe: oikea hae_vaylat.paivita ilman verkkoa (hallittu virhe) ja valemoduulilla (rakenne)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import importlib.util, json, os, sys, time, types
sys.path.insert(0, apu.JUURI)
spec = importlib.util.spec_from_file_location("hp", apu.JUURI + "/hae_pilkki.py")
hp = importlib.util.module_from_spec(spec); spec.loader.exec_module(hp)
virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1
t0 = time.time()
try:
    hp.hae_vaylat_alueet("/tmp/vaylatesti1"); tarkista(False, "ilman verkkoa pitäisi nostaa virhe")
except RuntimeError as e:
    tarkista("yhdenkään osa-alueen väylät" in str(e), f"ilman verkkoa hallittu virhe {time.time()-t0:.0f} s: {str(e)[:100]}")
def vale_paivita(kansio, osoite, loki=print, alue=None):
    assert osoite.endswith("/vaylat/" + os.path.basename(kansio) + "/"), osoite
    with open(os.path.join(kansio, "vaylat.json"), "w") as f:
        json.dump({"luotu": "2026-11-23T20:00:00Z", "linjat": [], "alueet": [], "merkit": [], "alue": alue}, f)
    return {"tila": "ok", "luotu": "2026-11-23T20:00:00Z"}
sys.modules["hae_vaylat"] = types.SimpleNamespace(paivita=vale_paivita)
r = hp.hae_vaylat_alueet("/tmp/vaylatesti2")
tarkista(len(r) == 4 and r[3]["nimi"] == "lappajarvi" and all(x["polku"] and x["tila"] == "ok" for x in r), "kolme meren osa-aluetta + Lappajärvi, polut ja tila ok")
tarkista(r[2]["polku"] == "data/vaylat/pohjoinen/vaylat.json" and os.path.exists("/tmp/vaylatesti2/vaylat/pohjoinen/vaylat.json"), "polku ja tiedosto")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
