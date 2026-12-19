"""Entity Graph: Institucion <-> Operator Ekonomik <-> Kategori.

KUFIZIM QE DUHET THENE QARTE: eksporti i APP-se jep vetem FITUESIN. Numrin e
ofertave e jep (sa u dorezuan, sa u kualifikuan), por JO se cilet ishin dhe me sa
ofertuan. Prandaj:

  • mund te llogarisim: fitoret, vleren e fituar, zbritjen e fituesit, perqendrimin
    e tregut te nje institucioni (HHI), dhe garen mesatare (sa ofertues per tender);
  • NUK mund te llogarisim: win_rate te vertete (pa emertimin e humbesve), as
    zbritjen mesatare te nje operatori qe NUK ka fituar.

win_rate i meposhtem eshte "pjesa e fitoreve ne kategori/institucion", jo
fitore/pjesemarrje. Eshte emertuar `pjesa_e_fitoreve` qe te mos ngaterrohet.
"""
from __future__ import annotations

import logging
import re
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Iterable, Sequence

from src.ingest.app_source import Procedura

log = logging.getLogger(__name__)


def normalizo(emri: str) -> str:
    t = re.sub(r"[\"'`]", "", (emri or "").strip().lower())
    t = re.sub(r"\b(shpk|sh\.p\.k|sha|sh\.a|ltd|llc|srl|&\s*co)\b\.?", "", t)
    t = re.sub(r"[^a-z0-9ëç ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


@dataclass(slots=True)
class Operator:
    emri: str
    nipt: str = ""
    fitore: int = 0
    vlera: float = 0.0
    zbritjet: list[float] = field(default_factory=list)
    kategorite: dict[str, int] = field(default_factory=dict)
    institucionet: dict[str, int] = field(default_factory=dict)
    e_fundit: date | None = None

    @property
    def zbritja_mesatare(self) -> float | None:
        return statistics.median(self.zbritjet) if self.zbritjet else None

    @property
    def vlera_mesatare(self) -> float:
        return self.vlera / self.fitore if self.fitore else 0.0


@dataclass(slots=True)
class Institucion:
    emri: str
    tendera: int = 0
    fond_total: float = 0.0
    fituesit: dict[str, int] = field(default_factory=dict)
    vlera_sipas_fituesit: dict[str, float] = field(default_factory=dict)
    ofertues: list[int] = field(default_factory=list)
    kategorite: dict[str, int] = field(default_factory=dict)

    @property
    def hhi(self) -> float | None:
        """Herfindahl-Hirschman mbi vlerat e fituara. 1.0 = nje firme merr gjithcka."""
        total = sum(self.vlera_sipas_fituesit.values())
        if total <= 0 or len(self.vlera_sipas_fituesit) == 0:
            return None
        return sum((v / total) ** 2 for v in self.vlera_sipas_fituesit.values())

    @property
    def dominuesi(self) -> tuple[str, float] | None:
        if not self.vlera_sipas_fituesit:
            return None
        total = sum(self.vlera_sipas_fituesit.values())
        emri, v = max(self.vlera_sipas_fituesit.items(), key=lambda x: x[1])
        return (emri, v / total) if total > 0 else None

    @property
    def gara_mesatare(self) -> float | None:
        o = [x for x in self.ofertues if x > 0]
        return statistics.median(o) if o else None


class Grafi:
    def __init__(self) -> None:
        self.operatoret: dict[str, Operator] = {}
        self.institucionet: dict[str, Institucion] = {}
        self.cift: dict[tuple[str, str], int] = defaultdict(int)  # (institucion, operator)

    def ndert(self, procedurat: Iterable[Procedura]) -> "Grafi":
        for p in procedurat:
            if not p.kategoria or not p.autoriteti:
                continue
            ik = normalizo(p.autoriteti)
            ins = self.institucionet.setdefault(ik, Institucion(emri=p.autoriteti.strip()))
            ins.tendera += 1
            ins.fond_total += p.fondi
            ins.kategorite[p.kategoria] = ins.kategorite.get(p.kategoria, 0) + 1
            if p.oferta_dorezuar:
                ins.ofertues.append(p.oferta_dorezuar)
            if not p.ka_fitues:
                continue
            ok = normalizo(p.fituesi)
            op = self.operatoret.setdefault(ok, Operator(emri=p.fituesi.strip(), nipt=p.nipt))
            op.fitore += 1
            op.vlera += p.vlera_fituese
            op.kategorite[p.kategoria] = op.kategorite.get(p.kategoria, 0) + 1
            op.institucionet[ins.emri] = op.institucionet.get(ins.emri, 0) + 1
            if p.publikimi and (op.e_fundit is None or p.publikimi > op.e_fundit):
                op.e_fundit = p.publikimi
            z = p.zbritja
            if z is not None:
                op.zbritjet.append(z)
            ins.fituesit[op.emri] = ins.fituesit.get(op.emri, 0) + 1
            ins.vlera_sipas_fituesit[op.emri] = ins.vlera_sipas_fituesit.get(op.emri, 0.0) + p.vlera_fituese
            self.cift[(ins.emri, op.emri)] += 1
        log.info("Grafi: %s operatorë, %s institucione", len(self.operatoret), len(self.institucionet))
        return self

    # ---- pyetje ------------------------------------------------------------
    def kunder_kujt(self, autoriteti: str, kategoria: str | None = None, n: int = 5) -> list[tuple[str, int, float | None]]:
        """Kush ka fituar me shume te ky institucion: (emri, fitore, zbritja mesatare)."""
        ins = self.institucionet.get(normalizo(autoriteti))
        if not ins:
            return []
        dalja = []
        for emri, fitore in sorted(ins.fituesit.items(), key=lambda x: -x[1])[: n * 3]:
            op = self.operatoret.get(normalizo(emri))
            if kategoria and op and kategoria not in op.kategorite:
                continue
            dalja.append((emri, fitore, op.zbritja_mesatare if op else None))
            if len(dalja) >= n:
                break
        return dalja

    def me_te_medhenjte(self, kategoria: str | None = None, n: int = 10) -> list[Operator]:
        ops = list(self.operatoret.values())
        if kategoria:
            ops = [o for o in ops if kategoria in o.kategorite]
        return sorted(ops, key=lambda o: -o.vlera)[:n]

    def perqendrimi(self, autoriteti: str) -> dict[str, object]:
        ins = self.institucionet.get(normalizo(autoriteti))
        if not ins:
            return {}
        dom = ins.dominuesi
        return {
            "tendera": ins.tendera,
            "hhi": ins.hhi,
            "dominuesi": dom[0] if dom else None,
            "pjesa_e_dominuesit": dom[1] if dom else None,
            "gara_mesatare": ins.gara_mesatare,
            "besueshmeria": "High" if ins.tendera >= 5 else "Low",
        }
