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
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import specifikimet as spec_mod  # noqa: E402  (dokumentet publike të tenderit)
import tregu as tregu_mod  # noqa: E402

from src.bom_parser import bom as bom_mod
from src.classify import rules as rregullat
from src.delta.tracker import Fotografi, krahaso, si_json
from src.entity_graph.graph import Grafi
from src.forensics import perjashtimet as perj_mod
from src.ingest import app_source
from src.ingest.kategorite import RENDI, kategoria
from src.no_limit.proxy import Vleresuesi, permbledhje as permbledhje_proxy
from src.pricing_oav.pricing import Modeli, llogarit_oferten
from src.report import executive as rap
from src.sourcing_margin import margin, rfq as rfq_mod

DIR = os.path.dirname(os.path.abspath(__file__))
# config_costs.json, thresholds.json, costs_ledger.csv dhe profili.json NUK rrine
# ne depo (eshte publike). Rrine te GitHub Secrets dhe fshehtesirat.py i shkruan
# ne disk ne fillim te punes. Lokalisht lexohen drejt nga disku, si gjithmone.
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
    # Raporti i plote nje here ne dite; gjate dites vetem kontrolle te shpejta
    # qe dergojne VETEM kur ka dicka te re ose urgjente.
    i_plote = (gj.get("raporti_i_plote") != sot.isoformat()) or ("--plot" in sys.argv)
    if "--shpejt" in sys.argv:
        i_plote = False
    log.info("Nisje %s", "e plotë" if i_plote else "e shpejtë (vetëm të rejat dhe urgjencat)")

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

    mbishkrime = 0
    for p in te_gjitha:
        baze = kategoria(p.objekti, p.cpv) or ""
        e_re_kat, arsyeja = rregullat.mbishkruaj(p.objekti, baze or None)
        p.kategoria = e_re_kat or ""
        if arsyeja and p.kategoria != baze:
            mbishkrime += 1
    log.info("Mbishkrime kategorie nga objekti: %s", mbishkrime)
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

    # ------------------------------------- operatoret e perjashtuar (APP/OCR)
    try:
        perjashtimet = perj_mod.mblidh(os.path.join(DATA, "vendime"),
                                       nga_viti=sot.year - 2,
                                       maksimumi=5 if i_plote else 0)
        te_perjashtuar = perj_mod.lidh_me_fituesit(perjashtimet, te_gjitha)
    except Exception as e:
        log.warning("Përjashtimet nuk u lexuan: %s", e)
        perjashtimet, te_perjashtuar = [], {}

    # ------------------------------------------------------------ cmimi/OAV
    modeli = Modeli(tonat, sot, cfg)

    # -------------------------------------------- rikuperimi i fondeve bosh
    vleresuesi = Vleresuesi(tonat)
    vleresimet: dict[str, object] = {}
    for p in te_hapura:
        vleresimet[p.referenca] = vleresuesi.vlereso(p)

    # ------------------------------------------- BOM, sourcing, RFQ, grupimi
    kuotat = margin.lexo_ledger(LEDGER)
    bomet: list = []
    sot_vepro: list[str] = []        # mbyllen brenda 3 ditesh
    sot_vepro_me_dite: list[tuple[str, int | None, str]] = []
    ia_vlen: list[str] = []          # ka kosto dhe del fitim
    te_rinj: list[str] = []          # shfaqen per here te pare
    prit_cmimin: list[str] = []      # pa kosto ende
    lene_menjane: list[str] = []     # AUTO_SKIP, me arsye

    te_hapura.sort(key=lambda p: (p.mbyllja or sot, -p.fondi))
    te_rinj_ref = {n.referenca for n in ndryshimet if n.lloji == "E_RE"}
    rendi = {k: i for i, k in enumerate(RENDI)}

    # një seancë e vetme drejt app.gov.al për gjithë raportin
    seanca_app = tregu_mod.seanca()
    spec_db = spec_mod.baza()

    for p in te_hapura:
        dite = (p.mbyllja - sot).days if p.mbyllja else None
        vl = vleresimet[p.referenca]
        b = bom_mod.nxirr(p)
        bomet.append(b)
        oferta = llogarit_oferten(p, modeli, cfg, fondi_override=vl.fondi,
                                  eshte_proxy=vl.eshte_proxy)
        if oferta is None:
            continue

        porta = rregullat.kontrollo(p, p.kategoria, vl.fondi, vl.eshte_proxy, dite, cfg, grafi)
        kanale, arsyet_kanal = rregullat.kanalet_e_lejuara(
            p.kategoria, dite, spec_e_mbyllur=(b.klasa == "RESTRICTED_SPEC"))
        rez = margin.vendos(
            oferta.objektiv, cfg, kuotat=kuotat.get(p.referenca),
            ofertues=p.oferta_dorezuar or grafi.perqendrimi(p.autoriteti).get("gara_mesatare"),
            rrezik_oav=oferta.rrezik_oav, sinjale_te_mbyllura=len(b.sinjale_te_mbyllura),
            dite_deri_mbyllja=dite, kanale_lejuara=kanale,
            arsyet_e_kanaleve=arsyet_kanal, porta=porta)

        artikujt_e_tenderit, kriteret_e_tenderit, bllokuese = [], [], 0
        artikujt_per_furnitorin = []
        if dite is not None and -3 <= dite <= 30:
            try:
                zerat, kriteret_e_tenderit, bllokuese = spec_mod.per_referencen(
                    seanca_app, p.referenca, db=spec_db)
                artikujt_e_tenderit, pa_kod = spec_mod.rreshtat_e_tenderit(zerat)
                # versioni për furnitorin: pa koston tonë dhe pa çmimin e tregut
                artikujt_per_furnitorin, _ = spec_mod.rreshtat_e_tenderit(
                    zerat, n=30, per_furnitorin=True)
                if pa_kod:
                    print(f"   makina pa kod: {', '.join(pa_kod)}")
            except Exception as e:
                print(f"   artikujt e {p.referenca}: {e}")

        # RFQ vetem per ato qe kalojne portat dhe kane kuptim per ne
        rruga = ""
        vlen = (p.kategoria in (RENDI[0], RENDI[1], RENDI[2])
                or p.fondi >= float(cfg.get("pragjet_e_vendimit", {}).get("fond_minimal_lek", 0)) * 5)
        if vlen and rez.vendimi not in ("LËRE", "AUTO_SKIP") and dite is not None and dite >= 0:
            rruga = rfq_mod.ruaj(
                rfq_mod.ndert(p, b, rez.kufiri, sot, kanale_lejuara=kanale,
                              artikujt=artikujt_per_furnitorin,
                              kriteret=kriteret_e_tenderit), RFQ_DOSJA)

        # çfarë kërkohet vërtet — nga dokumentet publike të tenderit
        teksti_bllokut = rap.bllok_tenderi(p, oferta, rezultat=rez, vl=vl, bom=b,
                                           dite=dite, grafi=grafi, rfq=rruga,
                                           te_perjashtuar=te_perjashtuar,
                                           artikujt=artikujt_e_tenderit,
                                           kriteret=kriteret_e_tenderit,
                                           bllokuese=bllokuese)

        # nje tender shkon ne NJE grup te vetem, sipas asaj qe duhet bere
        if rez.vendimi == "AUTO_SKIP":
            lene_menjane.append(rap.bllok_skip(p, rez, dite))
        elif dite is not None and 0 <= dite <= 3:
            sot_vepro.append(teksti_bllokut)
            sot_vepro_me_dite.append((teksti_bllokut, dite, p.referenca))
        elif rez.vendimi in ("FUTU", "KONTROLLO KOSTON"):
            ia_vlen.append(teksti_bllokut)
        elif p.referenca in te_rinj_ref:
            te_rinj.append(teksti_bllokut)
        elif rez.vendimi == "NEEDS_COST_INPUT":
            prit_cmimin.append((p.fondi, teksti_bllokut))

    prit_cmimin = [t for _, t in sorted(prit_cmimin, key=lambda x: -x[0])]

    # ------------------------------------------------------------- telemetri
    pa_fond = sum(1 for p in te_hapura if p.fondi <= 0)
    telemetri = {
        "vitet": {v: len(sipas_vitit.get(v, [])) for v in vitet},
        "te_fushave": len(tonat),
        "te_hapura": len(te_hapura),
        "pa_fond": pa_fond,
        "ne_pritje": sum(1 for p in tonat if p.ne_pritje(sot)),
        "bom": bom_mod.permbledhje(bomet),
        "kuota": sum(len(v) for v in kuotat.values()),
        "proxy": permbledhje_proxy([vleresimet[p.referenca] for p in te_hapura]),
        "skip": len(lene_menjane),
        "perjashtime": len(perjashtimet),
        "fitues_te_perjashtuar": len(te_perjashtuar),
        "spec": {k: sum(1 for b in bomet if b.klasa == k)
                 for k in ("OPEN_SPEC", "RESTRICTED_SPEC", "AMBIGUOUS_SPEC")},
        "mungesa": [
            "çmimet e ofertuesve të tjerë — APP-ja nuk i publikon fare",
            "specifikimet e disa tenderave — dokumenti ose mungon, ose është "
            "skanim pa tabelë të lexueshme",
            "vendimet e KPP-së — faqja e tyre nuk hapet nga serveri im",
        ],
    }

    # ---------------------------------------------------------------- raporti
    r = rap.Raporti(dita=sot, i_shpejte=not i_plote)
    te_renda = [n for n in ndryshimet if n.e_rende]
    if i_plote:
        r.shto("VEPRO SOT", sot_vepro[:6])
        r.shto("IA VLEN", ia_vlen[:5])
        r.shto("TË RINJ", te_rinj[:5])
        r.shto("KUJDES — DIÇKA NDRYSHOI", [rap.bllok_ndryshimi(n) for n in te_renda[:6]])
        r.shto("PRIT ÇMIMIN E FURNITORIT", prit_cmimin[:5])
        r.shto("LËNË MËNJANË", lene_menjane[:6])
        nga_viti = sot.year - 1
        te_fundit = sorted((x for x in perjashtimet if x.viti >= nga_viti),
                           key=lambda x: x.data.split(".")[::-1], reverse=True)
        r.shto("OPERATORË TË PËRJASHTUAR NGA PROKURIMI",
               [rap.bllok_perjashtimi(x, grafi) for x in te_fundit[:5]])
        r.shto("PËRMBLEDHJE", [rap.bllok_permbledhja(telemetri)])
    else:
        # Kontroll i shpejte: vetem tenderat e rinj, ndryshimet e renda dhe
        # ato qe mbyllen brenda nje dite. Asgje tjeter, qe te mos behet zhurme.
        # Nje kujtese afati dergohet VETEM NJE HERE ne dite, qe kontrollet e
        # cdo dy oresh te mos e perserisin te njejtin tender shtate here.
        njoftuar = gj.get("afat_njoftuar") or {}
        urgjent = []
        for t, d, ref in sot_vepro_me_dite:
            if d is None or d > 1:
                continue
            if njoftuar.get(ref) == sot.isoformat():
                continue
            urgjent.append(t)
            njoftuar[ref] = sot.isoformat()
        # pastro referencat e vjetra
        gj["afat_njoftuar"] = {k: v for k, v in njoftuar.items()
                               if v >= (sot - timedelta(days=3)).isoformat()}
        r.shto("TENDER I RI", te_rinj[:6])
        r.shto("KUJDES — DIÇKA NDRYSHOI", [rap.bllok_ndryshimi(n) for n in te_renda[:5]])
        r.shto("MBYLLET BRENDA NJË DITE", urgjent[:4])

    if r.bosh:
        log.info("Asgjë e re për të dërguar në këtë kontroll.")
    else:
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
    if i_plote and not r.bosh:
        gj["raporti_i_plote"] = sot.isoformat()
    with open(GJENDJA, "w", encoding="utf-8") as f:
        json.dump(gj, f, ensure_ascii=False)
    log.info("Mbaroi. Ndryshime: %s · të hapura: %s · RFQ: %s",
             len(ndryshimet), len(te_hapura), len(prit_cmimin) + len(ia_vlen))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
