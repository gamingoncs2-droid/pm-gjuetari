"""Sourcing & Margin Discovery Engine.

Problemi qe zgjidh: NUK kemi ende cmime te verifikuara furnizimi. Prandaj sistemi
nuk shpik marzhe. Ai punon mbrapsht:

    oferta e sugjeruar  ->  sa kosto TOTALE lejohet qe te mbetet marzhi i synuar
                        ->  sa mund te paguaj MAKSIMUM te furnitori, per cdo kanal
                            (duke zbritur transportin, doganen, TVSH-ne, garancite, SLA-ne)

Dalja eshte `max_landed_cost` dhe `max_buy_price` per kanal. Keto i dergohen
furnitorit si kufi: "me kete cmim ose me poshte, hyjme".

Vendimi:
  • NEEDS_COST_INPUT — s'ka ende kosto; jep max_buy_price dhe RFQ-ne
  • FUTU             — ka kosto te verifikuar dhe marzhi kalon pragun e mire
  • KONTROLLO KOSTON — marzhi mes pragut minimal dhe atij te mire, ose ka rreziqe
  • LERE             — marzhi nen pragun minimal, ose kosto mbi max_landed_cost

Kostot e futura nga perdoruesi ruhen te data/costs_ledger.csv dhe lexohen
automatikisht ne ekzekutimin e radhes.
"""
from __future__ import annotations

import csv
import io
import logging
import os
from dataclasses import dataclass, field
from typing import Literal

log = logging.getLogger(__name__)

Vendim = Literal["FUTU", "KONTROLLO KOSTON", "LËRE", "NEEDS_COST_INPUT", "AUTO_SKIP"]

LEDGER_KOKA = ("referenca", "artikulli", "kodi", "sasia", "kanali", "cmimi_njesi",
               "valuta", "furnitori", "data", "burimi", "shenim")


# ======================================================================= ledger
@dataclass(slots=True)
class Kuote:
    referenca: str
    artikulli: str
    kodi: str
    sasia: float
    kanali: str
    cmimi_njesi: float
    valuta: str
    furnitori: str
    burimi: str = "VERIFIED"     # VERIFIED | UNVERIFIED_ESTIMATE
    shenim: str = ""

    def ne_lek(self, cfg: dict) -> float:
        v = cfg.get("valuta", {})
        kurs = 1.0 if self.valuta.lower() == "lek" else float(v.get(f"lek_per_{self.valuta.lower()}", 1.0))
        return self.cmimi_njesi * self.sasia * kurs


def lexo_ledger(rruga: str) -> dict[str, list[Kuote]]:
    """referenca -> kuotat e futura nga perdoruesi. Mungesa e skedarit s'eshte gabim."""
    out: dict[str, list[Kuote]] = {}
    if not os.path.exists(rruga):
        return out
    try:
        with open(rruga, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f, delimiter=";"):
                try:
                    k = Kuote(
                        referenca=(r.get("referenca") or "").strip(),
                        artikulli=(r.get("artikulli") or "").strip(),
                        kodi=(r.get("kodi") or "").strip(),
                        sasia=float(str(r.get("sasia") or 1).replace(",", ".") or 1),
                        kanali=(r.get("kanali") or "").strip(),
                        cmimi_njesi=float(str(r.get("cmimi_njesi") or 0).replace(",", ".") or 0),
                        valuta=(r.get("valuta") or "lek").strip(),
                        furnitori=(r.get("furnitori") or "").strip(),
                        burimi=(r.get("burimi") or "VERIFIED").strip().upper(),
                        shenim=(r.get("shenim") or "").strip(),
                    )
                except (TypeError, ValueError):
                    continue
                if k.referenca and k.cmimi_njesi > 0:
                    out.setdefault(k.referenca, []).append(k)
    except Exception as e:
        log.warning("costs_ledger s'u lexua (%s); po vazhdoj pa kosto.", e)
    return out


def nis_ledger(rruga: str) -> None:
    """Krijon skedarin bosh me kokat, qe perdoruesi te dije ku t'i shkruaje cmimet."""
    if os.path.exists(rruga):
        return
    os.makedirs(os.path.dirname(rruga) or ".", exist_ok=True)
    with open(rruga, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(LEDGER_KOKA)
        w.writerow(["REF-00000-00-00-2026", "shembull: Toner Xerox 3020", "106R02773", "50",
                    "import_kine", "0.00", "usd", "FURNITORI", "2026-01-01", "VERIFIED",
                    "fshije kete rresht pasi te fusesh te tuat"])


# ================================================================ landed cost
@dataclass(slots=True)
class Kanali:
    id: str
    emri: str
    transport: float
    dogane: float
    dite: int

    @classmethod
    def nga_cfg(cls, kid: str, k: dict) -> "Kanali":
        return cls(id=kid, emri=k.get("emri", kid),
                   transport=float(k.get("transport_perqind", 0.0)),
                   dogane=float(k.get("dogane_perqind", 0.0)),
                   dite=int(k.get("kohe_dorezimi_dite", 0)))


def kanalet(cfg: dict) -> list[Kanali]:
    return [Kanali.nga_cfg(kid, k) for kid, k in cfg.get("kanalet_e_furnizimit", {}).items()]


def _kosto_e_parase(oferta: float, cfg: dict) -> float:
    f = cfg.get("kosto_financiare", {})
    bllokuar = oferta * (float(f.get("garanci_oferte_perqind", 0.02))
                         + float(f.get("garanci_kontrate_perqind", 0.10)))
    return bllokuar * float(f.get("kosto_vjetore_e_parase", 0.12)) * (
        float(f.get("dite_deri_ne_pagese", 60)) / 365.0)


def _kosto_operative(oferta: float, cfg: dict) -> float:
    o = cfg.get("kosto_operative", {})
    fikse = (float(o.get("transport_brenda_vendit_lek", 0))
             + float(o.get("ore_pune_per_dorezim", 0)) * float(o.get("cmimi_ores_lek", 0)))
    return fikse + oferta * float(o.get("sla_perqind_e_kontrates", 0.0))


@dataclass(slots=True)
class Kufiri:
    """Sa mund te paguash maksimum, qe te mbetet marzhi i synuar."""
    oferta: float
    marzh_target: float
    max_landed_cost: float
    max_buy_price: dict[str, float] = field(default_factory=dict)   # kanali -> lek
    kosto_fikse: float = 0.0

    def si_tekst(self) -> str:
        lek = lambda v: f"{v:,.0f} L".replace(",", ".")
        pjeset = " · ".join(f"{k} ≤ {lek(v)}" for k, v in self.max_buy_price.items())
        return f"max landed {lek(self.max_landed_cost)} → {pjeset}"


def kufiri_i_blerjes(oferta: float, cfg: dict, marzh_target: float | None = None,
                     kanale_lejuara: tuple[str, ...] | None = None) -> Kufiri:
    """Punon mbrapsht nga oferta te cmimi maksimal i blerjes, per cdo kanal."""
    if marzh_target is None:
        marzh_target = float(cfg.get("pragjet_e_vendimit", {}).get("marzh_neto_i_mire", 0.25))
    fikse = _kosto_e_parase(oferta, cfg) + _kosto_operative(oferta, cfg)
    max_landed = oferta * (1 - marzh_target) - fikse
    k = Kufiri(oferta=oferta, marzh_target=marzh_target,
               max_landed_cost=max(max_landed, 0.0), kosto_fikse=fikse)
    tvsh = 0.0 if cfg.get("tvsh_rimbursohet", True) else float(cfg.get("tvsh", 0.20))
    for kan in kanalet(cfg):
        if kanale_lejuara is not None and kan.id not in kanale_lejuara:
            continue
        # landed = blerje * (1+transport) * (1+dogane) * (1+tvsh)
        shumezuesi = (1 + kan.transport) * (1 + kan.dogane) * (1 + tvsh)
        k.max_buy_price[kan.id] = max(k.max_landed_cost / shumezuesi, 0.0) if shumezuesi else 0.0
    return k


@dataclass(slots=True)
class Kosto:
    blerja: float
    transporti: float
    dogana: float
    tvsh: float
    financiare: float
    operative: float
    kanali: str
    burimi: str

    @property
    def landed(self) -> float:
        return self.blerja + self.transporti + self.dogana + self.tvsh

    @property
    def totali(self) -> float:
        return self.landed + self.financiare + self.operative


def kosto_nga_kuotat(kuotat: list[Kuote], oferta: float, cfg: dict) -> Kosto | None:
    if not kuotat:
        return None
    kid = kuotat[0].kanali or next(iter(cfg.get("kanalet_e_furnizimit", {})), "")
    kan = next((k for k in kanalet(cfg) if k.id == kid), None)
    if kan is None:
        return None
    blerja = sum(k.ne_lek(cfg) for k in kuotat)
    transport = blerja * kan.transport
    dogana = (blerja + transport) * kan.dogane
    tvsh_n = 0.0 if cfg.get("tvsh_rimbursohet", True) else (blerja + transport + dogana) * float(cfg.get("tvsh", 0.20))
    burimi = "VERIFIED" if all(k.burimi == "VERIFIED" for k in kuotat) else "UNVERIFIED_ESTIMATE"
    return Kosto(blerja=blerja, transporti=transport, dogana=dogana, tvsh=tvsh_n,
                 financiare=_kosto_e_parase(oferta, cfg), operative=_kosto_operative(oferta, cfg),
                 kanali=kan.emri, burimi=burimi)


# ===================================================================== vendimi
@dataclass(slots=True)
class Rezultat:
    vendimi: Vendim
    oferta: float
    kufiri: Kufiri
    kosto: Kosto | None
    fitimi: float | None
    marzhi: float | None
    arsyet: list[str]
    besueshmeria: str
    flamuj: list[str] = field(default_factory=list)

    @property
    def markup(self) -> float | None:
        """Sa shtohet mbi koston. Ndryshe nga marzhi, qe matet mbi oferten."""
        if self.kosto is None or self.kosto.totali <= 0 or self.fitimi is None:
            return None
        return self.fitimi / self.kosto.totali

    def si_tekst(self) -> str:
        lek = lambda v: f"{v:,.0f} L".replace(",", ".")
        if self.kosto is None or self.marzhi is None:
            return f"{self.vendimi} · {self.kufiri.si_tekst()}"
        return (f"{self.vendimi} · fitim {lek(self.fitimi or 0)} ({self.marzhi*100:.0f}%)"
                f" · kosto {lek(self.kosto.totali)} [{self.kosto.burimi}]")


def vendos(oferta: float, cfg: dict, kuotat: list[Kuote] | None = None,
           ofertues: int | None = None, rrezik_oav: str = "",
           sinjale_te_mbyllura: int = 0, dite_deri_mbyllja: int | None = None,
           kanale_lejuara: tuple[str, ...] | None = None,
           arsyet_e_kanaleve: list[str] | None = None,
           porta=None) -> Rezultat:
    p = cfg.get("pragjet_e_vendimit", {})
    minimal = float(p.get("marzh_neto_minimal", 0.15))
    i_mire = float(p.get("marzh_neto_i_mire", 0.25))
    fond_min = float(p.get("fond_minimal_lek", 0))
    ofertues_max = int(p.get("ofertues_maksimal", 99))

    kufiri = kufiri_i_blerjes(oferta, cfg, marzh_target=i_mire, kanale_lejuara=kanale_lejuara)
    kosto = kosto_nga_kuotat(kuotat or [], oferta, cfg)
    arsyet: list[str] = list(arsyet_e_kanaleve or [])
    flamuj: list[str] = list(getattr(porta, "flamuj", []) or [])

    # Porta e hard-gate-eve vendos para cdo llogarie marzhi
    if porta is not None and not porta.kalon:
        return Rezultat(vendimi="AUTO_SKIP", oferta=oferta, kufiri=kufiri, kosto=None,
                        fitimi=None, marzhi=None,
                        arsyet=list(porta.arsyet) + arsyet, besueshmeria="High", flamuj=flamuj)

    if oferta < fond_min:
        arsyet.append(f"vlerë nën {fond_min:,.0f} L — kostoja e dosjes e ha fitimin".replace(",", "."))
    if ofertues and ofertues > ofertues_max:
        arsyet.append(f"~{ofertues} ofertues historikisht — garë e rëndë")
    if rrezik_oav.startswith("I LARTË"):
        arsyet.append("rrezik OAV — duhet justifikim çmimi")
    if sinjale_te_mbyllura:
        arsyet.append(f"{sinjale_te_mbyllura} sinjale specifikimi të mbyllur")

    if kosto is None:
        arsyet.insert(0, "nuk ka ende çmim furnitori")
        if dite_deri_mbyllja is not None:
            me_shpejt = [k for k in kanalet(cfg)
                         if k.dite <= dite_deri_mbyllja
                         and (kanale_lejuara is None or k.id in kanale_lejuara)]
            if not me_shpejt:
                arsyet.append(f"asnjë kanal s'e arrin afatin ({dite_deri_mbyllja} ditë)")
            else:
                arsyet.append("kanale brenda afatit: " + ", ".join(k.emri for k in me_shpejt))
        return Rezultat(vendimi="NEEDS_COST_INPUT", oferta=oferta, kufiri=kufiri, kosto=None,
                        fitimi=None, marzhi=None, arsyet=arsyet, besueshmeria="Low",
                        flamuj=flamuj)

    fitimi = oferta - kosto.totali
    marzhi = fitimi / oferta if oferta > 0 else -1.0

    if marzhi < minimal:
        vendimi: Vendim = "LËRE"
        arsyet.insert(0, f"marzh {marzhi*100:.0f}% nën pragun {minimal*100:.0f}%")
    elif marzhi < i_mire or kosto.burimi != "VERIFIED" or arsyet:
        vendimi = "KONTROLLO KOSTON"
        arsyet.insert(0, f"marzh {marzhi*100:.0f}%")
    else:
        vendimi = "FUTU"
        arsyet.insert(0, f"marzh {marzhi*100:.0f}% mbi pragun e mirë")

    if kosto.landed > kufiri.max_landed_cost and vendimi == "FUTU":
        vendimi = "KONTROLLO KOSTON"
        arsyet.append("landed mbi kufirin e synuar")

    return Rezultat(vendimi=vendimi, oferta=oferta, kufiri=kufiri, kosto=kosto,
                    fitimi=fitimi, marzhi=marzhi, arsyet=arsyet,
                    besueshmeria="High" if kosto.burimi == "VERIFIED" else "Low",
                    flamuj=flamuj)
