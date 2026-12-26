#!/usr/bin/env python3
"""Krahasimi i tri burimeve për çdo kod: Kina, Holanda, tregu shqiptar.

Një rresht për kod. Sa kushton nga Kina, sa nga Holanda, sa shitet këtu, dhe
cili burim del më lirë në Tiranë. Pa asnjë shifër të trilluar — ku mungon një
çmim, qeliza mbetet bosh.
"""
import os
import re

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
KINA = "/mnt/user-data/uploads/8b4a175d-LISTA-RAUNDI-2.xlsx"
HOLANDA = "/mnt/user-data/uploads/ca269931-for_Lirim_LISTA-FURNITORIT_3_.xlsx"
TREGU = os.path.join(RRUGA, "TREGU-I-BRENDSHEM.xlsx")
DALJA = os.path.join(RRUGA, "KRAHASIMI-I-BURIMEVE.xlsx")

# Shifra tonat, jo të furnitorëve — ndryshoji kur t'i konfirmosh.
USD_LEK = 93
EUR_LEK = 101
NGA_KINA = 1.45      # FOB + transport + doganë + TVSH
NGA_HOLANDA = 1.22   # EXW + transport + doganë + TVSH


def past(x):
    return re.sub(r"[^A-Z0-9]", "", str(x or "").upper())


def num(x):
    if x in (None, ""):
        return None
    try:
        v = float(str(x).replace(",", ".").replace("€", "").replace("$", "").strip())
        return v if v > 0 else None
    except Exception:
        return None


def nga_kina():
    ws = openpyxl.load_workbook(KINA, data_only=True)["Round 2"]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        c = num(r[8])
        if not c:
            continue
        try:
            moq = int(float(str(r[6]))) if r[6] else None
        except Exception:
            moq = None
        out[past(r[0])] = {"cmimi": c, "kodi_tyre": r[4], "faqe": r[5], "moq": moq}
    return out


def nga_holanda():
    ws = openpyxl.load_workbook(HOLANDA, data_only=True)["Sheet1"]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        c = num(r[3])
        if not c:
            continue
        sh = str(r[10] or "")
        out[past(r[0])] = {
            "cmimi": c,
            "stok": num(r[8]) or 0,
            "rinovuar": "remanufactured" in sh.lower(),
        }
    return out


def nga_tregu():
    ws = openpyxl.load_workbook(TREGU).worksheets[0]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        try:
            cm = float(str(r[5]).replace(" ", "").replace(",", "")) if r[5] else None
        except Exception:
            cm = None
        out[past(r[0])] = {
            "kodi": r[0], "marka": r[1], "lloji": r[2],
            "pershkrimi": r[3], "dyqane": r[4], "cmimi": cm,
        }
    return out


# ---- modeli i printerit -------------------------------------------------
# Çfarë NUK është model printeri: vetë kodet e konsumablave.
KONSUMABEL = re.compile(
    r"^(?:\d{3}[RKS]\d{4,6}|TN[-\s]?\d|TK[-\s]?\d|DR[-\s]?\d|DK[-\s]?\d|"
    r"MK[-\s]?\d|MLT|CLT|CLI|PGI|PG[-\s]?\d|CL[-\s]?\d|CRG|"
    r"C[EBF]\d{3}[A-Z]?|Q\d{4}[A-Z]?|W\d{4}[A-Z]?|T\d{3,4}$|\d{2}[A-Z]\d[A-Z]\d{2})",
    re.I)
# Fjalë që vetëm nuk janë model.
VETEM_MARKA = re.compile(
    r"^(?:brother|canon|hp|xerox|epson|samsung|kyocera|lexmark|ricoh|oki|"
    r"laserjet|officejet|deskjet|pixma|ecotank|workcentre|phaser|versalink|"
    r"altalink|imagerunner|ecosys|taskalfa|aficio)[\s-]*(?:tn|tk|cli|pgi|crg)?$",
    re.I)
PREFIKSET = ("VERSALINK", "ALTALINK", "WORKCENTRE", "IMAGERUNNER", "TASKALFA",
             "LASERJET", "OFFICEJET", "DESKJET", "ECOTANK", "ECOSYS", "PHASER",
             "PIXMA", "AFICIO", "DCP", "MFC", "HL", "WF", "XP", "SP", "IM",
             "MS", "MX", "CX", "CS", "FS")
MODEL = re.compile(
    r"\b((?:HL|DCP|MFC|MS|MX|CX|CS|WF|XP|SP|IM|FS|iP|MG|MP|TS|TR|ECOSYS|"
    r"TASKalfa|VersaLink|AltaLink|WorkCentre|Phaser|imageRUNNER|LaserJet|"
    r"OfficeJet|DeskJet|EcoTank|PIXMA|Aficio|[MPBCLE])"
    r"[-\s]?[A-Z]?\d{2,5}[A-Za-z]{0,4}(?:/[A-Z]{0,3}\d{2,5}[A-Za-z]{0,3})*)", re.I)


def zbukuro(celes):
    """VERSALINKB7025 -> VersaLink B7025 ; HLL5100DN -> HL-L5100DN."""
    for p in PREFIKSET:
        if celes.startswith(p) and len(celes) > len(p):
            mbetja = celes[len(p):]
            baze = p.capitalize() if len(p) > 3 else p
            if p in ("VERSALINK", "ALTALINK", "WORKCENTRE", "IMAGERUNNER",
                     "TASKALFA", "LASERJET", "OFFICEJET", "DESKJET", "ECOTANK"):
                baze = {"VERSALINK": "VersaLink", "ALTALINK": "AltaLink",
                        "WORKCENTRE": "WorkCentre", "IMAGERUNNER": "imageRUNNER",
                        "TASKALFA": "TASKalfa", "LASERJET": "LaserJet",
                        "OFFICEJET": "OfficeJet", "DESKJET": "DeskJet",
                        "ECOTANK": "EcoTank"}[p]
                return f"{baze} {mbetja}"
            return f"{p}-{mbetja}" if mbetja[0].isalpha() else f"{p} {mbetja}"
    return celes


def i_pranueshem(g, kodi):
    g = g.strip(" ,.;/-")
    if len(g) < 4 or not re.search(r"\d", g):
        return None
    if KONSUMABEL.match(g) or VETEM_MARKA.match(g):
        return None
    if past(g) == past(kodi) or past(g) in past(kodi) or past(kodi) in past(g):
        return None
    return g


def tabela_ime():
    """printerat.json — shtuar nga unë, jo nga të dhënat e mbledhura."""
    import json
    f = os.path.join(RRUGA, "printerat.json")
    if not os.path.exists(f):
        return {}
    d = json.load(open(f, encoding="utf-8"))
    return {past(k): v for k, v in d.items() if not k.startswith("_")}


def modelet(kodi, pershkrime, nga_json, imja=None):
    """Modelet e printerit: tabela e verifikuar, teksti, ose tabela ime."""
    if kodi in nga_json:
        emrat = sorted(zbukuro(x) for x in nga_json[kodi])
        return ", ".join(emrat[:3])[:46]
    gjetur = []
    for p in pershkrime:
        if not p:
            continue
        t = str(p)
        m = re.split(r"\bp[ëe]r\b|–|—", t, maxsplit=1, flags=re.I)
        t = m[1] if len(m) > 1 else t
        for g in MODEL.findall(t):
            g = i_pranueshem(g, kodi)
            if g and g not in gjetur:
                gjetur.append(g)
    if gjetur:
        return ", ".join(gjetur[:3])[:46]
    if imja:
        # kodet e ngjyrave bien te e njëjta familje: CLI571C -> CLI571
        for prove in (kodi, re.sub(r"(XL)?(BK|C|M|Y)$", "", kodi),
                      re.sub(r"XL$", "", kodi)):
            if prove in imja:
                return imja[prove][:46]
    return ""


def tabela_e_makinave():
    """makina_toner.json e kthyer: kodi -> makinat."""
    import json
    f = os.path.join(RRUGA, "makina_toner.json")
    out = {}
    if not os.path.exists(f):
        return out
    d = json.load(open(f, encoding="utf-8"))
    for makina, v in d.items():
        if makina.startswith("_") or not isinstance(v, dict):
            continue
        for fusha, vlera in v.items():
            if fusha in ("faqe", "burimi", "emri"):
                continue
            for kod in (vlera if isinstance(vlera, list) else [vlera]):
                if isinstance(kod, str) and len(past(kod)) >= 4:
                    out.setdefault(past(kod), set()).add(makina)
    return out


def sa_copa(dyqane, moq):
    """Sa copë të merren: MOQ-ja e Kinës urdhëron, ndryshe sipas kërkesës."""
    if moq:
        return moq
    d = dyqane or 0
    return 5 if d >= 6 else 3 if d >= 3 else 2


def main():
    kn, hl, tr = nga_kina(), nga_holanda(), nga_tregu()
    mak, imja = tabela_e_makinave(), tabela_ime()
    kodet = sorted(set(kn) | set(hl))

    wb = Workbook()
    ws = wb.active
    ws.title = "Krahasimi"
    titra = ["Kodi", "Marka", "Modeli i printerit", "Lloji", "Dyqane", "Faqe",
             "Kina FOB $", "MOQ", "Kina në Tiranë L",
             "Holanda €", "Stok", "Holanda në Tiranë L",
             "Më lirë nga", "Çmimi i tregut L", "Fiton për copë L",
             "Copë", "Kosto gjithsej L", "Fitim gjithsej L"]
    gj = [14, 10, 30, 13, 8, 8, 11, 7, 15, 11, 9, 17, 12, 15, 15, 7, 15, 15]
    for i, (t, g) in enumerate(zip(titra, gj), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"

    TRUP = Font(name="Arial", size=10)
    VERDHE = PatternFill("solid", fgColor="FFF2CC")
    GJELBER = PatternFill("solid", fgColor="E2EFDA")
    rreshta = []
    for k in kodet:
        t = tr.get(k, {})
        a, b = kn.get(k), hl.get(k)
        kina_l = a["cmimi"] * USD_LEK * NGA_KINA if a else None
        hol_l = b["cmimi"] * EUR_LEK * NGA_HOLANDA if b else None
        kandidat = [x for x in (kina_l, hol_l) if x]
        me_lire = min(kandidat) if kandidat else None
        burimi = ""
        if kina_l and hol_l:
            burimi = "Kina" if kina_l < hol_l else "Holanda"
        elif kina_l:
            burimi = "vetëm Kina"
        elif hol_l:
            burimi = "vetëm Holanda"
        treg = t.get("cmimi")
        fiton = treg - me_lire if (treg and me_lire and treg > me_lire) else None
        prints = modelet(k, [t.get("pershkrimi"), a and a.get("pershkrimi")],
                         mak, imja)
        # sasia: MOQ-ja vlen vetëm kur blerja bëhet nga Kina
        moq = a["moq"] if (a and burimi in ("Kina", "vetëm Kina")) else None
        n = sa_copa(t.get("dyqane"), moq) if fiton else None
        rreshta.append((t.get("dyqane") or 0, fiton or 0, [
            t.get("kodi") or k, t.get("marka"), prints, t.get("lloji"),
            t.get("dyqane"),
            a["faqe"] if a else None,
            round(a["cmimi"], 2) if a else None,
            a["moq"] if a else None,
            round(kina_l) if kina_l else None,
            round(b["cmimi"], 2) if b else None,
            (int(b["stok"]) if b and b["stok"] else None),
            round(hol_l) if hol_l else None,
            burimi, treg, round(fiton) if fiton else None,
            n,
            round(me_lire * n) if (n and me_lire) else None,
            round(fiton * n) if (n and fiton) else None,
        ]))
    rreshta.sort(key=lambda x: (-x[0], -x[1]))

    r_ = 2
    for _, _, vals in rreshta:
        for i, v in enumerate(vals, 1):
            c = ws.cell(row=r_, column=i, value=v)
            c.font = TRUP
            if i == 13 and v in ("Kina", "Holanda"):
                c.fill = GJELBER
            if i in (17, 18) and v:
                c.fill = VERDHE
        r_ += 1
    ws.auto_filter.ref = f"A1:R{r_-1}"

    # totalet
    f = r_ + 1
    ws.cell(row=f, column=1, value="TOTALI").font = Font(
        name="Arial", bold=True, size=11)
    for kol in (16, 17, 18):
        L = get_column_letter(kol)
        c = ws.cell(row=f, column=kol, value=f"=SUM({L}2:{L}{r_-1})")
        c.font = Font(name="Arial", bold=True, size=11)
        c.number_format = "#,##0"

    nota = ws.cell(row=f + 2, column=1, value=(
        f"Çmimet e Kinës janë FOB Zhuhai, të tyret. Çmimet e Holandës janë EXW "
        f"Holandë, të tyret. Çmimi i tregut është ai i dyqaneve shqiptare. "
        f"Kolonat «në Tiranë» i kam llogaritur unë: dollari {USD_LEK} lekë, "
        f"euro {EUR_LEK} lekë, plus {int((NGA_KINA-1)*100)}% mbi çmimin e Kinës "
        f"dhe {int((NGA_HOLANDA-1)*100)}% mbi atë të Holandës për transport, "
        f"doganë dhe TVSH. Ato dy përqindje janë hamendje imja — konfirmoji me "
        f"spedicionierin dhe numrat ndryshojnë. Kolona «Copë» është sasia e "
        f"propozuar: ku blerja bëhet nga Kina, aq sa kërkon MOQ-ja e tyre; ku "
        f"bëhet nga Holanda, 5 copë për kodet që i mbajnë 6+ dyqane, 3 për "
        f"3–5 dyqane, 2 për të tjerat. Modelet e printerit vijnë nga përshkrimet e dyqaneve dhe nga tabela jonë e verifikuar; ku mungonin, i kam plotësuar vetë te printerat.json — ato kontrolloji para se t'i vësh në një ofertë."))
    nota.font = Font(name="Arial", size=9, italic=True)
    nota.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=f + 2, start_column=1, end_row=f + 5, end_column=18)
    wb.save(DALJA)

    tedy = sum(1 for k in kodet if k in kn and k in hl)
    kosto = sum(v[16] or 0 for _, _, v in rreshta)
    fitim = sum(v[17] or 0 for _, _, v in rreshta)
    cope = sum(v[15] or 0 for _, _, v in rreshta)
    mem = sum(1 for _, _, v in rreshta if v[2])
    print(f"kode: {len(kodet)} | Kina {len(kn)} | Holanda {len(hl)} | të dyja {tedy}")
    print(f"me model printeri: {mem}")
    print(f"PLANI: {cope} copë · kosto {kosto:,.0f} L · fitim {fitim:,.0f} L")
    print(DALJA)


if __name__ == "__main__":
    main()
