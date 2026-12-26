#!/usr/bin/env python3
"""Përgjigjja për 77 modelet që furnitori nuk i kuotoi — "Need OEM Code".

Secili model merr njërën nga tri gjendjet:
  TASHMË E KUOTUAR — kodi gjendet me çmim brenda po atij skedari
  KODI — kodi i gjetur, pritet çmimi
  JO I TYRE — printer termik etiketash; Ninestar nuk prodhon për to
"""
import io
import os
import sys

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
BURIMI = "/mnt/user-data/uploads/9e91cd51-Quotation_for_PM_Servis-_Albani.xlsx"
DALJA = os.path.join(RRUGA, "KODET-E-MUNGUARA.xlsx")

# model (si e shkruan furnitori) -> (kodi, shenim, a eshte kuotuar tashme)
KODET = {
    # —— tashmë të kuotuara brenda po atij skedari ——
    "ECOTANK-L3210": ("Epson 003 (T00V) BK/C/M/Y", "already quoted in Part 1 — USD 0.73", True),
    "ECOTANK-L3560": ("Epson 003 (T00V) BK/C/M/Y", "already quoted in Part 1 — USD 0.73", True),
    "ECOTANK-L5310": ("Epson 003 (T00V) BK/C/M/Y", "already quoted in Part 1 — USD 0.73", True),
    "L-3276": ("Epson 003 (T00V) BK/C/M/Y", "already quoted in Part 1 — USD 0.73", True),
    "L-3286": ("Epson 003 (T00V) BK/C/M/Y", "already quoted in Part 1 — USD 0.73", True),
    "PIXMA-MG2551S": ("Canon PG-545 + CL-546", "already quoted — USD 7.87 / 8.16", True),
    "M-G2551S": ("Canon PG-545 + CL-546", "already quoted — USD 7.87 / 8.16", True),
    "PIXMA-TS3350": ("Canon PG-545 + CL-546", "already quoted — USD 7.87 / 8.16", True),
    "PIXMA-TS4150I": ("Canon PG-545 + CL-546", "already quoted — USD 7.87 / 8.16", True),
    "TS-4150I": ("Canon PG-545 + CL-546", "already quoted — USD 7.87 / 8.16", True),
    "MFC-L6950DW": ("Brother TN-3600 / TN-3600XL", "TN-3600 already quoted — USD 5.65", True),

    # —— kode të gjetura, presim çmimin ——
    "DESKJET-2320": ("HP 305 / 305XL (3YM61A / 3YM62A black, 3YM60A / 3YM63A tri-colour)",
                     "", False),
    "DESKJET-2820E": ("HP 305 / 305XL (3YM61A / 3YM62A black, 3YM60A / 3YM63A tri-colour)",
                      "", False),
    "SMART TANK-580": ("HP GT53 / GT53XL black (1VV22A / 1VV21A) + GT52 C/M/Y "
                       "(M0H54A / M0H55A / M0H56A)", "", False),
    "SMART TANK-581": ("HP GT53 / GT53XL black + GT52 C/M/Y", "", False),
    "SMART TANK-585": ("HP GT53 / GT53XL black + GT52 C/M/Y", "", False),
    "G-2416": ("Canon GI-490 BK/C/M/Y (0663C001 / 0664C001 / 0665C001 / 0666C001)",
               "", False),
    "PIXMA-G2416": ("Canon GI-490 BK/C/M/Y", "", False),
    "G-X2051": ("Canon GI-41 PGBK/C/M/Y (4528C001 / 4543C001 / 4544C001 / 4545C001)",
                "", False),
    "G-04": ("Canon GI-41 PGBK/C/M/Y — please confirm the exact G-series model",
             "", False),
    "MFC-J5330DW": ("Brother LC3217 BK/C/M/Y or LC3219XL BK/C/M/Y", "", False),
    "MFC-J5340DW": ("Brother LC3217 / LC3219XL", "", False),
    "MFC-J6975DW": ("Brother LC3219XL BK/C/M/Y", "", False),
    "L-C422XLVAL": ("Brother LC422XL value pack BK/C/M/Y", "", False),
    "DCP-T425WYJ": ("Brother BT5000 C/M/Y + BT6000 BK ink bottles", "", False),

    # —— jashtë gamës së furnitorit ——
    "TM-T20X": ("", "thermal receipt printer — paper roll, no ink/toner", None),
    "TM-T20III": ("", "thermal receipt printer — paper roll, no ink/toner", None),
    "TM-T20IV": ("", "thermal receipt printer — paper roll, no ink/toner", None),
    "TM-T88VII": ("", "thermal receipt printer — paper roll, no ink/toner", None),
    "TM-L90": ("", "thermal label printer — label roll, no ink/toner", None),
}
# Rongta dhe Zebra: printera termikë etiketash
PREFIKSA_JASHTE = ("RP-", "ZD-", "ZT-", "L-I4278")


def gjendja(model):
    m = model.strip().upper()
    if m in KODET:
        kodi, shenim, kuotuar = KODET[m]
        if kuotuar is None:
            return "JO I TYRE", kodi, shenim
        return ("TASHMË E KUOTUAR" if kuotuar else "KODI"), kodi, shenim
    if any(m.startswith(p) for p in PREFIKSA_JASHTE):
        return "JO I TYRE", "", "thermal label printer — label/ribbon roll, no ink/toner"
    return "PËR T'U GJETUR", "", ""


def main():
    wb0 = openpyxl.load_workbook(BURIMI, data_only=True)
    pa = [r for r in wb0["Part 3"].iter_rows(min_row=2, values_only=True)
          if r[1] and r[8] in (None, "")]

    wb = Workbook()
    ws = wb.active
    ws.title = "Missing OEM codes"
    titra = ["Brand", "Model (as in your sheet)", "Type", "Status",
             "OEM code", "Note", "Your price (USD)", "MOQ"]
    gj = [11, 26, 10, 20, 52, 42, 15, 8]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"

    TRUP = Font(name="Arial", size=10)
    NGJ = {"KODI": "FFF2CC", "TASHMË E KUOTUAR": "C6EFCE",
           "JO I TYRE": "F2F2F2", "PËR T'U GJETUR": "FCE4D6"}
    r_, numra = 2, {}
    for r in pa:
        st, kodi, shenim = gjendja(str(r[1]))
        numra[st] = numra.get(st, 0) + 1
        for col, v in ((1, r[0]), (2, r[1]), (3, r[2]), (4, st),
                       (5, kodi), (6, shenim)):
            c = ws.cell(row=r_, column=col, value=v)
            c.font = TRUP
            if col == 4:
                c.fill = PatternFill("solid", fgColor=NGJ[st])
        if st == "KODI":
            for col in (7, 8):
                ws.cell(row=r_, column=col).fill = PatternFill(
                    "solid", fgColor="FFF2CC")
        r_ += 1
    ws.auto_filter.ref = f"A1:H{r_-1}"

    sh = ws.cell(row=r_ + 1, column=1, value=(
        "Rows marked KODI: the OEM code is filled in — please quote the yellow columns.   "
        "Rows marked TASHMË E KUOTUAR / already quoted: the consumable is already priced "
        "elsewhere in your own sheet, no action needed.   "
        "Rows marked JO I TYRE: thermal receipt/label printers — they use paper or ribbon "
        "rolls, not ink or toner, so they are outside this quotation."))
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 1, start_column=1, end_row=r_ + 4, end_column=8)
    wb.save(DALJA)
    print(" · ".join(f"{k}: {v}" for k, v in sorted(numra.items())))
    print(DALJA)


if __name__ == "__main__":
    main()
