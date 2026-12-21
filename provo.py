#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provon ç'hyrje të dhënash ka vërtet secili dyqan — para se të shkruhet lexuesi.

Pse: Neptun-i lexohej nga 7 faqe të shkruara me dorë dhe jepte 49 produkte;
Globe-i nga fjalë kërkimi dhe me filtër që hidhte poshtë elektroshtëpiakët.
Hamendja s'punon — çdo dyqan ka rrugën e vet, dhe duhet gjetur, jo supozuar.

Provon me radhë: API-t e njohura (Woo, Shopify, Next.js, nopCommerce), hartat e
faqes (sitemap), dhe faqet e kategorive. Për secilën thotë sa produkte jep.
"""
import json, re, sys, time, urllib.parse, urllib.request, urllib.error

KOKA = {"User-Agent": "KRAHASO.AL/1.0 (krahasues çmimesh; +https://krahaso.al)",
        "Accept": "*/*"}


def merr(adresa, afati=25):
    try:
        k = urllib.request.Request(adresa, headers=KOKA)
        with urllib.request.urlopen(k, timeout=afati) as p:
            return p.getcode(), p.read(1_500_000).decode("utf-8", "replace"), dict(p.headers)
    except urllib.error.HTTPError as e:
        return e.code, "", dict(getattr(e, "headers", {}) or {})
    except Exception as e:
        return 0, type(e).__name__, {}


SHTIGJET = [
    # emri                      shtegu
    ("woo store",               "/wp-json/wc/store/products?per_page=1"),
    ("woo store v1",            "/wp-json/wc/store/v1/products?per_page=1"),
    ("shopify",                 "/products.json?limit=1"),
    ("api/products",            "/api/products?limit=1"),
    ("api/products (pa kufi)",  "/api/products"),
    ("api/categories",          "/api/categories"),
    ("api/category",            "/api/category"),
    ("api/catalog",             "/api/catalog"),
    ("api/search",              "/api/search?q=a"),
    ("api/v1/products",         "/api/v1/products"),
    ("next data",               "/_next/data"),
    ("sitemap",                 "/sitemap.xml"),
    ("sitemap_index",           "/sitemap_index.xml"),
    ("sitemap products",        "/product-sitemap.xml"),
    ("robots",                  "/robots.txt"),
    ("graphql",                 "/graphql?query=%7B__typename%7D"),
]


def sa_artikuj(teksti):
    """Sa produkte duken te përgjigjja — pa u varur nga forma e saj."""
    t = teksti.strip()
    if not t:
        return 0
    if t[0] in "[{":
        try:
            d = json.loads(t)
        except Exception:
            return -1
        if isinstance(d, list):
            return len(d)
        for celes in ("products", "items", "data", "results", "hits", "docs"):
            v = d.get(celes) if isinstance(d, dict) else None
            if isinstance(v, list):
                return len(v)
            if isinstance(v, dict):
                for c2 in ("items", "products", "results"):
                    if isinstance(v.get(c2), list):
                        return len(v[c2])
        return 1 if isinstance(d, dict) else 0
    if "<urlset" in t or "<sitemapindex" in t:
        return t.count("<loc>")
    return 0


def provo(hosti):
    print(f"\n=== {hosti} " + "=" * (56 - len(hosti)))
    baza = hosti if hosti.startswith("http") else "https://" + hosti
    gjetur = []
    for emri, shtegu in SHTIGJET:
        kodi, teksti, koka = merr(baza + shtegu)
        if kodi != 200:
            if kodi:
                print(f"   {emri:<22} HTTP {kodi}")
            else:
                print(f"   {emri:<22} {teksti}")
            continue
        sa = sa_artikuj(teksti)
        lloji = (koka.get("Content-Type") or "")[:28]
        shtese = ""
        for h in ("X-WP-Total", "X-Total-Count", "X-Total"):
            if koka.get(h):
                shtese = f" · {h}={koka[h]}"
        print(f"   {emri:<22} OK  artikuj={sa:<6}{lloji}{shtese}")
        if sa > 0 or "sitemap" in emri or emri == "robots":
            gjetur.append((emri, shtegu, sa, teksti[:400]))
        time.sleep(0.8)

    # harta e faqes: sa produkte ka vërtet
    for emri, shtegu, sa, _ in gjetur:
        if "sitemap" not in emri:
            continue
        kodi, teksti, _ = merr(baza + shtegu)
        nenhartat = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", teksti)
        prod = [u for u in nenhartat if re.search(r"produc|produkt|artikull|item", u, re.I)]
        print(f"   → {shtegu}: {len(nenhartat)} lidhje, prej tyre {len(prod)} harta produktesh")
        for u in prod[:3]:
            kodi2, t2, _ = merr(u)
            if kodi2 == 200:
                print(f"      {u.split('/')[-1][:46]}: {t2.count('<loc>')} adresa")
            time.sleep(0.8)

    # shenjat e platformës te faqja kryesore
    kodi, teksti, _ = merr(baza + "/")
    if kodi == 200:
        shenjat = [s for s in ("woocommerce", "cdn.shopify", "prestashop", "Magento",
                               "nopCommerce", "__NEXT_DATA__", "nuxt", "Vue", "Angular",
                               "opencart", "bigcommerce")
                   if s.lower() in teksti.lower()]
        print(f"   faqja: {kodi} · shenja: {', '.join(shenjat) or 'asnjë e njohur'}")
        m = re.search(r'"(?:apiUrl|API_URL|baseUrl|apiBase)"\s*:\s*"([^"]{6,90})"', teksti)
        if m:
            print(f"   adresa e API-t te faqja: {m.group(1)}")


def main():
    hostet = sys.argv[1:] or ["neptun.al", "globe.al", "megatek.al", "gotech.al", "aza.al"]
    for h in hostet:
        try:
            provo(h)
        except Exception as e:
            print(f"   {h}: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
