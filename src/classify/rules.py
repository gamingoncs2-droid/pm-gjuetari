"""Rregulla te rrepta klasifikimi, gjeografie dhe portash (hard-gates).

Pse ekziston: raporti i 20.12.2026 nxori tri gabime te verteta.
  1. "Blerje letër për printera dhe fotokopje" u klasifikua PRINTER. Eshte LETER,
     pra KANCELARI — nuk blihet toner per te.
  2. "Mirëmbajtje për Sistemet Skyline" (Albcontrol) mori kanale furnizimi
     tonerash. Nje mirembajtje softueri nuk blihet FOB Zhuhai.
  3. Letra A4 per Gjykaten e Lezhes, ~260 mije leke, u propozua si tender i
     vlefshem. Transporti jashte Tirane plus dosja e hane fitimin.

Prandaj ketu: objekti ka perparesi mbi CPV-ne, kanalet filtrohen sipas
kategorise, dhe tenderat qe s'ia vlejne hiqen PARA se te shkruhet RFQ-ja.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.ingest.kategorite import (KAMERA, KANCELARI, PC, PRINTER, RRJET,
                                   SERVIS, SOFTUER, TONER)

# ---------------------------------------------------------------- mbishkrime
# Radha ka rendesi: e para qe perputhet fiton mbi cdo gjykim tjeter.
MBISHKRIME: tuple[tuple[re.Pattern[str], str], ...] = (
    # LETRA eshte kancelari, jo printer dhe jo toner
    (re.compile(r"\bl[eë]t[eë]r\b|\bletra\b|\bletre\b|format\s*a[34]\b|\ba4\b|\ba3\b|"
                r"80\s*(?:gr|mg|g/m)|shtypshkrim|zarf|dosje|regjistra", re.I), KANCELARI),
    # Kompjutera
    (re.compile(r"\bpc\b|laptop|kompjuter|workstation|notebook|tablet\b", re.I), PC),
    # Licenca dhe dongla jane softuer, edhe kur quhen "mirembajtje"
    (re.compile(r"licen[cs]|dongle|dongla|abonim|subscription|rinovim\s+licen", re.I), SOFTUER),
    # Mirembajtje / servis / SLA / suport
    (re.compile(r"mir[eë]mbajtje|sh[eë]rbim teknik|\bsla\b|suport|mbeshtetje teknike|"
                r"skyline|helpdesk|asistenc[eë] teknike", re.I), SERVIS),
)


def mbishkruaj(objekti: str, kategoria_bazë: str | None) -> tuple[str | None, str]:
    """Korrigjon nje kategori te gabuar. NUK shton tendera te rinj.

    Nese filtri baze e ka hedhur poshte proceduren (None), mbishkrimi nuk e
    kthen brenda — perndryshe cdo "mirembajtje rruge" ose "leter zyrtare" do
    futej ne liste. Mbishkrimi vetem RIKLASIFIKON ato qe jane tashme tonat.
    """
    if not kategoria_bazë:
        return None, ""
    t = objekti or ""
    for rx, kat in MBISHKRIME:
        if rx.search(t):
            if kat != kategoria_bazë:
                return kat, f"objekti e thotë qartë: {kat}"
            return kat, ""
    return kategoria_bazë, ""


# ---------------------------------------------------------------- gjeografia
QYTETET_AFER = ("tiran", "kamez", "kamëz", "vore", "vorë", "kashar", "farke", "farkë",
                "paskuqan", "durres", "durrës", "shijak", "sauk", "petrele")
QYTETET_LARG = ("shkod", "lezh", "kuk", "has\b", "trop", "puk", "mirdit", "dib", "mat\b",
                "bulqiz", "burrel", "elbasan", "librazhd", "peqin", "gramsh", "cerrik",
                "korc", "korç", "pogradec", "devoll", "bilisht", "erseke", "ersekë", "kolonj",
                "berat", "kuc", "kuç", "skrapar", "polican", "fier", "lushnj", "mallakast",
                "roskovec", "patos", "vlor", "sarand", "delvin", "himar", "konispol",
                "gjirokast", "tepelen", "permet", "përmet", "memaliaj", "kelcyr", "kavaj",
                "rrogozhin", "kruj", "fush[eë]-?kruj", "lac", "laç", "kurbin", "mamurras")


def larg_tirane(autoriteti: str) -> bool | None:
    """True = jashte zones se Tiranes, False = brenda, None = s'dihet."""
    t = (autoriteti or "").lower()
    for q in QYTETET_AFER:
        if re.search(q, t):
            return False
    for q in QYTETET_LARG:
        if re.search(q, t):
            return True
    return None


# --------------------------------------------------------- kanalet e lejuara
KANALE_SIPAS_KATEGORISE: dict[str, tuple[str, ...]] = {
    TONER: ("shqiperi_shumice", "import_be", "import_kine"),
    PRINTER: ("shqiperi_shumice", "import_be", "import_kine"),
    KANCELARI: ("shqiperi_shumice",),
    PC: ("shqiperi_shumice", "import_be"),
    RRJET: ("shqiperi_shumice", "import_be"),
    KAMERA: ("shqiperi_shumice", "import_be"),
    SERVIS: ("partner_oem_ose_ekip_brendshem",),
    SOFTUER: ("partner_oem_ose_ekip_brendshem",),
}

# Importi ka kuptim vetem kur ka kohe ta sjellesh
DITE_MINIMALE_PER_IMPORT = 21


def kanalet_e_lejuara(kategoria: str, dite_deri_mbyllja: int | None,
                      spec_e_mbyllur: bool = False) -> tuple[tuple[str, ...], list[str]]:
    """Kthen (kanalet e lejuara, arsyet e perjashtimeve)."""
    lejuar = list(KANALE_SIPAS_KATEGORISE.get(kategoria, ("shqiperi_shumice",)))
    arsyet: list[str] = []
    if kategoria in (SERVIS, SOFTUER):
        arsyet.append("shërbim/licencë — nuk blihet nga importues tonerash, "
                      "duhet partner i prodhuesit ose ekipi yt")
        return tuple(lejuar), arsyet
    importet = [k for k in lejuar if k.startswith("import_")]
    if importet:
        if dite_deri_mbyllja is not None and dite_deri_mbyllja < DITE_MINIMALE_PER_IMPORT:
            for k in importet:
                lejuar.remove(k)
            arsyet.append(f"importi s'arrin — vetëm {dite_deri_mbyllja} ditë deri në mbyllje")
        elif spec_e_mbyllur:
            for k in importet:
                if k in lejuar:
                    lejuar.remove(k)
            arsyet.append("kërkesat duken të qepura — importi i kompatibëlve rrezikon skualifikim")
    return tuple(lejuar), arsyet


# ------------------------------------------------------------------- portat
FIRMA_NDERTIMI = re.compile(r"konstruksion|ndertim|nd[eë]rtim|\bcurri\b|inerte|beton|"
                            r"rruget|infrastruktur[eë] rrugore", re.I)


@dataclass(slots=True)
class Porta:
    kalon: bool
    vendimi: str = ""            # "" ose "AUTO_SKIP"
    arsyet: list[str] = field(default_factory=list)
    flamuj: list[str] = field(default_factory=list)


def kontrollo(p, kategoria: str, fondi: float, eshte_proxy: bool,
              dite: int | None, cfg: dict, grafi=None) -> Porta:
    """Hard-gates: hiq zhurmen PARA se te shkruhet RFQ-ja."""
    g = cfg.get("portat", {})
    fond_i_vogel = float(g.get("fond_i_vogel_jashte_tirane", 500_000))
    shume_ofertues = int(g.get("shume_ofertues", 6))
    pak_ofertues = int(g.get("pak_ofertues", 2))

    po = Porta(kalon=True)
    larg = larg_tirane(p.autoriteti)

    # 1. jashte Tirane + vlere e vogel te kancelaria/letra
    if larg and fondi < fond_i_vogel and kategoria in (KANCELARI,):
        po.kalon = False
        po.vendimi = "AUTO_SKIP"
        qytet = "jashtë Tiranës"
        po.arsyet.append((f"{qytet}, vlerë vetëm {fondi:,.0f} L — "
                          "transporti dhe koha e dosjes e hanë fitimin").replace(",", "."))
        return po

    # 2. gare e rende mbi vlere te ulet
    if p.oferta_dorezuar and p.oferta_dorezuar >= shume_ofertues and fondi < fond_i_vogel * 4:
        po.flamuj.append(f"🔴 {p.oferta_dorezuar} ofertues mbi vlerë të vogël — prioritet i ulët")

    # 3. gare e lehte
    if p.oferta_dorezuar and p.oferta_dorezuar <= pak_ofertues:
        po.flamuj.append(f"🟢 vetëm {p.oferta_dorezuar} ofertues — shiko dokumentet, ia vlen")

    # 4. profil jo-IT: fituesit historike jane firma ndertimi
    if grafi is not None:
        for emri, _, _ in grafi.kunder_kujt(p.autoriteti, kategoria, n=3):
            if FIRMA_NDERTIMI.search(emri):
                po.flamuj.append("🟡 këtu fitojnë firma ndërtimi — mendo konsorcium ose nënkontraktim")
                break

    # 5. fond proxy shume i vogel
    if eshte_proxy and fondi < fond_i_vogel / 2:
        po.flamuj.append("🟡 fond i llogaritur dhe i vogël — konfirmoje para se të shpenzosh kohë")
    return po
