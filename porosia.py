#!/usr/bin/env python3
"""Porosia e parë — tri grupe, një fletë për furnitor, pa asnjë shifër tonën.

  A  Dyqani        — kodet që i mban më shumë treg (shitje e përditshme)
  B  Tenderat      — kodet me kërkesë të freskët (2025 e këtej) në dokumentet e APP
  C  Dramë e bojra — pjesët që shoqërojnë tonerin dhe bojrat e printerave

Kërkesa e tenderave numërohet vetëm nga 2025 e këtej. Një kod i kërkuar shumë
në 2021 nuk është kërkesë, është histori.
"""
import collections
import datetime
import os
import re
import sqlite3

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
KRAHASIMI = os.path.join(RRUGA, "KRAHASIMI-I-BURIMEVE.xlsx")
DALJA = os.path.join(RRUGA, "POROSIA.xlsx")
VITI = 2025

# Marzh shumë i ngushtë ndaj çmimit të Toner & Toner.
HIQI = {"TN2320", "CB435A", "CE285A", "106R03394", "45807105"}

# Shtuar me dorë: makinat Xerox që dalin më shumë nëpër tendera, po që ranë
# jashtë renditjes sepse dyqanet shqiptare nuk i mbajnë.
# 106R03394 është versioni i Amerikës së Veriut: 77 përmendje te tenderat po
# zero oferta në dyqanet shqiptare. Versioni që përdoret këtu është 106R03396.
SHTESA = [
    ("106R02773", "Xerox", "WorkCentre 3020 / 3025", "Toner", 5),
    ("106R03396", "Xerox", "VersaLink B7025 / B7030 / B7035", "Toner", 4),
    ("45807102", "OKI", "B412 / B432 / B512 / MB472", "Toner", 5),
    ("106R04348", "Xerox", "B205 / B210 / B215", "Toner", 5),
    ("50F0Z00", "Lexmark", "MS310 / MS410 / MS510", "Drum unit", 4),
    ("56F0Z00", "Lexmark", "B2338 / B2442 / MB2338", "Drum unit", 3),
]

FIRMA = ["P&M SERVIS", "Tirana, Albania",
         "printertechn@gmail.com · +355 69 773 0230"]
KUSHTET = [
    ("Incoterms", "DAP Tirana, Albania"),
    ("Payment", "30% deposit, 70% before shipment"),
    ("Goods", "New compatible — not refilled, not remanufactured"),
    ("Warranty", "12 months from delivery"),
    ("Required with the goods",
     "Datasheet per item showing the part number and the rated yield at 5% coverage"),
]


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def kerkesa_e_fresket():
    """Copë të kërkuara nëpër tendera nga VITI e këtej, dhe në sa tendera."""
    f = os.path.join(RRUGA, "tregu.db")
    cope, here = collections.Counter(), collections.Counter()
    if not os.path.exists(f):
        return cope, here
    c = sqlite3.connect(f)
    c.text_factory = lambda b: b.decode("utf-8", "ignore")
    dt = {}
    for cn, ref in c.execute("select cn, referenca from tenderi"):
        m = re.search(r"-(\d{2})-(\d{2})-(\d{4})$", ref or "")
        if m:
            try:
                dt[cn] = datetime.date(int(m.group(3)), int(m.group(1)),
                                       int(m.group(2)))
            except Exception:
                pass
    for cn, kodi, sasia in c.execute(
            "select cn, kodi, sasia from artikulli where sasia is not null"):
        d = dt.get(cn)
        if not d or d.year < VITI:
            continue
        s = str(sasia).split("|")[0].strip()
        try:
            n = int(float(s.replace(",", ".")))
        except Exception:
            continue
        if not (1 <= n <= 20000):
            continue
        for k in re.findall(r"[A-Z0-9][A-Z0-9-]{3,}", str(kodi or "").upper()):
            if len(past(k)) >= 5:
                cope[past(k)] += n
                here[past(k)] += 1
    return cope, here


def te_rinovuarat():
    """Kodet që Holanda i shënon 'remanufactured' — të rimbushura, jo të reja."""
    f = "/mnt/user-data/uploads/ca269931-for_Lirim_LISTA-FURNITORIT_3_.xlsx"
    out = set()
    if not os.path.exists(f):
        return out
    ws = openpyxl.load_workbook(f, data_only=True)["Sheet1"]
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] and "remanufactured" in str(r[10] or "").lower():
            out.add(past(r[0]))
    return out


def main():
    cope, here = kerkesa_e_fresket()
    rinovuar = te_rinovuarat()
    ws0 = openpyxl.load_workbook(KRAHASIMI).worksheets[0]
    artikuj = []
    for r in ws0.iter_rows(min_row=2, values_only=True):
        if not r[0] or r[0] == "TOTALI" or len(str(r[0])) > 22:
            continue
        k = past(r[0])
        if k in HIQI or k in rinovuar:
            continue
        hol, stok = r[11], r[10]
        if not hol:            # porosia e parë shkon te Holanda: copë nga një
            continue
        if stok is not None and stok < 0:   # stok negativ = nuk e kanë
            continue
        artikuj.append({
            "kodi": r[0], "marka": r[1], "printeri": r[2] or "",
            "lloji": r[3] or "", "dyqane": r[4] or 0, "stok": stok or 0,
            "cope": cope.get(k, 0), "tendera": here.get(k, 0),
        })

    perdorur, grupet = set(), []

    # A — dyqani: sa më shumë dyqane e mbajnë
    a = sorted([x for x in artikuj if (x["dyqane"] or 0) >= 5],
               key=lambda x: -x["dyqane"])[:16]
    for x in a:
        perdorur.add(past(x["kodi"]))
        x["sasia"] = 6 if x["dyqane"] >= 7 else 5
    grupet.append(("A — Shop fast movers", a))

    # B — tenderat: kërkesë e freskët, nga 2025 e këtej
    b = sorted([x for x in artikuj if past(x["kodi"]) not in perdorur
                and x["cope"] >= 20], key=lambda x: -x["cope"])[:16]
    for x in b:
        perdorur.add(past(x["kodi"]))
        x["sasia"] = 6 if x["cope"] >= 150 else 4 if x["cope"] >= 60 else 3
    for kodi, marka, printeri, lloji, sasia in SHTESA:
        if past(kodi) in perdorur:
            continue
        perdorur.add(past(kodi))
        b.append({"kodi": kodi, "marka": marka, "printeri": printeri,
                  "lloji": lloji, "sasia": sasia, "dyqane": 0, "cope": 0})
    grupet.append(("B — Tender demand 2025–2026", b))

    # C — dramë dhe bojra
    def eshte_c(x):
        t = (x["lloji"] or "").lower()
        return "dram" in t or "drum" in t or "boj" in t
    c_ = sorted([x for x in artikuj if past(x["kodi"]) not in perdorur
                 and eshte_c(x) and (x["dyqane"] or 0) >= 2],
                key=lambda x: -(x["dyqane"] * 100 + min(x["cope"], 300)))[:10]
    for x in c_:
        perdorur.add(past(x["kodi"]))
        x["sasia"] = 4 if x["dyqane"] >= 5 else 3
    grupet.append(("C — Drums and ink cartridges", c_))

    titra = ["No.", "Part number", "Brand", "Printer model", "Type",
             "Quantity", "Unit price", "Total"]
    gj = [5, 16, 11, 34, 15, 9, 12, 12]
    TRUP = Font(name="Arial", size=10)
    H = Side(style="thin", color="BFBFBF")
    KUFI = Border(left=H, right=H, top=H, bottom=H)
    PLOTESO = PatternFill("solid", fgColor="FFF2CC")

    wb = Workbook()
    ws = wb.active
    ws.title = "Purchase order"
    r = 1
    for rr in FIRMA:
        ws.cell(row=r, column=1, value=rr).font = Font(
            name="Arial", size=11, bold=(r == 1))
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="PURCHASE ORDER").font = Font(
        name="Arial", size=13, bold=True)
    r += 1
    ws.cell(row=r, column=1,
            value="To: G&G / Ninestar Europe").font = Font(name="Arial", size=11)
    r += 2
    for emri, vlera in KUSHTET:
        ws.cell(row=r, column=1, value=emri).font = Font(
            name="Arial", size=10, bold=True)
        c = ws.cell(row=r, column=2, value=vlera)
        c.font = Font(name="Arial", size=10)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
        r += 1
    r += 1
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=r, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    r += 1

    nis, nr = r, 0
    for emri, grupi in grupet:
        if not grupi:
            continue
        c = ws.cell(row=r, column=1, value=emri)
        c.font = Font(name="Arial", bold=True, size=10, color="1F4E79")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        r += 1
        for x in grupi:
            nr += 1
            for j, v in enumerate([nr, x["kodi"], x["marka"], x["printeri"],
                                   x["lloji"], x["sasia"], None, None], 1):
                cc = ws.cell(row=r, column=j, value=v)
                cc.font = TRUP
                cc.border = KUFI
                if j in (7, 8):
                    cc.fill = PLOTESO
            ws.cell(row=r, column=8,
                    value=f'=IF(G{r}="","",F{r}*G{r})').font = TRUP
            r += 1

    ws.cell(row=r, column=5, value="TOTAL").font = Font(
        name="Arial", bold=True, size=11)
    for kol in (6, 8):
        L = get_column_letter(kol)
        cc = ws.cell(row=r, column=kol, value=f"=SUM({L}{nis}:{L}{r-1})")
        cc.font = Font(name="Arial", bold=True, size=11)

    n = ws.cell(row=r + 2, column=1, value=(
        "Please confirm stock availability, fill in the unit prices, and send "
        "us a proforma invoice with the total including freight to Tirana. If "
        "an item is not available, leave the row empty and tell us when you "
        "expect it back in stock."))
    n.font = Font(name="Arial", size=9, italic=True)
    n.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r + 2, start_column=1, end_row=r + 3, end_column=8)
    ws.column_dimensions["A"].width = 5
    wb.save(DALJA)

    for emri, g in grupet:
        print(f"{emri}: {len(g)} kode · {sum(x['sasia'] for x in g)} copë")
    print(f"gjithsej: {nr} kode")
    print(DALJA)


if __name__ == "__main__":
    main()
