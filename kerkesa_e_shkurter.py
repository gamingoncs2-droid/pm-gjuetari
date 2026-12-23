#!/usr/bin/env python3
"""Lista e shkurtër për furnitorin — vetëm ato që ia vlejnë vërtet.

Nga 2.717 kodet e tregut mbeten ato që analiza i nxori si më të kërkuara dhe
më të shitura. Kriteret, secili mjafton vetë:
    • është në planin e blerjes (kthimi më i lartë për lek të investuar)
    • del në 5 a më shumë tendera
    • e mbajnë 6 a më shumë dyqane
    • del në 3+ tendera DHE e mbajnë 4+ dyqane

Brenda nuk hyn asnjë shifër e jona: as çmim, as kosto, as sasi, as sa tendera.
Furnitori merr kodin, markën, përshkrimin — dhe kushtet që kërkojnë tenderat.
"""
import io
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analiza_stokut as an
import kerkesa_e_tregut as kt

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
TXT = os.path.join(RRUGA, "LISTA-FURNITORIT.txt")
XLSX = os.path.join(RRUGA, "LISTA-FURNITORIT.xlsx")


def zgjidh():
    d = an.mbledh()
    raporti, _ = an.raporti_i_kostos(d)
    d = an.vlereso(d, raporti)
    plan, _ = an.plani(d, 600_000)
    ne_plan = {x["kodi"] for x in plan}
    import re as _re
    # Dramet dhe njësitë e imazhit: asnjë dyqan shqiptar nuk i mban, prandaj
    # bien jashtë çdo kriteri që mbështetet te gjerësia e tregut. Pikërisht
    # andaj hyjnë veç: aty s'ka konkurrencë vendore.
    DRUM = _re.compile(r"^(DR|DK)-?\d|^(013R|101R|008R)\d|^\d{2}[A-Z]?0?Z|"
                       r"drum|tambur|imaging", _re.I)
    # Kodet e ngjitura nga nxjerrja ndahen, që pjesët e tyre të mos humbasin
    d2 = []
    for x in d:
        for k2 in kt.ndaj_kodet(x["kodi"]):
            k2 = kt.pastro_kodin(k2)
            if k2:
                d2.append({**x, "kodi": k2})
    pare_k = set()
    d = []
    for x in d2:
        if x["kodi"] in pare_k:
            continue
        pare_k.add(x["kodi"])
        d.append(x)

    out = []
    for x in d:
        k = x["kodi"]
        eshte_dram = bool(DRUM.match(k) or DRUM.search(x["emri"] or ""))
        vlen = (k in ne_plan
                or x["tendera"] >= 5
                or x["dyqane"] >= 6
                or (x["tendera"] >= 3 and x["dyqane"] >= 4)
                # Dramet hyjnë edhe kur dalin një herë të vetme: nuk i mban
                # asnjë dyqan këtu, pra çdo kërkesë e tyre është shitje e sigurt
                # për atë që i ka.
                or eshte_dram
                # sasia e madhe vlen vetë: 144 copë në tre tendera janë para,
                # edhe pa qenë kod që del shpesh
                or x["sasia"] >= 30)
        # kode të ngjitura me fjalë ("500ZDRUMUNIT") nuk i dërgohen furnitorit
        if len(k) > 10 and _re.search(r"(DRUM|UNIT|TONER|BLACK|OSE|EKUIVALENT)",
                                     k, _re.I):
            continue
        if vlen:
            out.append(x)
    # "Q2612AO" dhe "Q2612AC" janë mbetje nga "Q2612A ose Q2612A C" — po t'i
    # heqim shkronjën e fundit dalin te një kod që e kemi tashmë, pra hiqen.
    kodet = {x["kodi"].upper() for x in out}
    out = [x for x in out
           if not (len(x["kodi"]) >= 7 and x["kodi"][:-1].upper() in kodet)]
    # Grupi D — dalin rrallë dhe nuk i gjej te dyqanet: nuk i kërkohet çmim
    # furnitorit për mall që vetë nuk e besoj.
    out = [x for x in out
           if (x["tendera"] >= 2 or x["dyqane"] >= 3
               or DRUM.match(x["kodi"]) or (x["sasia"] or 0) >= 30)]
    # Bojrat inkjet: institucionet blejnë lazer, prandaj nuk dalin te tenderat —
    # po dyqani i shet çdo ditë. Hyjnë ato që i mbajnë 3+ dyqane.
    out += bojrat_e_tregut({x["kodi"].upper() for x in out})

    # Kodet që i shton vetë, nga njohja e tregut (shtesa.json)
    import json as _json
    f = os.path.join(RRUGA, "shtesa.json")
    if os.path.exists(f):
        pare_k = {x["kodi"].upper() for x in out}
        for z in _json.load(io.open(f, encoding="utf-8")).get("kodet", []):
            k = (z.get("kodi") or "").strip()
            if k and k.upper() not in pare_k:
                pare_k.add(k.upper())
                out.append({"kodi": k, "emri": z.get("pershkrimi", ""),
                            "marka_e_dhene": z.get("marka", ""),
                            "pershkrim_i_dhene": z.get("pershkrimi", ""),
                            "tendera": 0, "sasia": None, "dyqane": 0,
                            "treg": None, "kosto": None, "tavani": None})
    out.sort(key=lambda x: x["kodi"])
    return out


BOJE_RX = re.compile(r"boj[ëe]|ink|kartush|patron|refill|rimbushje|ecotank|"
                     r"inktank|smart tank", re.I)
KODI_BOJE = re.compile(
    r"\b(C13T\d{5}|T\d{3,4}|PG-?\d{2,3}|CL-?\d{2,3}|CLI-?\d{2,3}[A-Z]{0,2}|"
    r"PGI-?\d{2,3}[A-Z]{0,2}|LC\d{2,4}[A-Z]{0,2}|GI-?\d{2}|BT\d{4}|GT\d{2}|"
    r"\d{3}XL|GC\d{2})\b", re.I)
# "T480" del nga "Lenovo ThinkPad T480" — teksti i kompjuterave hidhet poshtë
JO_BOJE = re.compile(r"thinkpad|laptop|notebook|lenovo|macbook|ideapad|"
                     r"probook|elitebook|latitude|inspiron|vivobook", re.I)


def bojrat_e_tregut(tashme, pragu=3):
    """Bojrat që i mbajnë të paktën tre dyqane shqiptare."""
    import json as _json
    from collections import defaultdict
    f = os.path.join(RRUGA, "docs", "produktet.json")
    if not os.path.exists(f):
        return []
    d = _json.load(io.open(f, encoding="utf-8"))
    lista = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    MARKAT = ("HP", "Canon", "Epson", "Brother", "Lexmark", "Ricoh", "Samsung")
    kat = defaultdict(lambda: {"dyqane": set(), "emri": "", "marka": ""})
    for x in lista:
        em = x.get("emri") or ""
        if not BOJE_RX.search(em) or JO_BOJE.search(em):
            continue
        for k in {re.sub(r"[^A-Z0-9]", "", m.upper())
                  for m in KODI_BOJE.findall(em)}:
            e = kat[k]
            e["dyqane"].add(x.get("dyqani", ""))
            if not e["emri"]:
                e["emri"] = re.sub(r"\s+", " ", em)[:80]
            if not e["marka"]:
                for m in MARKAT:
                    if re.search(rf"\b{m}\b", em, re.I):
                        e["marka"] = m
                        break
    out = []
    for k, v in kat.items():
        if k in tashme or len(v["dyqane"]) < pragu:
            continue
        out.append({"kodi": k, "emri": v["emri"], "tendera": 0, "sasia": None,
                    "dyqane": len(v["dyqane"]), "treg": None, "kosto": None,
                    "tavani": None, "pershkrim_i_dhene": "",
                    "marka_e_dhene": v["marka"]})
    return out


def letra(n):
    sot = time.strftime("%d.%m.%Y")
    L = []
    a = L.append
    a("KËRKESË PËR ÇMIME")
    a("REQUEST FOR QUOTATION")
    a(f"P&M Servis · Tiranë, Shqipëri · printertechn@gmail.com · +355 69 773 0230 · {sot}")
    a("")
    a("SHQIP")
    a("")
    a("Jemi kompani servisi dhe furnizimi me konsumabël printerash në Shqipëri dhe")
    a("marrim pjesë rregullisht në tenderat e institucioneve publike.")
    a("")
    a(f"Te fleta «Quotation» e këtij skedari ka {n} kode — ato që na duhen")
    a("rregullisht. Na duhet çmimi për copë për secilin. Çmimet shkruaji aty,")
    a("te kolonat e verdha.")
    a("")
    a("KUSHTE QË MALLI DUHET T'I PLOTËSOJË")
    a("Këto nuk i vendosim ne — i kërkon institucioni te dokumentet e tenderit, dhe")
    a("oferta jonë skualifikohet nëse nuk plotësohen:")
    a("  - Malli i RI dhe i PAHAPUR — jo i rimbushur, jo i ricikluar, jo i rinovuar")
    a("  - Kodi i prodhuesit (part number) i shkruar qartë për çdo artikull")
    a("  - Katalog ose fletë teknike për çdo artikull")
    a("  - Garanci me shkrim, së paku 12 muaj nga dita e dorëzimit te klienti")
    a("  - Data e prodhimit jo më e vjetër se 12 muaj")
    a("  - Disa tendera kërkojnë ORIGJINAL me vulë origjinaliteti — na thuaj nëse")
    a("    mund të sigurosh edhe origjinal, dhe me ç'çmim veç")
    a("")
    a("ÇFARË NA DUHET NGA JU")
    a("  - çmimi për copë, FOB ose EXW — thuaj cilin")
    a("  - kodi juaj dhe kodi origjinal që zëvendëson")
    a("  - MOQ dhe sasia që e ke në stok tani")
    a("  - ditë deri në nisje, plus ditë rrugë deri në Tiranë")
    a("  - pesha dhe vëllimi, për llogarinë e transportit")
    a("  - garancia dhe kushtet e kthimit")
    a("")
    a("=" * 72)
    a("")
    a("ENGLISH")
    a("")
    a("We are a printer service and consumables supply company in Albania and we")
    a("bid regularly in public-sector tenders.")
    a("")
    a(f"The «Quotation» tab of this file lists {n} part numbers — the ones we need")
    a("on a regular basis. We need a unit price for each. Please fill the yellow")
    a("columns on that tab.")
    a("")
    a("CONDITIONS THE GOODS MUST MEET")
    a("These are not our conditions — the contracting authority requires them in the")
    a("tender documents, and our bid is disqualified if they are not met:")
    a("  - Goods NEW and UNOPENED — not refilled, not recycled, not remanufactured")
    a("  - Manufacturer part number clearly stated for every item")
    a("  - Catalogue or datasheet for every item")
    a("  - Written warranty, at least 12 months from delivery to the end client")
    a("  - Production date not older than 12 months")
    a("  - Some tenders require GENUINE OEM with an originality seal — tell us")
    a("    whether you can supply genuine as well, and at what separate price")
    a("")
    a("WHAT WE NEED FROM YOU")
    a("  - unit price, FOB or EXW — state which")
    a("  - your code and the OEM code it replaces")
    a("  - MOQ and the quantity you have in stock right now")
    a("  - days until dispatch, plus transit days to Tirana, Albania")
    a("  - weight and volume, for the freight calculation")
    a("  - warranty and return terms")
    a("")
    a("Order quantities are confirmed per order, once prices are agreed. If a code is")
    a("outside your range, leave the row empty. If you cannot meet any of the")
    a("conditions above, please say so now.")
    a("")
    a("Lirim Beqo — P&M Servis, Tirana, Albania")
    a("printertechn@gmail.com · +355 69 773 0230")
    return "\n".join(L)


def fleta(rr, teksti_i_letres=""):
    wb = Workbook()
    # Letra hyn brenda si fletë e parë — një skedar i vetëm, jo dy.
    wl = wb.active
    wl.title = "Letra"
    wl.column_dimensions["A"].width = 100
    i = 1
    for rresht in (teksti_i_letres or "").split("\n"):
        c = wl.cell(row=i, column=1, value=rresht)
        c.font = Font(name="Arial", size=10,
                      bold=rresht.isupper() and len(rresht) > 3)
        c.alignment = Alignment(vertical="top")
        i += 1
    ws = wb.create_sheet("Quotation")
    titra = ["Part number", "Brand", "Description",
             "Your unit price", "Currency", "FOB / EXW", "Your code",
             "MOQ", "Stock now", "Lead time (days)", "Notes"]
    gj = [18, 12, 48, 14, 10, 11, 16, 8, 10, 14, 26]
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
    for x in rr:
        marka = x.get("marka_e_dhene") or kt.prodhuesi(x["emri"], x["kodi"])
        pershkrim = (x.get("pershkrim_i_dhene")
                     or kt.pershkrimi(x["emri"], x["kodi"], marka))
        ws.cell(row=r_, column=1, value=x["kodi"]).font = TRUP
        ws.cell(row=r_, column=2, value=marka).font = TRUP
        ws.cell(row=r_, column=3, value=pershkrim).font = TRUP
        for col in range(4, 12):
            c = ws.cell(row=r_, column=col)
            c.fill, c.font = PLOTESO, TRUP
        r_ += 1
    ws.auto_filter.ref = f"A1:K{r_-1}"
    sh = ws.cell(row=r_ + 2, column=1,
                 value="Please fill the yellow columns. Goods must be new and unopened, with the "
                       "manufacturer part number stated and a 12-month written warranty. Order "
                       "quantities are confirmed per order, once prices are agreed.")
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 2, start_column=1, end_row=r_ + 4, end_column=11)
    wb.save(XLSX)


def main():
    rr = zgjidh()
    teksti = letra(len(rr))
    io.open(TXT, "w", encoding="utf-8").write(teksti)
    fleta(rr, teksti)
    import re as _re
    DRUM = _re.compile(r"^(DR|DK)-?\d|^(013R|101R|008R)\d|^\d{2}[A-Z]?0?Z", _re.I)
    nd = sum(1 for x in rr if DRUM.match(x["kodi"]))
    print(f"{len(rr)} kode · prej tyre {nd} drame e njësi imazhi")
    print(XLSX)


if __name__ == "__main__":
    main()
