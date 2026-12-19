"""Klasifikimi i procedurave ne 8 kategorite e P&M Servis.

Klasifikon nga objekti dhe nga kodet CPV. CPV-ja peshon me shume kur eshte e qarte,
sepse objekti shpesh eshte i pergjithshem ("Blerje materiale zyre").
"""
from __future__ import annotations

import re
from typing import Final

TONER: Final = "🖨️ TONER / BOJË"
PRINTER: Final = "📠 PRINTER / FOTOKOPJE"
PC: Final = "💻 PC / LAPTOP"
KANCELARI: Final = "📎 KANCELARI"
SERVIS: Final = "🔧 SERVIS / MIRËMBAJTJE"
RRJET: Final = "🌐 RRJET / SERVER / UPS"
SOFTUER: Final = "💿 SOFTUER / LICENSA"
KAMERA: Final = "📹 KAMERA / CCTV"

RENDI: Final = (TONER, PRINTER, SERVIS, PC, RRJET, KAMERA, KANCELARI, SOFTUER)

# CPV -> kategori. Prefikset me specifike vijne te parat.
CPV_HARTA: Final[tuple[tuple[str, str], ...]] = (
    ("30125", TONER), ("30192113", TONER), ("22610", TONER), ("30124", PRINTER),
    ("30232", PRINTER), ("30121", PRINTER), ("30120", PRINTER), ("42962", PRINTER),
    ("30213", PC), ("30211", PC), ("30214", PC), ("30231", PC), ("30237", PC),
    ("48", SOFTUER), ("72", SOFTUER),
    ("32333", KAMERA), ("32323", KAMERA), ("35125", KAMERA), ("31625", KAMERA),
    ("32412", RRJET), ("32413", RRJET), ("32420", RRJET), ("32421", RRJET),
    ("32422", RRJET), ("31154", RRJET), ("48821", RRJET), ("30233", RRJET),
    ("50310", SERVIS), ("50312", SERVIS), ("50323", SERVIS), ("50320", SERVIS),
    ("30199", KANCELARI), ("30197", KANCELARI), ("30192", KANCELARI), ("22800", KANCELARI),
)

# Fjalet qe vetem per printim perdoren
RX_TONER_FORTE = re.compile(r"\btoner|tonera|kartu[cç]|cartridge|\bdrum\b|konsumab|"
                            r"boj[eë]ra? printeri|boj[eë]ra? per printer|ink[- ]?jet", re.I)
# "boj*" eshte dykuptimesh: boje printeri po edhe boje fasade
RX_BOJE = re.compile(r"\bbojra?\b|\bboj[eë]\b", re.I)
RX_PRINT_KONTEKST = re.compile(r"printer|fotokopje|kopjues|toner|kartu[cç]|\bdrum\b|zyre|zyra", re.I)
RX_TONER = RX_TONER_FORTE
RX_PRINTER = re.compile(r"printer|fotokopje|kopjues|multifunksional|plotter|ploter|"
                        r"skaner dokumentesh|scanner dokumentesh|skaner barkodi", re.I)
RX_PC = re.compile(r"kompjuter|\bpc\b|laptop|notebook|tablet|pajisje informatike|"
                   r"pajisje kompjuterike|workstation|monitor kompjuteri", re.I)
RX_SERVIS = re.compile(r"mir[eë]mbajtje|riparim|servis|sh[eë]rbim teknik|mbeshtetje teknike", re.I)
RX_RRJET = re.compile(r"rrjet kompjuterik|rrjet të dhënash|rrjeti i te dhenave|kabllim strukturuar|"
                     r"\bserver\b|\bswitch\b|\brouter\b|firewall|\bups\b|rack\b|access point|"
                     r"pajisje rrjeti|infrastruktur[eë] rrjeti", re.I)
RX_SOFTUER = re.compile(r"softuer|software|licen[cs]|antivirus|sistem informacioni|aplikacion", re.I)
RX_KAMERA = re.compile(r"kamera|cctv|videosurvejim|survejim|sigurie fizike|nvr\b|dvr\b", re.I)
RX_KANCELARI = re.compile(r"kancelari|materiale zyre|artikuj zyre|l[eë]t[eë]r|letra a4|dosje|zarfa", re.I)

RX_JO = re.compile(
    r"karburant|ushqim|pastrim|uniform|\bmjek|ilaç|barna|medikament|shiring|kontrast|reagent|"
    r"laborator|stomatolog|protez|\bCT\b|rezonanc|ekograf|sterilizim|"
    r"ndertim|nd[eë]rtim|asfalt|rikonstruksion|rehabilitim|supervizion|kolaudim|projektim|punime|"
    r"ujesjell|uj[eë]sjell|kanalizim|kanalizime|hidro|vaditje|kullim|"
    r"energji elektrike|linja elektrike|nënstacion|nenstacion|trafo|ndri[cç]im rrugor|"
    r"automjet|goma|vaj motori|sigurim shendet|sigurim jete|"
    r"bojra ndertimi|bojra fasade|bojra hidroizolim|bojra rrugore|sinjalistik|"
    r"mobilje|karrige|tavolina|pastrues|detergjent|\bkarburante\b|dru zjarri|"
    r"veshje|k[eë]pu[cç]|tekstil|bar kopshtor|fidan|plehra kimike", re.I)


def nga_cpv(cpv: str) -> str | None:
    for kod in re.findall(r"\b(\d{8})\b", cpv or ""):
        for prefiks, kat in CPV_HARTA:
            if kod.startswith(prefiks):
                return kat
    return None


def nga_teksti(objekti: str) -> str | None:
    t = objekti or ""
    if RX_TONER_FORTE.search(t):
        return TONER
    if RX_BOJE.search(t) and RX_PRINT_KONTEKST.search(t):
        return TONER
    if RX_PRINTER.search(t):
        return PRINTER
    if RX_KAMERA.search(t):
        return KAMERA
    if RX_RRJET.search(t):
        return RRJET
    if RX_SOFTUER.search(t):
        return SOFTUER
    if RX_PC.search(t):
        return PC
    if RX_SERVIS.search(t):
        return SERVIS
    if RX_KANCELARI.search(t):
        return KANCELARI
    return None


# Kategorite "e dobeta" kerkojne qe teksti te duket i fushes IT, jo vetem nje fjale e vetme.
RX_IT_KONTEKST = re.compile(
    r"informatik|kompjuter|\bIT\b|rrjet kompjuterik|server|softuer|software|licen[cs]|"
    r"printer|fotokopje|toner|pajisje elektronike|teknologji informacioni|"
    r"kamera|cctv|survejim|\bups\b|switch|router", re.I)

KATEGORI_TE_DOBETA = (PC, RRJET, SOFTUER, SERVIS, KANCELARI)


def kategoria(objekti: str, cpv: str) -> str | None:
    """Kthen kategorine ose None nese procedura s'na perket.

    Rregulli: tonera dhe printera njihen nga teksti i qarte. Kategorite e tjera
    pranohen vetem kur CPV-ja e verteton, ose kur teksti permban kontekst IT.
    Keshtu "set shiringe per CT skaner" ose "rrjeti i ujesjellesit" nuk hyjne.
    """
    t = objekti or ""
    ka_jo = bool(RX_JO.search(t))

    nga_t = nga_teksti(t)
    nga_c = nga_cpv(cpv)

    # tonera / printera: teksti i qarte fiton, po jo kur eshte kontekst mjekesor a ndertimi
    if nga_t in (TONER, PRINTER):
        if ka_jo and not RX_TONER_FORTE.search(t):
            return None
        return nga_t

    if ka_jo:
        return None

    if nga_c:
        # CPV-ja e verteton; po per kategorite e dobeta kerkojme edhe kontekst
        if nga_c in KATEGORI_TE_DOBETA and not RX_IT_KONTEKST.search(t) and not nga_t:
            return None
        return nga_c

    if nga_t and nga_t in KATEGORI_TE_DOBETA and not RX_IT_KONTEKST.search(t):
        return None
    return nga_t
