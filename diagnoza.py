#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pse na refuzojnë disa dyqane? Provon të njëjtat adresa me dy identitete.

Dyshimi: vëzhguesi shkon i shtirur si Chrome ("Mozilla/5.0 ... Chrome/131.0")
pa asnjë shenjë tjetër shfletuesi — pikërisht ajo mospërputhje është ajo që
mbrojtjet e faqeve e njohin si robot dhe e bllokojnë. Një emër i ndershëm roboti
shpesh kalon. Ky skript e provon; s'anashkalon asnjë mbrojtje.

Xhiron në GitHub, ku rrjeti është i lirë.
"""
import urllib.request, urllib.error, json, io, time

E_NDERSHME = "KRAHASO.AL/1.0 (krahasues çmimesh; +https://krahaso.al)"
E_SHTIRUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

DYQANET = {
    "Pazaro": "https://pazaro.al",
    "Fredi Computers": "https://fredicomputers.al",
    "Ozone": "https://ozone.al",
    "SuperMart": "https://supermart.al",
    "Office Solution": "https://officesolution.al",
    "Alba Toner": "https://albatoner.al",
    "Aladini": "https://aladini.al",
    "Infosoft Office": "https://shop.infosoftoffice.al",
    "Computer Pro": "https://computerpro.al",
    "PC Store": "https://shop.pcstore.al",
    "CCS Office": "https://ccsoffice.al",
    "Andromeda": "https://andromeda.al",
    "Gjergji Kompjuter": "https://gjergjikompjuter.al",
    "Eco Market": "https://ecomarket.al",
}

SHTIGJET = ["/wp-json/wc/store/v1/products?per_page=1", "/sitemap.xml", "/"]


def provo(url, agjenti, timeout=25):
    k = urllib.request.Request(url, headers={
        "User-Agent": agjenti,
        "Accept": "text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "sq,en;q=0.8",
    })
    try:
        with urllib.request.urlopen(k, timeout=timeout) as p:
            return f"{p.status} ({len(p.read(4000))}b)"
    except urllib.error.HTTPError as e:
        return f"{e.code}"
    except Exception as e:
        return type(e).__name__


def main():
    rez = {}
    print(f"{'DYQANI':<20}{'SHTEGU':<42}{'I NDERSHËM':<14}{'I SHTIRUR'}")
    print("-" * 92)
    for emri, baza in DYQANET.items():
        rez[emri] = {}
        for sh in SHTIGJET:
            u = baza + sh
            a = provo(u, E_NDERSHME)
            time.sleep(1.5)
            b = provo(u, E_SHTIRUR)
            time.sleep(1.5)
            rez[emri][sh] = {"i_ndershem": a, "i_shtirur": b}
            shenje = "  ←" if a.startswith("200") and not b.startswith("200") else ""
            print(f"{emri[:19]:<20}{sh[:41]:<42}{a:<14}{b}{shenje}")
        print()
    io.open("docs/diagnoza.json", "w", encoding="utf-8").write(
        json.dumps(rez, ensure_ascii=False, indent=1))

    fiton = sum(1 for e in rez.values() for s in e.values()
                if s["i_ndershem"].startswith("200") and not s["i_shtirur"].startswith("200"))
    humb = sum(1 for e in rez.values() for s in e.values()
               if s["i_shtirur"].startswith("200") and not s["i_ndershem"].startswith("200"))
    print(f"Adresa ku emri i ndershëm kalon dhe i shtiruri jo: {fiton}")
    print(f"Adresa ku ndodh e kundërta: {humb}")


main()
