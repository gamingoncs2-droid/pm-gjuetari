#!/usr/bin/env python3
"""Boshllëku Xerox — kodet që i blen sektori publik dhe s'i mban askush këtu.

Nxjerrë nga dokumentet e tenderave të APP: 188 kode Xerox që institucionet i
kërkojnë me emër, dhe që nuk dalin në asnjë nga 51 dyqanet shqiptare që ndjekim.
Makina e secilit kodi vjen nga vetë teksti i dokumentit, jo nga hamendje.

Dy skedarë:
  XEROX-PER-FURNITORIN.xlsx  — shkon te furnitorët, pa asnjë shifër tonën
  XEROX-BOSHLLEKU.xlsx       — kopja jote, me sa herë e kërkon secili tender
"""
import io
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
LISTA = "/home/claude/xerox-lista.json"
PER_FURNITORIN = os.path.join(RRUGA, "XEROX-PER-FURNITORIN.xlsx")
E_JONA = os.path.join(RRUGA, "XEROX-BOSHLLEKU.xlsx")

LETRA = """REQUEST FOR QUOTATION — XEROX COPIER CONSUMABLES

P&M Servis · Rruga 5 Maji, Zogu i Zi · Tirana 1001, Albania
printertechn@gmail.com · +355 69 773 0230

Dear Sir or Madam,

We are a printer and copier service company in Tirana, Albania, and we supply
public institutions here.

The «Xerox» tab lists the Xerox consumables used by our market. These are
office copier supplies — VersaLink, AltaLink, WorkCentre and Phaser families.
They are not sold in retail here, so we buy them directly.

Please quote the ones you can supply, and tell us:

  - unit price, DAP Tirana if possible, otherwise FOB or EXW — state which
  - the rated yield at 5% coverage for each item
  - MOQ and the quantity you hold in stock
  - lead time to Tirana, Albania

Conditions the goods must meet, from our public tender documents:

  - New compatible is accepted — our tenders say "original or equivalent"
  - The OEM part number each item replaces must be stated on the box
  - A datasheet per item, showing the part number and the rated yield
  - A written warranty, at least 12 months from delivery

If an item is outside your range, please leave the row empty — that is useful
to us as well.

Best regards
Lirim Beqo — P&M Servis, Tirana, Albania
"""


def flete(wb, emri, titra, gjeresia, rreshtat, ngjyra="1F4E79", pa_mbushur=()):
    ws = wb.create_sheet(emri)
    for i, (t, g) in enumerate(zip(titra, gjeresia), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=ngjyra)
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"
    TRUP = Font(name="Arial", size=10)
    VERDHE = PatternFill("solid", fgColor="FFF2CC")
    for r, vals in enumerate(rreshtat, 2):
        for i, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=i, value=v)
            c.font = TRUP
            if i in pa_mbushur:
                c.fill = VERDHE
    ws.auto_filter.ref = f"A1:{get_column_letter(len(titra))}{len(rreshtat)+1}"
    return ws


def main():
    d = json.load(io.open(LISTA, encoding="utf-8"))

    # ---- skedari i furnitorit: pa asnjë shifër tonën
    wb = Workbook()
    wl = wb.active
    wl.title = "Letter"
    wl.column_dimensions["A"].width = 96
    for i, rresht in enumerate(LETRA.split("\n"), 1):
        c = wl.cell(row=i, column=1, value=rresht)
        c.font = Font(name="Arial", size=10,
                      bold=rresht.isupper() and len(rresht) > 3)
        c.alignment = Alignment(vertical="top")
    # Pa kolonë ngjyre: institucionet i listojnë të katër kodet në të njëjtën
    # tabelë, pra çdo kod del pranë çdo ngjyre dhe nxjerrja doli e pabesueshme.
    # Furnitori e di ngjyrën nga vetë kodi; një ngjyrë e gabuar vetëm fut gabim.
    rr = [[x["k"], x["lloji"] or "", x["makina"] or "",
           None, None, None, None, None] for x in d]
    flete(wb, "Xerox",
          ["Part number", "Type", "Machines",
           "Unit price", "Currency", "Rated yield", "MOQ", "Stock"],
          [15, 22, 48, 12, 10, 12, 8, 10], rr, pa_mbushur=(4, 5, 6, 7, 8))
    wb.save(PER_FURNITORIN)

    # ---- kopja jonë: me kërkesën e matur
    wb2 = Workbook()
    wb2.remove(wb2.active)
    rr2 = [[x["k"], x["here"], x["lloji"] or "", x["makina"] or ""] for x in d]
    ws = flete(wb2, "Boshllëku",
               ["Kodi", "Sa herë e kërkojnë tenderat", "Lloji",
                "Makinat (nga dokumentet e tenderave)"],
               [15, 14, 22, 58], rr2, ngjyra="7F3F00")
    n = len(rr2) + 3
    nota = ws.cell(row=n, column=1, value=(
        "Këto janë kodet Xerox që dalin te dokumentet e tenderave të APP-së dhe "
        "që nuk i shet asnjë nga 51 dyqanet shqiptare që ndjekim. Kolona e dytë "
        "është sa herë del kodi nëpër ato dokumente — matje e jona, dhe nuk "
        "duhet t'i shkojë kurrë furnitorit. Makinat janë marrë nga teksti i "
        "vetë dokumenteve."))
    nota.font = Font(name="Arial", size=9, italic=True)
    nota.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=n, start_column=1, end_row=n + 3, end_column=4)
    wb2.save(E_JONA)

    me_makine = sum(1 for x in d if x["makina"])
    print(f"{len(d)} kode · me makinë nga dokumentet: {me_makine}")
    print(PER_FURNITORIN)
    print(E_JONA)


if __name__ == "__main__":
    main()
