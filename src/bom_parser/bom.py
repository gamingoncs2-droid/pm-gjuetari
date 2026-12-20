"""BOM Intelligence — sa mund te nxirret realisht per pajisjet dhe specifikimet.

E VERTETA E PAKENDSHME, e verifikuar mbi te dhenat reale:
  • Eksporti i APP-se nuk ka asnje kolone me artikuj, sasi apo specifikime.
  • Nga 3.109 tendera te fituar te kategorive tona, vetem 10 e permendin ndonje
    marke ne objekt. Zero permbajne kod pjese (CF217A, TN-2420 etj.).
  • Buletini i APP-se (p.sh. Nr. 81 / 14.12.2026, 81.518 rreshta tekst) u skanua
    per cdo model kodi pjese: zero perputhje.
  • Dokumentet standarde te tenderit (DST), ku NDODHEN specifikimet, jane brenda
    bid.app.gov.al dhe kerkojne llogari operatori ekonomik.

Prandaj ky modul NUK pretendon te nxjerre BOM te plote. Ai ben tri gjera reale:
  1. Nxjerr cdo marke, model dhe kod pjese qe shfaqet ne objekt ose CPV.
  2. Nxjerr sasi kur objekti i permban ("500 cope", "20 toner").
  3. Shenon sinjalet e "specifikimit te mbyllur" — kur procedura duket e qepur
     per nje furnitor.
Cdo rresht vjen me nivel besueshmerie dhe me burimin.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Sequence

from src.ingest.app_source import Procedura

log = logging.getLogger(__name__)

MARKAT = ("HP", "Hewlett", "Canon", "Epson", "Brother", "Xerox", "Kyocera", "Ricoh",
          "Lexmark", "Samsung", "Pantum", "Konica", "Minolta", "Sharp", "OKI", "Toshiba",
          "Dell", "Lenovo", "Asus", "Acer", "Zebra", "Bixolon", "Cisco", "Mikrotik",
          "Ubiquiti", "Fortinet", "Hikvision", "Dahua", "APC", "Eaton")

KODET_RX = (
    ("HP", re.compile(r"\b(C[EF]\d{3}[A-Z])\b", re.I)),
    ("HP", re.compile(r"\b(Q\d{4}[A-Z])\b", re.I)),
    ("HP", re.compile(r"\b(W\d{4}[A-Z])\b", re.I)),
    ("Brother", re.compile(r"\b(TN[- ]?\d{3,4}[A-Z]{0,2})\b", re.I)),
    ("Brother", re.compile(r"\b(DR[- ]?\d{3,4})\b", re.I)),
    ("Kyocera", re.compile(r"\b(TK[- ]?\d{3,4})\b", re.I)),
    ("Samsung", re.compile(r"\b(MLT[- ]?D\d{3}[A-Z]?)\b", re.I)),
    ("Xerox", re.compile(r"\b(\d{3}R\d{5})\b", re.I)),
    ("Canon", re.compile(r"\b(CRG[- ]?\d{3})\b", re.I)),
    ("Epson", re.compile(r"\b(T\d{3,4})\b", re.I)),
    ("Lexmark", re.compile(r"\b(\d{2}[A-Z]\d[A-Z]\d{2})\b", re.I)),
)

SASIA_RX = re.compile(r"(\d[\d\.\s]{0,6})\s*(cop[eë]|pal[eë]|njësi|njesi|paketa|kuti|rul|rula)\b", re.I)
OEM_RX = re.compile(r"origjinal|orgjinal|\bOEM\b|prodhuesi|genuine", re.I)
KOMPATIBEL_RX = re.compile(r"kompatib|compatibel|ekuivalent|rigjeneruar|i rimbushur", re.I)
GARANCI_RX = re.compile(r"garanci\s*(?:prej\s*)?(\d+)\s*(muaj|vit|vjet)", re.I)
SLA_RX = re.compile(r"\bSLA\b|koh[eë]\s*reagimi|nd[eë]rhyrje brenda\s*(\d+)\s*(or[eë]|dit[eë])", re.I)


@dataclass(slots=True)
class Zeri:
    lloji: str
    marka: str = ""
    kodi: str = ""
    sasia: int | None = None
    burimi: str = "objekt"
    besueshmeria: str = "Low"


@dataclass(slots=True)
class BOM:
    referenca: str
    zerat: list[Zeri] = field(default_factory=list)
    kerkon_origjinal: bool = False
    lejon_kompatibel: bool = False
    garanci_muaj: int | None = None
    ka_sla: bool = False
    sinjale_te_mbyllura: list[str] = field(default_factory=list)
    plotesia: str = "e paplotë"
    klasa: str = "AMBIGUOUS_SPEC"   # OPEN_SPEC | RESTRICTED_SPEC | AMBIGUOUS_SPEC

    @property
    def e_perdorshme(self) -> bool:
        return bool(self.zerat) or bool(self.sinjale_te_mbyllura)


def _sasia(t: str) -> int | None:
    m = SASIA_RX.search(t)
    if not m:
        return None
    try:
        v = int(re.sub(r"[^\d]", "", m.group(1)))
        return v if 0 < v < 1_000_000 else None
    except ValueError:
        return None


def nxirr(p: Procedura, ditet_minimale: int = 7) -> BOM:
    t = f"{p.objekti} {p.cpv}"
    b = BOM(referenca=p.referenca)

    for marka in MARKAT:
        if re.search(rf"\b{re.escape(marka)}\b", t, re.I):
            b.zerat.append(Zeri(lloji="markë e përmendur", marka=marka,
                                burimi="objekt", besueshmeria="High"))
    for marka, rx in KODET_RX:
        for m in rx.finditer(t):
            b.zerat.append(Zeri(lloji="kod pjese", marka=marka,
                                kodi=re.sub(r"[\s\-]", "", m.group(1)).upper(),
                                burimi="objekt", besueshmeria="High"))

    s = _sasia(t)
    if s:
        b.zerat.append(Zeri(lloji="sasi", sasia=s, burimi="objekt", besueshmeria="Medium"))

    b.kerkon_origjinal = bool(OEM_RX.search(t))
    b.lejon_kompatibel = bool(KOMPATIBEL_RX.search(t))
    mg = GARANCI_RX.search(t)
    if mg:
        n = int(mg.group(1))
        b.garanci_muaj = n * 12 if mg.group(2).lower().startswith(("vit", "vjet")) else n
    b.ka_sla = bool(SLA_RX.search(t))

    # ---- sinjale te specifikimit te mbyllur --------------------------------
    kodet = [z for z in b.zerat if z.lloji == "kod pjese"]
    markat = {z.marka for z in b.zerat if z.lloji == "markë e përmendur"}
    if kodet and not b.lejon_kompatibel:
        b.sinjale_te_mbyllura.append(
            f"kod pjese i ngushtë pa fjalën 'ekuivalent': {', '.join(sorted({z.kodi for z in kodet}))}")
    if len(markat) == 1 and b.kerkon_origjinal:
        b.sinjale_te_mbyllura.append(f"vetëm '{markat.pop()}' + kërkohet origjinal — mbyll kompatibilët")
    if p.publikimi and p.mbyllja:
        dite = (p.mbyllja - p.publikimi).days
        if 0 <= dite < ditet_minimale:
            b.sinjale_te_mbyllura.append(f"afat {dite} ditë nga publikimi te mbyllja — i shkurtër për import")
    if p.oferta_dorezuar == 1 and p.ka_fitues:
        b.sinjale_te_mbyllura.append("një ofertues i vetëm")
    if p.oferta_dorezuar and p.oferta_kualifikuar and p.oferta_dorezuar >= 3 and p.oferta_kualifikuar == 1:
        b.sinjale_te_mbyllura.append(
            f"{p.oferta_dorezuar} oferta u dorëzuan, vetëm 1 u kualifikua — skualifikim masiv")

    if kodet:
        b.plotesia = "kode pjesësh të gjetura"
    elif markat:
        b.plotesia = "vetëm markë, pa kode"
    else:
        b.plotesia = "pa asnjë specifikim në të dhënat publike"

    # ---- klasifikimi i specifikimit ---------------------------------------
    if b.sinjale_te_mbyllura and (kodet or (len(markat) == 1 and b.kerkon_origjinal)):
        b.klasa = "RESTRICTED_SPEC"      # garë e ngushtuar: kod ose markë e vetme
    elif b.lejon_kompatibel or (not kodet and not b.kerkon_origjinal and markat):
        b.klasa = "OPEN_SPEC"            # garë reale
    elif not b.zerat:
        b.klasa = "AMBIGUOUS_SPEC"       # s'dihet asgjë — duhet sqarim zyrtar
    else:
        b.klasa = "AMBIGUOUS_SPEC"
    return b


def permbledhje(bomet: Sequence[BOM]) -> dict[str, int]:
    return {
        "me_kode": sum(1 for b in bomet if any(z.lloji == "kod pjese" for z in b.zerat)),
        "vetem_marke": sum(1 for b in bomet if b.plotesia == "vetëm markë, pa kode"),
        "bosh": sum(1 for b in bomet if b.plotesia.startswith("pa asnjë")),
        "me_sinjale": sum(1 for b in bomet if b.sinjale_te_mbyllura),
        "gjithsej": len(bomet),
    }
