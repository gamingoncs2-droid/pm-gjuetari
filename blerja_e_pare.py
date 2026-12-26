#!/usr/bin/env python3
"""Lista e blerjes së parë — 25 kodet më të kërkuara, burimi më i lirë.

Renditja bëhet me dy sinjale që i kemi të dyja nga të dhëna reale: sa dyqane
shqiptare e mbajnë kodin, dhe sa copë janë kërkuar për të nëpër tenderat e APP.
Sasia nuk është parashikim shitjeje — nuk kemi historik shitjesh — po nivel
stoku për një dyqan që sapo hapet.
"""
import collections
import os
import re
import sqlite3

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
KRAHASIMI = os.path.join(RRUGA, "KRAHASIMI-I-BURIMEVE.xlsx")
DALJA = os.path.join(RRUGA, "BLERJA-E-PARE.xlsx")
SA_KODE = 25


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def kerkesa_e_tenderave():
    """Sa copë janë kërkuar për çdo kod nëpër dokumentet e tenderave."""
    f = os.path.join(RRUGA, "tregu.db")
    out = collections.Counter()
    if not os.path.exists(f):
        return out
    c = sqlite3.connect(f)
    c.text_factory = lambda b: b.decode("utf-8", "ignore")
    for kodi, sasia in c.execute(
            "select kodi, sasia from artikulli where sasia is not null"):
        s = str(sasia).split("|")[0].strip()
        try:
            n = int(float(s.replace(",", ".")))
        except Exception:
            continue
        if not (1 <= n <= 20000):
            continue
        for k in re.findall(r"[A-Z0-9][A-Z0-9-]{3,}", str(kodi or "").upper()):
            if len(past(k)) >= 5:
                out[past(k)] += n
    return out


def sa_per_dy_muaj(dyqane, tender_cope):
    """Nivel stoku për dy muajt e parë — jo parashikim shitjeje."""
    d = dyqane or 0
    n = 6 if d >= 7 else 5 if d >= 5 else 4 if d >= 3 else 3
    if tender_cope >= 150:
        n += 2
    elif tender_cope >= 50:
        n += 1
    return n


def main():
    ws = openpyxl.load_workbook(KRAHASIMI).worksheets[0]
    kerkesa = kerkesa_e_tenderave()
    rr = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0] or r[0] == "TOTALI" or len(str(r[0])) > 22:
            continue
        kodi, marka, printeri, lloji, dyqane = r[0], r[1], r[2], r[3], r[4] or 0
        kina_l, moq, hol_l, stok, treg = r[8], r[7], r[11], r[10], r[13]
        if not treg or not (kina_l or hol_l):
            continue
        t = kerkesa.get(past(kodi), 0)
        n = sa_per_dy_muaj(dyqane, t)

        # Burimi më i lirë PËR KËTË SASI — MOQ-ja e Kinës numëron.
        zgjedhjet = []
        if hol_l:
            zgjedhjet.append(("Holanda", hol_l, n, hol_l * n))
        if kina_l:
            n_kina = max(n, moq or 1)
            zgjedhjet.append(("Kina", kina_l, n_kina, kina_l * n_kina))
        zgjedhjet.sort(key=lambda x: x[3])
        burimi, njesia, sasia, kosto = zgjedhjet[0]

        # Nëse Kina del më lirë vetëm sepse MOQ-ja e detyron sasi të madhe,
        # mbaje Holandën: për blerjen e parë nuk duam 20 copë të një kodi.
        if burimi == "Kina" and hol_l and sasia > n * 2:
            burimi, njesia, sasia, kosto = ("Holanda", hol_l, n, hol_l * n)

        rr.append({
            "kodi": kodi, "marka": marka, "printeri": printeri, "lloji": lloji,
            "dyqane": dyqane, "tender": t, "burimi": burimi,
            "njesia": round(njesia), "sasia": sasia, "kosto": round(kosto),
            "treg": treg, "fitim": round((treg - njesia) * sasia),
            "stok": stok,
            "renditje": (dyqane * 100) + min(t, 400),
        })
    rr.sort(key=lambda x: -x["renditje"])
    # Për blerjen e parë nuk hyjmë me 15–50 copë të një kodi vetëm sepse Kina
    # s'pranon më pak. Ato i veçojmë për një porosi të dytë.
    vone = [x for x in rr if x["burimi"] == "Kina" and x["sasia"] > 10]
    rr = [x for x in rr if not (x["burimi"] == "Kina" and x["sasia"] > 10)]
    rr, vone = rr[:SA_KODE], vone[:12]

    wb = Workbook()
    sh = wb.active
    sh.title = "Blerja e parë"
    titra = ["Kodi", "Marka", "Modeli i printerit", "Lloji", "Dyqane",
             "Kërkuar në tendera", "Blije nga", "Çmimi për copë L",
             "Copë", "Kosto L", "Çmimi i tregut L", "Fitim nëse shitet L"]
    gj = [14, 10, 32, 13, 8, 11, 11, 13, 7, 12, 14, 15]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = sh.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        sh.column_dimensions[get_column_letter(i)].width = g
    sh.freeze_panes = "A2"

    TRUP = Font(name="Arial", size=10)
    VERDHE = PatternFill("solid", fgColor="FFF2CC")
    r_ = 2
    for x in rr:
        vals = [x["kodi"], x["marka"], x["printeri"], x["lloji"], x["dyqane"],
                x["tender"] or None, x["burimi"], x["njesia"], x["sasia"],
                x["kosto"], x["treg"], x["fitim"]]
        for i, v in enumerate(vals, 1):
            c = sh.cell(row=r_, column=i, value=v)
            c.font = TRUP
            if i == 10:
                c.fill = VERDHE
        r_ += 1

    f = r_ + 1
    sh.cell(row=f, column=1, value="TOTALI").font = Font(
        name="Arial", bold=True, size=11)
    for kol in (9, 10, 12):
        L = get_column_letter(kol)
        c = sh.cell(row=f, column=kol, value=f"=SUM({L}2:{L}{r_-1})")
        c.font = Font(name="Arial", bold=True, size=11)
        c.number_format = "#,##0"

    nota = sh.cell(row=f + 2, column=1, value=(
        "«Copë» është nivel stoku për dy muajt e parë, jo parashikim shitjeje — "
        "historik shitjesh nuk kemi. Rregulli: 6 copë për kodet që i mbajnë 7+ "
        "dyqane, 5 për 5–6 dyqane, 4 për 3–4, plus 1–2 copë kur kodi kërkohet "
        "shumë nëpër tendera. «Blije nga» është burimi që del më lirë për atë "
        "sasi; ku Kina do të detyronte sasi shumë më të madhe se ç'na duhet, "
        "është mbajtur Holanda. Çmimet për copë përfshijnë transportin, doganën "
        "dhe TVSH-në sipas përqindjeve që kam vënë unë — konfirmoji."))
    nota.font = Font(name="Arial", size=9, italic=True)
    nota.alignment = Alignment(wrap_text=True, vertical="top")
    sh.merge_cells(start_row=f + 2, start_column=1, end_row=f + 6, end_column=12)

    if vone:
        s2 = wb.create_sheet("Për më vonë")
        for i, (t, g) in enumerate(zip(titra, gj), 1):
            c = s2.cell(row=1, column=i, value=t)
            c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
            c.fill = PatternFill("solid", fgColor="7F7F7F")
            c.alignment = Alignment(horizontal="center", wrap_text=True)
            s2.column_dimensions[get_column_letter(i)].width = g
        r2 = 2
        for x in vone:
            for i, v in enumerate([x["kodi"], x["marka"], x["printeri"],
                                   x["lloji"], x["dyqane"], x["tender"] or None,
                                   x["burimi"], x["njesia"], x["sasia"],
                                   x["kosto"], x["treg"], x["fitim"]], 1):
                s2.cell(row=r2, column=i, value=v).font = TRUP
            r2 += 1
        n2 = s2.cell(row=r2 + 2, column=1, value=(
            "Këto kode i ka vetëm Kina, dhe MOQ-ja e tyre të detyron të marrësh "
            "shumë më tepër se ç'të duhen për dy muaj. Nuk i vura te blerja e "
            "parë që të mos zërë një kod i vetëm një të pestën e parave. Merri "
            "në porosinë e dytë, kur ta dish se sa shiten vërtet."))
        n2.font = Font(name="Arial", size=9, italic=True)
        n2.alignment = Alignment(wrap_text=True, vertical="top")
        s2.merge_cells(start_row=r2 + 2, start_column=1,
                       end_row=r2 + 5, end_column=12)
    wb.save(DALJA)

    kosto = sum(x["kosto"] for x in rr)
    cope = sum(x["sasia"] for x in rr)
    fitim = sum(x["fitim"] for x in rr)
    nga = collections.Counter(x["burimi"] for x in rr)
    print(f"{len(rr)} kode · {cope} copë · kosto {kosto:,.0f} L · "
          f"fitim nëse shitet {fitim:,.0f} L")
    print("burimet:", dict(nga))
    print(DALJA)


if __name__ == "__main__":
    main()
