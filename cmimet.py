#!/usr/bin/env python3
"""Libri i çmimeve — për çdo kod: sa kërkohet, sa e ka tregu, sa e ke ti.

Dyqanet shqiptare nuk e shkruajnë kodin e tonerit, e shkruajnë modelin e makinës.
Prandaj lidhja bëhet përmes modelit: nga përshkrimi i artikullit në tender nxirret
modeli, dhe kërkohet te 88 mijë produktet e 51 dyqaneve që lexojmë çdo ditë.
"""
import io
import json
import os
import re
import sqlite3

RRUGA = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(RRUGA, "tregu.db")
PRODUKTET = os.path.join(RRUGA, "docs", "produktet.json")

# Çmimet e furnizuesit, nga kuotat që kemi marrë (dollarë për copë)
KOSTOJA = {
    "TN2421": 6.0, "TN3480": 14.0, "TN3430": 6.0, "TN2320": 6.0, "TN2220": 6.0,
    "TN3230": 6.0, "TN3130": 6.0, "TN1050": 6.0, "TN2000": 6.0, "TN2120": 6.0,
    "MLTD101S": 4.5, "MLTD111S": 9.0, "MLTD116L": 6.0, "MLTD119S": 6.0, "MLTD111L": 6.0,
    "Q2612A": 14.0, "CE278A": 6.0, "CE285A": 6.0, "CF217A": 4.5, "CE505A": 6.0,
    "CE505X": 9.0, "CF279A": 4.5, "W1106A": 4.5, "CF226A": 9.0, "CF230A": 9.0,
    "TK1150": 6.0, "TK1140": 14.0, "TK475": 14.0, "TK4105": 9.0, "TK3130": 14.0,
    "TK1160": 6.0, "TK1170": 6.0, "TK1130": 6.0, "TK120": 9.0, "TK130": 9.0,
}
KURSI = 100   # lekë për dollar, kurs bujar


def past(x):
    return re.sub(r"[^A-Z0-9]", "", (x or "").upper())


def modelet(tekst):
    return {past(m) for m in re.findall(r"\b([A-Z]{1,10}[- ]?\d{3,4}[A-Z]{0,3})\b", (tekst or "").upper())
            if len(past(m)) >= 5}


def tregu():
    """Indeks model → çmimet në dyqanet shqiptare."""
    if not os.path.exists(PRODUKTET):
        return {}
    d = json.load(io.open(PRODUKTET, encoding="utf-8"))
    p = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    idx = {}
    for x in p:
        cm = x.get("cmimi")
        if not cm:
            continue
        for m in modelet(x.get("emri")):
            idx.setdefault(m, []).append(cm)
    return idx


def libri(kufi=40):
    idx = tregu()
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    q = """SELECT kodi, COUNT(DISTINCT cn) n, MAX(emri) emri FROM artikulli
           WHERE LENGTH(kodi) BETWEEN 4 AND 26
           GROUP BY UPPER(kodi) ORDER BY n DESC LIMIT 400"""
    out = []
    for r in db.execute(q):
        cm = []
        for m in modelet(r["emri"]) | {past(r["kodi"])}:
            cm += idx.get(m, [])
        cm.sort()
        if not cm:
            continue
        kosto = KOSTOJA.get(past(r["kodi"]))
        out.append({
            "kodi": r["kodi"], "here": r["n"],
            "treg_min": cm[0], "treg_mes": cm[len(cm) // 2], "oferta": len(cm),
            "kosto": kosto * KURSI if kosto else None,
            "makina": re.sub(r"\s+", " ", (r["emri"] or "").split("·")[-1])[:40],
        })
        if len(out) >= kufi:
            break
    return out


def rreshtat_per_telegram(n=8):
    rr = []
    for x in libri(60):
        if not x["kosto"]:
            continue
        # mesi është i besueshëm; minimumi shpesh është një përputhje e gabuar
        fitimi = x["treg_mes"] - x["kosto"]
        rr.append(f"🔖 {x['kodi']} · kërkuar në {x['here']} tendera\n"
                  f"    tregu: ~{x['treg_mes']:,.0f} L ({x['oferta']} oferta)  ·  ti: {x['kosto']:,.0f} L\n"
                  f"    diferenca: {fitimi:,.0f} L për copë")
        if len(rr) >= n:
            break
    return rr


if __name__ == "__main__":
    print(f"{'KODI':<14}{'tendera':>8}{'tregu min':>12}{'tregu mes':>12}{'kostoja':>10}{'diferenca':>12}  makina")
    for x in libri(40):
        k = f"{x['kosto']:,.0f}" if x["kosto"] else "—"
        d = f"{x['treg_min'] - x['kosto']:,.0f}" if x["kosto"] else "—"
        print(f"{x['kodi'][:13]:<14}{x['here']:>8}{x['treg_min']:>12,.0f}{x['treg_mes']:>12,.0f}{k:>10}{d:>12}  {x['makina'][:30]}")
