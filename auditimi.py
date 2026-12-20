#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mat sa produkte ka vërtet secili dyqan kundrejt sa marrim ne.

Pse: kufijtë (maksimumi=600/700/900, MerrJep 3 faqe) i presin katalogët pa na
e thënë. Ky skript e nxjerr numrin e vërtetë aty ku dyqani e jep vetë:
  - WooCommerce  → koka X-WP-Total
  - Shopify      → numërimi i faqeve të products.json
  - çdo platformë→ sa adresa produktesh ka në sitemap

Xhiron në GitHub, ku rrjeti është i lirë. Shkruan docs/auditimi.json.
"""
import json, io, os, re, sys, collections, urllib.request, urllib.error, gzip
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vezhguesi import merr, WOO, F_PROD, lexo          # noqa: E402

KOHA = 25
RX_PROD = re.compile(r"/(product|produkt|products|shop|p)/", re.I)


def sa_kemi():
    d = lexo(F_PROD, {}).get("produktet", [])
    c = collections.Counter(p["dyqani"] for p in d)
    return c


def woo_total(baza):
    for rr in ("/wp-json/wc/store/v1", "/wp-json/wc/store"):
        try:
            k = urllib.request.Request(f"{baza}{rr}/products?per_page=1",
                                       headers={"User-Agent": "KRAHASO.AL/1.0 (+https://krahaso.al)"})
            with urllib.request.urlopen(k, timeout=KOHA) as p:
                t = p.headers.get("X-WP-Total")
                if t and t.isdigit():
                    return int(t)
        except Exception:
            continue
    return None


def shopify_total(baza):
    n = 0
    for f in range(1, 80):
        try:
            d = merr(f"{baza}/products.json?limit=250&page={f}", json_=True)
        except Exception:
            break
        pr = (d or {}).get("products") or []
        if not pr:
            break
        n += len(pr)
        if len(pr) < 250:
            break
    return n or None


def sitemap_total(baza):
    """Numëron adresat e produkteve në sitemap, duke ndjekur edhe indekset."""
    pare, radhe, n = set(), [], 0
    for u in (f"{baza}/sitemap.xml", f"{baza}/sitemap_index.xml",
              f"{baza}/wp-sitemap.xml", f"{baza}/product-sitemap.xml"):
        radhe.append(u)
    while radhe and len(pare) < 60:
        u = radhe.pop(0)
        if u in pare:
            continue
        pare.add(u)
        try:
            t = merr(u)
        except Exception:
            continue
        if isinstance(t, bytes):
            if t[:2] == b"\x1f\x8b":
                t = gzip.decompress(t)
            t = t.decode("utf-8", "replace")
        lidhjet = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t)
        nen = [x for x in lidhjet if x.endswith((".xml", ".xml.gz"))]
        if nen:
            radhe += [x for x in nen if ("product" in x.lower() or "produkt" in x.lower()
                                         or len(nen) <= 12)][:40]
        n += sum(1 for x in lidhjet if not x.endswith((".xml", ".xml.gz")) and RX_PROD.search(x))
    return n or None


def mat(emri, baza):
    rez = {"dyqani": emri, "faqja": baza}
    try:
        rez["woo"] = woo_total(baza)
    except Exception as e:
        rez["woo"] = f"gabim: {type(e).__name__}"
    if not isinstance(rez.get("woo"), int):
        try:
            rez["shopify"] = shopify_total(baza)
        except Exception:
            rez["shopify"] = None
    try:
        rez["sitemap"] = sitemap_total(baza)
    except Exception:
        rez["sitemap"] = None
    vlerat = [v for v in (rez.get("woo"), rez.get("shopify"), rez.get("sitemap"))
              if isinstance(v, int) and v > 0]
    rez["ka_vertet"] = max(vlerat) if vlerat else None
    return rez


FAQET = dict(WOO)
FAQET.update({
    "Gjirafa50": "https://gjirafa50.com", "GjirafaMall": "https://gjirafamall.com",
    "Toner & Toner": "https://tonerandtoner.al", "Globe": "https://globe.al",
    "Planet Computers": "https://www.planetcomputers.al", "Foleja": "https://foleja.com",
    "Digital Albania": "https://digialbania.com", "Blingu": "https://blingu.al",
    "B2B Kancelari": "https://b2bkancelari.com", "Ozone": "https://ozone.al",
    "XitoShop": "https://xitoshop.com", "Aksesore.al": "https://aksesore.al",
    "Fredi Computers": "https://fredicomputers.al", "ShitBlej": "https://shitblej.al",
    "Albi Computers": "https://albicomputers.al", "Pazaro": "https://pazaro.al",
    "Aladini": "https://aladini.al", "Tana": "https://www.tana.al",
    "SuperMart": "https://supermart.al", "Alba Toner": "https://albatoner.al",
    "Office Solution": "https://officesolution.al", "Neptun": "https://www.neptun.al",
    "Infosoft Office": "https://shop.infosoftoffice.al",
})


def main():
    kemi = sa_kemi()
    emrat = sorted(set(FAQET) | set(kemi))
    with ThreadPoolExecutor(max_workers=6) as ex:
        rez = list(ex.map(lambda e: mat(e, FAQET[e]) if e in FAQET
                          else {"dyqani": e, "faqja": None, "ka_vertet": None}, emrat))
    for r in rez:
        r["kemi"] = kemi.get(r["dyqani"], 0)
        v = r.get("ka_vertet")
        r["mungon"] = (v - r["kemi"]) if isinstance(v, int) and v > r["kemi"] else 0
    rez.sort(key=lambda r: -(r["mungon"] or 0))
    io.open("docs/auditimi.json", "w", encoding="utf-8").write(
        json.dumps({"dyqanet": rez}, ensure_ascii=False, indent=1))

    print(f"{'DYQANI':<24}{'KEMI':>8}{'KA':>9}{'MUNGON':>9}  BURIMI")
    for r in rez:
        burimi = ("woo" if isinstance(r.get("woo"), int) else
                  "shopify" if isinstance(r.get("shopify"), int) and r.get("shopify") else
                  "sitemap" if r.get("sitemap") else "—")
        ka = r["ka_vertet"] if r["ka_vertet"] else "?"
        print(f"{r['dyqani'][:23]:<24}{r['kemi']:>8}{str(ka):>9}{str(r['mungon'] or ''):>9}  {burimi}")
    gjithsej = sum(r["mungon"] or 0 for r in rez)
    print(f"\nTOTALI që na mungon, aty ku dyqani e thotë vetë: {gjithsej}")


main()
