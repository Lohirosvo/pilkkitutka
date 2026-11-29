"""Syvyysvaihe: oikea hae_syvyys.paivita ilman verkkoa (hallittu virhe) ja valemoduulilla (rakenne)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import importlib.util, json, os, sys, time, types
sys.path.insert(0, apu.JUURI)
import hae_syvyys
spec = importlib.util.spec_from_file_location("hp", apu.JUURI + "/hae_pilkki.py")
hp = importlib.util.module_from_spec(spec); spec.loader.exec_module(hp)
virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1
# 1. oikea paivita ilman verkkoa
t0 = time.time()
try:
    hp.hae_syvyydet("/tmp/syvtesti1")
    tarkista(False, "ilman verkkoa pitäisi nostaa virhe")
except RuntimeError as e:
    tarkista("yhdenkään osa-alueen" in str(e), f"ilman verkkoa hallittu virhe {time.time()-t0:.0f} s: {str(e)[:120]}")
# 2. valemoduuli: kirjoittaa tiedoston rakenna()-funktiolla
def vale_paivita(kansio, osoite, loki=print, alue=None):
    viivat = {3.0: [[(alue["lat_min"] + 0.01, alue["lon_min"] + 0.01), (alue["lat_min"] + 0.02, alue["lon_min"] + 0.03)]]}
    d = hae_syvyys.rakenna(viivat, "2026-11-23T18:00:00Z", "testi", alue)
    with open(os.path.join(kansio, "syvyys.json"), "w") as f: json.dump(d, f)
    return {"tila": "ok", "luotu": d["luotu"]}
vale = types.SimpleNamespace(paivita=vale_paivita)
sys.modules["hae_syvyys"] = vale
r = hp.hae_syvyydet("/tmp/syvtesti2")
tarkista(len(r) == 3 and all(x["polku"] and x["tila"] == "ok" for x in r), "kolme osa-aluetta, polut ja tila ok")
tarkista(all(os.path.exists(os.path.join("/tmp/syvtesti2", "syvyys", x["nimi"], "syvyys.json")) for x in r), "tiedostot oikeissa kansioissa")
tarkista(r[1]["polku"] == "data/syvyys/keski/syvyys.json", "polku suhteessa sivuun")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
