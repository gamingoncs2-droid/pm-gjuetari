#!/usr/bin/env python3
"""Libri i tregut — një skedar Excel me gjithçka dimë deri tani.

Fletët:
  Produktet      — kodet që kërkohen, sa herë, nga kush, çmimi në treg, kostoja jote
  Institucionet  — kush blen, sa shpenzon, kush ia mban, me ç'zbritje
  Makinat        — cilat modele ka administrata, sa herë përmenden
  Konkurrentet   — kush fiton në fushën tënde dhe sa shpesh
  Tenderat       — lista e tenderave me listë artikujsh
"""
import csv
import io
import json
import os
import re
import sqlite3
from collections import defaultdict

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(RRUGA, "tregu.db")
DALJA = os.path.join(RRUGA, "TREGU-I-TONERAVE.xlsx")

KOSTOJA = {  # dollarë për copë, nga kuotat e marra
    "TN2421": 6.0, "TN3480": 14.0, "TN3430": 6.0, "TN2320": 6.0, "TN2220": 6.0,
    "TN3230": 6.0, "TN3130": 6.0, "TN1050": 6.0, "TN2000": 6.0, "TN2120": 6.0,
    "MLTD101S": 4.5, "MLTD111S": 9.0, "MLTD116L": 6.0, "MLTD119S": 6.0, "MLTD111L": 6.0,
    "Q2612A": 14.0, "CE278A": 6.0, "CE285A": 6.0, "CF217A": 4.5, "CE505A": 6.0,
    "CE505X": 9.0, "CF279A": 4.5, "W1106A": 4.5, "CF226A": 9.0, "CF230A": 9.0,
    "TK1150": 6.0, "TK1140": 14.0, "TK475": 14.0, "TK4105": 9.0, "TK3130": 14.0,
    "TK1160": 6.0, "TK1170": 6.0, "TK1130": 6.0, "TK120": 9.0, "TK130": 9.0,
}
KURSI = 100

KRYE = Font(name="Arial", bold=True, color="FFFFFF", size=10)
NGJYRA = PatternFill("solid", fgColor="1F4E79")
TRUP = Font(name="Arial", size=10)
TITULL = Font(name="Arial", bold=True, size=11)


def past(x):
    return re.sub(r"[^A-Z0-9]", "", (x or "").upper())


def nr(x):
    try:
        return int(float((x or "0").replace(",", "")))
    except Exception:
        return 0


def modelet(t):
    return {past(m) for m in re.findall(r"\b([A-Z]{1,10}[- ]?\d{3,4}[A-Z]{0,3})\b", (t or "").upper())
            if len(past(m)) >= 5}


def tregu_i_dyqaneve():
    p = os.path.join(RRUGA, "docs", "produktet.json")
    if not os.path.exists(p):
        return {}, {}
    d = json.load(io.open(p, encoding="utf-8"))
    lista = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    cm, dyq = defaultdict(list), defaultdict(set)
    for x in lista:
        c = x.get("cmimi")
        if not c:
            continue
        for m in modelet(x.get("emri")):
            cm[m].append(c)
            dyq[m].add(x.get("dyqani", ""))
    return cm, dyq


def regjistri():
    """Tenderat zyrtarë sipas numrit të referencës — aty janë institucionet."""
    out = {}
    for vit in (2024, 2025, 2026):
        p = os.path.join(RRUGA, f"app_{vit}.csv")
        if not os.path.exists(p):
            continue
        for x in csv.DictReader(io.open(p, encoding="utf-8-sig")):
            out[x["Numri_i_references"]] = x
    return out


def kokat(ws, titra, gjeresi):
    for i, (t, g) in enumerate(zip(titra, gjeresi), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font, c.fill = KRYE, NGJYRA
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"


def ndertо():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    cm_treg, dyq_treg = tregu_i_dyqaneve()
    reg = regjistri()
    wb = Workbook()

    # ---------- 1. PRODUKTET ----------
    ws = wb.active
    ws.title = "Produktet"
    kokat(ws, ["Kodi", "Çfarë është", "Në sa tendera", "Copë të kërkuara",
               "Tavani i shtetit (L)", "Dyqane që e kanë", "Më lirë (L)",
               "Mesatarja (L)", "Më shtrenjtë (L)"],
          [18, 44, 13, 15, 17, 14, 13, 14, 15])
    import per_cope
    cm_treg, dyq_treg = tregu_i_dyqaneve()
    rreshtat = per_cope.llogarit()
    r_ = 2
    for x in rreshtat:
        cm = []
        modelet_e = per_cope.modelet(x["emri"]) | {x["kodi"]}
        for m in modelet_e:
            cm += cm_treg.get(m, [])
        cm = sorted(cm)
        dyqane = len({d for m in modelet_e for d in dyq_treg.get(m, set())})
        ws.cell(row=r_, column=1, value=x["kodi"]).font = TRUP
        ws.cell(row=r_, column=2, value=re.sub(r"\s+", " ", x["emri"])[:90]).font = TRUP
        ws.cell(row=r_, column=3, value=x["tendera"]).font = TRUP
        ws.cell(row=r_, column=4, value=x["sasia"]).font = TRUP
        ws.cell(row=r_, column=5, value=x["tavani"]).font = TRUP
        ws.cell(row=r_, column=6, value=dyqane or None).font = TRUP
        if cm:
            ws.cell(row=r_, column=7, value=round(cm[0])).font = TRUP
            ws.cell(row=r_, column=8, value=round(cm[len(cm) // 2])).font = TRUP
            ws.cell(row=r_, column=9, value=round(cm[-1])).font = TRUP
        for col in (5, 7, 8, 9):
            ws.cell(row=r_, column=col).number_format = "#,##0"
        r_ += 1
    ws.auto_filter.ref = f"A1:I{r_-1}"
    shenim = ws.cell(row=r_ + 1, column=1,
                     value="Stoku i tregut: çmimet janë nga 51 dyqane shqiptare, të mbledhura nga faqet e tyre. "
                           "«Më lirë» është oferta më e ulët e gjetur, «Mesatarja» ajo e mesit — përdore këtë të dytën, "
                           "sepse më e lira ndonjëherë është model i përafërt. Tavani i shtetit vihet vetëm aty ku "
                           "institucioni e ka publikuar çmimin për njësi në dokumentin e tenderit.")
    shenim.font = Font(name="Arial", size=9, italic=True)
    shenim.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 1, start_column=1, end_row=r_ + 3, end_column=9)

    # ---------- 2. INSTITUCIONET ----------
    ws2 = wb.create_sheet("Institucionet")
    kokat(ws2, ["Institucioni", "Tendera (3 vjet)", "Fondi gjithsej (L)", "Zbritja mesatare",
                "Oferta mesatare", "Fituesi i fundit", "Tenderi i fundit"],
          [52, 14, 18, 14, 14, 30, 14])
    FUSHA = re.compile(r"toner|bojra|fotokopj|printim|printer|skanim|kancelari|pjes[ëe] k[ëe]mbimi", re.I)
    sipas = defaultdict(list)
    for x in reg.values():
        if FUSHA.search(x.get("Objekti_i_prokurimit") or ""):
            sipas[x["Autoriteti_kontraktues"].strip()].append(x)
    rendit = sorted(sipas.items(), key=lambda kv: -sum(nr(y["Fondi_limit"]) for y in kv[1]))
    r_ = 2
    for a, lista in rendit:
        zb = sorted(round((1 - nr(y["Vlera_e_fituesit"]) / nr(y["Fondi_limit"])) * 100)
                    for y in lista if nr(y["Fondi_limit"]) and nr(y["Vlera_e_fituesit"])
                    and 0 <= nr(y["Vlera_e_fituesit"]) <= nr(y["Fondi_limit"]))
        of = sorted(int(y.get("Numri_i_ofertave_te_dorezuara") or 0) for y in lista)
        i_fundit = max(lista, key=lambda y: y.get("Data_e_mbylljes") or "")
        ws2.cell(row=r_, column=1, value=a[:70]).font = TRUP
        ws2.cell(row=r_, column=2, value=len(lista)).font = TRUP
        ws2.cell(row=r_, column=3, value=sum(nr(y["Fondi_limit"]) for y in lista)).font = TRUP
        ws2.cell(row=r_, column=4, value=(zb[len(zb) // 2] / 100 if zb else None)).font = TRUP
        ws2.cell(row=r_, column=5, value=(of[len(of) // 2] if of else None)).font = TRUP
        ws2.cell(row=r_, column=6, value=(i_fundit.get("Fituesi") or "").strip()[:40]).font = TRUP
        ws2.cell(row=r_, column=7, value=(i_fundit.get("Data_e_mbylljes") or "")[:10]).font = TRUP
        ws2.cell(row=r_, column=3).number_format = "#,##0"
        ws2.cell(row=r_, column=4).number_format = "0%"
        r_ += 1
    ws2.auto_filter.ref = f"A1:G{r_-1}"

    # ---------- 3. MAKINAT ----------
    ws3 = wb.create_sheet("Makinat")
    kokat(ws3, ["Makina", "Sa herë përmendet", "Kodet që i duhen"], [34, 16, 80])
    MAK = re.compile(r"((?:VERSALINK|ALTALINK|WORKCENTRE|TASKALFA|ECOSYS|IMAGERUNNER|LASERJET|"
                     r"OFFICEJET|HL-L|DCP-L|MFC-L|PHASER|BIZHUB|AFICIO)[ -]?[A-Z]?\d{3,4}[A-Z]{0,3})", re.I)
    mak = defaultdict(set)
    for x in db.execute("SELECT kodi, emri FROM artikulli"):
        for m in MAK.findall(x["emri"] or ""):
            mak[" ".join(m.split()).upper()].add(x["kodi"][:20])
    r_ = 2
    for m, kodet in sorted(mak.items(), key=lambda kv: -len(kv[1])):
        ws3.cell(row=r_, column=1, value=m).font = TRUP
        ws3.cell(row=r_, column=2, value=len(kodet)).font = TRUP
        ws3.cell(row=r_, column=3, value=", ".join(sorted(kodet)[:14])).font = TRUP
        r_ += 1
    ws3.auto_filter.ref = f"A1:C{r_-1}"

    # ---------- 4. KONKURRENTET ----------
    ws4 = wb.create_sheet("Konkurrentet")
    kokat(ws4, ["Operatori", "Fitore (3 vjet)", "Vlera gjithsej (L)", "Zbritja mesatare",
                "Institucioni kryesor"], [38, 14, 18, 15, 46])
    fit = defaultdict(list)
    for x in reg.values():
        if FUSHA.search(x.get("Objekti_i_prokurimit") or "") and (x.get("Fituesi") or "").strip():
            fit[x["Fituesi"].strip()].append(x)
    r_ = 2
    for f, lista in sorted(fit.items(), key=lambda kv: -len(kv[1]))[:120]:
        zb = sorted(round((1 - nr(y["Vlera_e_fituesit"]) / nr(y["Fondi_limit"])) * 100)
                    for y in lista if nr(y["Fondi_limit"]) and nr(y["Vlera_e_fituesit"])
                    and 0 <= nr(y["Vlera_e_fituesit"]) <= nr(y["Fondi_limit"]))
        kryesori = defaultdict(int)
        for y in lista:
            kryesori[y["Autoriteti_kontraktues"]] += nr(y["Vlera_e_fituesit"])
        ws4.cell(row=r_, column=1, value=f[:46]).font = TRUP
        ws4.cell(row=r_, column=2, value=len(lista)).font = TRUP
        ws4.cell(row=r_, column=3, value=sum(nr(y["Vlera_e_fituesit"]) for y in lista)).font = TRUP
        ws4.cell(row=r_, column=4, value=(zb[len(zb) // 2] / 100 if zb else None)).font = TRUP
        ws4.cell(row=r_, column=5, value=max(kryesori, key=kryesori.get)[:60] if kryesori else "").font = TRUP
        ws4.cell(row=r_, column=3).number_format = "#,##0"
        ws4.cell(row=r_, column=4).number_format = "0%"
        r_ += 1
    ws4.auto_filter.ref = f"A1:E{r_-1}"

    # ---------- 5. TENDERAT ----------
    ws5 = wb.create_sheet("Tenderat")
    kokat(ws5, ["Referenca", "Objekti", "Institucioni", "Fondi (L)", "Artikuj të nxjerrë"],
          [24, 56, 46, 16, 16])
    r_ = 2
    for t in db.execute("""SELECT t.referenca, t.objekti, t.fondi, COUNT(a.id) n
                           FROM tenderi t LEFT JOIN artikulli a ON a.cn=t.cn
                           GROUP BY t.cn ORDER BY n DESC"""):
        z = reg.get(t["referenca"] or "", {})
        ws5.cell(row=r_, column=1, value=t["referenca"]).font = TRUP
        ws5.cell(row=r_, column=2, value=(t["objekti"] or "")[:90]).font = TRUP
        ws5.cell(row=r_, column=3, value=(z.get("Autoriteti_kontraktues") or "")[:60]).font = TRUP
        ws5.cell(row=r_, column=4, value=nr(z.get("Fondi_limit")) or None).font = TRUP
        ws5.cell(row=r_, column=5, value=t["n"] or None).font = TRUP
        ws5.cell(row=r_, column=4).number_format = "#,##0"
        r_ += 1
    ws5.auto_filter.ref = f"A1:E{r_-1}"

    # ---------- 6. ÇMIMET FITUESE ----------
    ws5b = wb.create_sheet("Çmimet fituese")
    kokat(ws5b, ["Referenca", "Institucioni", "Objekti", "Fondi (L)",
                 "Fituesi", "Fitoi me (L)", "Zbritja", "Oferta", "Mbyllur më"],
          [21, 38, 44, 15, 30, 15, 10, 9, 12])
    FUSHA2 = re.compile(r"toner|bojra|boj[ëe]|fotokopj|printim|printer|skanim|kancelari|"
                        r"pjes[ëe] k[ëe]mbimi|materiale zyre|kartridg", re.I)
    rr5 = []
    for x in reg.values():
        if not FUSHA2.search(x.get("Objekti_i_prokurimit") or ""):
            continue
        f, v = nr(x.get("Fondi_limit")), nr(x.get("Vlera_e_fituesit"))
        if not v:
            continue
        rr5.append((x, f, v))
    rr5.sort(key=lambda t: -t[2])
    r_ = 2
    for x, f, v in rr5:
        ws5b.cell(row=r_, column=1, value=x.get("Numri_i_references")).font = TRUP
        ws5b.cell(row=r_, column=2, value=(x.get("Autoriteti_kontraktues") or "")[:58]).font = TRUP
        ws5b.cell(row=r_, column=3, value=(x.get("Objekti_i_prokurimit") or "")[:70]).font = TRUP
        ws5b.cell(row=r_, column=4, value=f or None).font = TRUP
        ws5b.cell(row=r_, column=5, value=(x.get("Fituesi") or "")[:40]).font = TRUP
        ws5b.cell(row=r_, column=6, value=v).font = TRUP
        if f and 0 < v <= f:
            ws5b.cell(row=r_, column=7, value=f"=1-F{r_}/D{r_}").font = TRUP
            ws5b.cell(row=r_, column=7).number_format = "0%"
        ws5b.cell(row=r_, column=8,
                  value=int(x.get("Numri_i_ofertave_te_dorezuara") or 0) or None).font = TRUP
        ws5b.cell(row=r_, column=9, value=(x.get("Data_e_mbylljes") or "")[:10]).font = TRUP
        for col in (4, 6):
            ws5b.cell(row=r_, column=col).number_format = "#,##0"
        r_ += 1
    ws5b.auto_filter.ref = f"A1:I{r_-1}"

    # ---------- 7. OFERTAT E GARUESVE ----------
    try:
        ws6 = wb.create_sheet("Ofertat e garuesve")
        kokat(ws6, ["Referenca", "Institucioni", "Objekti", "Fondi (L)",
                    "Ofertuesi", "Çmimi i ofruar (L)", "Skualifikuar"],
              [22, 40, 44, 16, 34, 18, 13])
        r_ = 2
        for g in db.execute("""SELECT referenca, autoriteti, objekti, fondi, ofertuesi,
                                      vlera, skualifikuar FROM gara
                               ORDER BY referenca, vlera"""):
            ws6.cell(row=r_, column=1, value=g["referenca"]).font = TRUP
            ws6.cell(row=r_, column=2, value=(g["autoriteti"] or "")[:60]).font = TRUP
            ws6.cell(row=r_, column=3, value=(g["objekti"] or "")[:70]).font = TRUP
            ws6.cell(row=r_, column=4, value=nr(g["fondi"]) or None).font = TRUP
            ws6.cell(row=r_, column=5, value=(g["ofertuesi"] or "")[:44]).font = TRUP
            ws6.cell(row=r_, column=6, value=g["vlera"] or None).font = TRUP
            ws6.cell(row=r_, column=7,
                     value=("po" if g["skualifikuar"] else "")).font = TRUP
            for col in (4, 6):
                ws6.cell(row=r_, column=col).number_format = "#,##0"
            r_ += 1
        ws6.auto_filter.ref = f"A1:G{r_-1}"
        if r_ > 2:
            sh = ws6.cell(row=r_ + 1, column=1,
                          value="Këto janë çmimet që kanë futur vërtet garuesit, marrë nga procesverbalet "
                                "e vlerësimit që institucioni publikon bashkë me njoftimin e fituesit. "
                                "Rreshti pa çmim do të thotë se ai operator nuk paraqiti ofertë të vlefshme.")
            sh.font = Font(name="Arial", size=9, italic=True)
            sh.alignment = Alignment(wrap_text=True, vertical="top")
            ws6.merge_cells(start_row=r_ + 1, start_column=1, end_row=r_ + 2, end_column=7)
    except Exception as e:
        print("fleta e ofertave s'u ndërtua:", e)

    wb.save(DALJA)
    return DALJA


if __name__ == "__main__":
    p = ndertо()
    print("u ndërtua:", p, os.path.getsize(p), "bajt")
