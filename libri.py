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
    kokat(ws, ["Kodi", "Prodhuesi", "Makina", "Në sa tendera", "Sasi e kërkuar",
               "Tavani i shtetit (L)", "Çmimi në treg (L)", "Dyqane që e kanë",
               "Kostoja jote (L)", "Fitimi ndaj tavanit (L)"],
          [20, 12, 40, 13, 13, 16, 16, 13, 14, 16])
    # sasia ruhet si "sasi|tavan"; për çdo kod marrim sasinë më të madhe të parë
    # (tabela e llogaritjes shkruan 1, ajo e sasive shkruan numrin e vërtetë)
    q = """SELECT kodi, COUNT(DISTINCT cn) n, MAX(emri) emri,
                  MAX(CAST(substr(sasia,1,instr(sasia||'|','|')-1) AS INTEGER)) sasia,
                  MAX(CAST(substr(sasia,instr(sasia||'|','|')+1) AS INTEGER)) tavan
           FROM artikulli WHERE LENGTH(kodi) BETWEEN 4 AND 26
           GROUP BY UPPER(kodi) ORDER BY n DESC, kodi"""
    r_ = 2
    for x in db.execute(q):
        emri = x["emri"] or ""
        prodh = emri.split("·")[0].strip()[:14] if "·" in emri else ""
        makina = re.sub(r"\s+", " ", emri.split("·")[-1]).strip()[:60]
        cm = []
        for m in modelet(emri) | {past(x["kodi"])}:
            cm += cm_treg.get(m, [])
        cm.sort()
        mes = cm[len(cm) // 2] if cm else None
        dyqane = len({d for m in modelet(emri) for d in dyq_treg.get(m, set())})
        kosto = KOSTOJA.get(past(x["kodi"]))
        kosto_l = kosto * KURSI if kosto else None
        ws.cell(row=r_, column=1, value=x["kodi"][:26]).font = TRUP
        ws.cell(row=r_, column=2, value=prodh).font = TRUP
        ws.cell(row=r_, column=3, value=makina).font = TRUP
        ws.cell(row=r_, column=4, value=x["n"]).font = TRUP
        ws.cell(row=r_, column=5, value=x["sasia"] or None).font = TRUP
        ws.cell(row=r_, column=6, value=x["tavan"] or None).font = TRUP
        ws.cell(row=r_, column=7, value=mes).font = TRUP
        ws.cell(row=r_, column=8, value=dyqane or None).font = TRUP
        ws.cell(row=r_, column=9, value=kosto_l).font = TRUP
        if x["tavan"] and kosto_l:
            ws.cell(row=r_, column=10, value=f"=F{r_}-I{r_}").font = TRUP
        for col in (6, 7, 9, 10):
            ws.cell(row=r_, column=col).number_format = "#,##0"
        r_ += 1
    ws.auto_filter.ref = f"A1:J{r_-1}"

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

    wb.save(DALJA)
    return DALJA


if __name__ == "__main__":
    p = ndertо()
    print("u ndërtua:", p, os.path.getsize(p), "bajt")
