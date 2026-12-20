"""Rikuperimi i tenderave pa Fondi_limit.

Rreth 30% e procedurave te hapura te APP-se nuk kane fare fond limit. Kjo eshte
mangesi e burimit, jo e botit — e matur: ne eksportin e 2026-es, nga procedurat e
hapura ~30% kane Fondi_limit bosh, ndersa te ato te mbyllura mungesa eshte ~0%.
Pra fondi vendoset me vone, ose thjeshte nuk publikohet ne eksport.

Rregulli i arte: kur fondi mungon, NUK llogaritet perqindje zbritjeje mbi te.
Zbritja do te ishte e pakuptimte. Ne vend te saj ndertojme nje fond te perafert
(proxy) dhe e shenojme qarte si te tille.

Zinxhiri, sipas rendit te besueshmerise:
  1. PROXY_INST_CPV   — mediana e fondeve te meparshme te TE NJEJTIT institucion
                        me TE NJEJTIN prefiks CPV. Me i besueshmi.
  2. PROXY_UNIT_BOM   — cmimi historik per njesi (fond/sasi) x sasia e nxjerre
                        nga objekti. Vlen vetem kur objekti permban sasine.
  3. PROXY_CAT_MEDIAN — mediana e kategorise, e kufizuar nga lloji i procedures
                        (nje "kerkese per propozim" eshte shume me e vogel se nje
                        procedure e hapur).
  4. COST_FLOOR_ONLY  — asnje baze historike: nuk jepet fond, jepet vetem
                        dyshemeja nga kostoja + marzhi minimal.

OAV nuk vleresohet dot mbi nje proxy. Kjo thuhet ne cdo rresht te raportit.
"""
from __future__ import annotations

import logging
import re
import statistics
from dataclasses import dataclass
from typing import Literal, Sequence

from src.entity_graph.graph import normalizo
from src.ingest.app_source import Procedura

log = logging.getLogger(__name__)

Statusi = Literal["ME_FOND", "NO_LIMIT_PROXY", "NO_LIMIT_COST_ONLY"]
Metoda = Literal["FAKT", "PROXY_INST_CPV", "PROXY_UNIT_BOM", "PROXY_CAT_MEDIAN", "COST_FLOOR_ONLY"]

SASIA_RX = re.compile(r"(\d[\d\.\s]{0,6})\s*(cop[eë]|pal[eë]|njësi|njesi|paketa|kuti|rul|rula|set)\b", re.I)


def cpv_prefiks(cpv: str, shifra: int = 5) -> str | None:
    m = re.search(r"\b(\d{8})\b", cpv or "")
    return m.group(1)[:shifra] if m else None


def sasia_nga_objekti(objekti: str) -> int | None:
    m = SASIA_RX.search(objekti or "")
    if not m:
        return None
    try:
        v = int(re.sub(r"[^\d]", "", m.group(1)))
    except ValueError:
        return None
    return v if 0 < v < 1_000_000 else None


@dataclass(slots=True)
class Vleresim:
    statusi: Statusi
    metoda: Metoda
    fondi: float                  # fondi zyrtar, ose proxy-ja
    eshte_proxy: bool
    besueshmeria: str             # High / Medium / Low
    baza: str                     # si u llogarit, me fjale
    n: int = 0                    # sa raste e mbeshtesin
    interval: tuple[float, float] | None = None   # P25–P75 i proxy-se

    @property
    def mund_te_vleresohet_oav(self) -> bool:
        return not self.eshte_proxy

    def etiketa(self) -> str:
        if not self.eshte_proxy:
            return "[FAKT]"
        return f"[{self.metoda} · {self.besueshmeria}]"


class Vleresuesi:
    """Mban bazat historike per te perafruar fondet qe mungojne."""

    def __init__(self, procedurat: Sequence[Procedura]) -> None:
        self._inst_cpv: dict[tuple[str, str], list[float]] = {}
        self._kat_lloj: dict[tuple[str, str], list[float]] = {}
        self._njesi: dict[str, list[float]] = {}
        n = 0
        for p in procedurat:
            baza = p.fondi if p.fondi > 0 else p.vlera_fituese
            if baza <= 0 or not p.kategoria:
                continue
            n += 1
            pre = cpv_prefiks(p.cpv)
            if pre:
                self._inst_cpv.setdefault((normalizo(p.autoriteti), pre), []).append(baza)
            self._kat_lloj.setdefault((p.kategoria, (p.lloji_procedures or "").strip().lower()), []).append(baza)
            s = sasia_nga_objekti(p.objekti)
            if s and s > 0:
                per_njesi = baza / s
                if 50 <= per_njesi <= 2_000_000:
                    self._njesi.setdefault(p.kategoria, []).append(per_njesi)
        log.info("Vlerësuesi: %s procedura me bazë; %s çifte inst+CPV, %s kategori me çmim njësie",
                 n, len(self._inst_cpv), len(self._njesi))

    @staticmethod
    def _p(v: Sequence[float], q: float) -> float:
        s = sorted(v)
        if not s:
            return 0.0
        i = min(int(q * (len(s) - 1) + 0.5), len(s) - 1)
        return s[i]

    def vlereso(self, p: Procedura, kosto_dyshemeje: float | None = None) -> Vleresim:
        if p.fondi > 0:
            return Vleresim(statusi="ME_FOND", metoda="FAKT", fondi=p.fondi, eshte_proxy=False,
                            besueshmeria="High", baza="Fondi_limit i publikuar nga autoriteti")

        # 1. i njejti institucion + i njejti CPV
        pre = cpv_prefiks(p.cpv)
        if pre:
            v = self._inst_cpv.get((normalizo(p.autoriteti), pre), [])
            if len(v) >= 3:
                return Vleresim(statusi="NO_LIMIT_PROXY", metoda="PROXY_INST_CPV",
                                fondi=statistics.median(v), eshte_proxy=True,
                                besueshmeria="High" if len(v) >= 6 else "Medium",
                                baza=f"mediana e {len(v)} prokurimeve të këtij institucioni me CPV {pre}",
                                n=len(v), interval=(self._p(v, 0.25), self._p(v, 0.75)))

        # 2. cmimi per njesi x sasia nga objekti
        s = sasia_nga_objekti(p.objekti)
        if s:
            v = self._njesi.get(p.kategoria, [])
            if len(v) >= 5:
                njesi = statistics.median(v)
                return Vleresim(statusi="NO_LIMIT_PROXY", metoda="PROXY_UNIT_BOM",
                                fondi=njesi * s, eshte_proxy=True, besueshmeria="Medium",
                                baza=f"{s} njësi × {njesi:,.0f} L/njësi (median e {len(v)} rasteve)".replace(",", "."),
                                n=len(v),
                                interval=(self._p(v, 0.25) * s, self._p(v, 0.75) * s))

        # 3. mediana e kategorise per te njejtin lloj procedure
        lloj = (p.lloji_procedures or "").strip().lower()
        v = self._kat_lloj.get((p.kategoria, lloj), [])
        if len(v) >= 5:
            return Vleresim(statusi="NO_LIMIT_PROXY", metoda="PROXY_CAT_MEDIAN",
                            fondi=statistics.median(v), eshte_proxy=True,
                            besueshmeria="Medium" if len(v) >= 20 else "Low",
                            baza=f"mediana e {len(v)} procedurave «{lloj or 'pa lloj'}» në këtë kategori",
                            n=len(v), interval=(self._p(v, 0.25), self._p(v, 0.75)))

        # 4. vetem dyshemeja nga kostoja
        if kosto_dyshemeje and kosto_dyshemeje > 0:
            return Vleresim(statusi="NO_LIMIT_COST_ONLY", metoda="COST_FLOOR_ONLY",
                            fondi=kosto_dyshemeje, eshte_proxy=True, besueshmeria="Low",
                            baza="asnjë bazë historike — vetëm dyshemeja nga kostoja + marzhi minimal")
        return Vleresim(statusi="NO_LIMIT_COST_ONLY", metoda="COST_FLOOR_ONLY", fondi=0.0,
                        eshte_proxy=True, besueshmeria="Low",
                        baza="as fond, as histori, as kosto — kërko sqarim zyrtar te autoriteti")


def permbledhje(vleresimet: Sequence[Vleresim]) -> dict[str, int]:
    nga_metoda: dict[str, int] = {}
    for v in vleresimet:
        nga_metoda[v.metoda] = nga_metoda.get(v.metoda, 0) + 1
    return nga_metoda
