#!/usr/bin/env python3
"""Çfarë kërkojnë vërtet — kodet, ngjyrat dhe sasitë, nga dokumentet publike.

Moduli i vjetër i specifikimeve mbante se dokumentet e tenderit rrinë brenda
bid.app.gov.al dhe duan llogari operatori. Nuk është ashtu: dokumenti shkarkohet
publikisht nga /GetData/DownloadDocument, pa fjalëkalim. Ky modul e bën atë për
një referencë të vetme dhe kthen artikujt me çmimin për copë.

Përdoret nga radari i përditshëm: për tenderat e ditës (pak në numër) i hap
dokumentet aty për aty, që mesazhi të thotë jo vetëm me sa të futesh, po dhe
çfarë të blesh.
"""
import io
import json
import os
import re
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tregu

RRUGA = os.path.dirname(os.path.abspath(__file__))
RUAJTJA = os.path.join(RRUGA, "specifikimet.db")
DOSJA = os.path.join(RRUGA, "dok_dites")

SKEMA = """
CREATE TABLE IF NOT EXISTS lexuar (
  referenca TEXT PRIMARY KEY,
  artikujt  TEXT,
  lexuar_me TEXT,
  kriteret  TEXT,
  bllokuese INTEGER
);
"""

# Procedurat me vlerë të vogël e shkruajnë MAKINËN, jo kodin e tonerit:
# "Xerox VersaLink C400/C405 — 2 copë". Prandaj njihet edhe makina.
MAKINA = re.compile(
    r"((?:VERSALINK|ALTALINK|WORKCENTRE|PHASER|DOCUPRINT|DCP[- ]?L|HL[- ]?L|MFC[- ]?L|"
    r"LASERJET|OFFICEJET|DESKJET|SMART TANK|TASKALFA|ECOSYS|IMAGERUNNER|IMAGECLASS|"
    r"BIZHUB|AFICIO|PANTUM|LIDE|WORKFORCE|ECOTANK|STYLUS|B\d{3}|MS\d{3}|MX\d{3}|"
    r"CS\d{3}|CX\d{3}|C\d{3})"
    r"[ -]?[A-Z]{0,2}\d{0,4}[A-Z]{0,4}(?:/[A-Z]?\d{3,4})?)", re.I)

NGJYRAT = {
    "black": "e zezë", "bk": "e zezë", "zez": "e zezë",
    "cyan": "cyan", "blu": "cyan",
    "magenta": "magenta", "margenta": "magenta", "marxhenta": "magenta",
    "rozë": "magenta", "roze": "magenta", "purpur": "magenta",
    "yellow": "e verdhë", "verdh": "e verdhë",
}


def baza():
    db = sqlite3.connect(RUAJTJA)
    db.executescript(SKEMA)
    return db


def ngjyra(t):
    t = (t or "").lower()
    for k, v in NGJYRAT.items():
        if k in t:
            return v
    return ""


def pastro(x):
    return re.sub(r"[^A-Z0-9]", "", (x or "").upper())


def nga_dokumentet(s, referenca, faqja=None, max_dok=3):
    """Hap tenderin nga referenca, shkarkon dokumentet dhe nxjerr artikujt."""
    os.makedirs(DOSJA, exist_ok=True)
    faqet = [faqja] if faqja else [tregu.FAQJA, tregu.BAZA + "/njoftimi-i-fituesit/"]
    for f in faqet:
        try:
            g = s.get(f, timeout=90)
            c = tregu.celesat(g.text)
            if not c:
                continue
            tok, uf = c
            fusha = {"TenderSubject": "", "ContractAuthorityName": "",
                     "ContractAuthorityID": "", "ReferenceNumber": referenca,
                     "DateFrom": "", "DateTo": "30.12.9999", "FundFrom": "", "FundTo": "",
                     "CPV": "", "ContractTypeID": "", "ProcedureID": "",
                     "__RequestVerificationToken": tok, "ufprt": uf}
            p = s.post(f, files={k: (None, v) for k, v in fusha.items()}, timeout=120)
            gjetur = list(tregu.nga_faqja(p.text))
        except Exception as e:
            print(f"   {referenca}: {e}")
            continue
        if not gjetur:
            continue

        out, n, teksti = [], 0, []
        for t in gjetur:
            for emri, adresa in t.get("dokumente", []):
                if not emri.lower().endswith((".docx", ".doc", ".pdf")):
                    continue
                # "Ftesë për ofertë" është dokumenti ku rri lista e artikujve
                # te procedurat me vlerë të vogël — pa të, nuk dilte asgjë.
                if not re.search(r"dst|specifik|preventiv|kriter|shtoj|formular|"
                                 r"ftes|ofert|argumentim|procesverbal|preventi",
                                 emri, re.I):
                    continue
                if n >= max_dok:
                    break
                rr = os.path.join(DOSJA, re.sub(r"[^A-Za-z0-9._-]", "_",
                                                referenca + "_" + emri)[:90])
                try:
                    d = s.get(adresa, timeout=180)
                    io.open(rr, "wb").write(d.content)
                    n += 1
                    for kodi, em, sasia in tregu.artikujt(rr):
                        pj = (sasia or "").split("|")
                        sa = int(pj[0]) if pj and pj[0].isdigit() else None
                        tv = int(pj[1]) if len(pj) > 1 and pj[1].isdigit() else None
                        out.append({"kodi": kodi, "emri": em, "lloji": "kod",
                                    "sasia": sa if sa and 1 <= sa <= 20000 else None,
                                    "tavani": tv if tv and 300 <= tv <= 2000000 else None,
                                    "ngjyra": ngjyra(em)})
                    out += makinat_e_dokumentit(rr)
                    import kriteret as kr_mod
                    teksti.append(kr_mod.teksti_i_dokumentit(rr))
                except Exception as e:
                    print(f"   dok {emri[:28]}: {e}")
                finally:
                    if os.path.exists(rr):
                        os.remove(rr)
                time.sleep(0.5)
        if out or teksti:
            return out, "\n".join(teksti)
    return [], ""


def makinat_e_dokumentit(rruga):
    """Rreshtat që emërtojnë një makinë, me sasinë nga kolona e saj."""
    out = []
    try:
        tabelat = tregu.tabelat(rruga) if hasattr(tregu, "tabelat") else []
    except Exception:
        tabelat = []
    if not tabelat:
        return out
    for rr in tabelat:
        if not rr:
            continue
        i_krye = i_sasi = None
        for n in range(min(6, len(rr))):
            a = tregu.kolona(rr[n], tregu.KOL_SASI)
            if a is not None:
                i_krye, i_sasi = n, a
                break
        for row in (rr[i_krye + 1:] if i_krye is not None else rr):
            teksti = " ".join(c for c in row if c)
            if len(teksti) < 5:
                continue
            m = MAKINA.search(teksti)
            if not m:
                continue
            sa = None
            if i_sasi is not None and i_sasi < len(row):
                v = re.sub(r"[^\d]", "", (row[i_sasi] or "").split("\n")[0])
                sa = int(v) if v.isdigit() and 0 < int(v) <= 20000 else None
            out.append({"kodi": "", "emri": teksti[:160], "lloji": "makinë",
                        "makina": " ".join(m.group(1).split()).upper(),
                        "sasia": sa, "tavani": None, "ngjyra": ngjyra(teksti)})
    return out


def per_referencen(s, referenca, db=None, rifresko=False):
    """Me ruajtje: një tender hapet një herë, jo çdo mëngjes."""
    vet = db is None
    db = db or baza()
    if not rifresko:
        v = db.execute("SELECT artikujt, kriteret, bllokuese FROM lexuar "
                       "WHERE referenca=?", (referenca,)).fetchone()
        if v:
            try:
                return (json.loads(v[0]), json.loads(v[1] or "[]"), v[2] or 0)
            except Exception:
                pass
    a, teksti = nga_dokumentet(s, referenca)
    import kriteret as kr_mod
    try:
        rr_kr, bllokuese = kr_mod.rreshtat(teksti) if teksti else ([], 0)
    except Exception as e:
        print(f"   kriteret e {referenca}: {e}")
        rr_kr, bllokuese = [], 0
    db.execute("INSERT INTO lexuar (referenca, artikujt, lexuar_me, kriteret, bllokuese) "
               "VALUES (?,?,?,?,?) "
               "ON CONFLICT(referenca) DO UPDATE SET artikujt=excluded.artikujt, "
               "lexuar_me=excluded.lexuar_me, kriteret=excluded.kriteret, "
               "bllokuese=excluded.bllokuese",
               (referenca, json.dumps(a, ensure_ascii=False),
                time.strftime("%Y-%m-%d %H:%M"),
                json.dumps(rr_kr, ensure_ascii=False), bllokuese))
    db.commit()
    if vet:
        db.close()
    return a, rr_kr, bllokuese


def harta_e_makinave():
    """Makina -> konsumabli. Tabelë e ruajtur, e verifikuar nga prodhuesit."""
    f = os.path.join(RRUGA, "makina_toner.json")
    if not os.path.exists(f):
        return {}
    d = json.load(io.open(f, encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def konsumabli(makina, harta):
    """Kodi i tonerit për një makinë; provon edhe formën e shkurtuar."""
    k = pastro(makina)
    if k in harta:
        return harta[k]
    for emri, v in harta.items():
        if k.startswith(emri) or emri.startswith(k):
            return v
    # Tenderi shpesh e shkruan vetëm modelin: "B8055" në vend të "AltaLink B8055".
    # Pranohet vetëm kur përputhet me një familje të vetme, që të mos ngatërrohet
    # B7130 me C7130.
    perputhjet = {emri: v for emri, v in harta.items() if emri.endswith(k)}
    nje = {tuple(v.get("toner") or []) for v in perputhjet.values()}
    if perputhjet and len(nje) == 1:
        return list(perputhjet.values())[0]
    return None


RENDI = ["e zezë", "cyan", "magenta", "e verdhë"]


def kodi_i_ngjyres(kodet, ngjyra):
    """Nga një set me katër kode, zgjidh atë të ngjyrës së kërkuar."""
    if not ngjyra or len(kodet) < 4:
        return kodet
    # disa prodhues e mbajnë ngjyrën në fund të kodit (TK-5140K, TK-5140C)
    fundi = {"e zezë": "K", "cyan": "C", "magenta": "M", "e verdhë": "Y"}[ngjyra]
    me_shkronje = [k for k in kodet if pastro(k).endswith(fundi)]
    if len(me_shkronje) == 1:
        return me_shkronje
    # te Xerox-i rendi është i fiksuar: e zezë, cyan, magenta, e verdhë
    try:
        return [sorted(kodet)[RENDI.index(ngjyra)]]
    except Exception:
        return kodet


def permbledhur(artikujt, n=10):
    """Një rresht për kod: sasia, ngjyra, tavani — pa përsëritur të njëjtin kod."""
    import per_cope
    cm_treg = per_cope.tregu_i_dyqaneve()
    sipas = {}
    for a in artikujt:
        k = pastro(a["kodi"])
        if not (4 <= len(k) <= 26):
            continue
        e = sipas.setdefault(k, {"kodi": a["kodi"], "sasia": 0, "tavani": None,
                                 "ngjyra": a.get("ngjyra", ""), "emri": a.get("emri", "")})
        if a.get("sasia"):
            e["sasia"] = max(e["sasia"], a["sasia"])
        if a.get("tavani"):
            e["tavani"] = a["tavani"]
        if a.get("ngjyra") and not e["ngjyra"]:
            e["ngjyra"] = a["ngjyra"]
    out = []
    for k, e in sorted(sipas.items(), key=lambda kv: -(kv[1]["sasia"] or 0))[:n]:
        pj = [e["kodi"]]
        if e["ngjyra"]:
            pj.append(e["ngjyra"])
        if e["sasia"]:
            pj.append(f"{e['sasia']} copë")
        treg = per_cope.mesorja([c for m in per_cope.modelet(e["emri"]) | {k}
                                 for c in cm_treg.get(m, [])])
        kosto = per_cope.KOSTOJA.get(k)
        if e["tavani"]:
            pj.append(f"tavani {e['tavani']:,} L/copë".replace(",", "."))
        if treg:
            pj.append(f"dyqanet {round(treg):,} L".replace(",", "."))
        if kosto:
            pj.append(f"ti {round(kosto * per_cope.KURSI):,} L".replace(",", "."))
        out.append(" · ".join(pj))
    return out, len(sipas)


def rreshtat_e_tenderit(artikujt, n=12, per_furnitorin=False):
    """Rreshtat që shkojnë në Telegram: çfarë kërkohet, sa, me ç'kod dhe ç'çmim."""
    import per_cope
    cm_treg = per_cope.tregu_i_dyqaneve()
    harta = harta_e_makinave()
    out, pa_kod = [], []

    # 1) rreshtat që kanë kodin e gatshëm
    rr, _ = permbledhur([a for a in artikujt if a.get("lloji") != "makinë"], n)
    if per_furnitorin:
        # Furnitori nuk e sheh as koston tonë, as çmimin e tregut tonë —
        # ai ka nevojë vetëm për kodin dhe sasinë.
        rr = [" · ".join(x for x in r.split(" · ")
                         if not x.startswith(("ti ", "dyqanet ", "tavani ")))
              for r in rr]
    out += rr

    # 2) rreshtat që japin makinën — përkthehen në konsumabël
    pare = set()
    for a in artikujt:
        if a.get("lloji") != "makinë" or not a.get("makina"):
            continue
        celes = (a["makina"], a.get("ngjyra", ""))
        if celes in pare:
            continue
        pare.add(celes)
        k = konsumabli(a["makina"], harta)
        pj = [a["makina"]]
        if a.get("ngjyra"):
            pj.append(a["ngjyra"])
        if a.get("sasia"):
            pj.append(f"{a['sasia']} copë")
        if per_furnitorin and len(pj) and k:
            pass
        if k:
            kodet = k.get("toner") or []
            if "drum" in (a.get("emri") or "").lower() and k.get("drum"):
                kodet = k["drum"]
            else:
                kodet = kodi_i_ngjyres(kodet, a.get("ngjyra", ""))
            pj.append("→ " + ", ".join(kodet[:3]))
            cm = []
            for kod in kodet[:2]:
                c = per_cope.mesorja(cm_treg.get(pastro(kod), []))
                if c:
                    cm.append(f"{round(c):,}".replace(",", ".") + " L")
            if cm and not per_furnitorin:
                pj.append("dyqanet " + " / ".join(cm))
        else:
            pa_kod.append(a["makina"])
            pj.append("→ kodi s'është në tabelë ende")
        out.append(" · ".join(pj))
        if len(out) >= n:
            break
    return out, sorted(set(pa_kod))


if __name__ == "__main__":
    ref = sys.argv[1] if len(sys.argv) > 1 else "REF-13451-12-21-2026"
    s = tregu.seanca()
    a, _t = nga_dokumentet(s, ref)
    print(f"{ref}: {len(a)} rreshta nga dokumentet")
    rr, sa = permbledhur(a)
    print(f"kode të veçanta: {sa}")
    for x in rr:
        print("   •", x)
