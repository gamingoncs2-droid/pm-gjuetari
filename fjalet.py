#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gjuetari i fjalëve — teknoservis.al

Çdo të hënë:
  1. Nga Search Console: çfarë kërkuan njerëzit këtë javë, cila fjalë u përdor
     më shumë, çfarë u ngjit, çfarë ra, çfarë doli për herë të parë.
  2. Nga vetë Google: si i shkruajnë njerëzit këto gjëra. Merr sugjerimet që
     del Google kur dikush shkruan "servis printerash..." dhe i krahason me
     javën e kaluar — çfarë është e re aty është trend që po lind.
  3. Thotë cilat nga ato fjalë nuk kanë faqe te sajti.

Punon në GitHub Actions. Nuk gërvisht rezultatet e Google — përdor API-n
zyrtare të Search Console dhe endpoint-in publik të sugjerimeve.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

SITE = os.environ.get("GSC_SITE") or "sc-domain:teknoservis.al"
TOKEN = os.environ.get("TG_TOKEN", "")
CHAT = os.environ.get("TG_CHAT", "")
SA_JSON = os.environ.get("GCP_SA_JSON", "")

GJENDJA = "data/fjalet.json"
RRENJA = "faqja"

# Nga keto fjale nisemi per te pyetur Google-in se si i shkruajne njerezit.
FARAT = [
    "servis printerash tirane",
    "riparim printeri tirane",
    "toner printeri",
    "boje printeri",
    "kartuce printeri",
    "fotokopje tirane",
    "servis laptopi tirane",
    "riparim laptopi tirane",
    "servis kompjuteri tirane",
    "instalim kamerash tirane",
    "mirembajtje printerash",
    # Faqet sipas shenjes ("printeri ben zhurme") sjellin 10 here me shume se
    # faqet sipas kodit ("Xerox 3200 LSU error"): 7.29 shfaqje per faqe kunder
    # 0.70. Prandaj korrim shenjat ashtu si i shkruan njeriu.
    "printeri nuk",
    "printeri ben",
    "fotokopja nuk",
    "laptopi nuk",
]

# Qytete jashte tregut tone — sugjerimet me to nuk na hyjne ne pune.
JASHTE_TREGUT = {
    "skopje", "bitola", "tetovo", "ohrid", "prilep", "kumanovo", "veles",
    "strumica", "stip", "kavadarci", "aerodrom", "kisela", "voda",
    "prishtine", "prishtina", "gjilan", "ferizaj", "peje", "gjakove",
    "mitrovice", "drenas", "dragodan", "fushe", "kosove", "kosovo",
    "beograd", "zagreb", "osijek", "sarajevo", "podgorica", "athina",
    "surabaya", "jakarta", "bandung", "terdekat", "jogja", "malang",
    "kolkata", "bahawalpur", "lahore", "karachi", "delhi", "mumbai",
}

# Nje sugjerim e mbajme vetem nese flet per punen tone — ndryshe hyn
# "toner and moisturizer" e gjera te tilla.
TONAT = {
    "printer", "printeri", "printerash", "printera", "printim", "printimi",
    "toner", "tonera", "toneri", "boje", "bojra", "kartuce", "kartuca",
    "fotokopje", "fotokopja", "fotokopjeve", "kopje", "skaner", "skanim",
    "laptop", "laptopi", "laptopash", "kompjuter", "kompjuteri", "kompjuterash",
    "servis", "riparim", "riparime", "mirembajtje", "kamera", "kamerash",
    "hp", "canon", "epson", "brother", "xerox", "kyocera", "ricoh", "samsung",
    "lexmark", "sharp", "konica", "minolta", "oki", "pantum",
}

# "toner" do te thote edhe krem fytyre — keto fjale e nxjerrin frazen jashte.
JO_TONAT = {
    "moisturizer", "serum", "skin", "face", "hair", "cream", "aha", "bha",
    "niacinamide", "acne", "rose", "micellar", "cleanser", "lotion", "spray",
    "lyrics", "song", "music", "movie", "film", "gif", "meme", "game",
    "recipe", "hotel", "aruba", "language", "meaning", "translate", "wiki",
    "muscle", "tone", "toning", "workout", "body",
    # "printer uk amazon", "printer tesco uk" — dyqane te huaj, jo tregu yne
    "amazon", "ebay", "tesco", "argos", "currys", "walmart", "alibaba",
    "deals", "sale", "offers", "reviews", "jobs", "brands", "filament",
    "nukkad",
}

SHKRONJAT = "abcdefghijklmnoprstuvz"   # alfabeti shqip, pa ato qe s'nisin fjale

NDALESA = set(
    "ne te per me nga dhe apo ose si sa ku kur cfare nje nuk eshte ka ja "
    "i e a ai ajo ato kjo ky im ime tek te tirane tirana shqiperi al com www "
    "near me in of the for and".split()
)


# ──────────────────────────── ndihmëse ───────────────────────────────

def pa_theks(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("ç", "c").replace("ë", "e")


def fjalet_e(q: str) -> list[str]:
    return [w for w in re.findall(r"[a-zçë0-9]+", q.lower())
            if len(w) > 2 and pa_theks(w) not in NDALESA]


def dergo(teksti: str) -> None:
    if not (TOKEN and CHAT):
        print(teksti)
        return
    for pjesa in ndaje(teksti, 3800):
        try:
            te_dhenat = urllib.parse.urlencode({
                "chat_id": CHAT, "text": pjesa,
                "parse_mode": "HTML", "disable_web_page_preview": "true",
            }).encode()
            urllib.request.urlopen(
                urllib.request.Request(
                    f"https://api.telegram.org/bot{TOKEN}/sendMessage", te_dhenat),
                timeout=30).read()
            time.sleep(0.4)
        except Exception as gabimi:
            print(f"Telegrami nuk shkoi: {gabimi}", file=sys.stderr)


def ndaje(teksti: str, kufiri: int) -> list[str]:
    if len(teksti) <= kufiri:
        return [teksti]
    pjeset, tani = [], ""
    for rreshti in teksti.split("\n"):
        if len(tani) + len(rreshti) + 1 > kufiri:
            pjeset.append(tani)
            tani = ""
        tani += rreshti + "\n"
    if tani.strip():
        pjeset.append(tani)
    return pjeset


def lexo() -> dict:
    try:
        with open(GJENDJA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def ruaj(g: dict) -> None:
    os.makedirs(os.path.dirname(GJENDJA), exist_ok=True)
    with open(GJENDJA, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, indent=1)


# ───────────────────────── Search Console ────────────────────────────

def gsc():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    kred = service_account.Credentials.from_service_account_info(
        json.loads(SA_JSON),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return build("searchconsole", "v1", credentials=kred, cache_discovery=False)


def merr(svc, nga: str, deri: str, rreshta: int = 1000):
    trupi = {"startDate": nga, "endDate": deri, "dimensions": ["query"],
             "rowLimit": rreshta, "dataState": "all"}
    return svc.searchanalytics().query(siteUrl=SITE, body=trupi).execute().get("rows", [])


# ──────────────────── si i shkruajnë njerëzit ────────────────────────

_HESHTJE_RRESHT = 0


def sugjerimet(fjala: str) -> list[str] | None:
    """Çfarë të propozon Google kur fillon të shkruash këtë.

    Kthen None kur Google nuk u përgjigj fare (na ndaloi ose ra lidhja).
    None dhe listë bosh nuk janë e njëjta gjë: bosh do të thotë 'pyeta dhe
    s'ka asgjë', None do të thotë 'nuk e dimë'. Ngatërrimi i tyre prodhon
    trende të rreme javën tjetër.
    """
    global _HESHTJE_RRESHT
    adresa = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "sq", "gl": "al", "q": fjala})
    # Nese Google na ka ndaluar fare, mos humb kohe duke provuar perseri:
    # 276 pyetje x 9 sekonda pritje e kalojne afatin e punes.
    prova_max = 1 if _HESHTJE_RRESHT >= 12 else 3
    for prova in range(prova_max):
        try:
            kerkesa = urllib.request.Request(adresa, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(kerkesa, timeout=15) as p:
                te_dhenat = json.loads(p.read().decode("utf-8", "replace"))
            gjetur = [s.strip().lower() for s in te_dhenat[1] if isinstance(s, str)]
            _HESHTJE_RRESHT = 0
            return [s for s in gjetur if e_jona(s)]
        except Exception:
            if prova < prova_max - 1:
                time.sleep(3 * (prova + 1))
    _HESHTJE_RRESHT += 1
    return None


# ─────────────── A është kjo frazë nga tregu ynë? ───────────────
# Thirrja i thotë Google-it "shqip, Shqipëri", po fara në anglisht
# ("printer toner") e tërheq indeksin botëror: na kthehet "printer toner
# geelong" (Australi) dhe "gst rate" (Indi). Prandaj nuk mjafton të pyesim;
# duhet parë vetë fraza.
#
# Rregulli: një frazë angleze e pastër, pa asnjë shenjë shqipe, pa vend
# shqiptar dhe pa model pajisjeje, nuk është e jona — përveç kur Search
# Console e ka parë vërtet. Ajo është e dhënë e tregut tonë, jo hamendje,
# dhe mbi të filtri mëson vetë javë pas jave.

SHENJA_SHQIPE = {
    "printeri", "printerash", "printera", "printimi", "printim",
    "toneri", "tonera", "boje", "bojra", "bojë", "kartuce", "kartuca",
    "fotokopje", "fotokopja", "fotokopjeve", "kopje", "kopja",
    "skaneri", "skanim", "skanimi", "laptopi", "laptopash",
    "kompjuteri", "kompjuterash", "kompjutera", "servis", "servisi",
    "riparim", "riparimi", "riparime", "mirembajtje", "kamerash", "kamera",
    "letra", "letre", "ngjyra", "ngjyrat", "shqip", "shqiperi", "cmimi",
    "cmim", "blej", "shitje", "perdorur", "zyra", "zyre", "nuk", "sdo",
}
VENDET_TONA = {
    "tirane", "tirana", "durres", "vlore", "shkoder", "elbasan", "fier",
    "korce", "berat", "lushnje", "kavaje", "kamez", "sarande", "pogradec",
    "gjirokaster", "lezhe", "kukes", "peshkopi", "kruje", "shqiperi",
}

def _model_pajisjeje(fraza: str) -> bool:
    """p.sh. 'xerox 3025', 'l3210', 'dcp l2540dw' — kerkese per nje model."""
    return bool(re.search(r"[a-z]{1,4}[- ]?\d{3,4}[a-z]{0,3}\b", fraza.lower()))

def _te_vertetat_nga_console() -> set:
    """Fraza qe Search Console i ka pare vertet. Keto s'i gjykojme me."""
    out = set()
    for shtegu in ("data/afer_majes.json", "data/fjalet_console.json"):
        try:
            with open(shtegu, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception:
            continue
        for celesi in ("ne_faqen_e_pare_pa_klikime", "ne_prag", "tashme_lart"):
            for x in d.get(celesi, []) or []:
                k = (x.get("kerkimi") or "").strip().lower()
                if k:
                    out.add(k)
    return out

_PROVUARA = None

def nga_tregu_yne(fraza: str) -> bool:
    global _PROVUARA
    if _PROVUARA is None:
        _PROVUARA = _te_vertetat_nga_console()
    f = fraza.lower().strip()
    if f in _PROVUARA:
        return True
    fjalet = [pa_theks(w) for w in re.findall(r"[a-zçë]+", f)]
    if any(w in SHENJA_SHQIPE or w in VENDET_TONA for w in fjalet):
        return True
    return _model_pajisjeje(f)


def e_jona(fraza: str) -> bool:
    """A flet kjo frazë për punën tonë?"""
    fjalet = [pa_theks(w) for w in re.findall(r"[a-zçë]+", fraza.lower())]
    if any(w in JO_TONAT or w in JASHTE_TREGUT for w in fjalet):
        return False
    if not any(w in TONAT for w in fjalet):
        return False
    return nga_tregu_yne(fraza)


def korrja() -> dict[str, dict[str, int]]:
    """Për çdo farë: çdo mënyrë shkrimi dhe në ç'vend e nxjerr Google.

    Vendi ka rëndësi: Google i rendit sugjerimet sipas sa kërkohen. Nëse një
    frazë ngjitet nga vendi 7 në vendin 2, kërkesa për të po rritet. Kjo është
    e vetmja matje falas që kemi — Trends i bllokon serverat.
    """
    gjithe: dict[str, dict[str, int]] = {}
    for fara in FARAT:
        vendet: dict[str, int] = {}

        pergjigje, heshtje = 0, 0

        def shto(lista: list[str] | None) -> None:
            nonlocal pergjigje, heshtje
            if lista is None:
                heshtje += 1
                return
            pergjigje += 1
            for vendi, s in enumerate(lista, 1):
                # mbaj vendin më të mirë ku e kemi parë
                if s not in vendet or vendi < vendet[s]:
                    vendet[s] = vendi

        shto(sugjerimet(fara))
        time.sleep(0.8)
        for shkronja in SHKRONJAT:
            shto(sugjerimet(f"{fara} {shkronja}"))
            time.sleep(0.8)

        # Nese me shume se gjysma e pyetjeve mbeten pa pergjigje, kjo fare
        # nuk u mat — mos e ruaj, qe te mos duket se frazat u zhduken.
        if heshtje > pergjigje:
            print(f"  {fara}: Google s'u përgjigj ({heshtje} nga {heshtje + pergjigje}) — lihet siç ishte")
        else:
            gjithe[fara] = vendet
            print(f"  {fara}: {len(vendet)} mënyra shkrimi")
    return gjithe


def vendet_e_vjetra(ruajtur) -> dict[str, dict[str, int]]:
    """Lexon gjendjen e javës së kaluar, edhe kur ishte ruajtur si listë."""
    dalja: dict[str, dict[str, int]] = {}
    for fara, vlera in (ruajtur or {}).items():
        if isinstance(vlera, dict):
            dalja[fara] = {k: int(v) for k, v in vlera.items()}
        elif isinstance(vlera, list):
            # formati i vjetër: e dinim që ishte aty, po jo në ç'vend
            dalja[fara] = {s: 0 for s in vlera}
    return dalja


# ───────────────────────── faqet e sajtit ────────────────────────────

def slugs() -> list[str]:
    gjetur = []
    for rrenja, _, skedaret in os.walk(RRENJA):
        if "index.html" in skedaret:
            gjetur.append(pa_theks(rrenja[len(RRENJA):].replace(os.sep, "/")))
    return gjetur


def ka_faqe(fraza: str, lista: list[str]) -> bool:
    fj = [pa_theks(w) for w in fjalet_e(fraza)][:2]
    if not fj:
        return True
    return any(all(w in s for w in fj) for s in lista)


# ──────────────────────────── kryesorja ──────────────────────────────

def main() -> int:
    if not SA_JSON.strip():
        print("Mungon GCP_SA_JSON.")
        return 0

    e_vjetra = lexo()
    svc = gsc()

    fund = dt.date.today() - dt.timedelta(days=3)
    fillim = fund - dt.timedelta(days=6)
    fund_para = fillim - dt.timedelta(days=1)
    fillim_para = fund_para - dt.timedelta(days=6)

    try:
        tani = merr(svc, fillim.isoformat(), fund.isoformat())
        para = merr(svc, fillim_para.isoformat(), fund_para.isoformat())
    except Exception as gabimi:
        dergo(f"<b>Gjuetari i fjalëve</b>\n\nGoogle nuk u përgjigj:\n{gabimi}")
        return 1

    tani_d = {r["keys"][0]: r for r in tani}
    para_d = {r["keys"][0]: r for r in para}

    # ── fjala me e perdorur e javes ──
    numri = collections.Counter()
    for q, r in tani_d.items():
        for w in fjalet_e(q):
            numri[pa_theks(w)] += r["impressions"]
    me_te_perdorurat = numri.most_common(10)

    # ── cfare u ngjit, cfare ra, cfare doli e re ──
    te_reja = sorted(
        [(q, r["impressions"], r["position"]) for q, r in tani_d.items()
         if q not in para_d and r["impressions"] >= 3],
        key=lambda x: -x[1])[:10]

    u_ngjiten = sorted(
        [(q, para_d[q]["impressions"], r["impressions"])
         for q, r in tani_d.items()
         if q in para_d and r["impressions"] >= para_d[q]["impressions"] + 5],
        key=lambda x: -(x[2] - x[1]))[:8]

    ranë = sorted(
        [(q, para_d[q]["impressions"], r["impressions"])
         for q, r in tani_d.items()
         if q in para_d and para_d[q]["impressions"] >= r["impressions"] + 5],
        key=lambda x: -(x[1] - x[2]))[:6]

    # ── si i shkruajne njerezit, dhe cfare eshte e re ──
    print("Po pyes Google-in si i shkruajnë njerëzit...")
    korr = korrja()
    korr_i_vjeter = vendet_e_vjetra(e_vjetra.get("sugjerimet", {}))
    lista_slug = slugs()

    te_reja_sug = []
    u_ngjit_sug: list[tuple[str, int, int]] = []
    ra_sug: list[tuple[str, int, int]] = []
    for fara, vendet in korr.items():
        e_vjeter = korr_i_vjeter.get(fara, {})
        for s, vendi in vendet.items():
            if not e_vjeter:
                continue
            if s not in e_vjeter:
                te_reja_sug.append(s)
                continue
            para = e_vjeter[s]
            if para <= 0:          # formati i vjetër nuk e mbante vendin
                continue
            if para - vendi >= 2:
                u_ngjit_sug.append((s, para, vendi))
            elif vendi - para >= 3:
                ra_sug.append((s, para, vendi))
    u_ngjit_sug.sort(key=lambda x: -(x[1] - x[2]))
    ra_sug.sort(key=lambda x: -(x[2] - x[1]))

    # Sa menyra shkrimi gjithsej, dhe cilat s'kane faqe
    te_gjitha = sorted({s for vendet in korr.values() for s in vendet})
    pa_faqe = [s for s in te_gjitha
               if not ka_faqe(s, lista_slug) and len(fjalet_e(s)) >= 2][:15]

    # ── raporti ──
    r = [f"Java {fillim:%d.%m} → {fund:%d.%m}", ""]

    if me_te_perdorurat:
        r.append("── Fjalët më të përdorura këtë javë ──")
        for w, sa in me_te_perdorurat:
            r.append(f"• {w} — u shfaq te {sa} kërkime")

    if te_reja:
        r.append("")
        r.append("── Kërkime që dolën për herë të parë ──")
        for q, shf, poz in te_reja:
            r.append(f"• {q} — {shf} shfaqje, vendi {poz:.1f}")

    if u_ngjiten:
        r.append("")
        r.append("── Po kërkohen më shumë se javën e kaluar ──")
        for q, p, t in u_ngjiten:
            r.append(f"• {q}: {p} → {t}")

    if ranë:
        r.append("")
        r.append("── Po kërkohen më pak ──")
        for q, p, t in ranë:
            r.append(f"• {q}: {p} → {t}")

    if u_ngjit_sug:
        r.append("")
        r.append("── Po i kërkojnë më shumë (ngjitën te sugjerimet e Google) ──")
        for s, para, tani_v in u_ngjit_sug[:8]:
            r.append(f"• {s}: vendi {para} → {tani_v}")

    if ra_sug:
        r.append("")
        r.append("── Po i kërkojnë më pak ──")
        for s, para, tani_v in ra_sug[:5]:
            r.append(f"• {s}: vendi {para} → {tani_v}")

    if te_reja_sug:
        r.append("")
        r.append("── Mënyra të reja si po i shkruajnë te Google ──")
        for s in sorted(set(te_reja_sug))[:12]:
            r.append(f"• {s}")
    elif not korr_i_vjeter:
        r.append("")
        r.append(f"── U mblodhën {len(te_gjitha)} mënyra shkrimi ──")
        r.append("Javën tjetër të them cilat janë të reja.")

    if pa_faqe:
        r.append("")
        r.append("── Këto i kërkojnë, po s'kemi faqe ──")
        for s in pa_faqe:
            r.append(f"• {s}")

    dergo("<b>Gjuetari i fjalëve</b>\n\n" + "\n".join(r))

    # Farat qe s'u maten kete jave mbajne vendet e javes se kaluar, qe baza
    # te mos humbase dhe javen tjeter te mos duken te gjitha si "te reja".
    per_ruajtje = dict(korr_i_vjeter)
    per_ruajtje.update(korr)

    ruaj({
        "java": fund.isoformat(),
        "sugjerimet": per_ruajtje,
        "fjalet_kryesore": me_te_perdorurat,
        "pa_faqe": pa_faqe,
    })

    print(f"kërkime këtë javë: {len(tani_d)} · mënyra shkrimi: {len(te_gjitha)} · "
          f"të reja: {len(set(te_reja_sug))} · pa faqe: {len(pa_faqe)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
