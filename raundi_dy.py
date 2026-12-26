#!/usr/bin/env python3
"""Raundi 2 — pikërisht kodet e listës sonë që mbetën pa çmim.

Prerja bëhet nga vetë përgjigjja e tyre: marrim listën që u dërgua, heqim çdo
kod që ata e kuotuan, dhe mbetja shkon prapa. Asnjë shtesë e jona, asnjë
përsëritje e asaj që kanë çmuar.
"""
import io
import os
import re
import sys

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
E_DERGUARA = "/mnt/user-data/uploads/2ea90778-LISTA-FURNITORIT_3.xlsx"
KUOTA = "/mnt/user-data/uploads/9e91cd51-Quotation_for_PM_Servis-_Albani.xlsx"
DALJA = os.path.join(RRUGA, "LISTA-RAUNDI-2.xlsx")


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def kodet_e_kuotuara():
    """Çdo kod që shfaqet me çmim në përgjigjen e tyre."""
    wb = openpyxl.load_workbook(KUOTA, data_only=True)
    out = set()
    for fleta, kol_kodi, kol_cmimi in (("Part 1", 1, 8), ("Part 3", 3, 8)):
        for r in wb[fleta].iter_rows(min_row=2, values_only=True):
            if not r[kol_kodi] or r[kol_cmimi] in (None, ""):
                continue
            for k in re.findall(r"[A-Z0-9][A-Z0-9-]{3,}", str(r[kol_kodi]).upper()):
                if len(past(k)) >= 4:
                    out.add(past(k))
    return out


def letra(sa_derguar, sa_kuotuar, sa_mbetur):
    L = []
    a = L.append
    a("SECOND ROUND — ITEMS STILL WITHOUT A PRICE")
    a("P&M Servis · Tirana, Albania · printertechn@gmail.com · +355 69 773 0230")
    a("")
    a("Dear Lyra,")
    a("")
    a("Thank you for the quotation.")
    a("")
    a(f"Of the {sa_derguar} part numbers in the list we sent you, {sa_kuotuar} came")
    a(f"back with a price. The remaining {sa_mbetur} are still open, and they are the")
    a("ones listed on the «Round 2» tab of this file.")
    a("")
    a("Nothing you have already priced is repeated here, so there is no overlap with")
    a("your previous sheet.")
    a("")
    a("WHAT WE NEED FROM YOU")
    a("  - unit price, FOB or EXW — state which")
    a("  - your code and the OEM code it replaces")
    a("  - MOQ and the quantity you have in stock right now")
    a("  - days until dispatch, plus transit days to Tirana, Albania")
    a("  - weight and volume, for the freight calculation")
    a("  - warranty and return terms")
    a("")
    a("If an item is outside your range, please just leave the row empty — that is")
    a("useful to us as well, so we know where to look elsewhere.")
    a("")
    a("CONDITIONS THE GOODS MUST MEET")
    a("These come from the public tender documents, not from us, and a bid is")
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
    kuotuar = kodet_e_kuotuara()
    ws0 = openpyxl.load_workbook(E_DERGUARA)["Quotation"]
    derguar = [r for r in ws0.iter_rows(min_row=2, values_only=True) if r[0]]
    mbetja = [r for r in derguar if past(r[0]) not in kuotuar]
    mbetja.sort(key=lambda r: str(r[0]))

    wb = Workbook()
    wl = wb.active
    wl.title = "Letra"
    wl.column_dimensions["A"].width = 100
    teksti = letra(len(derguar), len(derguar) - len(mbetja), len(mbetja))
    for i, rresht in enumerate(teksti.split("\n"), 1):
        c = wl.cell(row=i, column=1, value=rresht)
        c.font = Font(name="Arial", size=10,
                      bold=rresht.isupper() and len(rresht) > 3)
        c.alignment = Alignment(vertical="top")

    ws = wb.create_sheet("Round 2")
    titra = ["Part number", "Brand", "Description",
             "Your unit price", "Currency", "FOB / EXW", "Your code",
             "MOQ", "Stock now", "Lead time (days)", "Notes"]
    gj = [18, 12, 50, 14, 10, 11, 16, 8, 10, 14, 24]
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
    for r in mbetja:
        ws.cell(row=r_, column=1, value=r[0]).font = TRUP
        ws.cell(row=r_, column=2, value=r[1] or "").font = TRUP
        ws.cell(row=r_, column=3, value=(r[2] or "")[:70]).font = TRUP
        for col in range(4, 12):
            c = ws.cell(row=r_, column=col)
            c.fill, c.font = PLOTESO, TRUP
        r_ += 1
    ws.auto_filter.ref = f"A1:K{r_-1}"

    sh = ws.cell(row=r_ + 2, column=1, value=(
        "These are the part numbers from our original list that were not covered by "
        "your first quotation. Please fill the yellow columns. If an item is outside "
        "your range, leave the row empty."))
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 2, start_column=1, end_row=r_ + 4, end_column=11)
    wb.save(DALJA)

    print(f"u dërguan {len(derguar)} · kuotuan {len(derguar)-len(mbetja)} · "
          f"mbetën {len(mbetja)}")
    print(DALJA)


if __name__ == "__main__":
    main()
