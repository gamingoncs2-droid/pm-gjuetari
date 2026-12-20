#!/usr/bin/env python3
"""Inteligjenca e prokurimit — ekzekutuesi i mengjesit (07:17 Tirane).

    python inteligjenca.py            # ekzekutimi normal
    python inteligjenca.py --thate    # pa derguar ne Telegram, vetem printon
    python inteligjenca.py --tani     # kapercen kufirin "nje here ne dite"

Rrjedha: ingest -> kategori -> delta -> graf -> cmim/OAV -> BOM -> sourcing/marzh
         -> RFQ -> raport.
"""
from __future__ import annotations

import csv
import json
import logging
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.bom_parser import bom as bom_mod
from src.delta.tracker import Fotografi, krahaso, si_json
from src.entity_graph.graph import Grafi
from src.ingest import app_source
from src.ingest.kategorite import RENDI, kategoria
from src.no_limit.proxy import Vleresuesi, permbledhje as permbledhje_proxy
from src.pricing_oav.pricing import Modeli, llogarit_oferten
from src.report import executive as rap
from src.sourcing_margin import margin, rfq as rfq_mod

DIR = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(DIR, "config", "config_costs.json")
THR = os.path.join(DIR, "config", "thresholds.json")
DATA = os.path.join(DIR, "data")
FOTO = os.path.join(DATA, "delta_snapshot.json")
LEDGER = os.path.join(DIR, "config", "costs_ledger.csv")
RFQ_DOSJA = os.path.join(DATA, "rfq")
GJENDJA = os.path.join(DATA, "inteligjenca_state.json")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("inteligjenca")


def lexo_cfg() -> dict:
    """Bashkon config_costs.json me thresholds.json; pragjet e fundit fitojne."""
    cfg: dict = {}
    for rruga, emri in ((CFG, "config_costs.json"), (THR, "thresholds.json")):
        try:
            with open(rruga, encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception as e:
            log.error("%s s'u lexua (%s) — po vazhdoj me ç'kam.", emri, e)
    return cfg


def main() -> int:
    sot = date.today()
    thate = "--thate" in sys.argv
    tani = "--tani" in sys.argv
    os.makedirs(DATA, exist_ok=True)

    gj: dict = {}
    if os.path.exists(GJENDJA):
        try:
            with open(GJENDJA, encoding="utf-8") as f:
                gj = json.load(f)
        except Exception:
            gj = {}
    if gj.get("dita") == sot.isoformat() and not tani:
        log.info("Sot ka punuar njëherë. Përdor --tani për ta detyruar.")
        return 0

    cfg = lexo_cfg()
    margin.nis_ledger(LEDGER)

    # ---------------------------------------------------------------- ingest
    vitet = [sot.year, sot.year - 1, sot.year - 2]
    sipas_vitit = app_source.merr_vitet(vitet, DATA, sot=sot)
    te_gjitha = list(app_source.te_gjitha(sipas_vitit))
    if not te_gjitha:
        log.error("Asnjë e dhënë nga APP. Po ndalem pa prishur gjendjen.")
        rap.dergo_telegram(f"⚠️ {sot.strftime('%d.%m.%Y')} — eksporti i APP-së nuk u lexua dot. "
                           f"Raporti i sotëm mungon.")
        return 1

    for p in te_gjitha:
        p.kategoria = kategoria(p.objekti, p.cpv) or ""
    tonat = [p for p in te_gjitha if p.kategoria]
    te_hapura = [p for p in tonat if p.e_hapur(sot)]
    log.info("Procedura: %s gjithsej, %s në kategoritë tona, %s të hapura",
             len(te_gjitha), len(tonat), len(te_hapura))

    # ----------------------------------------------------------------- delta
    foto = Fotografi(FOTO)
    hera_pare = foto.e_zbrazet
    ndryshimet = krahaso(tonat, foto, sot)

    # ------------------------------------------------------------------ graf
    grafi = Grafi().ndert(tonat)

    # ------------------------------------------------------------ cmimi/OAV
    modeli = Modeli(tonat, sot, cfg)

    # -------------------------------------------- rikuperimi i fondeve bosh
    vleresuesi = Vleresuesi(tonat)
    vleresimet: dict[str, object] = {}
    for p in te_hapura:
        vleresimet[p.referenca] = vleresuesi.vlereso(p)

    # ---------------------------------------------------- BOM + sourcing/RFQ
    kuotat = margin.lexo_ledger(LEDGER)
    bomet: list = []
    sourcing_rreshta: list[str] = []
    afat_rreshta: list[str] = []
    tender_rreshta: list[str] = []

    te_hapura.sort(key=lambda p: (p.mbyllja or sot, -p.fondi))
    rendi = {k: i for i, k in enumerate(RENDI)}

    for p in te_hapura:
        dite = (p.mbyllja - sot).days if p.mbyllja else None
        vl = vleresimet[p.referenca]
        oferta = llogarit_oferten(p, modeli, cfg, fondi_override=vl.fondi,
                                  eshte_proxy=vl.eshte_proxy)
        b = bom_mod.nxirr(p)
        bomet.append(b)

        if dite is not None and 0 <= dite <= 7:
            afat_rreshta.append(rap.rresht_tenderi(p, oferta, grafi=None, dite=dite, vl=vl))

        if oferta is None:
            continue

        rez = margin.vendos(
            oferta.objektiv, cfg, kuotat=kuotat.get(p.referenca),
            ofertues=p.oferta_dorezuar or (grafi.perqendrimi(p.autoriteti).get("gara_mesatare")),
            rrezik_oav=oferta.rrezik_oav, sinjale_te_mbyllura=len(b.sinjale_te_mbyllura),
            dite_deri_mbyllja=dite)

        rruga = ""
        vlen = (p.kategoria in (RENDI[0], RENDI[1], RENDI[2])  # toner, printer, servis
                or p.fondi >= float(cfg.get("pragjet_e_vendimit", {}).get("fond_minimal_lek", 0)) * 5)
        if vlen and rez.vendimi != "LËRE" and dite is not None and dite >= 0:
            rruga = rfq_mod.ruaj(rfq_mod.ndert(p, b, rez.kufiri, sot), RFQ_DOSJA)
            sourcing_rreshta.append(rap.rresht_sourcing(p, rez, b, rruga, vl=vl))

    # te rinjte: vetem ato qe delta i shenoi si E_RE
    te_rinj_ref = {n.referenca for n in ndryshimet if n.lloji == "E_RE"}
    per_oferte = [p for p in te_hapura if p.referenca in te_rinj_ref]
    if hera_pare:
        per_oferte = sorted(te_hapura, key=lambda p: (rendi.get(p.kategoria, 99), -p.fondi))[:10]
    for p in per_oferte[:12]:
        dite = (p.mbyllja - sot).days if p.mbyllja else None
        vl = vleresimet[p.referenca]
        tender_rreshta.append(rap.rresht_tenderi(
            p, llogarit_oferten(p, modeli, cfg, fondi_override=vl.fondi, eshte_proxy=vl.eshte_proxy),
            grafi=grafi, dite=dite, vl=vl))

    # ------------------------------------------------------------- telemetri
    pa_fond = sum(1 for p in te_hapura if p.fondi <= 0)
    telemetri = {
        "vitet": {v: len(sipas_vitit.get(v, [])) for v in vitet},
        "te_fushave": len(tonat),
        "te_hapura": len(te_hapura),
        "pa_fond": pa_fond,
        "pa_fond_perqind": (pa_fond / len(te_hapura) * 100) if te_hapura else 0,
        "ne_pritje": sum(1 for p in tonat if p.ne_pritje(sot)),
        "bom": bom_mod.permbledhje(bomet),
        "kuota": sum(len(v) for v in kuotat.values()),
        "proxy": permbledhje_proxy([vleresimet[p.referenca] for p in te_hapura]),
        "spec": {k: sum(1 for b in bomet if b.klasa == k)
                 for k in ("OPEN_SPEC", "RESTRICTED_SPEC", "AMBIGUOUS_SPEC")},
        "mungesa": [
            "çmimet e ofertuesve të tjerë — s'ekzistojnë në eksportin e APP-së (21 kolona)",
            "specifikimet / DST — vetëm brenda bid.app.gov.al, kërkon llogari",
            "vendimet e KPP-së — kpp.gov.al nuk arrihet nga ky mjedis",
        ],
    }

    # ---------------------------------------------------------------- raporti
    r = rap.Raporti(dita=sot)
    te_renda = [n for n in ndryshimet if n.e_rende]
    te_tjera = [n for n in ndryshimet if not n.e_rende and n.lloji != "E_RE"]
    r.shto("🚨 DELTA, VONESA & KPP", [rap.rresht_delte(n) for n in te_renda[:8]])
    r.shto("🔁 NDRYSHIME TË TJERA", [rap.rresht_delte(n) for n in te_tjera[:6]])
    r.shto("🎯 TENDERA & OFERTA E REKOMANDUAR", tender_rreshta)
    r.shto("🛒 SOURCING & FITIMI", sourcing_rreshta[:8])
    r.shto("⏳ MBYLLEN BRENDA 7 DITËSH", afat_rreshta[:10])
    r.shto("📡 GJENDJA & MBULIMI I TË DHËNAVE", [rap.rresht_telemetrie(telemetri)])

    teksti = r.tekst()
    if thate:
        print(teksti)
    else:
        rap.dergo_telegram(teksti)

    # ------------------------------------------------------------------ ruaj
    foto.ruaj(sot)
    with open(os.path.join(DATA, "delta_i_sotem.json"), "w", encoding="utf-8") as f:
        json.dump(si_json(ndryshimet), f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, "tenderat_e_hapur.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Kategoria", "Mbyllet", "Ditë", "Autoriteti", "Objekti",
                    "Statusi i fondit", "Metoda", "Fondi (zyrtar ose proxy)",
                    "Futu me", "Konservator", "Agresiv", "Kufiri OAV", "Rrezik OAV",
                    "Max landed cost", "Vendimi", "Klasa e specifikimit",
                    "Besueshmëria", "Referenca"])
        for p in te_hapura:
            vl = vleresimet[p.referenca]
            b = bom_mod.nxirr(p)
            o = llogarit_oferten(p, modeli, cfg, fondi_override=vl.fondi, eshte_proxy=vl.eshte_proxy)
            if not o:
                w.writerow([p.kategoria, p.mbyllja or "", "", p.autoriteti, p.objekti,
                            vl.statusi, vl.metoda, 0, "", "", "", "", "nuk vlerësohet",
                            "", "NEEDS_COST_INPUT", b.klasa, vl.besueshmeria, p.referenca])
                continue
            rez = margin.vendos(o.objektiv, cfg, kuotat=kuotat.get(p.referenca),
                                rrezik_oav=o.rrezik_oav)
            w.writerow([p.kategoria, p.mbyllja or "",
                        (p.mbyllja - sot).days if p.mbyllja else "", p.autoriteti, p.objekti,
                        vl.statusi, vl.metoda, round(vl.fondi),
                        round(o.objektiv), round(o.konservator), round(o.agresiv),
                        round(o.kufiri_oav), o.rrezik_oav, round(rez.kufiri.max_landed_cost),
                        rez.vendimi, b.klasa, o.besueshmeria, p.referenca])
    gj["dita"] = sot.isoformat()
    with open(GJENDJA, "w", encoding="utf-8") as f:
        json.dump(gj, f, ensure_ascii=False)
    log.info("Mbaroi. Ndryshime: %s · të hapura: %s · RFQ: %s",
             len(ndryshimet), len(te_hapura), len(sourcing_rreshta))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
