"""Modelimi i cmimit te ofertes dhe rreziku OAV (ofertë anomalisht e ulët).

Metoda:
  • Statistika rezistente ndaj vlerave ekstreme: P10, P25, P50, P75, P90, IQR —
    jo mesatare aritmetike, sepse nje tender i vetem me 95% zbritje e prish ate.
  • Peshim recency: nje tender i vjeter peshon me pak. Gjysme-jeta vjen nga
    config_costs.json (parazgjedhje 365 dite).
  • Peshim i diferencuar: historia e VETE institucionit peshon 2x kundrejt
    medianes se kategorise, kur ka te pakten 3 raste.
  • OAV: oferta nen percentilin P10 te zbritjeve historike shenohet si rrezik.

Kufizimi ligjor qe duhet thene: kjo eshte INFERENCE statistikore. Ligji i
prokurimit publik i jep autoritetit te drejten te kerkoje shpjegim per nje oferte
qe duket anomalisht e ulet; nuk ekziston nje formule publike e fiksuar qe ta
percaktoje pragun per cdo rast. Prandaj pragu ketu eshte perafrues, jo ligjor.
"""
from __future__ import annotations

import logging
import math
import statistics
from dataclasses import dataclass
from datetime import date
from typing import Sequence

from src.entity_graph.graph import Grafi, normalizo
from src.ingest.app_source import Procedura

log = logging.getLogger(__name__)


@dataclass(slots=True)
class Shperndarje:
    """Shperndarja e zbritjeve (1 - vlera/fondi) per nje grup tenderash."""
    n: int
    p10: float
    p25: float
    p50: float
    p75: float
    p90: float

    @property
    def iqr(self) -> float:
        return self.p75 - self.p25

    @property
    def besueshmeria(self) -> str:
        return "High" if self.n >= 20 else ("Medium" if self.n >= 5 else "Low")


def _percentil(te_renditura: Sequence[float], q: float) -> float:
    if not te_renditura:
        return 0.0
    if len(te_renditura) == 1:
        return te_renditura[0]
    pos = q * (len(te_renditura) - 1)
    i = int(math.floor(pos))
    frac = pos - i
    if i + 1 >= len(te_renditura):
        return te_renditura[-1]
    return te_renditura[i] * (1 - frac) + te_renditura[i + 1] * frac


def shperndarja(zbritjet: Sequence[float]) -> Shperndarje | None:
    v = sorted(x for x in zbritjet if 0.0 <= x <= 0.95)
    if not v:
        return None
    return Shperndarje(n=len(v), p10=_percentil(v, 0.10), p25=_percentil(v, 0.25),
                       p50=_percentil(v, 0.50), p75=_percentil(v, 0.75), p90=_percentil(v, 0.90))


def _pesha_kohore(d: date | None, sot: date, gjysme_jeta: float) -> float:
    if not d or gjysme_jeta <= 0:
        return 1.0
    dite = max((sot - d).days, 0)
    return 0.5 ** (dite / gjysme_jeta)


def _mesatare_e_peshuar(cifte: Sequence[tuple[float, float]]) -> float | None:
    s = sum(w for _, w in cifte)
    return sum(v * w for v, w in cifte) / s if s > 0 else None


class Modeli:
    """Mban shperndarjet sipas kategorise dhe sipas (institucion, kategori)."""

    def __init__(self, procedurat: Sequence[Procedura], sot: date, cfg: dict) -> None:
        self.sot = sot
        self.gjysme_jeta = float(cfg.get("recency", {}).get("gjysme_jeta_dite", 365))
        self.pragu_oav = float(cfg.get("oav", {}).get("pragu_i_dyshimit", 0.10))
        self._kat: dict[str, list[tuple[float, float, date | None]]] = {}
        self._aut: dict[tuple[str, str], list[tuple[float, float, date | None]]] = {}
        for p in procedurat:
            z = p.zbritja
            if z is None or not p.kategoria or not p.ka_fitues:
                continue
            w = _pesha_kohore(p.publikimi, sot, self.gjysme_jeta)
            self._kat.setdefault(p.kategoria, []).append((z, w, p.publikimi))
            self._aut.setdefault((normalizo(p.autoriteti), p.kategoria), []).append((z, w, p.publikimi))
        log.info("Modeli i cmimit: %s kategori, %s cifte institucion-kategori",
                 len(self._kat), len(self._aut))

    def shperndarja_kategorise(self, kategoria: str) -> Shperndarje | None:
        return shperndarja([z for z, _, _ in self._kat.get(kategoria, [])])

    def shperndarja_institucionit(self, autoriteti: str, kategoria: str) -> Shperndarje | None:
        return shperndarja([z for z, _, _ in self._aut.get((normalizo(autoriteti), kategoria), [])])

    def zbritja_e_pritshme(self, autoriteti: str, kategoria: str) -> tuple[float, str, str]:
        """Kthen (zbritja, si u llogarit, besueshmeria)."""
        kat = self._kat.get(kategoria, [])
        aut = self._aut.get((normalizo(autoriteti), kategoria), [])
        z_kat = _mesatare_e_peshuar([(z, w) for z, w, _ in kat])
        z_aut = _mesatare_e_peshuar([(z, w) for z, w, _ in aut])
        if z_aut is not None and len(aut) >= 3:
            z = (z_kat * 1 + z_aut * 2) / 3 if z_kat is not None else z_aut
            return z, f"historia e institucionit ({len(aut)} tendera, peshë 2x) + kategoria ({len(kat)})", "High"
        if z_aut is not None and len(aut) >= 1:
            z = (z_kat * 2 + z_aut * 1) / 3 if z_kat is not None else z_aut
            return z, f"kategoria ({len(kat)}) + pak histori institucioni ({len(aut)})", "Medium"
        if z_kat is not None and len(kat) >= 5:
            return z_kat, f"vetëm kategoria ({len(kat)} tendera)", "Medium"
        return 0.30, "pa të dhëna të mjaftueshme — parazgjedhje 30%", "Low"


@dataclass(slots=True)
class Oferta:
    fondi: float
    zbritja_e_pritshme: float
    konservator: float
    objektiv: float
    agresiv: float
    kufiri_oav: float
    rrezik_oav: str
    metoda: str
    besueshmeria: str
    shp_kat: Shperndarje | None
    shp_aut: Shperndarje | None

    def si_tekst(self) -> str:
        lek = lambda v: f"{v:,.0f} L".replace(",", ".")
        return (f"objektiv {lek(self.objektiv)} · korridor {lek(self.konservator)}–{lek(self.agresiv)}"
                f" · nën {lek(self.kufiri_oav)} rrezik OAV")


def llogarit_oferten(p: Procedura, modeli: Modeli, cfg: dict,
                     fondi_override: float | None = None,
                     eshte_proxy: bool = False) -> Oferta | None:
    """fondi_override lejon llogaritjen mbi nje fond proxy, kur ai zyrtar mungon."""
    fondi = fondi_override if (fondi_override and fondi_override > 0) else p.fondi
    if fondi <= 0:
        return None
    z, metoda, bes = modeli.zbritja_e_pritshme(p.autoriteti, p.kategoria)
    if eshte_proxy:
        bes = "Low"
        metoda += " · mbi fond PROXY, jo zyrtar"
    sk = modeli.shperndarja_kategorise(p.kategoria)
    sa = modeli.shperndarja_institucionit(p.autoriteti, p.kategoria)
    baza = sa if (sa and sa.n >= 3) else sk

    shtese = 0.02  # sa poshte historikut ofrojme, qe te kalojme te parin
    konservator = fondi * (1 - z)
    objektiv = fondi * (1 - z - shtese)
    agresiv = fondi * (1 - (baza.p75 if baza else z + 0.05))

    # kufiri OAV: zbritja ne percentilin P90 te historikut (ose P10 i cmimit)
    zbritje_oav = baza.p90 if baza else z + 0.15
    kufiri = fondi * (1 - zbritje_oav)

    # Renditja duhet te jete gjithmone: konservator >= objektiv >= agresiv >= kufiri
    kufiri = min(kufiri, konservator)
    agresiv = min(max(agresiv, kufiri), objektiv)
    objektiv = min(objektiv, konservator)

    if eshte_proxy:
        rrezik = "NUK VLERËSOHET — fondi zyrtar mungon"
    elif agresiv <= kufiri * 1.001:
        rrezik = "I LARTË — oferta agresive prek kufirin P90 historik"
    elif objektiv < kufiri * 1.05:
        rrezik = "I MESËM — afër kufirit"
    else:
        rrezik = "I ULËT"

    return Oferta(fondi=fondi, zbritja_e_pritshme=z, konservator=konservator,
                  objektiv=objektiv, agresiv=agresiv, kufiri_oav=kufiri,
                  rrezik_oav=rrezik, metoda=metoda, besueshmeria=bes, shp_kat=sk, shp_aut=sa)
