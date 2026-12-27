#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prerja — cilat faqe të teknoservis.al nuk sjellin asgjë.

Sajti ka mbi 350 faqe, po Google e nxjerr vetëm për pak dhjetëra fraza. Faqet
e dobëta nuk rrinë thjesht pa bërë punë — ato e ulin gjithë sajtin, sepse
Google sheh shumë faqe të holla mbi të njëjtën temë dhe nuk di cilën të besojë.

Ky program i ndan faqet në katër grupe, nga të dhënat e Search Console (90 ditë):

  E FORTË     — merr klikime
  E GJALLË    — merr shfaqje po jo klikime (del, po askush s'e zgjedh)
  E HESHTUR   — zero shfaqje në 90 ditë: Google s'e nxjerr fare
  BINJAKE     — dy a më shumë faqe që mbulojnë të njëjtën temë

NUK fshin asgjë. Vetëm raporton, që vendimin ta marrësh ti.
"""
from __future__ import annotations

import collections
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
DALJA = "data/prerja.json"
DITE = 90

# Faqe qe s'duhen gjykuar sipas kerkimit: nuk jane aty per Google.
PERJASHTO = (
    "/faleminderit/", "/mjeti/", "/privatesia/", "/kushtet/", "/404",
    "/kontakt/", "/harta/", "/sitemap",
)


def pa_theks(s: str) -> str:
    s = s.replace("ë", "e").replace("ç", "c").replace("Ë", "e").replace("Ç", "c")
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn").lower()


# ───────────────────────── Search Console ────────────────────────────

def gsc():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    creds = service_account.Credentials.from_service_account_info(
        json.loads(SA_JSON),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return build("searchconsole", "v1", credentials=creds, cache_discovery=False)


def merr_faqet(svc, nga: str, deri: str) -> dict[str, dict]:
    """Çdo faqe që Google e ka nxjerrë qoftë një herë në këtë periudhë."""
    gjetur: dict[str, dict] = {}
    fillo = 0
    while True:
        trupi = {"startDate": nga, "endDate": deri, "dimensions": ["page"],
                 "rowLimit": 1000, "startRow": fillo, "dataState": "all"}
        rreshtat = svc.searchanalytics().query(siteUrl=SITE, body=trupi).execute().get("rows", [])
        if not rreshtat:
            break
        for r in rreshtat:
            adresa = r["keys"][0]
            shtegu = urllib.parse.urlparse(adresa).path or "/"
            if not shtegu.endswith("/"):
                shtegu += "/"
            v = gjetur.setdefault(shtegu, {"shfaqje": 0, "klikime": 0, "vendi": 0.0})
            v["shfaqje"] += r.get("impressions", 0)
            v["klikime"] += r.get("clicks", 0)
            v["vendi"] = max(v["vendi"], r.get("position", 0.0))
        if len(rreshtat) < 1000:
            break
        fillo += 1000
    return gjetur


# ────────────────────────── faqet e sajtit ───────────────────────────

def faqet_e_sajtit() -> dict[str, dict]:
    """Çdo faqe që Google lejohet ta indeksojë, me titullin dhe gjatësinë."""
    gjetur: dict[str, dict] = {}
    for rrenja, _, skedaret in os.walk(RRENJA):
        if "index.html" not in skedaret:
            continue
        shtegu = rrenja[len(RRENJA):].replace(os.sep, "/") or "/"
        if not shtegu.endswith("/"):
            shtegu += "/"
        if any(shtegu.startswith(p) for p in PERJASHTO):
            continue
        with open(os.path.join(rrenja, "index.html"), encoding="utf-8") as f:
            h = f.read()
        if 'name="robots" content="noindex' in h:
            continue

        tit = re.search(r"<title>(.*?)</title>", h, re.S)
        kryesorja = re.search(r"<main.*?</main>", h, re.S)
        teksti = re.sub(r"<[^>]+>", " ", kryesorja.group(0) if kryesorja else h)
        gjetur[shtegu] = {
            "titulli": re.sub(r"\s+", " ", tit.group(1)).strip() if tit else "",
            "fjale": len(teksti.split()),
        }
    return gjetur


def binjaket(faqet: dict[str, dict]):
    """Ndan dy gjëra të ndryshme.

    binjake  — 2 deri 5 faqe mbi të njëjtën temë: Google s'di cilën të besojë.
    familje  — mbi 5 faqe nën të njëjtën temë: nuk janë dublikata, është një
               kategori e tërë. Nëse ajo kategori është e heshtur, problemi
               nuk zgjidhet duke bashkuar dy faqe — duhet vendim për gjithë
               kategorinë.
    """
    sipas_temes: dict[str, list[str]] = collections.defaultdict(list)
    for shtegu in faqet:
        fj = [w for w in pa_theks(shtegu).replace("-", " ").replace("/", " ").split()
              if len(w) > 3 and w not in {"tirane", "dhe", "per", "nga"}]
        if len(fj) >= 2:
            sipas_temes["+".join(sorted(fj[:2]))].append(shtegu)
    dyshe = [(t, sorted(l)) for t, l in sipas_temes.items() if 2 <= len(l) <= 5]
    familje = [(t, sorted(l)) for t, l in sipas_temes.items() if len(l) > 5]
    return sorted(dyshe), sorted(familje, key=lambda x: -len(x[1]))


# ──────────────────────────── Telegram ───────────────────────────────

def dergo(teksti: str) -> None:
    if not TOKEN or not CHAT:
        print(teksti)
        return
    for pjesa in [teksti[i:i + 3500] for i in range(0, len(teksti), 3500)]:
        te_dhenat = urllib.parse.urlencode({
            "chat_id": CHAT, "text": pjesa, "parse_mode": "HTML",
            "disable_web_page_preview": "true"}).encode()
        try:
            urllib.request.urlopen(
                f"https://api.telegram.org/bot{TOKEN}/sendMessage", te_dhenat, timeout=20).read()
        except Exception as gabimi:
            print("Telegram:", gabimi)


# ──────────────────────────── kryesorja ──────────────────────────────

def main() -> int:
    if not SA_JSON.strip():
        print("Mungon GCP_SA_JSON.")
        return 0

    deri = dt.date.today() - dt.timedelta(days=3)
    nga = deri - dt.timedelta(days=DITE - 1)

    faqet = faqet_e_sajtit()
    try:
        nga_google = merr_faqet(gsc(), nga.isoformat(), deri.isoformat())
    except Exception as gabimi:
        dergo(f"<b>Prerja</b>\n\nGoogle nuk u përgjigj:\n{gabimi}")
        return 1

    te_forta, te_gjalla, te_heshtura = [], [], []
    for shtegu, info in faqet.items():
        g = nga_google.get(shtegu, {})
        shf, klik = g.get("shfaqje", 0), g.get("klikime", 0)
        rreshti = (shtegu, shf, klik, info["fjale"])
        if klik > 0:
            te_forta.append(rreshti)
        elif shf > 0:
            te_gjalla.append(rreshti)
        else:
            te_heshtura.append(rreshti)

    # Adresa qe Google ende i nxjerr po qe s'ekzistojne me: keto vendosin
    # cilat faqe te hequra ia vlen te kthehen. Pa shfaqje, kthimi s'ka kuptim.
    te_humbura = []
    for shtegu, g in nga_google.items():
        if shtegu in faqet or any(shtegu.startswith(p) for p in PERJASHTO):
            continue
        if g.get("shfaqje", 0) > 0:
            te_humbura.append((shtegu, g["shfaqje"], g.get("klikime", 0)))
    te_humbura.sort(key=lambda x: -x[1])

    te_forta.sort(key=lambda x: -x[2])
    te_gjalla.sort(key=lambda x: -x[1])
    te_heshtura.sort(key=lambda x: x[3])          # më të hollat të parat
    dyshet, familjet = binjaket(faqet)

    gjithsej = len(faqet)
    r = [f"90 ditë: {nga:%d.%m} → {deri:%d.%m} · {gjithsej} faqe", ""]
    r.append(f"E fortë (merr klikime): {len(te_forta)}")
    r.append(f"E gjallë (del, s'e zgjedhin): {len(te_gjalla)}")
    r.append(f"E heshtur (zero shfaqje): {len(te_heshtura)}")
    if gjithsej:
        r.append(f"→ {len(te_heshtura) * 100 // gjithsej}% e sajtit nuk e sheh askush.")

    if te_forta:
        r.append("")
        r.append("── Faqet që sjellin klikime ──")
        for shtegu, shf, klik, fj in te_forta[:12]:
            r.append(f"• {klik} klikime, {shf} shfaqje — {shtegu}")

    if te_gjalla:
        r.append("")
        r.append("── Dalin, po askush s'i zgjedh ──")
        r.append("Këtu titulli dhe përshkrimi janë problemi, jo përmbajtja.")
        for shtegu, shf, klik, fj in te_gjalla[:10]:
            r.append(f"• {shf} shfaqje, 0 klikime — {shtegu}")

    if te_heshtura:
        r.append("")
        r.append(f"── Të heshtura: {len(te_heshtura)} faqe, zero shfaqje ──")
        r.append("Më të hollat të parat — këto janë kandidatet e para për t'u bashkuar:")
        for shtegu, shf, klik, fj in te_heshtura[:15]:
            r.append(f"• {fj} fjalë — {shtegu}")

    if te_humbura:
        r.append("")
        r.append(f"── Adresa që s'ekzistojnë më, po Google ende i nxjerr ({len(te_humbura)}) ──")
        r.append("Vetëm këto ia vlen të kthehen — të tjerat s'i kërkon njeri:")
        for shtegu, shf, klik in te_humbura[:12]:
            r.append(f"• {shf} shfaqje, {klik} klikime — {shtegu}")

    if dyshet:
        r.append("")
        r.append(f"── Faqe binjake ({len(dyshet)} tema të ndara më dysh) ──")
        r.append("Google s'di cilën të besojë, prandaj s'beson asnjërën:")
        for tema, lista in dyshet[:8]:
            r.append(f"• {tema.replace('+', ' / ')}: " + ", ".join(lista))

    if familjet:
        r.append("")
        r.append("── Kategori të tëra, jo faqe të veçuara ──")
        for tema, lista in familjet[:5]:
            heshtur = sum(1 for p in lista if nga_google.get(p, {}).get("shfaqje", 0) == 0)
            mesatarja = sum(faqet[p]["fjale"] for p in lista) // max(len(lista), 1)
            r.append(f"• {tema.replace('+', ' / ')}: {len(lista)} faqe, "
                     f"{heshtur} të heshtura, mesatarja {mesatarja} fjalë")
        r.append("Këtu s'bëhet gjë duke bashkuar dy faqe — duhet vendim për gjithë kategorinë.")

    r.append("")
    r.append("Asgjë s'u fshi. Thuaj cilat t'i bashkoj ose t'i heq.")

    dergo("<b>Prerja — çfarë nuk sjell asgjë</b>\n\n" + "\n".join(r))

    os.makedirs("data", exist_ok=True)
    with open(DALJA, "w", encoding="utf-8") as f:
        json.dump({
            "perditesuar": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "periudha": [nga.isoformat(), deri.isoformat()],
            "gjithsej": gjithsej,
            "te_forta": [{"faqja": a, "shfaqje": b, "klikime": c, "fjale": d} for a, b, c, d in te_forta],
            "te_gjalla": [{"faqja": a, "shfaqje": b, "fjale": d} for a, b, c, d in te_gjalla],
            "te_heshtura": [{"faqja": a, "fjale": d} for a, b, c, d in te_heshtura],
            "te_humbura": [{"faqja": a, "shfaqje": b, "klikime": c} for a, b, c in te_humbura],
            "binjake": [{"tema": t, "faqet": l} for t, l in dyshet],
            "familje": [{"tema": t, "faqet": l} for t, l in familjet],
        }, f, ensure_ascii=False, indent=1)

    print(f"të forta: {len(te_forta)} · të gjalla: {len(te_gjalla)} · "
          f"të heshtura: {len(te_heshtura)} · të humbura: {len(te_humbura)} · "
          f"binjake: {len(dyshet)} · familje: {len(familjet)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
