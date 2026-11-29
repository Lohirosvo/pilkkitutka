"""v010-hakuajo: jäähavainnot. FMI timevaluepair (rakenne FMI:n avoimen datan mukainen, arvot 28.11.2026 tarkistetuista) ja SYKE Jaanpaksuus."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import apu; apu.esta_verkko()
JUURI = apu.JUURI
import sys, json, datetime as dt
sys.path.insert(0, apu.JUURI)
import hae_pilkki as hp
virheita = 0
def tarkista(e, v):
    global virheita
    print(("OK   " if e else "VIRHE ") + v); virheita += 0 if e else 1

def tvp_xml(asemat):
    """asemat: [(fmisid, nimi, lat, lon, {param: [(aika, arvo)]})]"""
    jasenet, n = [], 0
    for fmisid, nimi, lat, lon, sarjat in asemat:
        for param, pisteet in sarjat.items():
            n += 1
            tvp = "".join(f"<wml2:point><wml2:MeasurementTVP><wml2:time>{a}</wml2:time><wml2:value>{v}</wml2:value></wml2:MeasurementTVP></wml2:point>" for a, v in pisteet)
            jasenet.append(f"""<wfs:member><omso:PointTimeSeriesObservation gml:id="obs-obs-1-{n}">
<om:featureOfInterest><sams:SF_SpatialSamplingFeature gml:id="fi-1-{n}-{param}_PT1S_INSTANT"><sam:sampledFeature>
<target:LocationCollection gml:id="sampled-target-1-{n}"><target:member><target:Location gml:id="obsloc-fmisid-{fmisid}-pos">
<gml:identifier codeSpace="http://xml.fmi.fi/namespace/stationcode/fmisid">{fmisid}</gml:identifier>
<gml:name codeSpace="http://xml.fmi.fi/namespace/locationcode/name">{nimi}</gml:name>
<gml:name codeSpace="http://xml.fmi.fi/namespace/locationcode/geoid">-1</gml:name>
</target:Location></target:member></target:LocationCollection></sam:sampledFeature>
<sams:shape><gml:Point gml:id="point-1-{n}" srsName="http://www.opengis.net/def/crs/EPSG/0/4258"><gml:name>{nimi}</gml:name><gml:pos>{lat} {lon} </gml:pos></gml:Point></sams:shape>
</sams:SF_SpatialSamplingFeature></om:featureOfInterest>
<om:result><wml2:MeasurementTimeseries gml:id="obs-obs-1-{n}-{param}_PT1S_INSTANT">{tvp}</wml2:MeasurementTimeseries></om:result>
</omso:PointTimeSeriesObservation></wfs:member>""")
    return ("""<?xml version="1.0" encoding="UTF-8"?><wfs:FeatureCollection timeStamp="2026-11-28T03:08:44Z" numberMatched="2" numberReturned="2"
 xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:om="http://www.opengis.net/om/2.0"
 xmlns:omso="http://inspire.ec.europa.eu/schemas/omso/3.0" xmlns:sams="http://www.opengis.net/samplingSpatial/2.0"
 xmlns:sam="http://www.opengis.net/sampling/2.0" xmlns:target="http://xml.fmi.fi/namespace/om/atmosphericfeatures/1.1"
 xmlns:wml2="http://www.opengis.net/waterml/2.0">""" + "".join(jasenet) + "</wfs:FeatureCollection>").encode()

KAUDET = {  # [T] 28.11.2026: Vallgrund 2026 max 51 (19.3.), Rönnbuskören 2017 max 47 (13.3.), 2023 27/29/31 ja lumi 7/0/13
    2017: [(100671, "Vaasa Rönnbuskören", 63.0935, 21.517, {"ICE": [("2016-12-27T12:00:00Z", "8.0"), ("2017-03-13T10:00:00Z", "47.0"), ("2017-04-23T14:00:00Z", "NaN")],
                                                               "SNDICE": [("2016-12-27T12:00:00Z", "2.0"), ("2017-03-13T10:00:00Z", "5.0"), ("2017-04-23T14:00:00Z", "0.0")]})],
    2023: [(100671, "Vaasa Rönnbuskören", 63.0935, 21.517, {"ICE": [("2023-02-06T15:00:00Z", "27.0"), ("2023-02-13T15:00:00Z", "29.0"), ("2023-02-27T12:00:00Z", "31.0")],
                                                               "SNDICE": [("2023-02-06T15:00:00Z", "7.0"), ("2023-02-13T15:00:00Z", "0.0"), ("2023-02-27T12:00:00Z", "13.0")]})],
    2026: [(106956, "Mustasaari Vallgrund", 63.15833, 21.255, {"ICE": [("2026-01-04T09:00:00Z", "17.0"), ("2026-03-19T08:00:00Z", "51.0"), ("2026-04-14T07:00:00Z", "10.0")],
                                                                 "SNDICE": [("2026-01-04T09:00:00Z", "3.0"), ("2026-03-19T08:00:00Z", "0.0"), ("2026-04-14T07:00:00Z", "0.0")]}),
           (100660, "Kaskinen Sundet", 62.384, 21.215, {"ICE": [("2026-01-05T12:00:00Z", "15.0"), ("2026-03-16T09:00:00Z", "42.0")]})],
    2027: [(106956, "Mustasaari Vallgrund", 63.15833, 21.255, {"ICE": [("2026-11-24T09:00:00Z", "4.0")], "SNDICE": [("2026-11-24T09:00:00Z", "0.0")]})],
}
SYKE = [  # [T] Lappajärvi 493: 1961 (vain 41), 2025/26 kaikki liput
    {"Paikka_Id": 493, "Aika": "1961-01-15T00:00:00", "Arvo": 61, "Lippu_Id": 41},
    {"Paikka_Id": 493, "Aika": "1961-03-30T00:00:00", "Arvo": 41, "Lippu_Id": 41},
    {"Paikka_Id": 493, "Aika": "2025-11-20T00:00:00", "Arvo": 0, "Lippu_Id": 43},
    {"Paikka_Id": 493, "Aika": "2026-01-09T00:00:00", "Arvo": 6, "Lippu_Id": 37},
    {"Paikka_Id": 493, "Aika": "2026-01-09T00:00:00", "Arvo": 22, "Lippu_Id": 38},
    {"Paikka_Id": 493, "Aika": "2026-01-09T00:00:00", "Arvo": 24, "Lippu_Id": 41},
    {"Paikka_Id": 493, "Aika": "2026-01-09T00:00:00", "Arvo": 1, "Lippu_Id": 112},
    {"Paikka_Id": 493, "Aika": "2026-01-09T00:00:00", "Arvo": 22, "Lippu_Id": 113},
    {"Paikka_Id": 493, "Aika": "2026-03-10T00:00:00", "Arvo": 4, "Lippu_Id": 114},
    {"Paikka_Id": 493, "Aika": "2026-03-10T00:00:00", "Arvo": 43, "Lippu_Id": 41},
]
kutsut = []
def vale_get(url, yrityksia=3, aikaraja=90, otsakkeet=None):
    kutsut.append(url)
    assert "seaice::manual::timevaluepair" in url and "bbox=20.8,62.2,22.0,63.5" in url, url
    alku = hp.urllib.parse.parse_qs(hp.urllib.parse.urlparse(url).query)["starttime"][0]
    v = int(alku[:4]) + 1
    return tvp_xml(KAUDET.get(v, []))
syke_kutsut = []
def vale_sivut(polku, params, enint=30000):
    syke_kutsut.append(params["$filter"])
    rajaus = params["$filter"].split("datetime'")[1][:10] if "datetime'" in params["$filter"] else "0000"
    return [r for r in SYKE if r["Aika"][:10] >= rajaus]
hp.http_get = vale_get; hp.syke_sivut = vale_sivut
hp.syke_json = lambda polku, params=None: {"value": [{"Paikka_Id": 493, "Nimi": "Lappajärvi, Halkosaari", "KoordLat": 630920, "KoordLong": 233930}]}
hp.time.sleep = lambda s: None

# jäsennys
x = hp.jasenna_tvp(tvp_xml(KAUDET[2023]))
tarkista(len(x) == 2 and x[0]["fmisid"] == 100671 and x[0]["nimi"] == "Vaasa Rönnbuskören" and x[0]["lat"] == 63.0935 and x[0]["param"] == "ICE"
         and x[0]["pisteet"][0] == ("2023-02-06T15:00:00Z", 27.0) and x[1]["param"] == "SNDICE", f"timevaluepair: {x[0]['fmisid']} {x[0]['nimi']} {x[0]['param']}")
tarkista(hp.jasenna_tvp(tvp_xml(KAUDET[2017]))[0]["pisteet"][-1][1] is None, "NaN -> None")
try:
    hp.jasenna_tvp(b'<ExceptionReport xmlns="http://www.opengis.net/ows/1.1"><Exception><ExceptionText>Invalid parameter</ExceptionText></Exception></ExceptionReport>')
    tarkista(False, "virheraportti")
except RuntimeError as e:
    tarkista("Invalid" in str(e), f"virheraportti: {e}")
tarkista(hp.kausi_vuosi(dt.datetime(2026, 11, 28)) == 2027 and hp.kausi_vuosi(dt.datetime(2026, 3, 1)) == 2026, "kausi nimetään kevään vuodella")

nyt = dt.datetime(2026, 11, 28, 4, tzinfo=dt.timezone.utc)
J = hp.hae_jaahavainnot(nyt, None)
A = {a["id"]: a for a in J["asemat"]}
tarkista(set(A) == {"fmi-100671", "fmi-106956", "fmi-100660", "syke-493"}, f"asemat: {sorted(A)}")
tarkista(len([u for u in kutsut]) == 2027 - 2011 + 1, f"ensimmäinen ajo hakee kaudet 2011–2027 ({len(kutsut)} kyselyä)")
r = A["fmi-100671"]["kaudet"]["2017"]
tarkista(r[0] == [87, 8, 2] and r[1][1:] == [47, 5] and r[2] == [204, None, 0], f"Rönnbuskören 2017: päivä 1.10. alkaen, NaN pidetään lumen kanssa: {r}")
tarkista(A["fmi-106956"]["kaudet"]["2026"][1] == [169, 51, 0] and A["fmi-106956"]["kaudet"]["2027"] == [[54, 4, 0]], "Vallgrund 2026 max 51 (19.3. = päivä 169), nykykausi 2027")
tarkista(A["fmi-100660"]["kaudet"]["2026"][0] == [96, 15, None], "Kaskinen Sundet ilman lumisarjaa")
L = A["syke-493"]
tarkista(L["kaudet"]["1961"] == [[106, 61, None, None, None], [180, 41, None, None, None]], f"Lappajärvi 1961 vain kokonaispaksuus: {L['kaudet']['1961']}")
tarkista(L["kaudet"]["2026"][0] == [50, 0, None, None, None] and L["kaudet"]["2026"][1] == [100, 24, 22, 1, 6], f"heikko jää -> 0, liput sarakkeiksi: {L['kaudet']['2026'][:2]}")
tarkista([100, 24, 22, 1, 6] in L["kaudet"]["2026"] and all(len(x) == 5 for x in L["kaudet"]["2026"]), "veden pinta (38) ja vesikerros (114) eivät sotke sarakkeita")
tarkista(abs(L["lat"] - 63.15556) < 1e-4 and abs(L["lon"] - 23.65833) < 1e-4, f"SYKE-koordinaatit AAMMSS: {L['lat']}, {L['lon']}")
tarkista(J["historia_haettu"] == J["haettu"], "historia haettu nyt")
json.dumps(J)
koko = len(json.dumps(J, separators=(",", ":")))
tarkista(koko < 5000, f"koko {koko} merkkiä")

# toinen ajo: historia tuore -> vain nykykausi FMI:stä ja SYKE nykykaudesta
kutsut.clear(); syke_kutsut.clear()
J2 = hp.hae_jaahavainnot(nyt + dt.timedelta(hours=6), J)
A2 = {a["id"]: a for a in J2["asemat"]}
tarkista(len(kutsut) == 1 and "starttime=2026-10-01" in kutsut[0], f"tuore historia: yksi FMI-kysely nykykaudelle ({kutsut})")
tarkista(syke_kutsut and "datetime'2026-10-01T00:00:00'" in syke_kutsut[0], f"SYKE vain nykykausi: {syke_kutsut}")
tarkista(A2["fmi-100671"]["kaudet"]["2017"] == A["fmi-100671"]["kaudet"]["2017"] and A2["syke-493"]["kaudet"]["1961"] == L["kaudet"]["1961"], "vanhat kaudet säilyvät edellisestä")
tarkista(J2["historia_haettu"] == J["historia_haettu"], "historian aikaleima ei muutu")
# yli 30 vrk -> koko historia
kutsut.clear()
hp.hae_jaahavainnot(nyt + dt.timedelta(days=31), J)
tarkista(len(kutsut) == 2027 - 2011 + 1, "yli 30 vrk: koko historia uudelleen")
# nykykauden virhe ensimmäisessä ajossa nousee vaiheen virheeksi; vanhan kauden virhe ohitetaan
def osittain(url, **k):
    if "starttime=2014" in url: raise RuntimeError("HTTP 500")
    return vale_get(url)
hp.http_get = lambda url, yrityksia=3, aikaraja=90, otsakkeet=None: osittain(url)
J3 = hp.hae_jaahavainnot(nyt, None)
tarkista(len(J3["asemat"]) == 4, "yksittäisen vanhan kauden virhe ohitetaan")
print("VIRHEITÄ:", virheita)
