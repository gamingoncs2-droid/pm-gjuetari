#!/usr/bin/env python3
"""Lista e furnizimit — vetëm produktet, pa asnjë çmim.

Çdo kod vjen me një shenjë që thotë sa i provuar është, dhe prej nga:

  A — e kërkon tenderi DHE e mban tregu   → blije, provohet nga të dyja anët
  B — vetëm tenderi e kërkon              → blije kur ke tenderin në dorë
  C — vetëm tregu e mban                  → për banakun, jo për tender
  D — gjurmë e dobët                      → mos u nis prej saj

Çmimet nuk hyjnë këtu: ato merren nga furnitorët.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analiza_stokut as an
import kerkesa_e_tregut as kt

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
BURIMI = os.path.join(RRUGA, "LISTA-FURNITORIT.xlsx")
DALJA = os.path.join(RRUGA, "LISTA-E-FURNIZIMIT.xlsx")

NGJYRAT = {"A": "C6EFCE", "B": "FFF2CC", "C": "DDEBF7", "D": "F2F2F2"}
SHPJEGIMI = {
    "A": "e kërkon tenderi dhe e mban tregu",
    "B": "e kërkon vetëm tenderi",
    "C": "e mban vetëm tregu",
    "D": "gjurmë e dobët",
}


def klasa(x):
    t, dy = x.get("tendera", 0), x.get("dyqane", 0)
    if t >= 2 and dy >= 3:
        return "A"
    if t >= 2:
        return "B"
    if dy >= 3:
        return "C"
    return "D"


def main():
    wb0 = openpyxl.load_workbook(BURIMI)
    ws0 = wb0["Quotation"]
    rreshtat = [r for r in ws0.iter_rows(min_row=2, values_only=True) if r[0]]
    d = {x["kodi"].upper(): x for x in an.mbledh()}

    me_klase = []
    for r in rreshtat:
        x = d.get(str(r[0]).upper(), {})
        me_klase.append((klasa(x), r[0], r[1], r[2], x))
    rendi = {"A": 0, "B": 1, "C": 2, "D": 3}
    me_klase.sort(key=lambda z: (rendi[z[0]], str(z[1])))

    wb = Workbook()
    ws = wb.active
    ws.title = "Lista e furnizimit"
    titra = ["Grupi", "Çfarë do të thotë", "Kodi", "Marka", "Çfarë është"]
    gj = [8, 32, 18, 12, 48]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"

    TRUP = Font(name="Arial", size=10)
    r_ = 2
    for kl, kodi, marka, pershkrim, _x in me_klase:
        mbushja = PatternFill("solid", fgColor=NGJYRAT[kl])
        for col, vlera in ((1, kl), (2, SHPJEGIMI[kl]), (3, kodi),
                           (4, marka or ""), (5, pershkrim or "")):
            c = ws.cell(row=r_, column=col, value=vlera)
            c.font = TRUP
            if col <= 2:
                c.fill = mbushja
        r_ += 1
    ws.auto_filter.ref = f"A1:E{r_-1}"

    numrat = {}
    for kl, *_ in me_klase:
        numrat[kl] = numrat.get(kl, 0) + 1
    sh = ws.cell(row=r_ + 1, column=1, value=(
        f"A ({numrat.get('A', 0)} kode) — e kërkojnë tenderat dhe e mbajnë dyqanet: "
        "nga këto nis furnizimin.   "
        f"B ({numrat.get('B', 0)}) — e kërkojnë vetëm tenderat: porositi kur fiton, "
        "mos i mbaj në raft.   "
        f"C ({numrat.get('C', 0)}) — i mbajnë vetëm dyqanet: për banakun.   "
        f"D ({numrat.get('D', 0)}) — dalin rrallë dhe nuk i gjej te 51 dyqanet që ndjek: "
        "mos u nis prej tyre.   "
        "Baza: dokumentet e 3 viteve të fundit të tenderave publike dhe katalogjet "
        "e 51 dyqaneve shqiptare. Dyqanet pa faqe interneti nuk janë brenda."))
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 1, start_column=1, end_row=r_ + 5, end_column=5)
    wb.save(DALJA)
    print(" · ".join(f"{k}: {v}" for k, v in sorted(numrat.items())))
    print(DALJA)


if __name__ == "__main__":
    main()
