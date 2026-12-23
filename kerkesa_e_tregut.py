#!/usr/bin/env python3
"""Një kërkesë e vetme për furnitorët e huaj, për gjithë tregun.

Jo për një tender. Lista e çdo kodi që e blen administrata shqiptare, me sasinë
e kërkuar dhe në sa tendera është shfaqur — që furnitori të japë çmim për të
gjitha njëherësh. Pastaj çdo tender që del, ti e ke çmimin gati.

Nxjerr dy skedarë:
  KERKESA-TREGU.txt   — letra me kushtet, shqip dhe anglisht
  KERKESA-TREGU.xlsx  — fleta ku furnitori shkruan çmimet (ashtu si e duan ata)

Asgjë nga çmimet tona nuk hyn brenda.
"""
import io
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import per_cope

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RRUGA = os.path.dirname(os.path.abspath(__file__))
TXT = os.path.join(RRUGA, "KERKESA-TREGU.txt")
XLSX = os.path.join(RRUGA, "KERKESA-TREGU.xlsx")

KRYE = Font(name="Arial", bold=True, color="FFFFFF", size=10)
NGJYRA = PatternFill("solid", fgColor="1F4E79")
PLOTESO = PatternFill("solid", fgColor="FFF2CC")
TRUP = Font(name="Arial", size=10)


# Nxjerrësi kap edhe përmasa letre (71X102CM) dhe ngjit "ose ekuivalent" pas
# kodit. Ato nuk janë kode prodhuesi dhe s'kanë punë te një kërkesë çmimi.
PERMASA = re.compile(r"^\d{2,3}[Xx]\d{2,3}(CM|MM)?$|^[A-Z]?\d{2,3}[Xx]\d{2,3}", re.I)
NGJITUR = re.compile(r"(OSE\s*EKUIVALENT|EKUIVALENT|OSEEKUIVALENT|OSENJ[ËE]SOJ)$", re.I)
FJALE = re.compile(r"^(LET[ËE]R|FLET[ËE]|ASTAR|KARTON|KUTI|PAKO|COPE|COP[ËE])", re.I)


NDARJA = re.compile(
    r"(?:C[EBF]|Q|W)\d{3,4}[A-Z]{0,2}|(?:TN|DR)-?\d{3,4}[A-Z]{0,3}|"
    r"(?:MLT|CLT)-?[DRCKMY]\d{3}[A-Z]?|(?:TK|DK|MK)-?\d{3,4}[A-Z]?|"
    r"\d{3}[RSK]\d{4,5}|T\d{3}[A-Z]\d{2}[A-Z]?|\d{2}[A-Z]\d[A-Z0-9]{3,4}|"
    r"4[45]\d{6}|B\d{6}", re.I)


def ndaj_kodet(k):
    """Një qelizë mban ndonjëherë disa kode ngjitur: T650H21AT650H11A…"""
    if len(k) <= 14:
        return [k]
    gjetur = NDARJA.findall(k)
    if len(gjetur) >= 2 and sum(len(x) for x in gjetur) >= len(k) * 0.8:
        return [x.upper() for x in gjetur]
    return [k]


def pastro_kodin(k):
    """Kthen kodin e pastër, ose bosh nëse nuk është kod prodhuesi."""
    k = NGJITUR.sub("", (k or "").strip()).strip(" -·")
    if not k or PERMASA.match(k) or FJALE.match(k):
        return ""
    if len(k) < 4 or len(k) > 24:
        return ""
    if not re.search(r"\d", k):
        return ""
    return k


KONSUM = re.compile(r"toner|bojr?[ëae]|cartridge|kartrix|fishek|drum|tambur|"
                    r"ink\b|refill|developer|fuser", re.I)
KODI_NE_KATALOG = re.compile(
    r"\b(C[EBF]\d{3}[A-Z]{0,2}|Q\d{4}[A-Z]|W\d{4}[A-Z]|TN-?\d{3,4}[A-Z]{0,3}|"
    r"DR-?\d{3,4}[A-Z]{0,3}|MLT-?[DRC]\d{3}[A-Z]?|CLT-?[KCMY]\d{3}[A-Z]?|"
    r"TK-?\d{3,4}[A-Z]?|DK-?\d{3,4}|\d{3}R\d{5}|\d{2}[A-Z]\d[A-Z0-9]{2,4}|"
    r"C-?EXV\s?\d{1,2}|NPG-?\d{1,2}|GPR-?\d{1,2}|4[45]\d{6}|T\d{4}|C13T\d{5}|"
    r"CRG-?\d{3}[A-Z]?|B\d{6})\b", re.I)


ORIGJINAL_RX = re.compile(r"origjinal|orgjinal|\bOEM\b|genuine", re.I)
KOMPATIBIL_RX = re.compile(r"kompatib|compatib|ekuivalent|everyday|accura|"
                           r"tb print|di toner|freecolor|vecchio", re.I)


def nga_katalogu():
    """Çdo model konsumabli që e shet vërtet tregu shqiptar, nga 51 dyqane.

    Çmimet ndahen: origjinali dhe kompatibili nuk janë i njëjti treg — origjinali
    i Brother TN-423 shitet 23.190 L dhe kompatibili 910 L. Mesatarja mbi të dyja
    bashkë nuk do të thoshte asgjë.
    """
    import json
    from collections import defaultdict
    f = os.path.join(RRUGA, "docs", "produktet.json")
    if not os.path.exists(f):
        return {}
    d = json.load(io.open(f, encoding="utf-8"))
    lista_p = d["produktet"] if isinstance(d, dict) and "produktet" in d else d
    out = defaultdict(lambda: {"dyqane": set(), "emri": "",
                               "orig": [], "komp": [], "cdo": []})
    for x in lista_p:
        em = x.get("emri") or ""
        if not KONSUM.search(em):
            continue
        cm = x.get("cmimi")
        lloji = ("orig" if ORIGJINAL_RX.search(em) and not KOMPATIBIL_RX.search(em)
                 else "komp" if KOMPATIBIL_RX.search(em) else "cdo")
        for k in {re.sub(r"[^A-Z0-9]", "", m.upper())
                  for m in KODI_NE_KATALOG.findall(em)}:
            e = out[k]
            e["dyqane"].add(x.get("dyqani", ""))
            if cm:
                e[lloji].append(float(cm))
            if not e["emri"]:
                e["emri"] = re.sub(r"\s+", " ", em)[:90]
    return out


def cmimi_i_tregut(e):
    """Çmimi me të cilin konkurron ti: kompatibili, kur ka; ndryshe i përzieri.

    Mesorja e shkurtuar — hiqen 10% në të dy skajet, që një çmim pakoje a gabim
    të mos e tërheqë shifrën.
    """
    for celes in ("komp", "cdo", "orig"):
        v = sorted(e.get(celes) or [])
        if len(v) >= 3:
            n = max(1, len(v) // 10)
            v = v[n:len(v) - n] or v
        if v:
            # kthehet edhe skaji i poshtëm: planifikohet me atë, jo me mesoren
            i25 = max(0, int(len(v) * 0.25) - 1) if len(v) >= 4 else 0
            return v[len(v) // 2], celes, v[i25], v[0], v[-1], len(v)
    return None, "", None, None, None, 0


def lista():
    """Kodet për çmim: ato që kërkojnë tenderat PLUS ato që shet tregu.

    Vetëm kërkesat e tenderave nuk mjaftojnë — furnitori duhet të na japë çmim
    edhe për modelet që qarkullojnë në treg, se tenderi i nesërm mund t'i kërkojë.
    """
    rr = per_cope.llogarit()
    zgjedhur, pare = [], set()
    for x in rr:
        if not (x["sasia"] or x["tendera"] >= 2):
            continue
        k0 = pastro_kodin(x["kodi"])
        if not k0:
            continue
        for k in ndaj_kodet(k0):
            k = pastro_kodin(k)
            # pas pastrimit disa kode bëhen të njëjta — mbahet i pari
            if not k or k in pare:
                continue
            pare.add(k)
            y = dict(x)
            y["kodi"] = k
            zgjedhur.append(y)
    # tani shtohen modelet e tregut që s'kanë dalë ende në asnjë tender
    katalogu = nga_katalogu()
    for k, v in katalogu.items():
        kk = pastro_kodin(k)
        if not kk or kk in pare:
            if kk in pare:
                for y in zgjedhur:
                    if y["kodi"] == kk:
                        y["dyqane"] = len(v["dyqane"])
            continue
        pare.add(kk)
        zgjedhur.append({"kodi": kk, "emri": v["emri"], "tendera": 0,
                         "sasia": None, "tavani": None, "fituesi": None,
                         "tregu": None, "kostoja": None,
                         "dyqane": len(v["dyqane"])})
    # Rendi sipas kërkesës do ta tregonte prioritetin tonë që te rreshti i parë.
    # Alfabetikisht: furnitori e gjen kodin shpejt dhe nuk mëson asgjë prej rendit.
    zgjedhur.sort(key=lambda x: x["kodi"])
    return zgjedhur


PROVA = [("HP", r"^(C[EBF]|Q|W)\d{3,4}"), ("Brother", r"^(TN|DR)-?\d"),
         ("Samsung", r"^(MLT|CLT)-?[DRCKMY]"), ("Kyocera", r"^(TK|DK|MK)-?\d"),
         ("Xerox", r"^\d{3}[RSK]\d{4,5}$|^\d{2}[EK]\d{5}$"),
         ("Lexmark", r"^\d{2}[A-Z]\d|^\d{3}Z"), ("Canon", r"^C-?EXV|^NPG|^GPR"),
         ("OKI", r"^4[45]\d{6}$|^900\d{4}$"), ("Epson", r"^T\d{4}$|^C13T\d{5}$"),
         ("Ricoh", r"^SP\s?\d|^MP\s?C?\d"), ("Lexmark", r"^B\d{6}$|^MS\d|^MX\d"),
         ("OKI", r"^44\d{7}$|^45\d{6}$")]


def prodhuesi(emri, kodi=""):
    m = re.match(r"\s*([A-Za-z]+)\s*·", emri or "")
    if m:
        return m.group(1)
    for emri_p, rx in PROVA:
        if re.match(rx, (kodi or "").upper()):
            return emri_p
    return ""


LLOJI = [(r"\bdrum|tambur\b", "Drum unit"), (r"\bfuser\b", "Fuser unit"),
         (r"\bdeveloper\b", "Developer"), (r"\bbelt|rrip\b", "Transfer belt"),
         (r"\bwaste|mbetje\b", "Waste toner box"),
         (r"\bstaple|telash|kapse\b", "Staple cartridge"),
         (r"\bmaintenance|mir[ëe]mbajtje kit\b", "Maintenance kit"),
         (r"\bink|bojr?[ëae]\b", "Ink cartridge")]
NGJYRA_RX = [(r"\bcyan\b", "cyan"), (r"\bmagenta|margenta\b", "magenta"),
             (r"\byellow|verdh\b", "yellow"), (r"\bblack|\bi?\s?zi\b|\bzez\b", "black")]
MAKINA_RX = re.compile(
    r"\b((?:LaserJet|OfficeJet|DeskJet|VersaLink|AltaLink|WorkCentre|Phaser|TaskAlfa|"
    r"ECOSYS|imageRUNNER|Bizhub|Aficio|Pantum|Lexmark\s)[A-Za-z0-9\- ]{2,18})", re.I)
MBETURINA = re.compile(
    r"\d+\s*(faqe|pages|gr|fije|copë|cope)\b|\bpako\b[^,;]*|\bA4\b|"
    r"\bose ekuivalent\b|\bor equivalent\b|\bkompatib\w*\b|\bcompatible\b|"
    r"\bvalue pack\b|\+\s*\d+", re.I)


def pershkrimi(emri, kodi="", marka=""):
    """Përshkrim i shkurtër e i pastër — jo teksti i plotë i rreshtit të tenderit.

    Teksti i papërpunuar sillte pako me letër, printera dhe numra faqesh brenda
    një flete kuotimi për tonera. Mbahet vetëm: lloji, ngjyra dhe makina.
    """
    t = re.sub(r"^\s*[A-Za-z]+\s*·\s*", "", emri or "")
    t = re.sub(r"^\s*\d+\s*[|.]\s*", "", t)
    t = re.sub(r"\s*\|\s*", " ", t)
    t = MBETURINA.sub(" ", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,;:-·")

    # Lloji njihet para së gjithash nga forma e kodit: DR-3400 është dram edhe
    # kur teksti i tenderit e quan toner.
    KODI_LLOJI = [(r"^(DR|DK)-?\d", "Drum unit"),
                  (r"^(013R|101R)\d", "Drum unit"),
                  (r"^\d{2}[A-Z]?0?Z", "Drum unit"),
                  (r"^MK-?\d", "Maintenance kit"),
                  (r"^(WT|008R)\d", "Waste toner box"),
                  (r"^(BU|064)\d", "Transfer belt")]
    lloji = ""
    for rx, emri_l in KODI_LLOJI:
        if re.match(rx, (kodi or "").upper()):
            lloji = emri_l
            break
    if not lloji:
        lloji = "Toner cartridge"
        # Në shqip "bojë" do të thotë edhe toner, prandaj teksti nuk mjafton:
        # kodet lazer mbeten toner edhe kur rreshti thotë "bojë".
        LAZER = re.compile(r"^(TN|DR|TK|DK|MK|MLT|CLT|C[EBF]\d|Q\d|W\d|"
                           r"\d{3}R\d|\d{2}[A-Z]\d|4[45]\d{6}|B\d{6}|CRG)", re.I)
        eshte_lazer = bool(LAZER.match((kodi or "").upper()))
        for rx, emri_l in LLOJI:
            if re.search(rx, t, re.I):
                if emri_l == "Ink cartridge" and eshte_lazer:
                    continue
                lloji = emri_l
                break
    ngjyra = ""
    for rx, emri_n in NGJYRA_RX:
        if re.search(rx, t, re.I):
            ngjyra = emri_n
            break
    m = MAKINA_RX.search(t)
    makina = " ".join(m.group(1).split())[:26] if m else ""
    if not makina:
        # modeli i makinës pa emër serie: "HL-L6250DN", "TAS Kalfa 6002"
        for g in re.findall(r"\b([A-Z]{1,5}-?[A-Z]?\s?\d{3,4}[A-Z]{0,3})\b", t, re.I):
            gg = " ".join(g.split())
            if pastro_kodin(gg.upper().replace(" ", "")) == kodi.upper():
                continue
            if re.match(r"^\d", gg):
                continue
            makina = gg[:26]
            break
    # pastrohet nga ngjyra dhe nga marka e përsëritur
    makina = re.sub(r"\s+(zez[ëe]?|black|cyan|magenta|yellow|verdh[ëe]?|bk)$", "",
                    makina, flags=re.I).strip()
    if marka:
        makina = re.sub(rf"^(?:{re.escape(marka)}\s+)+", "", makina, flags=re.I).strip()
    # kodi i KËTIJ rreshti ngelet ndonjëherë brenda emrit të makinës — hiqet
    # vetëm ai, jo çdo fjalë që duket kod (ndryshe humbet modeli B8055)
    if kodi:
        ck = re.sub(r"[^A-Za-z0-9]", "", kodi).upper()
        makina = " ".join(w for w in makina.split()
                          if re.sub(r"[^A-Za-z0-9]", "", w).upper() != ck)
    # copëza kodi që ngelet pas modelit: "AltaLink B8055 006"
    makina = re.sub(r"\s+\d{1,4}$", "", makina).strip()
    makina = re.sub(r"\s+[A-Z]?\d{0,2}$", lambda m: m.group(0)
                    if re.search(r"\d{3}", m.group(0)) else "", makina).strip()
    # emri i serisë i prerë përgjysmë nga teksti i burimit
    makina = re.sub(r"^(Center|Link|Alfa|Runner|Jet)\b", "", makina).strip()
    # mbetje si "ML" ose "P" pa numër nuk thonë asgjë — hiqen fare
    if not re.search(r"\d{2,}", makina):
        makina = ""

    pjeset = [lloji]
    if ngjyra:
        pjeset.append(ngjyra)
    if marka and marka.lower() not in lloji.lower():
        pjeset.append(f"for {marka}")
    if makina and (not marka or marka.lower() not in makina.lower()):
        pjeset.append(makina)
    elif makina:
        pjeset.append(makina)
    out = " · ".join(pjeset)
    return out[:70] if len(out) > 12 else f"{lloji} {kodi}"[:70]


def letra(rr):
    sot = time.strftime("%d.%m.%Y")
    n = len(rr)
    cope = sum(x["sasia"] or 0 for x in rr)
    L = []
    a = L.append
    a("KËRKESË PËR ÇMIME — FURNIZIM VJETOR")
    a("REQUEST FOR QUOTATION — ANNUAL SUPPLY")
    a(f"P&M Servis · Tiranë, Shqipëri · printertechn@gmail.com · +355 69 773 0230 · {sot}")
    a("")
    a("SHQIP")
    a("")
    a("Jemi kompani servisi dhe furnizimi me konsumabël printerash në Shqipëri dhe")
    a("marrim pjesë rregullisht në tenderat e institucioneve publike. Lista që vjen")
    a("më poshtë është e gjithë kërkesa reale e tregut tonë, e nxjerrë nga dokumentet")
    a("e tenderave publike të tre viteve të fundit.")
    a("")
    a(f"Janë {n} kode — gjithë gama që na duhet për tregun tonë.")
    a("Na duhet çmimi për copë për secilin, që të kemi përgjigje gati sa herë del tenderi.")
    a("")
    a("Çmimet shkruaji te skedari Excel bashkëngjitur, te kolonat e verdha.")
    a("")
    a("KUSHTE QË MALLI DUHET T'I PLOTËSOJË")
    a("Këto nuk i vendosim ne — i kërkon institucioni te dokumentet e tenderit, dhe")
    a("oferta skualifikohet nëse nuk plotësohen:")
    a("  - Malli i RI dhe i PAHAPUR — jo i rimbushur, jo i ricikluar, jo i rinovuar")
    a("  - Kodi i prodhuesit (part number) i shkruar qartë për çdo artikull")
    a("  - Katalog ose fletë teknike për çdo artikull")
    a("  - Garanci me shkrim, së paku 12 muaj nga dita e dorëzimit te klienti")
    a("  - Data e prodhimit jo më e vjetër se 12 muaj")
    a("  - Për disa tendera kërkohet ORIGJINAL me vulë origjinaliteti — na thuaj")
    a("    nëse mund të sigurosh edhe origjinal, dhe me ç'çmim")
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
    a("bid regularly in public-sector tenders. The list below is the real demand of")
    a("our market, taken from the public tender documents of the last three years.")
    a("")
    a(f"There are {n} part numbers — the full range we need for our market.")
    a("We need a unit price for each one, so that we can answer immediately")
    a("whenever a tender is published.")
    a("")
    a("Order quantities are confirmed per order, once prices are agreed. If a code")
    a("is outside your range, leave the row empty.")
    a("")
    a("Please fill the attached Excel file — the yellow columns.")
    a("")
    a("CONDITIONS THE GOODS MUST MEET")
    a("These are not our conditions — the contracting authority requires them in the")
    a("tender documents, and a bid is disqualified if they are not met:")
    a("  - Goods NEW and UNOPENED — not refilled, not recycled, not remanufactured")
    a("  - Manufacturer part number clearly stated for every item")
    a("  - Catalogue or datasheet for every item")
    a("  - Written warranty, at least 12 months from delivery to the end client")
    a("  - Production date not older than 12 months")
    a("  - Some tenders require GENUINE OEM with an originality seal — tell us")
    a("    whether you can also supply genuine, and at what price")
    a("")
    a("WHAT WE NEED FROM YOU")
    a("  - unit price, FOB or EXW — state which")
    a("  - your code and the OEM code it replaces")
    a("  - MOQ and the quantity you have in stock right now")
    a("  - days until dispatch, plus transit days to Tirana, Albania")
    a("  - weight and volume, for the freight calculation")
    a("  - warranty and return terms")
    a("")
    a("If you cannot meet any of the conditions above, please say so now: our bid")
    a("gets disqualified by the evaluation committee and the goods stay with us.")
    a("")
    a("Lirim Beqo — P&M Servis, Tirana, Albania")
    a("printertechn@gmail.com · +355 69 773 0230")
    return "\n".join(L)


def fleta(rr):
    wb = Workbook()
    ws = wb.active
    ws.title = "Quotation"
    # Sasia dhe numri i tenderave janë të dhënat TONA — po i pa furnitori, e di
    # te cilat kode jemi të varur dhe aty e ngre çmimin. Nuk hyjnë këtu.
    titra = ["Part number", "Brand", "Description",
             "Your unit price", "Currency", "FOB / EXW",
             "Your code", "MOQ", "Stock now", "Lead time (days)", "Notes"]
    gjeresi = [18, 12, 48, 14, 10, 11, 16, 8, 10, 14, 26]
    for i, (t, g) in enumerate(zip(titra, gjeresi), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font, c.fill = KRYE, NGJYRA
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = g
    ws.freeze_panes = "A2"

    r_ = 2
    for x in rr:
        ws.cell(row=r_, column=1, value=x["kodi"]).font = TRUP
        ws.cell(row=r_, column=2, value=prodhuesi(x["emri"], x["kodi"])).font = TRUP
        mk = prodhuesi(x["emri"], x["kodi"])
        ws.cell(row=r_, column=3,
                value=pershkrimi(x["emri"], x["kodi"], mk)).font = TRUP
        for col in range(4, 12):          # kolonat që i mbush furnitori
            c = ws.cell(row=r_, column=col)
            c.fill, c.font = PLOTESO, TRUP
        r_ += 1
    ws.auto_filter.ref = f"A1:K{r_-1}"

    sh = ws.cell(row=r_ + 1, column=1,
                 value="Please fill the yellow columns. Goods must be new and unopened, with the "
                       "manufacturer part number stated and a 12-month written warranty. Order "
                       "quantities are confirmed per order, once prices are agreed.")
    sh.font = Font(name="Arial", size=9, italic=True)
    sh.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r_ + 1, start_column=1, end_row=r_ + 3, end_column=11)
    wb.save(XLSX)


def main():
    rr = lista()
    io.open(TXT, "w", encoding="utf-8").write(letra(rr))
    fleta(rr)
    print(f"{len(rr)} kode · {sum(x['sasia'] or 0 for x in rr)} copë")
    print(TXT)
    print(XLSX)


if __name__ == "__main__":
    main()
