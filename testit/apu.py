"""Testien yhteiset apufunktiot (v1, 29.11.2026).

JUURI = varaston juuri. esta_verkko(): testit eivät saa koskaan hakea oikeita rajapintoja (GitHub Actionsissa verkko on auki),
joten urllib.request.urlopen sallii vain paikalliset valepalvelimet (127.0.0.1, localhost).
"""
import os
import urllib.error
import urllib.parse
import urllib.request

JUURI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ALKUP = urllib.request.urlopen


def esta_verkko():
    def esto(url, *a, **k):
        osoite = url.full_url if hasattr(url, "full_url") else str(url)
        isanta = urllib.parse.urlsplit(osoite).hostname or ""
        if isanta in ("127.0.0.1", "localhost"):
            return _ALKUP(url, *a, **k)
        raise urllib.error.URLError(f"verkko estetty testissä: {isanta}")
    urllib.request.urlopen = esto
