#!/usr/bin/env python3
"""Lista sipas TREGUT TË BRENDSHËM — çfarë shitet vërtet në Shqipëri.

Baza: 12.397 produkte konsumabli nga 51 dyqane shqiptare.
Rregulli: sa më shumë dyqane e mbajnë një kod, aq më shumë shitet. Aq.

Tenderat nuk e vendosin këtë listë. Ato shtojnë vetëm një shenjë anash, që ta
dish nëse kodi del edhe në prokurim publik.

Dalja: një skedar, me kodet të renditura sipas sa dyqane i mbajnë.
"""
import io
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
DALJA = os.path.join(RRUGA, "TREGU-I-BRENDSHEM.xlsx")

KONSUM = re.compile(r"toner|bojr?[ëae]|cartridge|kartrix|kartush|patron|fishek|"
                    r"drum|tambur|ink\b|refill|rimbushje|developer|fuser|imaging", re.I)
JO = re.compile(r"thinkpad|laptop|notebook|lenovo|macbook|monitor|tastier|mouse|"
                r"kabllo|hard disk|\bssd\b|\bram\b|printer\s+[a-z]*\s*\d+\s*(ppm|faqe/min)", re.I)

# Kodet e prodhuesve — gjithë format që shfaqen te dyqanet
KODI = re.compile(
    r"\b("
    r"C[EBF]\d{3}[A-Z]{0,2}|Q\d{4}[A-Z]|W\d{3,4}[A-Z]|"          # HP
    r"TN-?\d{3,4}[A-Z]{0,3}|DR-?\d{3,4}[A-Z]{0,3}|LC-?\d{2,4}[A-Z]{0,2}|"  # Brother
    r"BT-?\d{4}|"
    r"MLT-?[DRC]\d{3}[A-Z]?|CLT-?[KCMY]\d{3}[A-Z]?|"              # Samsung
    r"TK-?\d{3,4}[A-Z]?|DK-?\d{3,4}|MK-?\d{3,4}|"                 # Kyocera
    r"\d{3}R\d{5}|\d{3}[KS]\d{5}|"                                # Xerox
    r"\d{2}[A-Z]\d[A-Z0-9]{2,4}|\d{2}[A-Z]\d{4}|"                 # Lexmark
    r"C-?EXV\s?\d{1,2}|NPG-?\d{1,2}|GPR-?\d{1,2}|CRG-?\d{3}[A-Z]?|"  # Canon
    r"PG-?\d{2,3}[A-Z]{0,2}|CL-?\d{2,3}[A-Z]{0,2}|CLI-?\d{2,3}[A-Z]{0,2}|"
    r"PGI-?\d{2,3}[A-Z]{0,2}|GI-?\d{2,3}[A-Z]{0,4}|"
    r"4[45]\d{6}|"                                                # OKI
    r"C13T\d{5}|T\d{3,4}|"                                        # Epson
    r"SP\s?\d{3,4}[A-Z]{0,2}|GC\d{2}|"                            # Ricoh
    r"\d{3}XL|GT5[23][A-Z]{0,2}"                                  # HP numerike
    r")\b", re.I)

MARKAT = ("HP", "Canon", "Epson", "Brother", "Lexmark", "Xerox", "Kyocera",
          "Samsung", "Ricoh", "OKI", "Konica", "Minolta", "Sharp", "Pantum")

LLOJI = [(r"\bdrum|tambur|imaging\b", "Dram / njësi imazhi"),
         (r"\bfuser\b", "Fuser"),
         (r"\bdeveloper\b", "Developer"),
         (r"\bmaintenance|mir[ëe]mbajtje kit\b", "Maintenance kit"),
         (r"\brefill|rimbushje|shishe\b", "Bojë shishe (refill)"),
         (r"\bkartush|patron|ink\b|bojr?[ëae]\b", "Bojë kartushë"),
         (r"\btoner\b", "Toner")]

ORIGJINAL = re.compile(r"origjinal|orgjinal|\bOEM\b|genuine", re.I)
KOMPAT = re.compile(r"kompatib|compatib|ekuivalent", re.I)


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def lloji_i(t):
    for rx, emri in LLOJI:
        if re.search(rx, t, re.I):
            return emri
    return "Toner"


def mesorja(a):
    a = sorted(a)
    return a[len(a) // 2] if a else None


def mblidh():
    f = os.path.join(RRUGA, "docs", "produktet.json")
    d = json.load(io.open(f, encoding="utf-8"))
    lista = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    kat = defaultdict(lambda: {"dyqane": set(), "emri": "", "marka": "",
                               "komp": [], "orig": []})
    for x in lista:
        em = x.get("emri") or ""
        if not KONSUM.search(em) or JO.search(em):
            continue
        cm = x.get("cmimi")
        eshte_orig = bool(ORIGJINAL.search(em) and not KOMPAT.search(em))
        for k in {past(m) for m in KODI.findall(em)}:
            if len(k) < 4:
                continue
            e = kat[k]
            e["dyqane"].add(x.get("dyqani", ""))
            if cm:
                e["orig" if eshte_orig else "komp"].append(float(cm))
            if not e["emri"]:
                e["emri"] = re.sub(r"\s+", " ", em)[:95]
            if not e["marka"]:
                for m in MARKAT:
                    if re.search(rf"\b{m}\b", em, re.I):
                        e["marka"] = m
                        break
    return kat


def tenderat():
    """Vetëm si shenjë anash: a del ky kod edhe në prokurim publik."""
    try:
        import sqlite3
        db = sqlite3.connect(os.path.join(RRUGA, "tregu.db"))
        return {past(r[0]): r[1] for r in db.execute(
            "SELECT kodi, COUNT(DISTINCT cn) FROM artikulli GROUP BY UPPER(kodi)")}
    except Exception:
        return {}


def main():
    kat = mblidh()
    tnd = tenderat()
    rr = [(len(v["dyqane"]), k, v) for k, v in kat.items() if len(v["dyqane"]) >= 2]
    rr.sort(key=lambda z: (-z[0], z[1]))

    wb = Workbook()
    ws = wb.active
    ws.title = "Tregu i brendshem"
    titra = ["Kodi", "Marka", "Lloji", "Çfarë është",
             "Sa dyqane e mbajnë", "Çmimi i tregut (L)"]
    gj = [18, 12, 20, 56, 15, 16]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"

    TRUP = Font(name="Arial", size=10)
    r_ = 2
    for n, k, v in rr:
        cm = mesorja(v["komp"]) or mesorja(v["orig"])
        ws.cell(row=r_, column=1, value=k).font = TRUP
        ws.cell(row=r_, column=2, value=v["marka"]).font = TRUP
        ws.cell(row=r_, column=3, value=lloji_i(v["emri"])).font = TRUP
        ws.cell(row=r_, column=4, value=v["emri"][:80]).font = TRUP
        ws.cell(row=r_, column=5, value=n).font = TRUP
        ws.cell(row=r_, column=6, value=round(cm) if cm else None).font = TRUP
        ws.cell(row=r_, column=6).number_format = "#,##0"
        r_ += 1
    ws.auto_filter.ref = f"A1:F{r_-1}"

    sh = ws.cell(row=r_ + 1, column=1, value=(
        "Renditur sipas sa dyqane shqiptare e mbajnë kodin — sa më shumë dyqane, "
        "aq më shumë shitet. Baza: 12.397 produkte konsumabli nga 51 dyqane me faqe "
        "interneti. Dyqanet pa faqe nuk janë brenda. Çmimi është ai i kompatibilit "
        "kur ka, ndryshe i origjinalit."))
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 1, start_column=1, end_row=r_ + 4, end_column=6)
    wb.save(DALJA)
    print(f"{len(rr)} kode")
    for pr in (10, 8, 6, 4, 3, 2):
        print(f"   me {pr}+ dyqane: {sum(1 for n, _, _ in rr if n >= pr)}")
    print(DALJA)


if __name__ == "__main__":
    main()
