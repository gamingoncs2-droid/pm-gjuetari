#!/usr/bin/env python3
"""Një skedar i vetëm për çdo furnitor — e gjithë gama, pa copa.

Bashkon çdo burim kodesh që kemi:
  • listën e tregut të brendshëm (51 dyqane shqiptare)
  • listën që i është dërguar tashmë një furnitori
  • kodet nga dokumentet e tenderave publike
  • kodet e shtuara me dorë (shtesa.json)

Hiqet çdo përsëritje, çdo kod i prishur, dhe çdo shifër jona. Dalja është një
skedar që i shkon njësoj Ninestar-it, Aster-it, Ten-Print-it apo kujtdo tjetër.
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
DALJA = os.path.join(RRUGA, "LISTA-MASTER.xlsx")

BURIMET = [
    (os.path.join(RRUGA, "TREGU-I-BRENDSHEM.xlsx"), None, 0, 1, 3),
    (os.path.join(RRUGA, "LISTA-FURNITORIT.xlsx"), "Quotation", 0, 1, 2),
    ("/mnt/user-data/uploads/2ea90778-LISTA-FURNITORIT_3.xlsx", "Quotation", 0, 1, 2),
]

PRISHUR = re.compile(r"(DRUM|UNIT|TONER|BLACK|OSE|EKUIVALENT|CARTRIDGE)$", re.I)
PERMASA = re.compile(r"^\d{2,3}[Xx]\d{2,3}", re.I)


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def i_vlefshem(k):
    k = str(k or "").strip()
    if not k or len(k) < 4 or len(k) > 24:
        return False
    if not re.search(r"\d", k):
        return False
    if PERMASA.match(k) or (len(k) > 10 and PRISHUR.search(past(k))):
        return False
    return True


def mblidh():
    out = {}
    for rruga, fleta, i_kod, i_marke, i_pers in BURIMET:
        if not os.path.exists(rruga):
            continue
        wb = openpyxl.load_workbook(rruga)
        ws = wb[fleta] if fleta and fleta in wb.sheetnames else wb.worksheets[0]
        for r in ws.iter_rows(min_row=2, values_only=True):
            k = r[i_kod] if i_kod < len(r) else None
            if not i_vlefshem(k):
                continue
            kk = past(k)
            marke = r[i_marke] if i_marke < len(r) else ""
            pers = r[i_pers] if i_pers < len(r) else ""
            e = out.setdefault(kk, {"kodi": str(k).strip(), "marka": "", "pers": ""})
            if marke and not e["marka"]:
                e["marka"] = str(marke).strip()
            if pers and len(str(pers)) > len(e["pers"]):
                e["pers"] = re.sub(r"\s+", " ", str(pers)).strip()[:80]

    f = os.path.join(RRUGA, "shtesa.json")
    if os.path.exists(f):
        for z in json.load(io.open(f, encoding="utf-8")).get("kodet", []):
            k = (z.get("kodi") or "").strip()
            if not i_vlefshem(k):
                continue
            e = out.setdefault(past(k), {"kodi": k, "marka": "", "pers": ""})
            e["marka"] = e["marka"] or z.get("marka", "")
            e["pers"] = e["pers"] or z.get("pershkrimi", "")
    return out


def letra(n):
    L = []
    a = L.append
    a("REQUEST FOR QUOTATION")
    a("P&M Servis · Tirana, Albania · printertechn@gmail.com · +355 69 773 0230")
    a("")
    a("Dear Sir or Madam,")
    a("")
    a("We are a printer service and consumables supply company in Albania. We serve")
    a("business customers and we bid regularly in public-sector tenders.")
    a("")
    a(f"The «Quotation» tab of this file lists {n} part numbers — the full range we")
    a("work with. We would like a unit price for each one.")
    a("")
    a("Please fill the yellow columns. If an item is outside your range, just leave")
    a("the row empty — that is useful to us too, so we know where to look elsewhere.")
    a("")
    a("WHAT WE NEED FROM YOU")
    a("  - unit price, FOB or EXW — please state which")
    a("  - your own code and the OEM code it replaces")
    a("  - MOQ and the quantity you have in stock right now")
    a("  - days until dispatch, plus transit days to Tirana, Albania")
    a("  - weight and volume, for the freight calculation")
    a("  - warranty and return terms")
    a("")
    a("CONDITIONS THE GOODS MUST MEET")
    a("These come from the public tender documents, not from us. A bid is")
    a("disqualified if they are not met:")
    a("  - Goods NEW and UNOPENED — not refilled, not recycled, not remanufactured")
    a("  - Manufacturer part number clearly stated for every item")
    a("  - Catalogue or datasheet for every item")
    a("  - Written warranty, at least 12 months from delivery to the end client")
    a("  - Production date not older than 12 months")
    a("  - Some tenders require GENUINE OEM with an originality seal — please tell us")
    a("    whether you can supply genuine as well, and at what separate price")
    a("")
    a("Order quantities are confirmed per order, once prices are agreed.")
    a("")
    a("Best regards")
    a("Lirim Beqo — P&M Servis, Tirana, Albania")
    a("printertechn@gmail.com · +355 69 773 0230")
    return "\n".join(L)


def main():
    kat = mblidh()
    rr = sorted(kat.values(), key=lambda e: e["kodi"].upper())

    wb = Workbook()
    wl = wb.active
    wl.title = "Letra"
    wl.column_dimensions["A"].width = 100
    for i, rresht in enumerate(letra(len(rr)).split("\n"), 1):
        c = wl.cell(row=i, column=1, value=rresht)
        c.font = Font(name="Arial", size=10,
                      bold=rresht.isupper() and len(rresht) > 3)
        c.alignment = Alignment(vertical="top")

    ws = wb.create_sheet("Quotation")
    titra = ["Part number", "Brand", "Description",
             "Your unit price", "Currency", "FOB / EXW", "Your code",
             "MOQ", "Stock now", "Lead time (days)", "Notes"]
    gj = [18, 12, 52, 14, 10, 11, 16, 8, 10, 14, 24]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"

    TRUP = Font(name="Arial", size=10)
    PLOTESO = PatternFill("solid", fgColor="FFF2CC")
    r_ = 2
    for e in rr:
        ws.cell(row=r_, column=1, value=e["kodi"]).font = TRUP
        ws.cell(row=r_, column=2, value=e["marka"]).font = TRUP
        ws.cell(row=r_, column=3, value=e["pers"]).font = TRUP
        for col in range(4, 12):
            c = ws.cell(row=r_, column=col)
            c.fill, c.font = PLOTESO, TRUP
        r_ += 1
    ws.auto_filter.ref = f"A1:K{r_-1}"

    sh = ws.cell(row=r_ + 2, column=1, value=(
        "Please fill the yellow columns. Goods must be new and unopened, with the "
        "manufacturer part number stated and a 12-month written warranty. Order "
        "quantities are confirmed per order, once prices are agreed."))
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 2, start_column=1, end_row=r_ + 4, end_column=11)
    wb.save(DALJA)
    print(f"{len(rr)} kode")
    print(DALJA)


if __name__ == "__main__":
    main()
