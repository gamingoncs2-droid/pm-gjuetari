"""Gjenerator RFQ — kerkesa gati per t'u derguar furnitoreve, me kufirin e cmimit.

Per cdo tender te rekomanduar prodhon nje tekst qe mund te kopjohet direkt ne
email ose WhatsApp, me: artikujt e njohur, sasine kur dihet, dhe — ajo qe ka
rendesi — cmimin maksimal qe mund te paguajme per kanal.

Kanalet jane propozime PER VERIFIKIM, jo furnitore te konfirmuar.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date

from src.bom_parser.bom import BOM
from src.ingest.app_source import Procedura
from src.sourcing_margin.margin import Kufiri

KANALE_PER_VERIFIKIM: dict[str, tuple[str, ...]] = {
    "partner_oem_ose_ekip_brendshem": (
        "Partner i autorizuar i prodhuesit të sistemit (kërko çmim partneri dhe letër autorizimi)",
        "Distributori rajonal i prodhuesit për Ballkanin",
        "Ekipi yt — orët e punës, udhëtimet dhe koha e reagimit sipas SLA-së",
    ),
    "shqiperi_shumice": (
        "Alba Toner — albatoner.al, 067 207 0664 (shumicë e pakicë, që prej 2003)",
        "Toner & Toner — tonerandtoner.al, 069 738 8305",
        "Euro Office — eurooffice.al",
        "A&A Albcanon — store.albcanon.com",
    ),
    "import_be": (
        "SUD RIGENERAZIONI (SR Distribuzioni) — srdistribuzioni.it, Barletta IT",
        "Ninestar / G&G — magazina në Holandë (pyet për ex-warehouse NL)",
        "Katun Europe, Static Control Europe — distributorë pjesësh servisi",
    ),
    "import_kine": (
        "Ninestar / G&G — FOB Zhuhai (kuota ekzistuese: NT-PX3020C $5.00, NT-FXB7025C $17.70)",
        "Aster Graphics, Hanp, Colortek — alternativa për krahasim çmimi",
    ),
}

TEKSTI_KANALIT = {
    "partner_oem_ose_ekip_brendshem": "Partner i prodhuesit / ekipi yt",
    "shqiperi_shumice": "Shqipëri / shumicë lokale",
    "import_be": "Import BE (Itali / Holandë)",
    "import_kine": "Import Kinë (FOB)",
}


@dataclass(slots=True)
class RFQ:
    referenca: str
    autoriteti: str
    objekti: str
    teksti: str
    rruga: str = ""


def _lek(v: float) -> str:
    return f"{v:,.0f} L".replace(",", ".")


def ndert(p: Procedura, bom: BOM, kufiri: Kufiri, sot: date | None = None,
          kanale_lejuara: tuple[str, ...] | None = None) -> RFQ:
    sot = sot or date.today()
    rr: list[str] = []
    a = rr.append

    a("KËRKESË PËR OFERTË (RFQ)")
    a(f"P&M Servis · Tiranë · printertechn@gmail.com · +355 69 773 0230 · {sot.strftime('%d.%m.%Y')}")
    a("")
    a(f"Tender publik: {p.objekti.strip()}")
    a(f"Autoriteti: {p.autoriteti.strip()}")
    a(f"Referenca: {p.referenca}")
    if p.mbyllja:
        a(f"Afati i ofertës: {p.mbyllja.strftime('%d.%m.%Y')}  ({(p.mbyllja - sot).days} ditë)")
    a(f"Fondi limit: {_lek(p.fondi)}")
    a("")

    a("ARTIKUJT")
    kodet = sorted({z.kodi for z in bom.zerat if z.lloji == "kod pjese" and z.kodi})
    markat = sorted({z.marka for z in bom.zerat if z.lloji == "markë e përmendur" and z.marka})
    sasia = next((z.sasia for z in bom.zerat if z.lloji == "sasi" and z.sasia), None)
    if kodet:
        for k in kodet:
            a(f"  • {k}" + (f"   sasia: {sasia}" if sasia else "   sasia: për t'u konfirmuar"))
    elif markat:
        a(f"  • Konsumabël / pajisje {', '.join(markat)} — modelet nuk janë publike")
        a("    (specifikimet ndodhen në dokumentet e tenderit, brenda bid.app.gov.al)")
    else:
        a("  • Specifikimet nuk janë publike në të dhënat e APP-së.")
        a("    Na duhet lista e artikujve nga dokumentet e tenderit para porosisë.")
    if bom.kerkon_origjinal:
        a("  ! Kërkohet ORIGJINAL (OEM) — kompatibilët mund të skualifikohen")
    elif bom.lejon_kompatibel:
        a("  ✓ Lejohet kompatibël / ekuivalent")
    if bom.garanci_muaj:
        a(f"  ! Garanci e kërkuar: {bom.garanci_muaj} muaj")
    if bom.ka_sla:
        a("  ! Kërkohet SLA / kohë reagimi")
    a("")

    a("KUFIRI YNË I ÇMIMIT")
    a(f"  Oferta që planifikojmë: {_lek(kufiri.oferta)}")
    a(f"  Marzhi i synuar: {kufiri.marzh_target*100:.0f}%")
    a(f"  Kosto maksimale e mallit në Tiranë (landed): {_lek(kufiri.max_landed_cost)}")
    a("")
    a("  Çmimi maksimal i blerjes, sipas rrugës:")
    for kid, vlera in kufiri.max_buy_price.items():
        a(f"    • {TEKSTI_KANALIT.get(kid, kid)}: deri në {_lek(vlera)}")
    a("")

    sherbim = kanale_lejuara == ("partner_oem_ose_ekip_brendshem",)
    a("ÇFARË NA DUHET NGA JU")
    if sherbim:
        for x in ("tarifa e partnerit për këtë sistem, për vit dhe për ndërhyrje",
                  "letër autorizimi ose certifikim nga prodhuesi",
                  "koha e reagimit që garantoni (SLA)",
                  "çfarë mbulon dhe çfarë nuk mbulon kontrata",
                  "a duhet trajnim ose certifikim i teknikut tonë"):
            a(f"  - {x}")
        a("")
        a("KANALE PËR T'U PYETUR (për verifikim, jo të konfirmuar)")
        for x in KANALE_PER_VERIFIKIM["partner_oem_ose_ekip_brendshem"]:
            a(f"    - {x}")
        a("")
        a("Pas përgjigjes, çmimet shkruhen te config/costs_ledger.csv.")
        a("")
        a("Lirim Beqo — P&M Servis")
        return RFQ(referenca=p.referenca, autoriteti=p.autoriteti, objekti=p.objekti,
                   teksti="\n".join(rr))
    for x in ("çmimi për njësi dhe totali",
              "kodi juaj dhe kodi origjinal që zëvendëson",
              "MOQ dhe sasia në stok tani",
              "koha: ditë deri në nisje + ditë rrugë deri në Tiranë",
              "garancia dhe kushtet e kthimit",
              "a lëshoni faturë me TVSH / EUR.1 për origjinë BE"):
        a(f"  - {x}")
    a("")

    a("KANALE PËR T'U PYETUR (për verifikim, jo të konfirmuar)")
    for kid, lista in KANALE_PER_VERIFIKIM.items():
        if kanale_lejuara is not None and kid not in kanale_lejuara:
            continue
        a(f"  {TEKSTI_KANALIT.get(kid, kid)}:")
        for x in lista:
            a(f"    - {x}")
    a("")
    a("Pas përgjigjes, çmimet shkruhen te data/costs_ledger.csv dhe sistemi kalon")
    a("vetë nga NEEDS_COST_INPUT te FUTU / KONTROLLO KOSTON / LËRE.")

    return RFQ(referenca=p.referenca, autoriteti=p.autoriteti, objekti=p.objekti,
               teksti="\n".join(rr))


def ruaj(rfq: RFQ, dosja: str) -> str:
    os.makedirs(dosja, exist_ok=True)
    emri = "".join(c if c.isalnum() or c in "-_" else "_" for c in rfq.referenca) or "pa-referencë"
    rruga = os.path.join(dosja, f"RFQ-{emri}.txt")
    with open(rruga, "w", encoding="utf-8") as f:
        f.write(rfq.teksti)
    rfq.rruga = rruga
    return rruga
