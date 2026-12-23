"""Järvivaihe (SYKE Hydrologiarajapinta) valeverkolla: asemat, sivutus, historia, virhepolut."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import datetime as dt, importlib.util, json, sys
spec = importlib.util.spec_from_file_location("hp", apu.JUURI + "/hae_pilkki.py")
hp = importlib.util.module_from_spec(spec); spec.loader.exec_module(hp)
virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1
nyt = dt.datetime(2026, 11, 24, 6, 0, tzinfo=dt.timezone.utc)
# synteettinen sarja: 2020-01-01 -> eilen, kesä korkea (asteikko 500 + 100), talvi laskee
def arvo(d, pid):
    pohja = {2324: 6940, 2312: 520, 77: 300, 2691: 8060}[pid]
    doy = d.timetuple().tm_yday
    return pohja + (100 if 166 <= doy <= 243 else 0) - (40 if doy > 300 else 0) + (d.year - 2020)
SARJA = {pid: [(dt.date(2020, 1, 1) + dt.timedelta(days=i)) for i in range((dt.date(2026, 11, 23) - dt.date(2020, 1, 1)).days + 1)] for pid in (2324, 2312, 77, 2691)}
kutsut = []
def vale(polku, params=None):
    kutsut.append((polku, dict(params or {})))
    p = params or {}
    if polku == "Paikka":
        f = p["$filter"]
        if "Paikka_Id eq 2324" in f: return {"value": [{"Paikka_Id": 2324, "Nimi": "Lappajärvi, Karvala", "Tila_Id": 1}]}
        if "Paikka_Id eq 2312" in f: return {"value": [{"Paikka_Id": 2312, "Nimi": "Hirvijärven tekojärvi", "Tila_Id": 1}]}
        if "Paikka_Id eq 2691" in f: return {"value": [{"Paikka_Id": 2691, "Nimi": "Kyrkösjärven tekojärvi", "Tila_Id": 1}]}
        if "Varpula" in f: return {"value": [{"Paikka_Id": 55, "Nimi": "Varpula, vanha", "Tila_Id": 2}, {"Paikka_Id": 77, "Nimi": "Varpulan tekojärvi", "Tila_Id": 1}]}
        return {"value": []}
    if polku.startswith("VedenkTasoTieto"):
        if "2312" in polku and "N2000" in polku: return {"odata.metadata": "x", "value": [{"Paikka_Id": 2312, "TasoKoordinaatisto": "N2000", "Tasokorjaus": 52}]}
        return {"Tasokorjaus": 13} if "2324" in polku and "'N60'" in polku else {"Tasokorjaus": None}
    if polku == "Vedenkorkeus":
        f = p["$filter"]; pid = int(f.split("Paikka_Id eq ")[1].split(" ")[0]); alku = f.split("datetime'")[1][:10]
        rivit = [{"Paikka_Id": pid, "Aika": d.isoformat() + "T00:00:00", "Arvo": arvo(d, pid)} for d in SARJA[pid] if d.isoformat() >= alku]
        skip, top = int(p.get("$skip", 0)), 400          # palvelin rajoittaa sivun 400:aan ja antaa nextLinkin
        sivu = rivit[skip:skip + top]
        d = {"value": sivu}
        if skip + top < len(rivit): d["odata.nextLink"] = "Vedenkorkeus?$skiptoken=x"
        return d
    raise RuntimeError("tuntematon " + polku)
hp.syke_json = vale
r = hp.hae_jarvet(nyt, None)
L, V, H, KY = r
tarkista(L["asema"]["id"] == 2324 and V["asema"]["id"] == 77 and H["asema"]["id"] == 2312, "asemat: tunnetut id:t ja Varpula nimellä (aktiivinen tekojärvi)")
tarkista(KY["tunnus"] == "kyrkosjarvi" and KY["asema"]["id"] == 2691 and KY["paivat"][-1][1] == 8060 - 40 + 6 and KY["historia"]["kesa_med_cm"], f"Kyrkösjärvi: asema 2691, viimeisin {KY['paivat'][-1]}")
tarkista(L["tasokorjaus_cm"] == 13 and H["tasokorjaus_cm"] is None and H["tasokorjaus_n2000_cm"] == 52 and "N2000" in H["tasotieto"], "tasokorjaus N60 ja N2000 (myös value-lista), raakavastaus talteen")
tarkista(L["asema"]["kentat"]["Nimi"] == "Lappajärvi, Karvala", "aseman kentät talteen")
tarkista(len(L["paivat"]) >= 119 and L["paivat"][-1][0] == "2026-11-23", f"tuoreet 120 vrk: {len(L['paivat'])} vrk, viimeisin {L['paivat'][-1]}")
hv = H["historia"]
tarkista(hv["vuosia"] >= 6 and hv["kesa_med_cm"] is not None, f"historia {hv['vuosia']} vuotta, kesän mediaani {hv['kesa_med_cm']}")
p = hv["pv"]["11-24"]
tarkista(p[0] == 520 - 40 + 0 and p[2] == 520 - 40 + 5 and p[3] == 6 and p[1] == 482.5, f"24.11. min/med/max/n {p}")
sivuja = sum(1 for k in kutsut if k[0] == "Vedenkorkeus")
tarkista(sivuja > 9, f"sivutus nextLinkillä ({sivuja} sivukutsua)")
tarkista(all(not k[0].startswith("Vedenkorkeus") or "$top" in k[1] for k in kutsut), "jokaisessa kyselyssä $top")
S = hv["sarja"]
import datetime as _d
i24 = (_d.date(2025, 11, 24) - _d.date.fromisoformat(S["alku"])).days
tarkista(S["alku"] <= "2020-01-02" and len(S["cm"]) > 6 * 365 and isinstance(S["cm"][i24], int) and S["cm"][i24] == round(dict(H["paivat"] + [])["2025-11-24"]) if "2025-11-24" in dict(H["paivat"]) else isinstance(S["cm"][i24], int),
         f"koko päiväsarja historiassa (Lowrance-korjaus): alku {S['alku']}, {len(S['cm'])} vrk, 24.11.2025 = {S['cm'][i24]}")
# vanha historia ilman sarjaa haetaan uudelleen
vanha_ilman = [dict(x, historia={k: v for k, v in x["historia"].items() if k != "sarja"}) for x in r]
kutsut.clear(); r_s = hp.hae_jarvet(nyt + dt.timedelta(hours=6), vanha_ilman)
tarkista(all("sarja" in x["historia"] for x in r_s) and any(k[0] == "Vedenkorkeus" and "2020-01-01" in k[1]["$filter"] for k in kutsut), "historia ilman sarjaa haetaan uudelleen")

# toinen ajo: historia kantaa (ei uutta 6 v hakua)
kutsut.clear()
r2 = hp.hae_jarvet(nyt + dt.timedelta(hours=6), r)
pitkat = [k for k in kutsut if k[0] == "Vedenkorkeus" and "2020-01-01" in k[1]["$filter"]]
tarkista(not pitkat and r2[2]["historia"]["luotu"] == r[2]["historia"]["luotu"], "historia kantaa ajosta toiseen (uusinta 30 vrk)")
# yksi järvi kaatuu: edellinen data säilyy
def osittain(polku, params=None):
    if "77" in json.dumps(params or {}) or "Varpula" in json.dumps(params or {}, ensure_ascii=False): raise RuntimeError("HTTP 503")
    return vale(polku, params)
hp.syke_json = osittain
r3 = hp.hae_jarvet(nyt, r)
print("     r3:", r3[1].get("virhe"), r3[1].get("edellinen"), r3[1].get("paivat") == V["paivat"], r3[0].get("virhe"))
tarkista(r3[1].get("virhe") and r3[1].get("edellinen") and r3[1]["paivat"] == V["paivat"] and not r3[0].get("virhe"), "Varpula kaatuu -> edellinen säilyy, muut ok")
def kaatuu(*a, **k): raise RuntimeError("verkko poikki")
hp.syke_json = kaatuu
try:
    hp.hae_jarvet(nyt, None); tarkista(False, "pitäisi nostaa")
except RuntimeError as e:
    tarkista("yhdenkään järven" in str(e) and "Varpulan tekojärvi: RuntimeError: verkko poikki" in str(e), f"kaikki kaatuvat ilman edellistä -> virhe, syyt mukana: {str(e)[:110]}")
r4 = hp.hae_jarvet(nyt, r)
tarkista(all(x.get("edellinen") for x in r4), "kaikki kaatuvat, edellinen olemassa -> ei virhettä, merkintä")
# syke_json: Accept-otsake, XML-vastaus -> uusi yritys $format=json, virheteksti
import importlib
hp2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(hp2)
pyynnot = []
def vale_get(url, yrityksia=3, aikaraja=90, otsakkeet=None):
    pyynnot.append((url, otsakkeet))
    if "%24format" in url or "$format=json" in url: return b'{"value": [{"Paikka_Id": 2324}]}'
    return b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'
hp2.http_get = vale_get
d = hp2.syke_json("Paikka", {"$filter": "Paikka_Id eq 2324"})
tarkista(d["value"][0]["Paikka_Id"] == 2324 and len(pyynnot) == 2 and pyynnot[0][1] == {"Accept": "application/json"}
         and pyynnot[0][0].startswith("https://rajapinnat.ymparisto.fi/api/Hydrologiarajapinta/1.2/odata/Paikka?$filter=Paikka_Id%20eq%202324"), f"1.2 ensin; XML -> $format=json uudelleen: {pyynnot[1][0][-60:]}")
hp2.http_get = lambda *a, **k: b"<html>Service Unavailable</html>"
hp2._SYKE_TOIMIVA = None
try:
    hp2.syke_json("Vedenkorkeus", {"$top": 1}); tarkista(False, "pitäisi nostaa")
except RuntimeError as e:
    tarkista("1.2: ei JSON-vastaus (Vedenkorkeus): <html>Service Unavailable" in str(e) and "1.1:" in str(e) and "1.0:" in str(e), f"kaikki versiot kokeiltu, virheessä vastauksen alku: {str(e)[:90]}")
# 1.2 kaatuu (404), 1.1 toimii -> lukitaan 1.1
hp2._SYKE_TOIMIVA = None; pyynnot.clear()
def vale2(url, yrityksia=3, aikaraja=90, otsakkeet=None):
    pyynnot.append(url)
    if "/1.2/" in url: raise RuntimeError("HTTP 404: Not Found")
    return b'{"value": []}'
hp2.http_get = vale2
hp2.syke_json("Paikka", {"$top": 1}); hp2.syke_json("Vedenkorkeus", {"$top": 1})
tarkista(hp2._SYKE_TOIMIVA.endswith("/1.1/odata/") and sum("/1.2/" in u for u in pyynnot) == 1, "1.2 virhe -> 1.1 käyttöön ja lukitaan")
print("VIRHEITÄ:", virheita); sys.exit(1 if virheita else 0)
