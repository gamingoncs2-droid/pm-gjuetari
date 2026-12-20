"""Shkarkon dhe lexon eksportet e hapura te APP-se (app.gov.al).

Burimi: https://www.app.gov.al/GetData/ExportDocument?year=YYYY
Formati: CSV me ';' si ndares, UTF-8 me BOM, 21 kolona.

KUFIZIM I RENDESISHEM: eksporti permban VETEM fituesin dhe vleren e tij.
Nuk ka asnje kolone me cmimet e ofertuesve te tjere, as arsyet e skualifikimit.
Ato gjenden vetem brenda bid.app.gov.al (kerkon llogari) ose ne buletinat PDF.
"""
from __future__ import annotations

import csv
import io
import logging
import os
import re
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Iterator, Sequence

log = logging.getLogger(__name__)

csv.field_size_limit(10_000_000)

URL = "https://www.app.gov.al/GetData/ExportDocument?year={viti}"
UA = {"User-Agent": "Mozilla/5.0 (compatible; pm-gjuetari/2.0)"}

KOLONAT = (
    "Autoriteti_kontraktues", "Numri_i_references", "Objekti_i_prokurimit",
    "Lloji_i_procedures", "Tipi_i_kontrates", "Lloji_i_marreveshjes_kuader",
    "Fondi_limit", "Data_e_publikimit", "Data_e_hapjes", "Data_e_mbylljes",
    "Anulluar", "Arsyeja_e_anullimit", "Pezulluar", "Fituesi", "NIPT_i_fituesit",
    "Vlera_e_fituesit", "Vlera_e_fituesit_ne_lidhjen_e_kontrates",
    "Lidhja_e_kontrates_me_TVSH", "Numri_i_ofertave_te_dorezuara",
    "Numri_i_ofertave_te_kualifikuara", "Kodet_CPV",
)


def _numer(s: str | None) -> float:
    if not s:
        return 0.0
    t = re.sub(r"[^\d,.\-]", "", str(s)).strip()
    if not t:
        return 0.0
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".") if len(t.split(",")[-1]) <= 2 else t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return 0.0


def _data(s: str | None) -> date | None:
    if not s:
        return None
    t = str(s).strip()[:19]
    for f in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S", "%d.%m.%Y %H:%M:%S"):
        try:
            return datetime.strptime(t, f).date()
        except ValueError:
            continue
    return None


def _po(s: str | None) -> bool:
    return str(s or "").strip().lower() in ("po", "yes", "true", "1")


@dataclass(slots=True)
class Procedura:
    """Nje procedure prokurimi, e tipizuar."""
    referenca: str
    autoriteti: str
    objekti: str
    lloji_procedures: str
    tipi_kontrates: str
    fondi: float
    publikimi: date | None
    hapja: date | None
    mbyllja: date | None
    anulluar: bool
    pezulluar: bool
    arsyeja_anullimit: str
    fituesi: str
    nipt: str
    vlera_fituese: float
    vlera_kontrates: float
    oferta_dorezuar: int
    oferta_kualifikuar: int
    cpv: str
    viti: int
    kategoria: str = ""
    raw: dict[str, str] = field(default_factory=dict, repr=False)

    # ---- veti te rrjedhura -------------------------------------------------
    @property
    def ka_fitues(self) -> bool:
        return bool(self.fituesi.strip())

    @property
    def zbritja(self) -> float | None:
        """Sa poshte fondit u fitua. None kur s'llogaritet dot."""
        if self.fondi <= 0 or self.vlera_fituese <= 0:
            return None
        if self.vlera_fituese > self.fondi * 1.05:
            return None  # e dhene e papajtueshme
        return 1.0 - self.vlera_fituese / self.fondi

    def e_hapur(self, sot: date) -> bool:
        return bool(
            self.mbyllja and self.mbyllja >= sot
            and not self.anulluar and not self.pezulluar and not self.ka_fitues
        )

    def ne_pritje(self, sot: date) -> bool:
        """E mbyllur, s'eshte anulluar, po ende pa fitues te shpallur."""
        return bool(
            self.mbyllja and self.mbyllja < sot
            and not self.anulluar and not self.pezulluar and not self.ka_fitues
        )

    def dite_pa_shpallur(self, sot: date) -> int | None:
        if not self.ne_pritje(sot) or not self.mbyllja:
            return None
        return (sot - self.mbyllja).days

    # ---- gjurme te ndara, qe te dime SAKTESISHT c'ndryshoi ----------------
    def gjurma_meta(self) -> str:
        """Institucioni, lloji i procedures, statusi."""
        return "|".join(str(x) for x in (
            self.autoriteti.strip(), self.lloji_procedures, self.tipi_kontrates,
            self.lloji_marreveshjes if hasattr(self, "lloji_marreveshjes") else "",
            self.anulluar, self.pezulluar,
        ))

    def gjurma_fond(self) -> str:
        """Vetem fondi limit. I ndare, sepse korrigjimi i fondit eshte sinjal me vete."""
        return str(round(self.fondi))

    def gjurma_afat(self) -> str:
        """Datat. Ndryshimi ketu = shtyrje ose paravendosje afati."""
        return "|".join(str(x) for x in (self.publikimi, self.hapja, self.mbyllja))

    def gjurma_dokumente(self) -> str:
        """Objekti dhe CPV — perafrimi me i mire i 'dokumenteve' qe kemi.

        KUFIZIM: eksporti i APP-se NUK permban liste dokumentesh as versione te
        tyre. Nje rishikim i DST-se qe nuk prek objektin apo CPV-ne nuk kapet dot
        nga keto te dhena. Pra ky hash kap vetem ndryshimin e objektit/CPV-se.
        """
        return "|".join((self.objekti.strip(), self.cpv.strip()))

    def gjurma_rezultat(self) -> str:
        """Fituesi, vlera, numri i ofertave."""
        return "|".join(str(x) for x in (
            self.fituesi.strip(), self.nipt, round(self.vlera_fituese),
            round(self.vlera_kontrates), self.oferta_dorezuar, self.oferta_kualifikuar,
        ))

    def gjurma(self) -> str:
        return "||".join((self.gjurma_meta(), self.gjurma_afat(), self.gjurma_fond(),
                          self.gjurma_dokumente(), self.gjurma_rezultat()))


def _nga_rreshti(r: dict[str, str], viti: int) -> Procedura:
    g = lambda k: (r.get(k) or "").strip()
    return Procedura(
        referenca=g("Numri_i_references"),
        autoriteti=g("Autoriteti_kontraktues"),
        objekti=g("Objekti_i_prokurimit"),
        lloji_procedures=g("Lloji_i_procedures"),
        tipi_kontrates=g("Tipi_i_kontrates"),
        fondi=_numer(r.get("Fondi_limit")),
        publikimi=_data(r.get("Data_e_publikimit")),
        hapja=_data(r.get("Data_e_hapjes")),
        mbyllja=_data(r.get("Data_e_mbylljes")),
        anulluar=_po(r.get("Anulluar")),
        pezulluar=_po(r.get("Pezulluar")),
        arsyeja_anullimit=g("Arsyeja_e_anullimit"),
        fituesi=g("Fituesi"),
        nipt=g("NIPT_i_fituesit"),
        vlera_fituese=_numer(r.get("Vlera_e_fituesit")),
        vlera_kontrates=_numer(r.get("Vlera_e_fituesit_ne_lidhjen_e_kontrates")),
        oferta_dorezuar=int(_numer(r.get("Numri_i_ofertave_te_dorezuara"))),
        oferta_kualifikuar=int(_numer(r.get("Numri_i_ofertave_te_kualifikuara"))),
        cpv=g("Kodet_CPV"),
        viti=viti,
        raw=dict(r),
    )


def shkarko(viti: int, cache_dir: str, rifresko: bool = True, timeout: int = 180) -> str:
    """Kthen rrugen e skedarit lokal; e shkarkon nese mungon ose rifresko=True."""
    os.makedirs(cache_dir, exist_ok=True)
    rruga = os.path.join(cache_dir, f"app_{viti}.csv")
    if os.path.exists(rruga) and not rifresko:
        return rruga
    url = URL.format(viti=viti)
    e_fundit: Exception | None = None
    for prova in range(1, 4):   # retry me backoff
        try:
            log.info("Po shkarkoj %s (prova %s)", url, prova)
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                te_dhenat = r.read()
            if len(te_dhenat) < 50_000:
                raise ValueError(f"pergjigje dyshimisht e vogel: {len(te_dhenat)} bajt")
            me_perkohshem = rruga + ".tmp"
            with open(me_perkohshem, "wb") as f:
                f.write(te_dhenat)
            os.replace(me_perkohshem, rruga)  # idempotente: ose i plote, ose i vjetri
            return rruga
        except Exception as e:
            e_fundit = e
            log.warning("Shkarkimi i %s deshtoi (%s).", viti, e)
            if prova < 3:
                time.sleep(5 * prova)
    log.error("Shkarkimi i %s deshtoi perfundimisht: %s", viti, e_fundit)
    if not os.path.exists(rruga):
        raise e_fundit if e_fundit else RuntimeError("shkarkim i deshtuar")
    log.info("Po perdor kopjen lokale te %s", viti)
    return rruga


def lexo(rruga: str, viti: int) -> list[Procedura]:
    with open(rruga, encoding="utf-8-sig", errors="replace") as f:
        koka = f.readline()
        f.seek(0)
        ndares = ";" if koka.count(";") > koka.count(",") else ","
        rd = csv.DictReader(f, delimiter=ndares)
        mungojne = [k for k in ("Numri_i_references", "Objekti_i_prokurimit") if k not in (rd.fieldnames or [])]
        if mungojne:
            raise ValueError(f"eksporti i {viti} s'ka kolonat {mungojne}; kolonat: {rd.fieldnames}")
        return [_nga_rreshti(r, viti) for r in rd]


def merr_vitet(vitet: Sequence[int], cache_dir: str, rifresko_vitin_aktual: bool = True,
               sot: date | None = None) -> dict[int, list[Procedura]]:
    sot = sot or date.today()
    dalja: dict[int, list[Procedura]] = {}
    for v in vitet:
        try:
            rruga = shkarko(v, cache_dir, rifresko=(rifresko_vitin_aktual and v >= sot.year))
            dalja[v] = lexo(rruga, v)
            log.info("Viti %s: %s procedura", v, len(dalja[v]))
        except Exception as e:
            log.error("Viti %s nuk u lexua: %s", v, e)
            dalja[v] = []
    return dalja


def te_gjitha(sipas_vitit: dict[int, list[Procedura]]) -> Iterator[Procedura]:
    for v in sorted(sipas_vitit):
        yield from sipas_vitit[v]
