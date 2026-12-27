#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dëftesa — a bëri punë ndryshimi që bëmë?

Deri tani ndryshonim një faqe dhe askush s'e mati nëse u ngjit apo jo. Pa
këtë, çdo javë merret me hamendje: "duket sikur ndihmoi".

Si punon:
  1. Çdo ditë shikon cilat faqe kanë ndryshuar në depo që nga dje.
  2. Për çdo faqe të ndryshuar shënon vendin e saj në Google atë ditë — kjo
     është pika e nisjes.
  3. Pas 21 ditësh e mat përsëri dhe thotë: u ngjit, ra, apo s'ndryshoi gjë.

Ajo që del nga kjo nuk është raport — është vendim: përsëritim atë që ngjiti
dhe ndalojmë atë që s'bëri asgjë.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

SITE = os.environ.get("GSC_SITE") or "sc-domain:teknoservis.al"
TOKEN = os.environ.get("TG_TOKEN", "")
CHAT = os.environ.get("TG_CHAT", "")
SA_JSON = os.environ.get("GCP_SA_JSON", "")

LIBRI = "data/defteza.json"
RRENJA = "faqja"
PRIT_DITE = 21            # sa ditë i lëmë Google-it para se ta gjykojmë
DRITARJA = 14             # mbi sa ditë matet vendi, para dhe pas
NDRYSHIM_I_VOGEL = 0.4    # nën këtë s'quhet lëvizje


# ───────────────────────── Search Console ────────────────────────────

def gsc():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    creds = service_account.Credentials.from_service_account_info(
        json.loads(SA_JSON),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return build("searchconsole", "v1", credentials=creds, cache_discovery=False)


def mat_faqen(svc, shtegu: str, nga: str, deri: str) -> dict:
    """Vendi, shfaqjet dhe klikimet e një faqeje në një periudhë."""
    trupi = {
        "startDate": nga, "endDate": deri, "dimensions": ["page"],
        "rowLimit": 1, "dataState": "all",
        "dimensionFilterGroups": [{"filters": [
            {"dimension": "page", "operator": "contains", "expression": shtegu}]}],
    }
    rreshtat = svc.searchanalytics().query(siteUrl=SITE, body=trupi).execute().get("rows", [])
    if not rreshtat:
        return {"vendi": None, "shfaqje": 0, "klikime": 0}
    r = rreshtat[0]
    return {"vendi": round(r.get("position", 0), 1),
            "shfaqje": r.get("impressions", 0),
            "klikime": r.get("clicks", 0)}


# ──────────────────────── çfarë ndryshoi ─────────────────────────────

MAX_PER_COMMIT = 20       # mbi kaq faqe, commit-i eshte mekanik, jo ndryshim fjalesh
MAX_NE_DITE = 40          # sa ndryshime shenojme ne nje dite
# 40 sepse nje dite pune e vetme mund te prekë 20-30 faqe; me 12 gjysma
# e ndryshimeve do mbetej pa u matur dhe s'do e dinim kurre a benin pune.

# Mbi kaq faqe të prekura në një commit të vetëm, s'është punë faqeje — është
# menyja ose fundi i faqes, i njëjti kudo. Këto nuk maten: do të mbytnin
# ndryshimet e vërteta të tekstit dhe do të mbushnin ditarin kot.
BOILERPLATE_MBI = 50


def faqet_e_ndryshuara() -> list[str]:
    """Faqet e prekura nga ndryshime të qëllimta në 24 orët e fundit.

    Commit-et që prekin dhjetëra faqe njëherësh (ngarkimi i parë i sajtit,
    ndreqja e orarit kudo, lidhësi automatik) janë ndryshime mekanike: ato
    s'kanë një fjalë për t'u matur. Nëse i shënojmë, dëftesa mbushet me 348
    rreshta dhe s'thotë më asgjë. Prandaj kalohen.
    """
    try:
        hashet = subprocess.run(
            ["git", "log", "--since=24 hours ago", "--pretty=%H"],
            capture_output=True, text=True, timeout=60).stdout.split()
    except Exception:
        return []

    gjetur: dict[str, set[str]] = {}
    for h in hashet:
        try:
            skedaret = subprocess.run(
                ["git", "show", "--name-only", "--pretty=format:", h],
                capture_output=True, text=True, timeout=60).stdout.splitlines()
        except Exception:
            continue
        faqet = []
        for rreshti in skedaret:
            rreshti = rreshti.strip()
            if not rreshti.startswith(f"{RRENJA}/") or not rreshti.endswith("index.html"):
                continue
            shtegu = rreshti[len(RRENJA):-len("index.html")]
            if shtegu.startswith("/mjeti/"):      # mjete private, jo per Google
                continue
            faqet.append(shtegu or "/")
        if 0 < len(faqet) <= MAX_PER_COMMIT:
            for shtegu in faqet:
                gjetur.setdefault(shtegu, set()).add(cfare_ndryshoi(h, shtegu))
        elif len(faqet) > MAX_PER_COMMIT:
            print(f"  kalohet commit-i mekanik {h[:8]}: {len(faqet)} faqe njëherësh")
    return {k: "+".join(sorted(v)) for k, v in sorted(gjetur.items())[:MAX_NE_DITE]}


def cfare_ndryshoi(commit: str, shtegu: str) -> str:
    """Titull, lidhje apo përmbajtje?

    Pa këtë, pas 21 ditësh dimë vetëm se faqja lëvizi, jo pse. Dhe atëherë
    s'dimë çfarë të përsërisim.
    """
    skedari = f"{RRENJA}{shtegu}index.html"
    try:
        diff = subprocess.run(["git", "show", commit, "--", skedari],
                              capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return "?"
    shtuar = [r for r in diff.splitlines() if r.startswith("+") and not r.startswith("+++")]
    hequr = [r for r in diff.splitlines() if r.startswith("-") and not r.startswith("---")]
    teksti = "\n".join(shtuar + hequr)
    if "<title>" in teksti or 'name="description"' in teksti:
        return "titulli"
    nga_shtuar = sum(r.count("<a ") for r in shtuar)
    nga_hequr = sum(r.count("<a ") for r in hequr)
    if nga_shtuar != nga_hequr:
        return "lidhje"
    return "permbajtje"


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


def lexo() -> dict:
    try:
        with open(LIBRI, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"hyrjet": []}


def ruaj(d: dict) -> None:
    os.makedirs("data", exist_ok=True)
    with open(LIBRI, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


# ──────────────────────────── kryesorja ──────────────────────────────

def main() -> int:
    if not SA_JSON.strip():
        print("Mungon GCP_SA_JSON.")
        return 0

    sot = dt.date.today()
    libri = lexo()
    hyrjet = libri.get("hyrjet", [])
    svc = gsc()

    # ── 1. shëno ndryshimet e reja ──
    tashme = {h["faqja"] for h in hyrjet if h.get("gjendja") == "pritje"}
    te_reja = []
    for shtegu, lloji in faqet_e_ndryshuara().items():
        if shtegu in tashme:
            continue                      # e kemi tashmë në pritje
        deri = sot - dt.timedelta(days=3)
        nga = deri - dt.timedelta(days=DRITARJA - 1)
        try:
            para = mat_faqen(svc, shtegu, nga.isoformat(), deri.isoformat())
        except Exception as gabimi:
            print(f"  s'u mat {shtegu}: {gabimi}")
            continue
        hyrjet.append({
            "faqja": shtegu,
            "ndryshuar": sot.isoformat(),
            "lloji": lloji,
            "para": para,
            "gjendja": "pritje",
        })
        te_reja.append((shtegu, para, lloji))

    # ── 2. gjyko ato që u mbushën 21 ditë ──
    gjykuar = []
    for h in hyrjet:
        if h.get("gjendja") != "pritje":
            continue
        ndryshuar = dt.date.fromisoformat(h["ndryshuar"])
        if (sot - ndryshuar).days < PRIT_DITE:
            continue
        deri = sot - dt.timedelta(days=3)
        nga = deri - dt.timedelta(days=DRITARJA - 1)
        try:
            pas = mat_faqen(svc, h["faqja"], nga.isoformat(), deri.isoformat())
        except Exception as gabimi:
            print(f"  s'u mat {h['faqja']}: {gabimi}")
            continue
        h["pas"] = pas
        h["gjendja"] = "gjykuar"

        vp, vd = h["para"].get("vendi"), pas.get("vendi")
        if vp is None and vd is None:
            h["verdikti"] = "ende s'del"
        elif vp is None:
            h["verdikti"] = "doli për herë të parë"
        elif vd is None:
            h["verdikti"] = "doli nga rezultatet"
        elif vp - vd >= NDRYSHIM_I_VOGEL:
            h["verdikti"] = "u ngjit"       # vend më i vogël = më lart
        elif vd - vp >= NDRYSHIM_I_VOGEL:
            h["verdikti"] = "ra"
        else:
            h["verdikti"] = "s'ndryshoi"
        gjykuar.append(h)

    # ── 3. raporti ──
    if te_reja or gjykuar:
        r = []
        if gjykuar:
            r.append("── Verdikti pas 21 ditësh ──")
            for h in gjykuar:
                vp = h["para"].get("vendi")
                vd = h["pas"].get("vendi")
                nga_t = f"{vp}" if vp is not None else "s'dilte"
                ne_t = f"{vd}" if vd is not None else "s'del"
                shf = h["pas"].get("shfaqje", 0) - h["para"].get("shfaqje", 0)
                r.append(f"• {h['verdikti'].upper()} [{h.get('lloji','?')}] — {h['faqja']}")
                r.append(f"   vendi {nga_t} → {ne_t} · shfaqje {shf:+d}")
            ngjitur = sum(1 for h in gjykuar if h["verdikti"] in ("u ngjit", "doli për herë të parë"))
            r.append("")
            r.append(f"{ngjitur} nga {len(gjykuar)} ndryshime bënë punë.")
            sipas: dict[str, list[int]] = {}
            for h in gjykuar:
                c = sipas.setdefault(h.get("lloji", "?"), [0, 0])
                c[1] += 1
                if h["verdikti"] in ("u ngjit", "doli për herë të parë"):
                    c[0] += 1
            if len(sipas) > 1:
                r.append("Sipas llojit të ndryshimit:")
                for lloji, (mire, gjithsej) in sorted(sipas.items(), key=lambda x: -x[1][1]):
                    r.append(f"  {lloji}: {mire} nga {gjithsej}")

        if te_reja:
            r.append("")
            r.append("── U shënuan sot, gjykohen pas 21 ditësh ──")
            for shtegu, para, lloji in te_reja:
                v = para.get("vendi")
                nisja = v if v is not None else "s'del"
                r.append(f"• {shtegu} [{lloji}] — nisemi nga vendi {nisja}")

        dergo("<b>Dëftesa e ndryshimeve</b>\n\n" + "\n".join(r))

    # mbaj vetëm 200 hyrjet e fundit
    libri["hyrjet"] = hyrjet[-200:]
    libri["perditesuar"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    ruaj(libri)

    ne_pritje = sum(1 for h in libri["hyrjet"] if h.get("gjendja") == "pritje")
    print(f"të reja: {len(te_reja)} · të gjykuara: {len(gjykuar)} · në pritje: {ne_pritje}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
