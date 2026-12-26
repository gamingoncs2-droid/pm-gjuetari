#!/usr/bin/env python3
"""Raundi i dytë për furnitorin — VETËM ato që nuk i ka kuotuar ende.

Nuk i dërgohet e njëjta listë dy herë. Kjo merr listën e tregut të brendshëm,
heq çdo kod që furnitori e ka çmuar tashmë në kuotën e vet, dhe lë mbetjen.

Brenda nuk ka asnjë shifër tonën: as sa dyqane e mbajnë, as çmim tregu, as
tendera. Vetëm kodi, marka, lloji dhe përshkrimi.
"""
import io
import os
import re
import sys
import time

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
TREGU = os.path.join(RRUGA, "TREGU-I-BRENDSHEM.xlsx")
KUOTA = "/mnt/user-data/uploads/9e91cd51-Quotation_for_PM_Servis-_Albani.xlsx"
DALJA = os.path.join(RRUGA, "LISTA-RAUNDI-2.xlsx")

# Sa dyqane duhet ta mbajnë një kod që t'ia vlejë të kërkohet çmim.
# 3+ do të thotë: e mban të paktën një e njëzetë e tregut që ndjek.
PRAGU = 3


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def tashme_te_kuotuara():
    wb = openpyxl.load_workbook(KUOTA, data_only=True)
    out = set()
    for fleta, kol in (("Part 1", 1), ("Part 3", 3)):
        for r in wb[fleta].iter_rows(min_row=2, values_only=True):
            if not r[kol]:
                continue
            for k in re.findall(r"[A-Z0-9][A-Z0-9-]{3,}", str(r[kol]).upper()):
                if len(past(k)) >= 4:
                    out.add(past(k))
    return out


def main():
    kuotuar = tashme_te_kuotuara()
    ws0 = openpyxl.load_workbook(TREGU).active
    rr = [r for r in ws0.iter_rows(min_row=2, values_only=True)
          if r[0] and isinstance(r[4], int)]
    mbetja = [r for r in rr
              if past(r[0]) not in kuotuar and r[4] >= PRAGU]
    mbetja.sort(key=lambda r: str(r[0]))

    wb = Workbook()
    ws = wb.active
    ws.title = "Round 2"
    titra = ["Part number", "Brand", "Type", "Description",
             "Your unit price", "Currency", "FOB / EXW", "Your code",
             "MOQ", "Stock now", "Lead time (days)", "Notes"]
    gj = [18, 12, 20, 50, 14, 10, 11, 16, 8, 10, 14, 22]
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
        ws.cell(row=r_, column=3, value=r[2] or "").font = TRUP
        ws.cell(row=r_, column=4, value=(r[3] or "")[:70]).font = TRUP
        for col in range(5, 13):
            c = ws.cell(row=r_, column=col)
            c.fill, c.font = PLOTESO, TRUP
        r_ += 1
    ws.auto_filter.ref = f"A1:L{r_-1}"

    sh = ws.cell(row=r_ + 2, column=1, value=(
        "These are the items from our range that were not covered by your first "
        "quotation. Everything you already priced has been removed, so there is no "
        "overlap with your previous sheet. Please fill the yellow columns. Goods must "
        "be new and unopened, with the manufacturer part number stated and a 12-month "
        "written warranty."))
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 2, start_column=1, end_row=r_ + 4, end_column=12)
    wb.save(DALJA)

    print(f"tashmë të kuotuara: {len(kuotuar)}")
    print(f"mbetja për raundin 2 (me {PRAGU}+ dyqane): {len(mbetja)}")
    print(DALJA)


if __name__ == "__main__":
    main()
