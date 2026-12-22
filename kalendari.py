#!/usr/bin/env python3
"""Kalendari — kush e rishpall tenderin e vet dhe kur.

Institucionet blejnë tonerë dhe shërbim printimi në të njëjtën periudhë çdo vit.
Nga tre vitet e fundit nxirret për secilin: sa herë ka shpallur, çdo sa muaj, dhe
kur pritet hera tjetër. Kështu dosja dhe malli përgatiten para se tenderi të dalë,
jo pasi të jetë shpallur me dhjetë ditë afat.
"""
import csv
import io
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

RRUGA = os.path.dirname(os.path.abspath(__file__))
# fjalët që e bëjnë tenderin tonin
FUSHA = re.compile(r"toner|bojra|boj[ëe] printer|fishek|fotokopj|printim|printer|skanim|"
                   r"pjes[ëe] k[ëe]mbimi|kancelari|mir[ëe]mbajtje.*(zyr|pajisje|printer|kompjuter)", re.I)
# CPV-të që e sigurojnë
KODET = ("30125110", "30125120", "30125100", "30125000", "30124140",
         "50313100", "50313200", "50310000", "50312000", "30232110", "30121100")


def nr(x):
    try:
        return int(float((x or "0").replace(",", "")))
    except Exception:
        return 0


def dt(x):
    for f in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime((x or "").strip()[:10], f).date()
        except Exception:
            pass
    return None


def lexo():
    rr = []
    for vit in (2024, 2025, 2026):
        p = os.path.join(RRUGA, f"app_{vit}.csv")
        if not os.path.exists(p):
            continue
        for x in csv.DictReader(io.open(p, encoding="utf-8-sig")):
            o = x.get("Objekti_i_prokurimit") or ""
            kodet = re.findall(r"(\d{8})-\d", x.get("Kodet_CPV") or "")
            if not (FUSHA.search(o) or any(k in KODET for k in kodet)):
                continue
            d = dt(x.get("Data_e_publikimit"))
            if not d:
                continue
            rr.append({"a": (x.get("Autoriteti_kontraktues") or "").strip(),
                       "d": d, "o": o, "f": nr(x.get("Fondi_limit")),
                       "v": nr(x.get("Vlera_e_fituesit")),
                       "fit": (x.get("Fituesi") or "").strip(),
                       "of": x.get("Numri_i_ofertave_te_dorezuara") or ""})
    return rr


def parashiko(rr, dite=120):
    sot = date.today()
    sipas = defaultdict(list)
    for x in rr:
        sipas[x["a"]].append(x)
    out = []
    for a, lista in sipas.items():
        lista.sort(key=lambda x: x["d"])
        datat = [x["d"] for x in lista]
        if len(datat) < 2:
            continue
        hapat = [(datat[i] - datat[i - 1]).days for i in range(1, len(datat))]
        hapat = [h for h in hapat if h > 25]          # hiq lotet e së njëjtës ditë
        if not hapat:
            continue
        hapat.sort()
        tipik = hapat[len(hapat) // 2]
        e_fundit = datat[-1]
        pritet = e_fundit + timedelta(days=tipik)
        while pritet < sot:
            pritet += timedelta(days=max(tipik, 90))
        if (pritet - sot).days > dite:
            continue
        zb = [round((1 - x["v"] / x["f"]) * 100) for x in lista
              if x["f"] and x["v"] and 0 <= (1 - x["v"] / x["f"]) <= 1]
        zb.sort()
        out.append({
            "a": a, "pritet": pritet, "here": len(lista), "cdo": tipik,
            "fondi": max(x["f"] for x in lista),
            "zbritja": zb[len(zb) // 2] if zb else None,
            "fituesi": lista[-1]["fit"], "objekti": lista[-1]["o"][:60],
            "oferta": lista[-1]["of"],
        })
    out.sort(key=lambda x: (x["pritet"], -x["fondi"]))
    return out


if __name__ == "__main__":
    dite = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    rr = lexo()
    p = parashiko(rr, dite)
    print(f"{len(rr)} tendera të fushës sonë në tre vjet; {len(p)} institucione presin të shpallin brenda {dite} ditësh\n")
    print(f"{'Pritet':<12}{'Institucioni':<44}{'Fondi':>11}  {'Herë':>4} {'Çdo':>5} {'Zbritja':>8}  Fituesi i fundit")
    for x in p[:40]:
        z = f"{x['zbritja']}%" if x["zbritja"] is not None else "—"
        print(f"{x['pritet'].strftime('%d.%m.%Y'):<12}{x['a'][:42]:<44}{x['fondi']:>11,}  "
              f"{x['here']:>4} {x['cdo']:>4}d {z:>8}  {x['fituesi'][:26]}")
