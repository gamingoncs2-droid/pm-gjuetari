"""Operatoret e perjashtuar nga prokurimi publik — vendimet e APP-se.

Burimi: www.app.gov.al -> Transparenca -> Vendime te APP -> Vendime per
Operatoret Ekonomike. Jane PDF te skanuara, prandaj kalohen ne OCR.

Pse ka vlere: kur nje konkurrent qe fiton rregullisht te nje institucion eshte i
perjashtuar nga prokurimi, ai tender behet shume me i arritshem. Dhe nese dikush
u perjashtua per "dokumentacion me te dhena te rreme", e di me ke ke punen.

KPP-ja (kpp.al) nuk arrihet nga ky mjedis — WAF-i i tyre refuzon kerkesat e
serverit. Ky modul e zevendeson pjeserisht me burimin e APP-se, qe eshte i hapur.

Gjithcka ruhet ne cache: PDF-i dhe teksti i OCR-se. Vetem vendimet e reja
perpunohen cdo dite.
"""
from __future__ import annotations

import html
import json
import logging
import os
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date

log = logging.getLogger(__name__)

BAZA = "https://www.app.gov.al"
LISTA = ("https://www.app.gov.al/transparenca/vendime-të-app/"
         "vendime-për-operatorët-ekonomikë/")
UA = {"User-Agent": "pm-gjuetari/2.0 (+https://teknoservis.al)"}

# Rritet sa here ndryshojne rregullat e leximit, qe cache-i te rilexohet pa OCR te ri.
VERSIONI_PARSERIT = 2

# OCR-ja i ngaterron shkronjat me theks; keto i kthejme ne shqip te lexueshem
# Radha ka rendesi: fjalet e plota ndreqen PARA shkronjave te vecanta.
ZEVENDESIME = (
    ("géllime", "qëllime"), ("gëllime", "qëllime"), ("géllim", "qëllim"), ("gëllim", "qëllim"),
    ("fugi", "fuqi"), ("fuqgi", "fuqi"), ("paragitje", "paraqitje"), ("paragit", "paraqit"),
    ("shogéri", "shoqëri"), ("shogëri", "shoqëri"), ("shogqëri", "shoqëri"),
    ("kérkes", "kërkes"), ("pérjasht", "përjasht"), ("kualifikimi", "kualifikimi"),
    ("é", "ë"), ("è", "ë"), ("ê", "ë"), ("¢", "ç"), ("¢", "ç"),
)

RX_NIPT = re.compile(r"\bNIPT\s*[:\-]?\s*([A-Z]\s?\d{8}\s?[A-Z])", re.I)
# Forma me e besueshme: nje emer ne thonjeza i ndjekur nga shpk/sha
THONJ = r"[\u201c\u201d\u00ab\u00bb\"'\u2018\u2019]"
RX_EMER_ME_FORME = re.compile(
    THONJ + r"\s*([^\n" + "\u201c\u201d\"'" + r"]{2,55}?)\s*" + THONJ +
    r"\s*,?\s*(?:shpk|sh\.?\s?p\.?\s?k|sha|sh\.?\s?a)\b", re.I)
RX_OPERATOR = re.compile(r"operator(?:in|i|it)\s+ekonomik\s*" + THONJ + r"?\s*"
                         r"([^\n,;]{2,55}?)\s*" + THONJ + r"?\s*"
                         r"(?:shpk|sh\.?\s?p\.?\s?k|sha|sh\.?\s?a|,|me\s+NIPT)", re.I)
RX_SHOQERI = re.compile(r"shoq[eë]ri[ns]?[eë]?\s*" + THONJ + r"([^\n" + "\u201c\u201d\"'" + r"]{2,55})" + THONJ, re.I)
# fjale qe nuk jane emra firmash
JO_EMER = re.compile(r"^(nga lista|ndaj t|list[eë]|operator[eë]t|procedim|t[eë] cilit)", re.I)
RX_PERIUDHA = re.compile(r"peri[uy]dh[eë]\s*(?:prej\s*)?(\d+)\s*\(?\s*\w*\s*\)?\s*(vjet|vite|muaj)", re.I)
RX_ARSYEJA = re.compile(r"p[eë]r\s+((?:keqinformim|paraqitje|mospjes[eë]marrje|t[eë]rheqje|"
                        r"mosp[eë]rmbushje|falsifik|dok[^.\n]{0,70})[^.\n]{0,90})", re.I)
RX_GJYKATA = re.compile(r"(pezullim\w*|rr[eë]zim\w*|shfuqizim\w*|l[eë]n[eë]\s+n[eë]\s+fuqi)", re.I)
RX_VENDIMI = re.compile(r"Vendimi[nt]?\s*Nr\.?\s*(\d+)[^0-9]{0,12}dat[eë]\s*(\d{2}\.\d{2}\.\d{4})", re.I)


def pastro(t: str) -> str:
    for a, b in ZEVENDESIME:
        t = t.replace(a, b)
    return re.sub(r"[ \t]+", " ", t)


@dataclass(slots=True)
class Perjashtim:
    nr: str
    data: str
    operatori: str
    nipt: str
    periudha: str
    arsyeja: str
    gjykata: str
    dokumenti: str
    besueshmeria: str = "Medium"   # OCR — jo tekst i mirefillte
    skedari: str = ""

    @property
    def viti(self) -> int:
        try:
            return int(self.data.split(".")[-1])
        except (ValueError, IndexError):
            return 0


def _merr(url: str, timeout: int = 90) -> bytes:
    q = urllib.parse.quote(url, safe=":/?=&")
    return urllib.request.urlopen(urllib.request.Request(q, headers=UA), timeout=timeout).read()


def lista_e_vendimeve(nga_viti: int = 2024) -> list[tuple[str, str, str]]:
    """Kthen [(data_sortuese, titulli, url_i_dokumentit)] nga faqja e APP-se."""
    try:
        s = _merr(LISTA).decode("utf-8", "replace")
    except Exception as e:
        log.error("Faqja e vendimeve nuk u lexua: %s", e)
        return []
    pa = re.findall(r'<a[^>]+href="([^"]+DownloadDoc[^"]*)"[^>]*>\s*(?:<[^>]+>\s*)*'
                    r'([^<]{0,90}Vendimin Nr[^<]{0,40})', s, re.S)
    out: list[tuple[str, str, str]] = []
    for h, t in pa:
        t = html.unescape(t).strip()
        m = re.search(r"date\s*(\d{2})\.(\d{2})\.(\d{4})", t)
        if not m or int(m.group(3)) < nga_viti:
            continue
        url = html.unescape(h)
        if url.startswith("/"):
            url = BAZA + url
        out.append((f"{m.group(3)}{m.group(2)}{m.group(1)}", t, url))
    out.sort(reverse=True)
    log.info("Vendime per operatoret nga %s e tutje: %s", nga_viti, len(out))
    return out


def _id_i_dokumentit(url: str) -> str:
    m = re.search(r"documentId=([0-9a-f\-]{8,})", url, re.I)
    return m.group(1) if m else re.sub(r"\W+", "", url)[-24:]


def _ocr(pdf: str, dosja: str) -> str:
    """Kthen tekstin; perdor OCR vetem nese PDF-i s'ka tekst te mirefillte."""
    try:
        from pypdf import PdfReader
        t = "\n".join((p.extract_text() or "") for p in PdfReader(pdf).pages)
        if len(t.strip()) > 300:
            return t
    except Exception:
        pass
    me_perkohshem = tempfile.mkdtemp(dir=dosja)
    try:
        subprocess.run(["pdftoppm", "-r", "200", "-png", pdf,
                        os.path.join(me_perkohshem, "f")], check=False, timeout=180)
        pjeset = []
        for png in sorted(os.listdir(me_perkohshem)):
            if not png.endswith(".png"):
                continue
            rr = subprocess.run(["tesseract", os.path.join(me_perkohshem, png), "stdout",
                                 "-l", "ita+eng", "--psm", "6"],
                                capture_output=True, text=True, timeout=180)
            pjeset.append(rr.stdout)
        return "\n".join(pjeset)
    except Exception as e:
        log.warning("OCR deshtoi per %s: %s", pdf, e)
        return ""
    finally:
        for f in os.listdir(me_perkohshem):
            try:
                os.unlink(os.path.join(me_perkohshem, f))
            except OSError:
                pass
        try:
            os.rmdir(me_perkohshem)
        except OSError:
            pass


def analizo_tekstin(t: str, url: str, titulli: str) -> Perjashtim | None:
    t = pastro(t)
    mv = RX_VENDIMI.search(t)
    mt = re.search(r"Nr\.?\s*(\d+),?\s*date\s*(\d{2}\.\d{2}\.\d{4})", titulli)
    nr = (mv.group(1) if mv else (mt.group(1) if mt else ""))
    dt = (mv.group(2) if mv else (mt.group(2) if mt else ""))

    emri = ""
    for rx in (RX_EMER_ME_FORME, RX_OPERATOR, RX_SHOQERI):
        for m in rx.finditer(t):
            kandidat = re.sub(r"\s+", " ", m.group(1)).strip(" ,.:;\u201c\u201d\"'")
            if len(kandidat) >= 2 and not JO_EMER.match(kandidat):
                emri = kandidat
                break
        if emri:
            break
    nipt = ""
    mn = RX_NIPT.search(t)
    if mn:
        nipt = re.sub(r"\s+", "", mn.group(1)).upper()
    per = ""
    mp = RX_PERIUDHA.search(t)
    if mp:
        per = f"{mp.group(1)} {mp.group(2).lower()}"
    ars = ""
    ma = RX_ARSYEJA.search(t)
    if ma:
        ars = re.sub(r"\s+", " ", ma.group(1)).strip()[:150]
    gjy = ""
    mg = RX_GJYKATA.search(t)
    if mg and "Gjykat" in t:
        gjy = mg.group(1).lower()

    if not emri and not nipt:
        return None
    return Perjashtim(nr=nr, data=dt, operatori=emri, nipt=nipt, periudha=per,
                      arsyeja=ars, gjykata=gjy, dokumenti=url)


def mblidh(dosja_cache: str, nga_viti: int = 2024, maksimumi: int = 40) -> list[Perjashtim]:
    """Shkarkon, kthen ne tekst dhe analizon vendimet e reja. Idempotente."""
    os.makedirs(dosja_cache, exist_ok=True)
    indeksi = os.path.join(dosja_cache, "indeksi.json")
    ruajtur: dict[str, dict] = {}
    if os.path.exists(indeksi):
        try:
            with open(indeksi, encoding="utf-8") as f:
                ruajtur = json.load(f)
        except Exception:
            ruajtur = {}

    # Rilexo nga cache-i cdo vendim qe u analizua me nje version me te vjeter
    # te rregullave. Pa OCR te ri — teksti eshte tashme i ruajtur.
    rilexuar = 0
    for kid, v in list(ruajtur.items()):
        if v.get("versioni") == VERSIONI_PARSERIT:
            continue
        txt = os.path.join(dosja_cache, f"{kid}.txt")
        if not os.path.exists(txt):
            continue
        try:
            with open(txt, encoding="utf-8") as f:
                t = f.read()
        except OSError:
            continue
        pp = analizo_tekstin(t, v.get("dokumenti", ""), v.get("nr", ""))
        if pp:
            pp.skedari = os.path.basename(txt)
            d = asdict(pp)
            d["versioni"] = VERSIONI_PARSERIT
            d["nr"] = pp.nr or v.get("nr", "")
            d["data"] = pp.data or v.get("data", "")
            ruajtur[kid] = d
        else:
            v["versioni"] = VERSIONI_PARSERIT
        rilexuar += 1
    if rilexuar:
        log.info("U rilexuan nga cache-i %s vendime me rregullat e reja.", rilexuar)

    te_rejat = 0
    for _, titulli, url in lista_e_vendimeve(nga_viti):
        kid = _id_i_dokumentit(url)
        if kid in ruajtur:
            continue
        if te_rejat >= maksimumi:
            log.info("U ndal te %s vendime te reja; pjesa tjeter neser.", maksimumi)
            break
        pdf = os.path.join(dosja_cache, f"{kid}.pdf")
        txt = os.path.join(dosja_cache, f"{kid}.txt")
        try:
            if not os.path.exists(pdf):
                with open(pdf, "wb") as f:
                    f.write(_merr(url))
            if os.path.exists(txt):
                with open(txt, encoding="utf-8") as f:
                    t = f.read()
            else:
                t = _ocr(pdf, dosja_cache)
                with open(txt, "w", encoding="utf-8") as f:
                    f.write(t)
        except Exception as e:
            log.warning("Vendimi %s nuk u lexua: %s", titulli[:40], e)
            continue
        p = analizo_tekstin(t, url, titulli)
        if p:
            p.skedari = os.path.basename(txt)
            ruajtur[kid] = asdict(p) | {"versioni": VERSIONI_PARSERIT}
        else:
            ruajtur[kid] = {"nr": "", "data": "", "operatori": "", "nipt": "",
                            "periudha": "", "arsyeja": "", "gjykata": "",
                            "dokumenti": url, "besueshmeria": "Low", "skedari": "",
                            "versioni": VERSIONI_PARSERIT}
        te_rejat += 1

    with open(indeksi, "w", encoding="utf-8") as f:
        json.dump(ruajtur, f, ensure_ascii=False, indent=1)
    te_gjitha = [Perjashtim(**{k: val for k, val in v.items() if k != "versioni"})
                 for v in ruajtur.values() if v.get("operatori") or v.get("nipt")]
    # nje vendim i vetem mund te kete disa dokumente; mbaj me te plotin per cdo celes
    sipas_celesit: dict[str, Perjashtim] = {}
    for x in te_gjitha:
        celesi = (x.nipt or normalizo_emrin(x.operatori)) + "|" + x.nr
        e_vjetra = sipas_celesit.get(celesi)
        pikë = len(x.arsyeja) + len(x.periudha) + len(x.operatori)
        if e_vjetra is None or pikë > len(e_vjetra.arsyeja) + len(e_vjetra.periudha) + len(e_vjetra.operatori):
            sipas_celesit[celesi] = x
    out = list(sipas_celesit.values())
    log.info("Përjashtime të njohura: %s (të reja sot: %s)", len(out), te_rejat)
    return out


# ------------------------------------------------------------------ lidhja
def normalizo_emrin(e: str) -> str:
    t = re.sub(r"[\"'`“”]", "", (e or "").lower())
    t = re.sub(r"\b(shpk|sh\.?p\.?k|sha|sh\.?a|ltd|srl)\b\.?", "", t)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9ëç ]+", " ", t)).strip()


def lidh_me_fituesit(perjashtimet: list[Perjashtim], procedurat) -> dict[str, Perjashtim]:
    """NIPT ose emër -> përjashtimi, për fituesit që njohim nga APP-ja."""
    nga_nipt = {p.nipt: p for p in perjashtimet if p.nipt}
    nga_emri = {normalizo_emrin(p.operatori): p for p in perjashtimet if p.operatori}
    gjetur: dict[str, Perjashtim] = {}
    for pr in procedurat:
        if not pr.ka_fitues:
            continue
        p = nga_nipt.get(pr.nipt.strip().upper()) or nga_emri.get(normalizo_emrin(pr.fituesi))
        if p:
            gjetur[pr.fituesi.strip()] = p
    if gjetur:
        log.info("Fitues të njohur që janë përjashtuar: %s", len(gjetur))
    return gjetur
