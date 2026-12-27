#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Google Trends për fjalët tona — sa po rritet ose bie interesi në Shqipëri.

Trends s'ka API zyrtare dhe shpesh i bllokon serverat. Prandaj këtu çdo gabim
kthehet bosh, pa e prishur punën e gjuetarit të fjalëve. Nëse kthehet bosh,
raporti thjesht nuk e ka këtë pjesë.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

BAZA = "https://trends.google.com/trends/api"
KOKAT = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept-Language": "sq-AL,sq;q=0.9,en;q=0.8",
}


def _merr(adresa: str, cookie: str = "") -> str:
    k = dict(KOKAT)
    if cookie:
        k["Cookie"] = cookie
    kerkesa = urllib.request.Request(adresa, headers=k)
    with urllib.request.urlopen(kerkesa, timeout=20) as p:
        teksti = p.read().decode("utf-8", "replace")
    # Trends e nis përgjigjen me ")]}'," — hiqe para se ta lexosh si JSON.
    return teksti[teksti.find("{"):] if "{" in teksti else ""


def _cookie() -> str:
    """Trends kërkon një cookie NID; merret nga një kërkesë e parë."""
    try:
        kerkesa = urllib.request.Request("https://trends.google.com/trends/explore?geo=AL",
                                         headers=KOKAT)
        with urllib.request.urlopen(kerkesa, timeout=20) as p:
            for celes, vlera in p.getheaders():
                if celes.lower() == "set-cookie" and vlera.startswith("NID="):
                    return vlera.split(";")[0]
    except Exception:
        pass
    return ""


def interesi(fjala: str, muaj: int = 12, cookie: str = "") -> dict:
    """Kthen {'tani': x, 'me_pare': y, 'ndryshimi': z} ose {} nëse s'u mor dot.

    Numrat e Trends janë 0–100, relativë ndaj pikut të vetë fjalës — pra
    thonë 'sa më shumë se para', jo 'sa kërkime'.
    """
    kerkesa = {
        "comparisonItem": [{"keyword": fjala, "geo": "AL", "time": f"today {muaj}-m"}],
        "category": 0,
        "property": "",
    }
    adresa = f"{BAZA}/explore?" + urllib.parse.urlencode(
        {"hl": "sq", "tz": "-60", "req": json.dumps(kerkesa, ensure_ascii=False)})
    try:
        te_dhenat = json.loads(_merr(adresa, cookie))
    except Exception as gabimi:
        return {"gabim": str(gabimi)[:120]}

    token, kerkesa_e_widget = "", None
    for w in te_dhenat.get("widgets", []):
        if w.get("id") == "TIMESERIES":
            token, kerkesa_e_widget = w.get("token", ""), w.get("request")
            break
    if not token or not kerkesa_e_widget:
        return {"gabim": "s'ka TIMESERIES"}

    adresa2 = f"{BAZA}/widgetdata/multiline?" + urllib.parse.urlencode(
        {"hl": "sq", "tz": "-60", "req": json.dumps(kerkesa_e_widget, ensure_ascii=False),
         "token": token})
    try:
        d2 = json.loads(_merr(adresa2, cookie))
        pikat = [p["value"][0] for p in d2["default"]["timelineData"] if p.get("value")]
    except Exception as gabimi:
        return {"gabim": str(gabimi)[:120]}
    if len(pikat) < 8:
        return {"gabim": "pak pika"}

    tani = sum(pikat[-4:]) / 4
    me_pare = sum(pikat[-8:-4]) / 4
    return {
        "tani": round(tani, 1),
        "me_pare": round(me_pare, 1),
        "ndryshimi": round(tani - me_pare, 1),
        "pikat": pikat[-12:],
    }


def provo(fjalet: list[str]) -> dict[str, dict]:
    c = _cookie()
    dalja = {}
    for f in fjalet:
        dalja[f] = interesi(f, cookie=c)
        time.sleep(2)
    return dalja


if __name__ == "__main__":
    import sys
    fjalet = sys.argv[1:] or ["servis printerash", "fotokopje", "servis laptopi"]
    for fjala, rez in provo(fjalet).items():
        print(f"{fjala:22} -> {rez}")
