#!/usr/bin/env python3
"""Çmimi për copë — tre çmimet për çdo kod: tregu, fituesi, kostoja jote.

Si nxirret çmimi i fituesit për copë, pa pasur ofertën e tij artikull për artikull:

  Shteti e publikon tavanin për copë në dokumentin e tenderit (DST).
  Fituesi e fiton me një zbritje ndaj fondit limit.
  Oferta e tij është shuma e çmimeve për njësi, pra e njëjta zbritje bie mbi
  çdo artikull. Prandaj:

      çmimi i fituesit për copë  ≈  tavani për copë × (vlera e fituesit / fondi limit)

  Kjo është përafrim, jo shifër zyrtare — por bie brenda pak përqindësh, sepse
  shuma e çmimeve për njësi është pikërisht ajo që vlerësohet në këto tendera.
"""
import csv
import io
import json
import os
import re
import sqlite3
from collections import defaultdict

RRUGA = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(RRUGA, "tregu.db")

KOSTOJA = {
    "TN2421": 6.0, "TN3480": 14.0, "TN3430": 6.0, "TN2320": 6.0, "TN2220": 6.0,
    "TN3230": 6.0, "TN3130": 6.0, "TN1050": 6.0, "TN2000": 6.0, "TN2120": 6.0,
    "MLTD101S": 4.5, "MLTD111S": 9.0, "MLTD116L": 6.0, "MLTD119S": 6.0, "MLTD111L": 6.0,
    "Q2612A": 14.0, "CE278A": 6.0, "CE285A": 6.0, "CF217A": 4.5, "CE505A": 6.0,
    "CE505X": 9.0, "CF279A": 4.5, "W1106A": 4.5, "CF226A": 9.0, "CF230A": 9.0,
    "TK1150": 6.0, "TK1140": 14.0, "TK475": 14.0, "TK4105": 9.0, "TK3130": 14.0,
    "TK1160": 6.0, "TK1170": 6.0, "TK1130": 6.0, "TK120": 9.0, "TK130": 9.0,
}
KURSI = 100


def past(x):
    return re.sub(r"[^A-Z0-9]", "", (x or "").upper())


def nr(x):
    try:
        return float(re.sub(r"[^\d.]", "", (x or "0").replace(",", "")))
    except Exception:
        return 0.0


def modelet(t):
    return {past(m) for m in re.findall(r"\b([A-Z]{1,10}[- ]?\d{3,4}[A-Z]{0,3})\b",
                                       (t or "").upper()) if len(past(m)) >= 5}


def regjistri():
    """Fondi dhe vlera e fituesit për çdo referencë — baza e llogaritjes."""
    out = {}
    for vit in (2024, 2025, 2026):
        p = os.path.join(RRUGA, f"app_{vit}.csv")
        if not os.path.exists(p):
            continue
        for x in csv.DictReader(io.open(p, encoding="utf-8-sig")):
            r = (x.get("Numri_i_references") or "").strip()
            if r:
                out[r] = x
    return out


def tregu_i_dyqaneve():
    p = os.path.join(RRUGA, "docs", "produktet.json")
    if not os.path.exists(p):
        return {}
    d = json.load(io.open(p, encoding="utf-8"))
    lista = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    cm = defaultdict(list)
    for x in lista:
        c = x.get("cmimi")
        if not c:
            continue
        for m in modelet(x.get("emri")):
            cm[m].append(float(c))
    return cm


def zbritja(x):
    """Sa përqind nën fondin limit u fitua — 0.86 do të thotë 14% zbritje."""
    f, v = nr(x.get("Fondi_limit")), nr(x.get("Vlera_e_fituesit"))
    if f > 0 and 0 < v <= f:
        return v / f
    return None


def mesorja(a):
    a = sorted(a)
    return a[len(a) // 2] if a else None


def llogarit():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    reg = regjistri()
    cm_treg = tregu_i_dyqaneve()

    tavani = defaultdict(list)   # kodi -> tavanet për copë
    fituesi = defaultdict(list)  # kodi -> çmimi i llogaritur i fituesit për copë
    sasia = defaultdict(int)
    tendera = defaultdict(set)
    emri_i = {}

    for a in db.execute("""SELECT a.kodi, a.emri, a.sasia, t.referenca
                           FROM artikulli a JOIN tenderi t ON t.cn = a.cn"""):
        kodi = past(a["kodi"])
        if not (4 <= len(kodi) <= 26):
            continue
        pjeset = (a["sasia"] or "").split("|")
        sa = int(pjeset[0]) if pjeset and pjeset[0].isdigit() else 0
        tv = int(pjeset[1]) if len(pjeset) > 1 and pjeset[1].isdigit() else 0
        # Filtra: kolona e gabuar jep "tavan" 1 ose 66 lekë për një drum.
        # Asnjë toner apo pjesë këmbimi nuk kushton nën 300 lekë për copë.
        if not (300 <= tv <= 2_000_000):
            tv = 0
        if tv and sa and tv == sa:          # e njëjta qelizë lexuar dy herë
            tv = 0
        if not (1 <= sa <= 20_000):
            sa = 0
        emri_i.setdefault(kodi, a["emri"] or "")
        tendera[kodi].add(a["referenca"])
        if sa:
            sasia[kodi] = max(sasia[kodi], sa)
        if tv:
            tavani[kodi].append(tv)
            z = zbritja(reg.get(a["referenca"] or "", {}))
            if z:
                fituesi[kodi].append(tv * z)

    rresht = []
    for kodi in sorted(tendera, key=lambda k: -len(tendera[k])):
        tv = mesorja(tavani[kodi])
        ft = mesorja(fituesi[kodi])
        treg = mesorja([c for m in modelet(emri_i.get(kodi, "")) | {kodi}
                        for c in cm_treg.get(m, [])])
        kosto = KOSTOJA.get(kodi)
        rresht.append({
            "kodi": kodi, "emri": emri_i.get(kodi, "")[:110],
            "tendera": len(tendera[kodi]), "sasia": sasia[kodi] or None,
            "tavani": round(tv) if tv else None,
            "fituesi": round(ft) if ft else None,
            "tregu": round(treg) if treg else None,
            "kostoja": round(kosto * KURSI) if kosto else None,
        })
    return rresht


def rreshtat_per_telegram(n=8):
    rr = [x for x in llogarit() if x["fituesi"]]
    rr.sort(key=lambda x: -(x["tendera"] * (x["sasia"] or 1)))
    out = []
    for x in rr[:n]:
        pjeset = [f"shteti {x['tavani']:,} L"]
        if x["fituesi"]:
            pjeset.append(f"fituesi ~{x['fituesi']:,} L")
        if x["tregu"]:
            pjeset.append(f"dyqanet {x['tregu']:,} L")
        if x["kostoja"]:
            pjeset.append(f"ti {x['kostoja']:,} L")
        out.append(f"• <b>{x['kodi']}</b> ({x['tendera']} tendera) — " + " · ".join(pjeset))
    return out


if __name__ == "__main__":
    rr = llogarit()
    me_tavan = [x for x in rr if x["tavani"]]
    print(f"kode gjithsej: {len(rr)} | me tavan për copë: {len(me_tavan)} | "
          f"me çmim të fituesit: {sum(1 for x in rr if x['fituesi'])}")
    print()
    print(f"{'KODI':<14}{'TEND':>5}{'COPË':>7}{'SHTETI':>10}{'FITUESI':>10}{'DYQANET':>10}{'TI':>8}")
    for x in me_tavan[:22]:
        print(f"{x['kodi']:<14}{x['tendera']:>5}{x['sasia'] or '-':>7}"
              f"{x['tavani'] or '-':>10}{x['fituesi'] or '-':>10}"
              f"{x['tregu'] or '-':>10}{x['kostoja'] or '-':>8}")
