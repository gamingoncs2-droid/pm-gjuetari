#!/usr/bin/env python3
"""Kriteret e kualifikimit — çfarë kërkon tenderi dhe a i plotëson ti.

Kriteret rrinë brenda dokumentit standard të tenderit, te seksioni
"Kriteret e veçanta të kualifikimit". Ky modul e pret atë seksion, e ndan në
kërkesa të veçanta, dhe secilën e krahason me profilin tënd (profili.json).

Dalja është tri llojesh:
  ✅ e plotëson        — ke atë që kërkohet
  ❌ s'e plotëson      — kjo të ndalon; mos u fut pa e zgjidhur
  ⚠️ duhet kontrolluar — kërkesa ekziston po s'dihet nga profili
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tregu

RRUGA = os.path.dirname(os.path.abspath(__file__))
PROFILI = os.path.join(RRUGA, "profili.json")

FILLIMI = re.compile(r"KRITERET?\s+E\s+VE[ÇC]ANTA\s+T[ËE]\s+KUALIFIKIMIT", re.I)
FUNDI = re.compile(r"(SHTOJCA\s+\d|SEKSIONI\s+I{1,3}\b|FORMULAR[IT]?\s+I\s+OFERT)", re.I)

# Çdo kërkesë: si njihet, si quhet shqip, dhe cila fushë e profilit e vendos.
KERKESAT = [
    ("iso_9001", r"ISO\s*9001", "Certifikatë ISO 9001 (menaxhimi i cilësisë)"),
    ("iso_14001", r"ISO\s*14001", "Certifikatë ISO 14001 (mjedisi)"),
    ("iso_45001", r"ISO\s*45001|OHSAS\s*18001", "Certifikatë ISO 45001 (siguria në punë)"),
    ("iso_27001", r"ISO\s*27001", "Certifikatë ISO 27001 (siguria e informacionit)"),
    ("autorizim_prodhuesi",
     r"autorizim[^.]{0,60}(prodhues|fabrik)|vërtetim[^.]{0,40}prodhues|"
     r"letër[^.]{0,30}autorizimi", "Autorizim nga prodhuesi"),
    ("diplome_universitare",
     r"diplom[ëa][^.]{0,80}(universit|larta)|inxhinier[^.]{0,40}diplom",
     "Inxhinier me diplomë universitare"),
    ("mund_te_jape_mostra", r"\bmostr", "Mostra të mallit"),
    ("mund_te_jape_katalogje", r"katalog", "Katalogë ose përshkrime teknike"),
    ("mund_te_jape_garanci_12muaj", r"garanci", "Deklaratë garancie"),
    ("mund_te_jape_sigurim_oferte", r"sigurim[ií]?\s+i?\s*ofert", "Sigurim oferte"),
    ("staf_i_certifikuar",
     r"(staf|punonjës|personel)[^.]{0,60}(certifikuar|trajnuar|kualifikuar)",
     "Staf i certifikuar"),
]

# Kërkesa që nuk i mbulon profili por duhen parë me sy
PA_PERGJIGJE = [
    (r"xhiro[^.]{0,80}", "Xhiro vjetore e kërkuar"),
    (r"(furnizime|shërbime|punë)[^.]{0,40}t[ëe]\s+ngjashme[^.]{0,120}", "Përvojë e mëparshme e ngjashme"),
    (r"vërtetim[^.]{0,60}(tatim|detyrim)", "Vërtetim detyrimesh tatimore"),
    (r"licenc[ëa][^.]{0,80}", "Licencë e veçantë"),
    (r"afat[ií][^.]{0,30}l[ëe]vrim[^.]{0,60}", "Afati i lëvrimit"),
]

ORIGJINAL = re.compile(r"origjinal", re.I)
EKUIVALENT = re.compile(r"ekuivalent|kompatib", re.I)
NUK_APLIKOHET = re.compile(r"nuk\s+aplikohet", re.I)


def profili():
    if not os.path.exists(PROFILI):
        return {}
    return json.load(io.open(PROFILI, encoding="utf-8"))


def seksioni_i_kritereve(teksti):
    """Pret vetëm pjesën e kritereve, jo gjithë formularin standard."""
    m = FILLIMI.search(teksti)
    if not m:
        return ""
    pjesa = teksti[m.start():]
    f = FUNDI.search(pjesa[200:])
    return pjesa[:200 + f.start()] if f else pjesa[:12000]


def teksti_i_dokumentit(rruga):
    e = rruga.lower()
    try:
        if e.endswith(".doc") and not e.endswith(".docx"):
            rruga = tregu.ne_docx(rruga) or rruga
            e = rruga.lower()
        if e.endswith((".docx", ".doc")):
            import docx
            d = docx.Document(rruga)
            pjeset = [p.text for p in d.paragraphs]
            for t in d.tables:
                for row in t.rows:
                    pjeset.append(" | ".join(c.text.strip() for c in row.cells))
            return "\n".join(pjeset)
        if e.endswith(".pdf"):
            import pdfplumber
            with pdfplumber.open(rruga) as pdf:
                return "\n".join((f.extract_text() or "") for f in pdf.pages[:60])
    except Exception as ex:
        print("   teksti:", ex)
    return ""


def nxirr(teksti):
    """Kthen listën e kërkesave të gjetura, me fjalinë ku shkruhet."""
    s = seksioni_i_kritereve(teksti) or teksti
    out = []
    pare = set()
    for celes, rx, emri in KERKESAT:
        m = re.search(rx, s, re.I)
        if not m:
            continue
        rrethi = s[max(0, m.start() - 160):m.start() + 260]
        if NUK_APLIKOHET.search(rrethi) and len(rrethi) < 400:
            continue
        if emri in pare:
            continue
        pare.add(emri)
        out.append({"celes": celes, "emri": emri,
                    "fjalia": " ".join(rrethi.split())[:200]})
    for rx, emri in PA_PERGJIGJE:
        m = re.search(rx, s, re.I)
        if m and emri not in pare:
            pare.add(emri)
            out.append({"celes": None, "emri": emri,
                        "fjalia": " ".join(m.group(0).split())[:200]})
    return out


def malli_si_kerkohet(teksti):
    """A pranohet ekuivalent, apo vetëm origjinal — kjo vendos ç'mund të blesh."""
    s = seksioni_i_kritereve(teksti) or teksti
    if EKUIVALENT.search(s):
        return "origjinale ose ekuivalente"
    if ORIGJINAL.search(s):
        return "VETËM ORIGJINALE"
    return ""


def verdikti(kerkesat, prof=None):
    """Secila kërkesë: a e plotëson, a jo, apo duhet parë."""
    prof = prof if prof is not None else profili()
    ka = (prof or {}).get("ka", {})
    rr = []
    bllokuese = 0
    for k in kerkesat:
        c = k["celes"]
        if c is None or c not in ka:
            rr.append(("⚠️", k["emri"]))
            continue
        if ka.get(c):
            rr.append(("✅", k["emri"]))
        else:
            rr.append(("❌", k["emri"]))
            bllokuese += 1
    return rr, bllokuese


def rreshtat(teksti, prof=None):
    """Rreshtat e gatshëm për Telegram."""
    kerkesat = nxirr(teksti)
    if not kerkesat:
        return [], 0
    rr, bllokuese = verdikti(kerkesat, prof)
    out = []
    malli = malli_si_kerkohet(teksti)
    if malli:
        out.append(("ℹ️", f"Malli: {malli}"))
    out += rr
    return [f"{sh} {em}" for sh, em in out], bllokuese


if __name__ == "__main__":
    f = sys.argv[1] if len(sys.argv) > 1 else "/tmp/kuvendi_dst.docx"
    t = teksti_i_dokumentit(f)
    print(f"{len(t)} shkronja teksti")
    rr, b = rreshtat(t)
    print(f"\n▸ KRITERET  ({b} që s'i plotëson)")
    for x in rr:
        print("   ", x)
