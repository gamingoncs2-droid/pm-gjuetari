#!/usr/bin/env python3
"""Çfarë duhet mbajtur stok — llogaritur mbi të dhënat, jo me ndjesi.

Për çdo kod mblidhen gjashtë gjëra:
  sa shpesh kërkohet (tendera/vit) · sa copë kërkohen · sa dyqane e mbajnë ·
  çmimi i tregut · kostoja jote · sa konkurrencë ka

Prej tyre dalin tri gjëra që vendosin:
  FITIMI PËR COPË    = çmimi i tregut − kostoja
  QARKULLIMI         = sa shpesh kërkohet × sa gjerë shitet
  PARAJA E NGRIRË    = kostoja × copët që mban

Renditja bëhet sipas fitimit për çdo lek të investuar, jo sipas fitimit total:
një toner me 2.000 L fitim që shitet 10 herë në vit ia kalon një drumi me
15.000 L fitim që shitet një herë.
"""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kerkesa_e_tregut as kt
import per_cope

RRUGA = os.path.dirname(os.path.abspath(__file__))
VITE = 3  # të dhënat mbulojnë tre vjet tenderash


def teksti_i_dyqaneve():
    """Çdo produkt i dyqaneve si tekst i pastruar, që kodi të gjendet brenda tij.

    Nxjerrja e kodeve nga emrat e produkteve humbiste shumë: "Drum Lexmark 500Z
    (50F0Z00)" nuk kapej nga asnjë model. Kërkimi i drejtpërdrejtë i kodit tonë
    brenda tekstit nuk e ka atë problem.
    """
    import json
    f = os.path.join(RRUGA, "docs", "produktet.json")
    if not os.path.exists(f):
        return []
    d = json.load(io.open(f, encoding="utf-8"))
    lista = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    out = []
    for x in lista:
        em = (x.get("emri") or "")
        if not kt.KONSUM.search(em):
            continue
        out.append((re.sub(r"[^A-Z0-9]", "", em.upper()),
                    x.get("dyqani", ""), x.get("cmimi")))
    return out


def mbledh():
    rr = per_cope.llogarit()
    katalogu = kt.nga_katalogu()
    cmimet = per_cope.tregu_i_dyqaneve()
    produktet = teksti_i_dyqaneve()
    out = []
    for x in rr:
        k = kt.pastro_kodin(x["kodi"])
        if not k:
            continue
        import re as _re
        ck = _re.sub(r"[^A-Z0-9]", "", k.upper())
        e = katalogu.get(ck, {})
        # kërkimi i drejtpërdrejtë i kodit brenda tekstit të produktit
        if len(ck) >= 5:
            dy, cm_drejt = set(), []
            for t, dyqani, cmimi in produktet:
                if ck in t:
                    dy.add(dyqani)
                    if cmimi:
                        cm_drejt.append(float(cmimi))
            if len(dy) > len(e.get("dyqane", set())):
                e = {"dyqane": dy, "komp": cm_drejt, "cdo": cm_drejt,
                     "orig": [], "emri": e.get("emri", "")}
        dyqane = len(e.get("dyqane", set()))
        treg, lloji_cmimit, i_ulet, me_lire, me_shtrenjte, n_cm = (
            kt.cmimi_i_tregut(e) if e else (None, "", None, None, None, 0))
        if not treg:
            c = [v for m in per_cope.modelet(x["emri"]) | {k} for v in cmimet.get(m, [])]
            treg = per_cope.mesorja(sorted(c))
            lloji_cmimit = "model"
            i_ulet = me_lire = me_shtrenjte = None
            n_cm = len(c)
        out.append({
            "kodi": k, "emri": x["emri"], "tendera": x["tendera"],
            "sasia": x["sasia"] or 0, "dyqane": dyqane,
            "treg": treg, "kosto": x["kostoja"], "tavani": x["tavani"],
            "lloji_cmimit": lloji_cmimit, "treg_i_ulet": i_ulet,
            "me_lire": me_lire, "me_shtrenjte": me_shtrenjte, "sa_cmime": n_cm,
        })
    return out


def raporti_i_kostos(te_dhenat):
    """Sa është kostoja ndaj çmimit të tregut, te kodet ku i dimë të dyja."""
    r = [x["kosto"] / x["treg"] for x in te_dhenat
         if x["kosto"] and x["treg"] and 0 < x["kosto"] < x["treg"]]
    r.sort()
    return r[len(r) // 2] if r else 0.40, len(r)


def vlereso(te_dhenat, raporti):
    """Çdo kodi i vihen tregues të krahasueshëm."""
    for x in te_dhenat:
        x["kosto_e_vleresuar"] = None
        # Vlerësimi vlen vetëm aty ku çmimi rri brenda brezit ku kemi kuota reale.
        # Mbi atë brez raporti nuk qëndron, prandaj aty nuk vlerësohet fare.
        if not x["kosto"] and x["treg"] and x["treg"] <= 12000:
            x["kosto_e_vleresuar"] = round(x["treg"] * raporti)
        kosto = x["kosto"] or x["kosto_e_vleresuar"]
        x["kosto_per_llogari"] = kosto
        # planifikohet me çmimin e ulët të tregut: nëse del fitim edhe aty,
        # del fitim gjithmonë
        x["cmimi_i_kujdesshem"] = x.get("treg_i_ulet") or x["treg"]
        x["fitimi"] = ((x["cmimi_i_kujdesshem"] - kosto)
                       if (x["cmimi_i_kujdesshem"] and kosto) else None)
        # sa herë në vit del në tendera, plus shitja e lirë te servisi
        x["frekuenca"] = x["tendera"] / VITE
        x["gjeresia"] = min(x["dyqane"], 8) / 8          # 0..1
        x["qarkullimi"] = x["frekuenca"] * (0.4 + 0.6 * x["gjeresia"])
        if x["fitimi"] and kosto:
            # fitimi vjetor për çdo lek të ngrirë në magazinë
            x["kthimi"] = (x["fitimi"] * x["qarkullimi"]) / kosto
        else:
            x["kthimi"] = None
    return te_dhenat


def sasia_e_rekomanduar(x, muaj=3):
    """Sa copë të mbash: kërkesa mesatare e tre muajve, me një minimum pune."""
    ne_vit = (x["sasia"] / VITE) if x["sasia"] else 0
    nga_tenderat = ne_vit * muaj / 12
    # edhe pa sasi të njohur, një kod që del shpesh do mbajtur nga pak
    baza = 2 if x["tendera"] >= 5 else (1 if x["tendera"] >= 3 else 0)
    n = max(round(nga_tenderat), baza)
    if x["kosto_per_llogari"] and x["kosto_per_llogari"] > 15000:
        n = min(n, 2)          # malli i shtrenjtë nuk mbahet stok
    return min(n, 40)


def plani(te_dhenat, buxheti=None, muaj=3):
    """Lista e blerjes: kodet me kthimin më të lartë, deri sa mbaron buxheti."""
    kandidate = [x for x in te_dhenat
                 if x["kthimi"] and x["tendera"] >= 2 and x["kosto_per_llogari"]]
    kandidate.sort(key=lambda x: -x["kthimi"])
    plan, shpenzuar = [], 0
    for x in kandidate:
        n = sasia_e_rekomanduar(x, muaj)
        if n <= 0:
            continue
        kosto = n * x["kosto_per_llogari"]
        if buxheti and shpenzuar + kosto > buxheti:
            continue
        plan.append({**x, "cope": n, "investimi": kosto,
                     "fitimi_total": n * x["fitimi"]})
        shpenzuar += kosto
    return plan, shpenzuar


def ne_excel(plan, rruga):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = "Plani i blerjes"
    titra = ["Kodi", "Çfarë është", "Copë për të blerë", "Kostoja për copë (L)",
             "Kostoja — kuotë apo vlerësim", "Çmimi i ulët i tregut (L)",
             "Më lirë (L)", "Më shtrenjtë (L)", "Fitimi për copë (L)",
             "Investimi (L)", "Fitimi gjithsej (L)", "Në sa tendera",
             "Dyqane që e kanë"]
    gj = [14, 40, 10, 14, 15, 14, 11, 13, 13, 13, 14, 11, 12]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"
    TRUP = Font(name="Arial", size=10)
    r_ = 2
    for x in plan:
        ws.cell(row=r_, column=1, value=x["kodi"]).font = TRUP
        ws.cell(row=r_, column=2,
                value=kt.pershkrimi(x["emri"], x["kodi"],
                                    kt.prodhuesi(x["emri"], x["kodi"]))).font = TRUP
        ws.cell(row=r_, column=3, value=x["cope"]).font = TRUP
        ws.cell(row=r_, column=4, value=x["kosto_per_llogari"]).font = TRUP
        ws.cell(row=r_, column=5,
                value=("vlerësim" if x["kosto_e_vleresuar"] else "kuotë")).font = TRUP
        ws.cell(row=r_, column=6, value=round(x["cmimi_i_kujdesshem"])).font = TRUP
        ws.cell(row=r_, column=7,
                value=round(x["me_lire"]) if x.get("me_lire") else None).font = TRUP
        ws.cell(row=r_, column=8,
                value=round(x["me_shtrenjte"]) if x.get("me_shtrenjte") else None).font = TRUP
        ws.cell(row=r_, column=9, value=round(x["fitimi"])).font = TRUP
        ws.cell(row=r_, column=10, value=f"=C{r_}*D{r_}").font = TRUP
        ws.cell(row=r_, column=11, value=f"=C{r_}*I{r_}").font = TRUP
        ws.cell(row=r_, column=12, value=x["tendera"]).font = TRUP
        ws.cell(row=r_, column=13, value=x["dyqane"] or None).font = TRUP
        for col in (4, 6, 7, 8, 9, 10, 11):
            ws.cell(row=r_, column=col).number_format = "#,##0"
        r_ += 1
    ws.cell(row=r_, column=2, value="GJITHSEJ").font = Font(name="Arial", bold=True)
    for col, shk in ((3, "C"), (10, "J"), (11, "K")):
        c = ws.cell(row=r_, column=col, value=f"=SUM({shk}2:{shk}{r_-1})")
        c.font = Font(name="Arial", bold=True)
        c.number_format = "#,##0"
    ws.auto_filter.ref = f"A1:M{r_-1}"
    sh = ws.cell(row=r_ + 2, column=1,
                 value="Kostoja «kuotë» vjen nga çmimet që të kanë dhënë furnitorët; «vlerësim» "
                       "është 23% e çmimit të tregut — raporti që del te 32 kodet ku i dimë të dyja. "
                       "Fitimi llogaritet me çmimin e ULËT të tregut, jo me mesataren: nëse del fitim "
                       "aty, del gjithmonë. Rreshtat me kosto të vlerësuar kërkoji kuotë para se të porositësh.")
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 2, start_column=1, end_row=r_ + 4, end_column=13)
    wb.save(rruga)


def main():
    d = mbledh()
    raporti, n_r = raporti_i_kostos(d)
    print(f"Kodet ku dihen kostoja dhe çmimi: {n_r}")
    print(f"Kostoja del mesatarisht {raporti*100:.0f}% e çmimit të tregut "
          f"→ e përdor këtë për kodet pa kuotë\n")
    d = vlereso(d, raporti)

    for emri, buxheti in (("300.000 L", 300_000), ("600.000 L", 600_000),
                          ("pa kufi", None)):
        plan, shpenzuar = plani(d, buxheti)
        fitimi = sum(x["fitimi_total"] for x in plan)
        cope = sum(x["cope"] for x in plan)
        print(f"Buxheti {emri:<10} → {len(plan):>3} kode · {cope:>4} copë · "
              f"investim {shpenzuar:>9,.0f} L · fitim i pritshëm {fitimi:>9,.0f} L"
              .replace(",", "."))

    plan, shpenzuar = plani(d, 600_000)
    print(f"\n{'KODI':<13}{'COPË':>5}{'KOSTO/C':>9}{'TREGU':>8}{'FITIM/C':>9}"
          f"{'INVESTIM':>10}{'TEND':>5}{'DYQ':>4}")
    for x in plan[:28]:
        yll = "*" if x["kosto_e_vleresuar"] else " "
        print(f"{x['kodi']:<13}{x['cope']:>5}{x['kosto_per_llogari']:>8,}{yll}"
              f"{round(x['cmimi_i_kujdesshem']):>8,}{round(x['fitimi']):>9,}"
              f"{round(x['investimi']):>10,}{x['tendera']:>5}{x['dyqane']:>4}"
              .replace(",", "."))
    print("\n* = kostoja është vlerësim, jo kuotë e marrë")
    rruga = os.path.join(RRUGA, "PLANI-I-BLERJES.xlsx")
    ne_excel(plan, rruga)
    print("u shkrua:", rruga)
    return plan


if __name__ == "__main__":
    main()
