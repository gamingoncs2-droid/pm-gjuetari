"""Delta Tracker — kap ndryshimet e heshtura te procedurave te APP-se.

APP-ja e rishkruan skedarin e hapur cdo dite pa thene se c'ndryshoi. Ky modul
mban nje fotografi ditore me hash per cdo procedure dhe nxjerr ndryshimet:

  • shtyrje ose paravendosje afati          (AFAT_SHTYRE / AFAT_PERPARA)
  • ndryshim i fondit limit                 (FOND_NDRYSHOI)
  • ndryshim i objektit ose i CPV-se        (OBJEKT_NDRYSHOI / CPV_NDRYSHOI)
  • anulim ose pezullim                     (ANULLUAR / PEZULLUAR)
  • shpallje fituesi                        (FITUES_U_SHPALL)
  • ndryshim i fituesit ose i vleres        (FITUES_NDRYSHOI / VLERE_NDRYSHOI)
  • procedure e re                          (E_RE)
  • vonese anormale ne shpallje             (VONESE_ANORMALE)

Vonesa anormale krahasohet me medianen e vete institucionit, e cila mesohet nga
fotografite tona: ruajme daten kur e pame PER HERE TE PARE fituesin. Pra kjo
matje behet e besueshme pas disa javesh pune, jo diten e pare.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import statistics
import tempfile
from dataclasses import asdict, dataclass
from datetime import date
from typing import Iterable, Sequence

from src.ingest.app_source import Procedura

log = logging.getLogger(__name__)

NDRYSHIME_TE_RENDA = {"ANULLUAR", "FOND_NDRYSHOI", "CPV_NDRYSHOI", "OBJEKT_NDRYSHOI",
                      "FITUES_NDRYSHOI", "VONESE_ANORMALE"}


@dataclass(slots=True)
class Ndryshim:
    referenca: str
    lloji: str
    autoriteti: str
    objekti: str
    kategoria: str
    me_pare: str
    tani: str
    shenim: str = ""
    besueshmeria: str = "High"   # High = dokumentuar nga vete eksporti

    @property
    def e_rende(self) -> bool:
        return self.lloji in NDRYSHIME_TE_RENDA


def _hash(gjurma: str) -> str:
    return hashlib.sha256(gjurma.encode("utf-8")).hexdigest()[:16]


def _ruaj_atomik(rruga: str, te_dhenat: dict) -> None:
    os.makedirs(os.path.dirname(rruga) or ".", exist_ok=True)
    d = os.path.dirname(rruga) or "."
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(te_dhenat, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, rruga)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class Fotografi:
    """Gjendja e ruajtur e procedurave, me hash per secilen."""

    def __init__(self, rruga: str) -> None:
        self.rruga = rruga
        self.te_dhenat: dict = {"procedurat": {}, "dita": None, "versioni": 2}
        if os.path.exists(rruga):
            try:
                with open(rruga, encoding="utf-8") as f:
                    e = json.load(f)
                if isinstance(e, dict) and "procedurat" in e:
                    self.te_dhenat = e
            except Exception as e:
                log.warning("Fotografia %s s'u lexua (%s); po nis nga e para.", rruga, e)

    @property
    def procedurat(self) -> dict[str, dict]:
        return self.te_dhenat["procedurat"]

    @property
    def e_zbrazet(self) -> bool:
        return not self.procedurat

    def ruaj(self, sot: date) -> None:
        self.te_dhenat["dita"] = sot.isoformat()
        _ruaj_atomik(self.rruga, self.te_dhenat)


def _mesatarja_e_shpalljes(foto: Fotografi, autoriteti: str, sot: date) -> float | None:
    """Mediana e diteve nga mbyllja te shpallja e fituesit, per kete institucion.

    KUFIZIM: eksporti i APP-se s'ka kolone me daten e shpalljes se fituesit.
    Prandaj kjo matje mbeshtetet VETEM te fotografite tona: dita kur e pame per
    here te pare fituesin. Rastet e shenuara sot NUK numerohen, sepse per to
    "fitues_pare_pare" eshte thjesht dita e sotme, jo data e vertete e shpalljes.
    Pra matja behet e besueshme vetem pas disa javesh pune.
    """
    sot_iso = sot.isoformat()
    ditet: list[int] = []
    for p in foto.procedurat.values():
        if p.get("aut") != autoriteti:
            continue
        mb, fp = p.get("mbyllja"), p.get("fitues_pare_pare")
        if not mb or not fp or fp == sot_iso:
            continue
        try:
            ditet.append((date.fromisoformat(fp) - date.fromisoformat(mb)).days)
        except ValueError:
            continue
    ditet = [d for d in ditet if 0 <= d <= 400]
    return statistics.median(ditet) if len(ditet) >= 3 else None


def krahaso(procedurat: Sequence[Procedura], foto: Fotografi, sot: date,
            vetem_kategorite: bool = True) -> list[Ndryshim]:
    """Krahason gjendjen e sotme me fotografine dhe e perditeson ate."""
    ndryshimet: list[Ndryshim] = []
    hera_pare = foto.e_zbrazet
    ruajtura = foto.procedurat

    for p in procedurat:
        if not p.referenca:
            continue
        if vetem_kategorite and not p.kategoria:
            continue

        hm, ha, hf, hd, hr = (_hash(p.gjurma_meta()), _hash(p.gjurma_afat()),
                              _hash(p.gjurma_fond()), _hash(p.gjurma_dokumente()),
                              _hash(p.gjurma_rezultat()))
        h = _hash(p.gjurma())
        e_vjetra = ruajtura.get(p.referenca)
        e_re = {
            "h": h, "h_meta": hm, "h_afat": ha, "h_fond": hf, "h_dok": hd, "h_rez": hr,
            "aut": p.autoriteti, "kat": p.kategoria,
            "fondi": round(p.fondi), "mbyllja": p.mbyllja.isoformat() if p.mbyllja else None,
            "cpv": p.cpv[:300], "obj": p.objekti[:300],
            "anulluar": p.anulluar, "pezulluar": p.pezulluar,
            "fituesi": p.fituesi, "vlera": round(p.vlera_fituese),
            "pare": (e_vjetra or {}).get("pare") or sot.isoformat(),
            "vonese_raportuar": bool((e_vjetra or {}).get("vonese_raportuar")),
            "fitues_pare_pare": (e_vjetra or {}).get("fitues_pare_pare"),
        }
        if p.ka_fitues and not e_re["fitues_pare_pare"]:
            e_re["fitues_pare_pare"] = sot.isoformat()

        def shto(lloji: str, me_pare: str, tani: str, shenim: str = "") -> None:
            ndryshimet.append(Ndryshim(
                referenca=p.referenca, lloji=lloji, autoriteti=p.autoriteti,
                objekti=p.objekti, kategoria=p.kategoria, me_pare=me_pare,
                tani=tani, shenim=shenim))

        if e_vjetra is None:
            if not hera_pare:
                shto("E_RE", "—", f"fond {e_re['fondi']:,} L".replace(",", "."))
        elif (e_vjetra.get("h") != h
              or e_vjetra.get("h_meta") != hm or e_vjetra.get("h_afat") != ha
              or e_vjetra.get("h_fond") != hf
              or e_vjetra.get("h_dok") != hd or e_vjetra.get("h_rez") != hr):
            ndryshoi_meta = e_vjetra.get("h_meta") not in (None, hm)
            ndryshoi_afat = e_vjetra.get("h_afat") not in (None, ha)
            ndryshoi_fond = e_vjetra.get("h_fond") not in (None, hf)
            ndryshoi_dok = e_vjetra.get("h_dok") not in (None, hd)
            ndryshoi_rez = e_vjetra.get("h_rez") not in (None, hr)
            log.debug("%s: meta=%s afat=%s fond=%s dok=%s rez=%s", p.referenca,
                      ndryshoi_meta, ndryshoi_afat, ndryshoi_fond, ndryshoi_dok, ndryshoi_rez)
            if e_vjetra.get("fondi") != e_re["fondi"]:
                shto("FOND_NDRYSHOI", f"{e_vjetra.get('fondi', 0):,}".replace(",", "."),
                     f"{e_re['fondi']:,}".replace(",", "."))
            if e_vjetra.get("mbyllja") != e_re["mbyllja"]:
                a, b = e_vjetra.get("mbyllja"), e_re["mbyllja"]
                lloji = "AFAT_SHTYRE"
                if a and b:
                    try:
                        lloji = "AFAT_SHTYRE" if date.fromisoformat(b) > date.fromisoformat(a) else "AFAT_PERPARA"
                    except ValueError:
                        pass
                shto(lloji, a or "—", b or "—")
            if (e_vjetra.get("cpv") or "") != e_re["cpv"]:
                shto("CPV_NDRYSHOI", (e_vjetra.get("cpv") or "")[:80], e_re["cpv"][:80])
            if (e_vjetra.get("obj") or "") != e_re["obj"]:
                shto("OBJEKT_NDRYSHOI", (e_vjetra.get("obj") or "")[:80], e_re["obj"][:80])
            if not e_vjetra.get("anulluar") and p.anulluar:
                shto("ANULLUAR", "aktive", p.arsyeja_anullimit[:120] or "anulluar")
            if not e_vjetra.get("pezulluar") and p.pezulluar:
                shto("PEZULLUAR", "aktive", "pezulluar")
            vj_fit = (e_vjetra.get("fituesi") or "").strip()
            if not vj_fit and p.ka_fitues:
                z = p.zbritja
                shto("FITUES_U_SHPALL", "—", p.fituesi,
                     f"{p.vlera_fituese:,.0f} L".replace(",", ".") + (f" · {z*100:.0f}% nën fondin" if z else ""))
            elif vj_fit and p.ka_fitues and vj_fit != p.fituesi:
                shto("FITUES_NDRYSHOI", vj_fit, p.fituesi)
            elif vj_fit and p.ka_fitues and e_vjetra.get("vlera") != e_re["vlera"]:
                shto("VLERE_NDRYSHOI", f"{e_vjetra.get('vlera', 0):,}".replace(",", "."),
                     f"{e_re['vlera']:,}".replace(",", "."))

        # vonese anormale: e mbyllur se fundmi (jo e braktisur), ende pa fitues,
        # dhe raportohet VETEM NJE HERE per procedure.
        dite = p.dite_pa_shpallur(sot)
        tashme_raportuar = bool((e_vjetra or {}).get("vonese_raportuar"))
        if (dite is not None and 21 <= dite <= 180 and not hera_pare and not tashme_raportuar):
            pritet = _mesatarja_e_shpalljes(foto, p.autoriteti, sot)
            if pritet is not None and dite > max(pritet * 2, pritet + 21):
                e_re["vonese_raportuar"] = True
                n = Ndryshim(referenca=p.referenca, lloji="VONESE_ANORMALE",
                             autoriteti=p.autoriteti, objekti=p.objekti, kategoria=p.kategoria,
                             me_pare=f"zakonisht ~{pritet:.0f} ditë", tani=f"{dite} ditë pa fitues",
                             shenim="mund të ketë ankesë në KPP ose rishpallje", besueshmeria="Medium")
                ndryshimet.append(n)

        ruajtura[p.referenca] = e_re

    log.info("Delta: %s ndryshime mbi %s procedura të ruajtura", len(ndryshimet), len(ruajtura))
    return ndryshimet


def si_json(ndryshimet: Iterable[Ndryshim]) -> list[dict]:
    return [asdict(n) for n in ndryshimet]
