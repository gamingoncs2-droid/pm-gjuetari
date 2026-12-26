#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mësuesi — teknoservis.al

Mban hartën: çdo fjalë që kërkohet → cila faqe jona e mbulon.

Çdo javë:
  1. Merr çdo kërkim që na sjell Google (Search Console, 90 ditë) dhe çdo mënyrë
     shkrimi që mblodhi Gjuetari i fjalëve.
  2. Për secilën gjen faqen tonë që duhet ta mbulojë — sipas adresës, titullit
     dhe titujve brenda faqes.
  3. I ndan në tri grupe:
       • MBULUAR  — ka faqe dhe del mirë (vendi 1-3). Mos e prek.
       • AFËR     — ka faqe po del 4-15. Këtu punon Lidhësi çdo natë.
       • MUNGON   — s'ka faqe fare. Këto rrinë në radhë për t'u ndërtuar.
  4. E shkruan radhën te data/radha-e-faqeve.json dhe e dërgon në Telegram.

Pse radhë e jo ndërtim automatik: faqe të holla e të ngjashme e ulin sajtin.
Ky projekt e pagoi një herë — 34 faqe modelesh u ndërtuan dhe u fshinë.
Ndërtuesi i faqeve ka fre: refuzon çdo faqe nën 300 fjalë ose mbi 62% të
ngjashme. Radha tregon çfarë ia vlen; freni vendos çfarë del.
"""

from __future__ import annotations

import datetime as dt
import html as html_lib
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
RADHA = "data/radha-e-faqeve.json"
HARTA = "data/harta-e-fjaleve.json"
FJALET = "data/fjalet.json"

SHFAQJE_MIN = 3
NDALESA = set(
    "ne te per me nga dhe apo ose si sa ku kur cfare nje nuk eshte ka ja ne "
    "i e a ai ajo ato kjo ky im ime tek te near me in of the for and or a an "
    "tirane tirana shqiperi al com www http https".split()
)


def pa_theks(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("ç", "c").replace("ë", "e")


def fjalet_e(q: str) -> list[str]:
    gjetur = []
    for w in re.findall(r"[a-zçë0-9]+", q.lower()):
        p = pa_theks(w)
        if p in NDALESA:
            continue
        # "a3", "a4", "05a", "3025" jane kuptimplota edhe pse te shkurtra
        if len(p) > 2 or any(c.isdigit() for c in p):
            gjetur.append(p)
    return gjetur


def dergo(teksti: str) -> None:
    if not (TOKEN and CHAT):
        print(teksti)
        return
    for pjesa in ndaj(teksti, 3800):
        try:
            d = urllib.parse.urlencode({
                "chat_id": CHAT, "text": pjesa, "parse_mode": "HTML",
                "disable_web_page_preview": "true"}).encode()
            urllib.request.urlopen(urllib.request.Request(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage", d), timeout=30).read()
        except Exception as gabimi:
            print(f"Telegrami nuk shkoi: {gabimi}", file=sys.stderr)


def ndaj(teksti: str, kufi: int) -> list[str]:
    if len(teksti) <= kufi:
        return [teksti]
    pjeset, tani = [], ""
    for rreshti in teksti.split("\n"):
        if len(tani) + len(rreshti) + 1 > kufi:
            pjeset.append(tani)
            tani = ""
        tani += rreshti + "\n"
    if tani.strip():
        pjeset.append(tani)
    return pjeset


# ───────────────────────── harta e faqeve ────────────────────────────

def profili_i_faqeve() -> dict[str, dict[str, set[str]]]:
    """Për çdo faqe: fjalët e adresës, të titullit dhe të titujve brenda.

    Të ndara, sepse nuk peshojnë njëlloj: adresa e thotë se për çfarë është
    faqja; një h2 mund ta përmendë fjalën kalimthi.
    """
    faqet: dict[str, dict[str, set[str]]] = {}
    for rrenja, _, skedaret in os.walk(RRENJA):
        if "index.html" not in skedaret:
            continue
        shtegu = rrenja[len(RRENJA):].replace(os.sep, "/") or "/"
        if not shtegu.endswith("/"):
            shtegu += "/"
        with open(os.path.join(rrenja, "index.html"), encoding="utf-8") as f:
            h = f.read()
        if 'name="robots" content="noindex' in h:
            continue

        def nxirr(etiketa: str) -> str:
            return " ".join(
                re.sub(r"<[^>]+>", " ", html_lib.unescape(m.group(1)))
                for m in re.finditer(rf"<{etiketa}[^>]*>(.*?)</{etiketa}>", h, re.S | re.I)
            )

        faqet[shtegu] = {
            "adresa": set(fjalet_e(shtegu.replace("-", " ").replace("/", " "))),
            "titulli": set(fjalet_e(nxirr("title") + " " + nxirr("h1"))),
            "titujt": set(fjalet_e(nxirr("h2") + " " + nxirr("h3"))),
        }
    return faqet


def faqja_me_e_pershtatshme(fraza: str, faqet: dict[str, dict[str, set[str]]]):
    """Adresa peshon më shumë se titulli, titulli më shumë se titujt brenda."""
    fj = set(fjalet_e(fraza))
    if not fj:
        return None, 0.0
    me_e_mira, pika_me_e_mire, mbulimi_me_i_mire = None, 0.0, 0.0
    for shtegu, pjeset in faqet.items():
        ne_adrese = fj & pjeset["adresa"]
        ne_titull = fj & pjeset["titulli"]
        pika = (
            2.0 * len(ne_adrese) + 1.0 * len(ne_titull) + 0.3 * len(fj & pjeset["titujt"])
        ) / (2.0 * len(fj))

        # Faqja më e ngushtë fiton: "servis printerash" i takon faqes së
        # printerave, jo asaj të printerave termikë.
        teprica = len(pjeset["adresa"] - fj)
        pika /= 1 + 0.18 * teprica

        if shtegu == "/":
            pika *= 0.5

        if pika > pika_me_e_mire:
            me_e_mira = shtegu
            pika_me_e_mire = pika
            mbulimi_me_i_mire = len(ne_adrese | ne_titull) / len(fj)
    return me_e_mira, round(mbulimi_me_i_mire, 2)


# ───────────────────────── Search Console ────────────────────────────

def gsc():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    kred = service_account.Credentials.from_service_account_info(
        json.loads(SA_JSON),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return build("searchconsole", "v1", credentials=kred, cache_discovery=False)


def merr(svc, nga, deri, rreshta=5000):
    trupi = {"startDate": nga, "endDate": deri, "dimensions": ["query"],
             "rowLimit": rreshta, "dataState": "all"}
    return svc.searchanalytics().query(siteUrl=SITE, body=trupi).execute().get("rows", [])


# ──────────────────────────── kryesorja ──────────────────────────────

def main() -> int:
    if not SA_JSON.strip():
        print("Mungon GCP_SA_JSON.")
        return 0

    faqet = profili_i_faqeve()
    print(f"faqe të indeksueshme: {len(faqet)}")

    svc = gsc()
    deri = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    nga = (dt.date.today() - dt.timedelta(days=90)).isoformat()
    try:
        rreshtat = merr(svc, nga, deri)
    except Exception as gabimi:
        dergo(f"<b>Mësuesi</b>\n\nGoogle nuk u përgjigj:\n{gabimi}")
        return 1

    # Kërkimet reale që na sjell Google
    kerkimet = {r["keys"][0]: r for r in rreshtat if r["impressions"] >= SHFAQJE_MIN}

    # Mënyrat e shkrimit që mblodhi Gjuetari — kërkesë që ende s'na vjen
    sugjerimet: set[str] = set()
    try:
        with open(FJALET, encoding="utf-8") as f:
            d = json.load(f)
        for lista in d.get("sugjerimet", {}).values():
            sugjerimet.update(lista)
    except Exception:
        pass
    sugjerimet -= set(kerkimet)

    mbuluar, afer, mungon = [], [], []
    harta = {}

    for fraza, r in kerkimet.items():
        shtegu, pika = faqja_me_e_pershtatshme(fraza, faqet)
        harta[fraza] = {"faqja": shtegu, "perputhje": round(pika, 2),
                        "vendi": round(r["position"], 1),
                        "shfaqje": r["impressions"], "burimi": "google"}
        if shtegu is None or pika < 0.6:
            mungon.append((fraza, r["impressions"], round(r["position"], 1), "google"))
        elif r["position"] <= 3.0:
            mbuluar.append((fraza, shtegu, round(r["position"], 1)))
        else:
            afer.append((fraza, shtegu, round(r["position"], 1), r["impressions"]))

    for fraza in sugjerimet:
        shtegu, pika = faqja_me_e_pershtatshme(fraza, faqet)
        harta[fraza] = {"faqja": shtegu, "perputhje": round(pika, 2),
                        "vendi": None, "shfaqje": 0, "burimi": "sugjerim"}
        if shtegu is None or pika < 0.6:
            mungon.append((fraza, 0, None, "sugjerim"))

    mungon.sort(key=lambda x: -x[1])
    afer.sort(key=lambda x: -x[3])

    # ─── radha e faqeve per t'u bere ───
    radha = [{"fraza": f, "shfaqje": s, "vendi": v, "burimi": b}
             for f, s, v, b in mungon[:60]]
    os.makedirs("data", exist_ok=True)
    with open(RADHA, "w", encoding="utf-8") as f:
        json.dump({"perditesuar": dt.date.today().isoformat(), "radha": radha},
                  f, ensure_ascii=False, indent=1)
    with open(HARTA, "w", encoding="utf-8") as f:
        json.dump({"perditesuar": dt.date.today().isoformat(), "harta": harta},
                  f, ensure_ascii=False, indent=1)

    # ─── raporti ───
    r = [f"{len(harta)} fjalë të matura · {len(faqet)} faqe", ""]
    r.append(f"✅ Mbuluar mirë (vendi 1-3): <b>{len(mbuluar)}</b>")
    r.append(f"◐ Kanë faqe po janë prapa: <b>{len(afer)}</b>")
    r.append(f"✗ Pa faqe fare: <b>{len(mungon)}</b>")

    me_kerkese = [x for x in mungon if x[1] > 0][:12]
    if me_kerkese:
        r.append("")
        r.append("── S'kemi faqe, po Google po na nxjerr ──")
        for fraza, shf, vendi, _ in me_kerkese:
            r.append(f"• {fraza} — {shf} shfaqje, vendi {vendi}")

    pa_kerkese = [x[0] for x in mungon if x[1] == 0][:10]
    if pa_kerkese:
        r.append("")
        r.append("── Kërkohen te Google, s'na vijnë fare ──")
        for fraza in pa_kerkese:
            r.append(f"• {fraza}")

    if afer[:8]:
        r.append("")
        r.append("── Kanë faqe, Lidhësi po i shtyn ──")
        for fraza, shtegu, vendi, shf in afer[:8]:
            r.append(f"• {fraza} — vendi {vendi} → {shtegu}")

    dergo("<b>Mësuesi — harta e fjalëve</b>\n\n" + "\n".join(r))

    print(f"mbuluar {len(mbuluar)} · afër {len(afer)} · mungon {len(mungon)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
