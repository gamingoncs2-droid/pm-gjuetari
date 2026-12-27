#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Propozuesi — porosia e saktë e punës: ku mungon fjala e klientit dhe pse.

Pse nuk i shkruan vetë fjalët: u provua. Mekanika nxjerr gjëra si
"Fotokopje near me — Fotokopje për noterizim", "Servis laptopi: servis HP në
Tiranë" dhe "Servis kompjuterash tirane në Tiranë". Kjo është mbushje fjalësh;
Google e ndëshkon dhe njeriu e lexon si mashtrim. Një faqe e keqe kushton më
shumë se një faqe e pandryshuar.

Prandaj ky program nuk shkruan tekst. Bën diçka më të dobishme: nga çdo frazë
ku Google na nxjerr te vendet 4–15, thotë saktësisht ç'lloj boshllëku është,
që mundi të shkojë vetëm aty ku bën punë:

  MUNGON FJALA   — faqja është e duhura, po fjala e klientit s'gjendet në të.
                   Kjo ndreqet me një fjali. Puna më e shpejtë që kemi.
  FAQJA E GABUAR — fraza u lidh me faqen e gabuar: ose harta është e vjetër
                   dhe ndreqet vetë të hënën, ose faqja e duhur s'ekziston.
  E KA FJALËN    — fjala është aty dhe prapë jemi poshtë. Mos humb kohë me
                   tekstin: problemi është titulli që s'klikohet, ose pesha
                   e sajtit që e ulin faqet e holla.
  FRAZË ANGLEZE  — "near me" e të ngjashme. Këto s'fitohen me tekst shqip;
                   i vendos profili i Google Biznesit, jo faqja.
"""
from __future__ import annotations

import datetime as dt
import html as H
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

TOKEN = os.environ.get("TG_TOKEN", "")
CHAT = os.environ.get("TG_CHAT", "")

HARTA = "data/harta-e-fjaleve.json"
FJALET = "data/fjalet.json"      # ç'po ngjitet te sugjerimet e Google
DALJA = "data/propozimet.json"
RRENJA = "faqja"

VENDI_NGA, VENDI_DERI = 3.5, 15.0
MIN_SHFAQJE = 5

ANGLISHT = {"near", "best", "cheap", "repair", "service", "shop", "store",
            "price", "fix", "how", "what", "where", "laptop", "printer", "computer"}
NDALESA = {"tirane", "tirana", "dhe", "per", "nga", "nje", "the", "in", "al", "me"}


def pa_theks(s: str) -> str:
    s = s.replace("ë", "e").replace("ç", "c").replace("Ë", "e").replace("Ç", "c")
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn").lower()


def kuptimplota(fraza: str) -> list[str]:
    return [pa_theks(w) for w in re.findall(r"[a-zA-Zçë0-9]+", fraza.lower())
            if pa_theks(w) not in NDALESA and len(pa_theks(w)) > 2]


def i_perket_faqes(shtegu: str, fraza: str) -> bool:
    """A flet vërtet kjo faqe për këtë frazë?

    Mësuesi e lidh frazën me faqen më të afërt, po "më e afërt" nuk është
    "e duhura": "servis laptopi" u lidh me /servis-hp-tirane/ vetëm sepse
    ndajnë fjalën "servis".
    """
    ne_adrese = set(kuptimplota(shtegu.replace("-", " ").replace("/", " ")))
    fj = kuptimplota(fraza)
    if not fj or not ne_adrese:
        return False
    return all(any(w.startswith(a[:5]) or a.startswith(w[:5]) for a in ne_adrese) for w in fj)


def teksti_i_faqes(shtegu: str) -> str | None:
    plot = os.path.join(RRENJA, shtegu.strip("/"), "index.html")
    if not os.path.exists(plot):
        return None
    with open(plot, encoding="utf-8") as f:
        h = f.read()
    kryesorja = re.search(r"<main.*?</main>", h, re.S)
    tit = re.search(r"<title>(.*?)</title>", h, re.S)
    teksti = re.sub(r"<[^>]+>", " ", H.unescape(kryesorja.group(0) if kryesorja else h))
    if tit:
        teksti += " " + H.unescape(tit.group(1))
    return teksti


def klasifiko(fraza: str, faqja: str) -> tuple[str, str]:
    """Kthen (lloji, çfarë të bëhet)."""
    fj = kuptimplota(fraza)
    if any(w in ANGLISHT for w in fj):
        return ("FRAZË ANGLEZE",
                "s'fitohet me tekst shqip — e vendos profili i Google Biznesit")
    if not i_perket_faqes(faqja, fraza):
        return ("FAQJA E GABUAR",
                "ose harta është e vjetër dhe ndreqet të hënën, ose faqja e duhur mungon")
    teksti = teksti_i_faqes(faqja)
    if teksti is None:
        return ("FAQJA S'EKZISTON", "duhet faqe e re")
    if pa_theks(fraza) in pa_theks(teksti):
        return ("E KA FJALËN",
                "teksti s'është problemi — shiko titullin që s'klikohet")
    return ("MUNGON FJALA", "ndreqet me një fjali — puna më e shpejtë")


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


def main() -> int:
    try:
        with open(HARTA, encoding="utf-8") as f:
            harta = json.load(f)["harta"]
    except Exception:
        print("S'ka hartë fjalësh — nis mësuesin një herë.")
        return 0

    # Fjalët që po ngjiten te sugjerimet e Google: kërkesa për to po rritet.
    # Këto duhen para të tjerave — puna aty jep më shumë se puna te një frazë
    # që po bie. Nëse skedari mungon, thjesht s'kemi këtë shenjë sot.
    ne_ngjitje = {}
    try:
        with open(FJALET, encoding="utf-8") as fh:
            sug = json.load(fh).get("sugjerimet", {}) or {}
        for fraza, v in sug.items():
            if not isinstance(v, dict):
                continue
            tani, more = v.get("vendi"), v.get("vendi_i_meparshem")
            if isinstance(tani, int) and isinstance(more, int) and more - tani >= 2:
                ne_ngjitje[fraza.lower()] = more - tani
    except Exception:
        pass

    gjetjet = []
    for fraza, v in harta.items():
        if v.get("burimi") != "google":
            continue
        vendi, shfaqje, faqja = v.get("vendi", 99), v.get("shfaqje", 0), v.get("faqja")
        if not faqja or not (VENDI_NGA <= vendi <= VENDI_DERI) or shfaqje < MIN_SHFAQJE:
            continue
        lloji, cfare = klasifiko(fraza, faqja)
        gjetjet.append({"fraza": fraza, "faqja": faqja, "vendi": vendi,
                        "shfaqje": shfaqje, "lloji": lloji, "cfare": cfare,
                        "ngjitje": ne_ngjitje.get(fraza.lower(), 0)})

    if not gjetjet:
        print("Asnjë frazë te vendet 4–15 me kërkesë të matur.")
        return 0

    # Së pari ato që po ngjiten, pastaj sipas sa veta i shohin.
    gjetjet.sort(key=lambda g: (-g["ngjitje"], -g["shfaqje"]))
    radha = ["MUNGON FJALA", "FAQJA E GABUAR", "FAQJA S'EKZISTON", "E KA FJALËN", "FRAZË ANGLEZE"]

    sa_ngjiten = sum(1 for g in gjetjet if g["ngjitje"])
    r = [f"{len(gjetjet)} fraza ku Google na nxjerr te vendet 4–15.", ""]
    if sa_ngjiten:
        r.append(f"↑ {sa_ngjiten} prej tyre po kërkohen më shumë se javën e kaluar.")
        r.append("Ato dalin të parat: aty puna jep më shumë.")
        r.append("")
    for lloji in radha:
        te_tilla = [g for g in gjetjet if g["lloji"] == lloji]
        if not te_tilla:
            continue
        r.append(f"── {lloji} ({len(te_tilla)}) ──")
        r.append(te_tilla[0]["cfare"])
        for g in te_tilla[:6]:
            r.append(f"• {g['fraza']} — {g['shfaqje']} shfaqje, vendi {g['vendi']}")
            r.append(f"   {g['faqja']}")
        r.append("")

    sa_shpejt = sum(g["shfaqje"] for g in gjetjet if g["lloji"] == "MUNGON FJALA")
    if sa_shpejt:
        r.append(f"Vetëm duke shtuar fjalët që mungojnë: {sa_shpejt} shfaqje në lojë.")

    dergo("<b>Porosia e punës — ku mungon fjala</b>\n\n" + "\n".join(r))

    os.makedirs("data", exist_ok=True)
    with open(DALJA, "w", encoding="utf-8") as f:
        json.dump({"perditesuar": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "gjetjet": gjetjet}, f, ensure_ascii=False, indent=1)

    nga_lloji = {l: sum(1 for g in gjetjet if g["lloji"] == l) for l in radha}
    print(" · ".join(f"{l}: {n}" for l, n in nga_lloji.items() if n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
