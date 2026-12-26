#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lidhësi automatik — teknoservis.al

Çdo natë:
  1. Pyet Google Search Console për çfarë po dalim dhe në cilin vend.
  2. Merr temat ku jemi vendi 4-15 — aty ku një shtytje e vogël bën punë.
  3. Google na thotë vetë cilën faqe e nxjerr për atë temë.
  4. Gjen faqet e tjera që e përmendin atë temë pa e lidhur, dhe u vë lidhjen.
  5. E ngarkon vetë te hostingu dhe mat javën tjetër nëse u ngjit.

Nuk shkruan tekst të ri dhe nuk prek asgjë brenda lidhjeve, menysë a fundit
të faqes. Vetëm shton lidhje aty ku teksti tashmë e thotë atë fjalë.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

SITE = os.environ.get("GSC_SITE") or "sc-domain:teknoservis.al"
TOKEN = os.environ.get("TG_TOKEN", "")
CHAT = os.environ.get("TG_CHAT", "")
SA_JSON = os.environ.get("GCP_SA_JSON", "")

RRENJA = "faqja"
GJENDJA = "data/lidhesi.json"

POZ_MIN, POZ_MAX = 3.4, 15.0   # afër faqes 1, po jo aty
SHFAQJE_MIN = 5                # injoro temat pa kërkesë të vërtetë
MAX_GJITHSEJ = 10              # sa lidhje të reja në një natë
MAX_PER_FAQE = 2               # sa lidhje të reja nga e njëjta faqe
MAX_PER_TEME = 3               # sa faqe të reja të lidhen me të njëjtën temë
MAX_PER_TEME_GJITHSEJ = 8      # sa lidhje mund të mbledhë një faqe gjithsej
PRIT_DITE = 7                  # sa ditë pritet matja para se ta shtyjmë sërish

NDALESA = set(
    "ne te per me nga dhe apo ose si sa ku kur cfare nje i e a ai ajo "
    "tirane tirana shqiperi al com www http https".split()
)


# ───────────────────────────── ndihmëse ──────────────────────────────

def pa_theks(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("ç", "c").replace("ë", "e")


def fjale_kuptimplota(q: str) -> list[str]:
    return [
        w for w in re.findall(r"[a-zçë0-9]+", q.lower())
        if len(w) > 3 and pa_theks(w) not in NDALESA
    ]


def dergo(teksti: str) -> None:
    if not (TOKEN and CHAT):
        print(teksti)
        return
    try:
        te_dhenat = urllib.parse.urlencode({
            "chat_id": CHAT, "text": teksti,
            "parse_mode": "HTML", "disable_web_page_preview": "true",
        }).encode()
        urllib.request.urlopen(
            urllib.request.Request(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage", te_dhenat),
            timeout=30,
        ).read()
    except Exception as gabimi:
        print(f"Telegrami nuk shkoi: {gabimi}", file=sys.stderr)


def lexo_gjendjen() -> dict:
    try:
        with open(GJENDJA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"shtyrjet": [], "te_bera": []}


def ruaj_gjendjen(g: dict) -> None:
    os.makedirs(os.path.dirname(GJENDJA), exist_ok=True)
    with open(GJENDJA, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, indent=1)


# ───────────────────────────── Google ────────────────────────────────

def gsc():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    kredencialet = service_account.Credentials.from_service_account_info(
        json.loads(SA_JSON),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"],
    )
    return build("searchconsole", "v1", credentials=kredencialet, cache_discovery=False)


def merr(svc, nga: str, deri: str, dimensionet: list[str], rreshta: int = 2000):
    trupi = {"startDate": nga, "endDate": deri, "dimensions": dimensionet,
             "rowLimit": rreshta, "dataState": "all"}
    return svc.searchanalytics().query(siteUrl=SITE, body=trupi).execute().get("rows", [])


# ──────────────────────── puna mbi faqet ─────────────────────────────

# Brenda ketyre nuk preket asgje.
JASHTE = {"a", "script", "style", "title", "head", "nav", "header", "footer",
          "button", "select", "option", "textarea", "h1", "noscript", "svg"}

NDAJ = re.compile(r"(<[^>]+>)")
EMRI_I_TAGUT = re.compile(r"<\s*(/?)\s*([a-zA-Z0-9]+)")


JASHTE_PERMBAJTJES = {"header", "nav", "footer", "head"}


def shto_lidhjen(html: str, fraza: str, shtegu: str) -> tuple[str, str]:
    """Vë lidhjen te shfaqja e parë e frazës që është tekst i lirë.

    Kthen (html, gjendja) ku gjendja është:
      "shtuar" — u vendos lidhja
      "ka"     — përmbajtja e ka tashmë lidhjen (menyja nuk numërohet)
      "jo"     — fraza nuk gjendet si tekst i lirë

    Nuk prek asgjë brenda tageve, lidhjeve, menysë apo fundit të faqes.
    """
    pjeset = NDAJ.split(html)
    stiva: list[str] = []
    fraza_pa = pa_theks(fraza)
    gjetur_vendi: int | None = None

    for i, pjesa in enumerate(pjeset):
        if pjesa.startswith("<"):
            gj = EMRI_I_TAGUT.match(pjesa)
            if gj:
                mbyllje, emri = gj.group(1), gj.group(2).lower()
                if mbyllje:
                    if emri in stiva:
                        # hiq deri te hapja e fundit e ketij tagu
                        while stiva and stiva.pop() != emri:
                            pass
                elif not pjesa.rstrip().endswith("/>"):
                    # a eshte nje lidhje drejt kesaj faqeje, brenda permbajtjes?
                    if (emri == "a"
                            and f'href="{shtegu}"' in pjesa
                            and not any(t in JASHTE_PERMBAJTJES for t in stiva)):
                        return html, "ka"
                    stiva.append(emri)
            continue

        if gjetur_vendi is not None:
            continue
        if not pjesa.strip() or any(t in JASHTE for t in stiva):
            continue
        if any(t in JASHTE_PERMBAJTJES for t in stiva):
            continue

        # kerko frazen pa theks, po zevendeso tekstin origjinal
        pjesa_pa = pa_theks(pjesa)
        vendi = pjesa_pa.find(fraza_pa)
        if vendi == -1:
            continue

        # kufijte e fjaleve, qe te mos presim mes nje fjale
        para = pjesa_pa[vendi - 1] if vendi > 0 else " "
        pas_i = vendi + len(fraza_pa)
        pas = pjesa_pa[pas_i] if pas_i < len(pjesa_pa) else " "
        if para.isalnum() or pas.isalnum():
            continue

        # Shënoje, po vazhdo të lexosh: ndoshta më poshtë ka lidhje tashmë.
        gjetur_vendi = i
        teksti = pjesa[vendi:pas_i]
        pjeset[i] = (
            pjesa[:vendi]
            + f'<a href="{shtegu}">{teksti}</a>'
            + pjesa[pas_i:]
        )

    if gjetur_vendi is None:
        return html, "jo"
    return "".join(pjeset), "shtuar"


def faqet_e_sajtit() -> list[str]:
    gjetur = []
    for rrenja, _, skedaret in os.walk(RRENJA):
        for emri in skedaret:
            if emri == "index.html":
                gjetur.append(os.path.join(rrenja, emri))
    return sorted(gjetur)


def shtegu_i_faqes(rruga: str) -> str:
    """faqja/servis-epson-tirane/index.html -> /servis-epson-tirane/"""
    p = rruga[len(RRENJA):].replace(os.sep, "/")
    p = p[: -len("index.html")]
    return p or "/"


# ──────────────────────────── kryesorja ──────────────────────────────

def main() -> int:
    if not SA_JSON.strip():
        print("Mungon GCP_SA_JSON — lidhësi s'punon dot.")
        return 0

    gjendja = lexo_gjendjen()
    te_bera = {tuple(x) for x in gjendja.get("te_bera", [])}

    svc = gsc()
    deri = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    nga = (dt.date.today() - dt.timedelta(days=30)).isoformat()

    try:
        rreshtat = merr(svc, nga, deri, ["query", "page"])
    except Exception as gabimi:
        dergo(f"<b>Lidhësi</b>\n\nNuk mora dot të dhënat nga Google:\n{gabimi}")
        return 1

    # ─── matja e shtyrjeve te meparshme ───
    poz_tani = {}
    for r in rreshtat:
        poz_tani.setdefault(r["keys"][0], r["position"])

    rezultatet = []
    for shtyrja in gjendja.get("shtyrjet", []):
        dite = (dt.date.today() - dt.date.fromisoformat(shtyrja["data"])).days
        if dite < 7 or shtyrja.get("matur"):
            continue
        tema = shtyrja["tema"]
        if tema in poz_tani:
            levizi = shtyrja["poz"] - poz_tani[tema]
            rezultatet.append((tema, shtyrja["poz"], poz_tani[tema], levizi))
        shtyrja["matur"] = True

    # ─── kandidatet e kesaj nate ───
    # Nje teme -> nje faqe e vetme. Google mund te nxjerre disa faqe per te
    # njejten fjale; marrim ate me te forten, qe e njejta fjale te mos coje
    # te dy vende te ndryshme.
    me_e_mira: dict[str, tuple] = {}
    for r in rreshtat:
        tema, faqja = r["keys"][0], r["keys"][1]
        if not (POZ_MIN < r["position"] <= POZ_MAX):
            continue
        if r["impressions"] < SHFAQJE_MIN:
            continue
        if len(fjale_kuptimplota(tema)) < 1:
            continue
        e_vjetra = me_e_mira.get(tema)
        if e_vjetra is None or r["impressions"] > e_vjetra[3]:
            me_e_mira[tema] = (tema, faqja, r["position"], r["impressions"])
    kandidatet = sorted(me_e_mira.values(), key=lambda x: -x[3])

    faqet = faqet_e_sajtit()
    permbajtja: dict[str, str] = {}
    sa_nga_faqja: dict[str, int] = {}
    sa_lidhje = gjendja.get("sa_lidhje", {})
    te_shtuara = []

    # Temat e shtyra kohët e fundit presin matjen — kjo e bën ciklin të mësojë.
    ne_pritje = {
        s["tema"] for s in gjendja.get("shtyrjet", [])
        if not s.get("matur")
        and (dt.date.today() - dt.date.fromisoformat(s["data"])).days < PRIT_DITE
    }

    for tema, adresa, poz, shf in kandidatet:
        if len(te_shtuara) >= MAX_GJITHSEJ:
            break
        if tema in ne_pritje:
            continue
        shtegu = urllib.parse.urlparse(adresa).path
        if not shtegu.endswith("/"):
            shtegu += "/"
        if sa_lidhje.get(shtegu, 0) >= MAX_PER_TEME_GJITHSEJ:
            continue
        per_kete_teme = 0

        for rruga in faqet:
            if (len(te_shtuara) >= MAX_GJITHSEJ
                    or per_kete_teme >= MAX_PER_TEME
                    or sa_lidhje.get(shtegu, 0) >= MAX_PER_TEME_GJITHSEJ):
                break
            if shtegu_i_faqes(rruga) == shtegu:
                continue                      # mos e lidh faqen me vetveten
            # Nëse kjo faqe është vetë për këtë temë, mos e dërgo tjetërkund.
            slug_i_saj = pa_theks(shtegu_i_faqes(rruga))
            if all(pa_theks(w) in slug_i_saj for w in fjale_kuptimplota(tema)):
                continue
            if sa_nga_faqja.get(rruga, 0) >= MAX_PER_FAQE:
                continue
            if (tema, rruga) in te_bera:
                continue

            if rruga not in permbajtja:
                with open(rruga, encoding="utf-8") as f:
                    permbajtja[rruga] = f.read()
            html = permbajtja[rruga]

            i_ri, gjendja_e_lidhjes = shto_lidhjen(html, tema, shtegu)
            if gjendja_e_lidhjes == "ka":
                te_bera.add((tema, rruga))
                continue
            if gjendja_e_lidhjes != "shtuar":
                continue

            permbajtja[rruga] = i_ri
            sa_nga_faqja[rruga] = sa_nga_faqja.get(rruga, 0) + 1
            sa_lidhje[shtegu] = sa_lidhje.get(shtegu, 0) + 1
            per_kete_teme += 1
            te_bera.add((tema, rruga))
            te_shtuara.append({
                "tema": tema, "nga": shtegu_i_faqes(rruga),
                "te": shtegu, "poz": round(poz, 1), "shfaqje": shf,
            })

    # ─── shkruaji ───
    prekura = set()
    for x in te_shtuara:
        for rruga in faqet:
            if shtegu_i_faqes(rruga) == x["nga"]:
                prekura.add(rruga)
    for rruga in prekura:
        with open(rruga, "w", encoding="utf-8") as f:
            f.write(permbajtja[rruga])

    # ─── gjendja ───
    sot = dt.date.today().isoformat()
    for x in te_shtuara:
        tashme = next((s for s in gjendja["shtyrjet"]
                       if s["tema"] == x["tema"] and not s.get("matur")), None)
        if not tashme:
            gjendja["shtyrjet"].append(
                {"data": sot, "tema": x["tema"], "poz": x["poz"], "faqja": x["te"]})
    gjendja["shtyrjet"] = gjendja["shtyrjet"][-120:]
    gjendja["sa_lidhje"] = sa_lidhje
    gjendja["te_bera"] = [list(t) for t in sorted(te_bera)][-4000:]
    gjendja["heren_e_fundit"] = sot
    ruaj_gjendjen(gjendja)

    # ─── njoftimi ───
    rreshta = []
    if te_shtuara:
        rreshta.append(f"U shtuan <b>{len(te_shtuara)}</b> lidhje të brendshme.")
        rreshta.append("")
        sipas_temes: dict[str, list] = {}
        for x in te_shtuara:
            sipas_temes.setdefault(x["tema"], []).append(x)
        for tema, lista in sipas_temes.items():
            rreshta.append(
                f"• <b>{tema}</b> — vendi {lista[0]['poz']}, "
                f"{lista[0]['shfaqje']} shfaqje → {len(lista)} lidhje te {lista[0]['te']}"
            )
    if rezultatet:
        rreshta.append("")
        rreshta.append("── Çfarë bëri shtytja e javës së kaluar ──")
        for tema, para, tani, levizi in rezultatet:
            shenja = "↑" if levizi > 0 else ("↓" if levizi < 0 else "=")
            rreshta.append(f"• {tema}: {para:.1f} → {tani:.1f} {shenja}{abs(levizi):.1f}")

    if rreshta:
        dergo("<b>Lidhësi automatik</b>\n\n" + "\n".join(rreshta))
    else:
        print("Asgjë për të shtuar sonte.")

    print(f"lidhje te reja: {len(te_shtuara)} · faqe te prekura: {len(prekura)} · "
          f"kandidate: {len(kandidatet)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
