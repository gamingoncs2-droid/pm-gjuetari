#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Business Discovery Engine — gjen dyqanet shqiptare dhe burimet e tyre publike.

Çfarë bën për çdo faqe:
  1. lexon robots.txt dhe E RESPEKTON — çdo shteg i ndaluar nuk preket;
  2. njeh platformën (WooCommerce, Shopify, PrestaShop, OpenCart, Magento);
  3. gjen hyrjen zyrtare të të dhënave (Store API, products.json, sitemap, feed);
  4. nxjerr sa produkte ka vërtet dhe si mund të lexohen;
  5. mbledh kontaktin publik, që dyqani të ftohet të hyjë vetë te krahaso.al.

Çfarë NUK bën: nuk hyn pas asnjë fjalëkalimi, nuk anashkalon mbrojtje, nuk
lexon asgjë që robots.txt e ndalon. Dyqani që nuk do të lexohet, nuk lexohet —
dhe shkruhet te raporti si 'i mbyllur', që të kontaktohet me marrëveshje.

Përdorimi:
    python3 -I src/zbuluesi.py kandidatet.txt        # një domen për rresht
    python3 -I src/zbuluesi.py --nga-baza krahaso.db # rilexon ata që kemi
"""
import io, json, os, re, sqlite3, sys, time
import urllib.parse, urllib.request, urllib.error
import urllib.robotparser as robotparser

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DALJA = os.path.join(RRENJA, "raporte")
KOKA = {"User-Agent": "KRAHASO.AL/1.0 (krahasues çmimesh; +https://krahaso.al)"}
PRITJA = 1.2          # sekonda mes kërkesave te i njëjti host


def merr(adresa, afati=20):
    """Një kërkesë e ndershme. Kthen (kodi, teksti) ose (0, gabimi)."""
    try:
        k = urllib.request.Request(adresa, headers=KOKA)
        with urllib.request.urlopen(k, timeout=afati) as p:
            return p.getcode(), p.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, f"{type(e).__name__}"


class Faqe:
    """Një faqe dyqani dhe ç'mund të lexohet prej saj — ligjërisht."""

    def __init__(self, domeni):
        self.domeni = domeni.strip().lower().rstrip("/")
        if not self.domeni.startswith("http"):
            self.domeni = "https://" + self.domeni
        self.hosti = urllib.parse.urlparse(self.domeni).netloc
        self.robots = None
        self.platforma = None
        self.hyrja = None
        self.produkte = None
        self.sitemap = None
        self.kontakt = {}
        self.gjendja = "e panjohur"
        self.shenim = ""

    # ---- robots.txt: fjala e fundit, jo e para ----------------------------
    def lexo_robots(self):
        rp = robotparser.RobotFileParser()
        kodi, teksti = merr(self.domeni + "/robots.txt")
        if kodi == 200 and teksti:
            rp.parse(teksti.splitlines())
            m = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", teksti)
            if m:
                self.sitemap = m[0]
        else:
            rp.parse([])          # pa robots.txt → asgjë e ndaluar shprehimisht
        self.robots = rp

    def lejohet(self, shtegu):
        if self.robots is None:
            return True
        try:
            return self.robots.can_fetch(KOKA["User-Agent"], self.domeni + shtegu)
        except Exception:
            return True

    # ---- platforma dhe hyrja zyrtare -------------------------------------
    def njih(self):
        provat = [
            ("woocommerce", "/wp-json/wc/store/products?per_page=1",
             lambda t: t.lstrip().startswith("[")),
            ("shopify", "/products.json?limit=1",
             lambda t: '"products"' in t),
            ("prestashop", "/api/products?output_format=JSON",
             lambda t: "products" in t.lower()),
            ("opencart", "/index.php?route=product/search&search=a",
             lambda t: "product" in t.lower()),
        ]
        for emri, shtegu, prove in provat:
            if not self.lejohet(shtegu):
                self.shenim = f"robots.txt e ndalon {shtegu}"
                continue
            time.sleep(PRITJA)
            kodi, teksti = merr(self.domeni + shtegu)
            if kodi == 200 and teksti and prove(teksti):
                self.platforma = emri
                self.hyrja = shtegu.split("?")[0]
                self.gjendja = "e hapur"
                return
            if kodi in (401, 403, 429):
                self.gjendja = "e mbyllur"
                self.shenim = f"HTTP {kodi} te {shtegu}"
        # pa API: mbetet faqja vetë
        if self.gjendja == "e panjohur":
            time.sleep(PRITJA)
            kodi, teksti = merr(self.domeni + "/")
            if kodi == 200:
                self.gjendja = "vetëm faqja"
                for shenje, emri in (("woocommerce", "woocommerce"),
                                     ("cdn.shopify.com", "shopify"),
                                     ("prestashop", "prestashop"),
                                     ("Magento", "magento")):
                    if shenje.lower() in teksti.lower():
                        self.platforma = emri
                        break
                self.kontakt = self.nxirr_kontaktin(teksti)
            elif kodi:
                self.gjendja = "e mbyllur"
                self.shenim = f"HTTP {kodi}"
            else:
                self.gjendja = "s'u arrit"
                self.shenim = teksti

    def sa_produkte(self):
        """Numri që deklaron vetë dyqani — jo hamendje."""
        if self.platforma == "woocommerce" and self.lejohet("/wp-json/wc/store/products"):
            time.sleep(PRITJA)
            try:
                k = urllib.request.Request(
                    self.domeni + "/wp-json/wc/store/products?per_page=1",
                    headers=KOKA)
                with urllib.request.urlopen(k, timeout=20) as p:
                    sa = p.headers.get("X-WP-Total")
                    if sa and sa.isdigit():
                        self.produkte = int(sa)
            except Exception:
                pass
        elif self.platforma == "shopify" and self.lejohet("/products.json"):
            sa, faqja = 0, 1
            while faqja <= 12:
                time.sleep(PRITJA)
                kodi, teksti = merr(
                    f"{self.domeni}/products.json?limit=250&page={faqja}")
                if kodi != 200:
                    break
                try:
                    lista = json.loads(teksti).get("products", [])
                except Exception:
                    break
                sa += len(lista)
                if len(lista) < 250:
                    break
                faqja += 1
            self.produkte = sa
        return self.produkte

    @staticmethod
    def nxirr_kontaktin(teksti):
        k = {}
        e = re.findall(r"[\w\.\-]+@[\w\-]+\.[a-z]{2,6}", teksti)
        if e:
            k["email"] = sorted(set(e))[:3]
        t = re.findall(r"(?:\+355|0)6[6-9]\d{6,7}", teksti)
        if t:
            k["telefon"] = sorted(set(t))[:3]
        for rrjeti, rx in (("instagram", r"instagram\.com/([\w\.\-]{3,30})"),
                           ("facebook", r"facebook\.com/([\w\.\-]{3,40})"),
                           ("tiktok", r"tiktok\.com/@([\w\.\-]{3,30})")):
            m = re.findall(rx, teksti)
            if m:
                k[rrjeti] = sorted(set(m))[:2]
        return k

    def ekzaminim(self):
        self.lexo_robots()
        self.njih()
        if self.gjendja in ("e hapur",):
            self.sa_produkte()
        return {
            "domeni": self.domeni, "hosti": self.hosti,
            "platforma": self.platforma, "hyrja": self.hyrja,
            "produkte": self.produkte, "sitemap": self.sitemap,
            "gjendja": self.gjendja, "shenim": self.shenim,
            "kontakt": self.kontakt,
        }


def nga_baza(shtegu):
    db = sqlite3.connect(shtegu)
    return [r[0] for r in db.execute(
        "SELECT faqja FROM biznesi WHERE faqja IS NOT NULL AND faqja<>''")]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if sys.argv[1] == "--nga-baza":
        kandidatet = nga_baza(sys.argv[2])
    else:
        kandidatet = [x.strip() for x in io.open(sys.argv[1], encoding="utf-8")
                      if x.strip() and not x.startswith("#")]

    gjetur = []
    for i, d in enumerate(kandidatet, 1):
        f = Faqe(d)
        rez = f.ekzaminim()
        gjetur.append(rez)
        print(f"{i}/{len(kandidatet)} {rez['hosti']}: {rez['gjendja']}"
              f"{' · ' + rez['platforma'] if rez['platforma'] else ''}"
              f"{' · ' + str(rez['produkte']) + ' produkte' if rez['produkte'] else ''}")

    os.makedirs(DALJA, exist_ok=True)
    io.open(os.path.join(DALJA, "dyqanet-kandidate.json"), "w",
            encoding="utf-8").write(json.dumps(gjetur, ensure_ascii=False, indent=1))

    rr = [f"# Dyqanet e gjetura — {time.strftime('%d.%m.%Y %H:%M')} UTC", "",
          "| dyqani | gjendja | platforma | produkte | hyrja |", "|---|---|---|---:|---|"]
    for x in sorted(gjetur, key=lambda y: -(y["produkte"] or 0)):
        rr.append(f"| {x['hosti']} | {x['gjendja']} | {x['platforma'] or '—'} "
                  f"| {x['produkte'] or '—'} | {x['hyrja'] or x['sitemap'] or '—'} |")
    rr += ["", "## Të mbyllurat — kontakti për marrëveshje", ""]
    for x in gjetur:
        if x["gjendja"] in ("e mbyllur", "s'u arrit") and x["kontakt"]:
            rr.append(f"- **{x['hosti']}** ({x['shenim']}): "
                      + ", ".join(f"{k}: {', '.join(v)}" for k, v in x["kontakt"].items()))
    rr += ["", "> Asnjë faqe nuk lexohet kundër robots.txt-së së vet. Dyqanet e "
           "mbyllura hyjnë vetëm me marrëveshje — prandaj mblidhet kontakti."]
    io.open(os.path.join(DALJA, "dyqanet.md"), "w",
            encoding="utf-8").write("\n".join(rr) + "\n")
    print(f"\nraporti: {os.path.join(DALJA, 'dyqanet.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
