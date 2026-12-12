"""v012-hakuajo: lumen aluevesiarvo (SYKE LumiAlue, Kyrönjoki Skatila 131) valerajapinnalla: kyselyn suodatin,
talvikaudet (elokuusta alkaen), tavanomainen taso päivittäin, kevään huippu 1.2.–1.4., viimeisin arvo, virheelliset rivit."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
import sys, datetime as dt
sys.path.insert(0, apu.JUURI)
import hae_pilkki as hp
virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1
# 10 aiempaa talvea: huippu 3.1. = 40 + 10·i mm (40…130), lisäksi kuluvan talven kaksi arvoa ja rikkinäinen rivi
rivit = []
for i in range(10):
    k = 2016 + i
    for d, v in ((f"{k - 1}-12-01", 5 + i), (f"{k}-01-01", 20 + 5 * i), (f"{k}-03-01", 40 + 10 * i), (f"{k}-03-16", 30 + 10 * i), (f"{k}-05-01", 0)):
        rivit.append({"Paikka_Id": 131, "Aika": d + "T00:00:00", "Arvo": f"{v:.2f}"})
rivit += [{"Paikka_Id": 131, "Aika": "2026-11-16T00:00:00", "Arvo": "0.05"}, {"Paikka_Id": 131, "Aika": "2026-12-01T00:00:00", "Arvo": "1.29"},
          {"Paikka_Id": 131, "Aika": "2026-12-16T00:00:00", "Arvo": None}]
kysely = []
hp.syke_sivut = lambda polku, params, enint=30000: (kysely.append((polku, params)), rivit)[1]
nyt = dt.datetime(2026, 12, 12, 8, tzinfo=dt.timezone.utc)
L = hp.hae_lumi(nyt)
tarkista(kysely[0][0] == "LumiAlue" and "Paikka_Id eq 131" in kysely[0][1]["$filter"] and "1990-08-01" in kysely[0][1]["$filter"],
         f"kysely LumiAlue, paikka 131, 36 talvea ({kysely[0][1]['$filter']})")
tarkista(L["viimeisin"] == ["2026-12-01", 1.3] and L["kausi"] == [["2026-11-16", 0.1], ["2026-12-01", 1.3]], f"kuluva talvi ja viimeisin {L['viimeisin']} (tyhjä arvo ohitettu)")
tarkista(L["kevatmax"] == {"p25": 60, "med": 90, "p75": 110, "n": 10}, f"kevään huippu aiemmista talvista {L['kevatmax']}")
tarkista(L["pv"]["12-01"][1] == 10 and L["pv"]["12-01"][3] == 10 and "11-16" not in L["pv"], f"tavanomainen taso 1.12. {L['pv']['12-01']}, kuluvaa talvea ei lasketa mukaan")
def kaatuu(*a, **k): raise RuntimeError("HTTP 404 (1.2)")
osoitteet = []
hp.syke_sivut = kaatuu
hp.syke_json_osoitteesta = lambda base, polku, params=None: (osoitteet.append(base), (_ for _ in ()).throw(RuntimeError("HTTP 400")) if "/1.2/" in base else {"value": rivit})[1]
L2 = hp.hae_lumi(nyt)
tarkista(L2["viimeisin"] == ["2026-12-01", 1.3] and any("/1.2/" in o for o in osoitteet) and any("/1.1/" in o for o in osoitteet),
         "lukittu versio ei tue LumiAlue -> kokeillaan versiot erikseen, 1.1 toimii")
try:
    hp.syke_sivut = lambda *a, **k: []
    hp.hae_lumi(nyt); tarkista(False, "tyhjä vastaus -> virhe")
except RuntimeError:
    tarkista(True, "tyhjä vastaus -> virhe (vaihe käyttää edellistä)")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
