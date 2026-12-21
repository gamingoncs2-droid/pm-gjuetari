#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Identiteti Kanonik i produktit — motori që njeh të njëjtin produkt
nëpër dyqane të ndryshme, edhe kur emri shkruhet ndryshe.

Rregulli i parë: KURRË nuk fshihet e nuk bashkohet asgjë. Produktet, ofertat
dhe historia mbeten ashtu siç janë. Grupimi është një SHTRESË mbi to: çdo
produkt merr një 'identitet' dhe lidhja ruan metodën dhe sigurinë. Po doli
gabim, hiqet lidhja — jo të dhënat.

Shtresat, nga më e sigurta te më e dyshimta:

  1. BARKOD (EAN-13/8, UPC-12) — numri i prodhuesit. Siguri 1.00.
  2. MARKË + KOD MODELI (MPN) — p.sh. HP + CE505A. Siguri 0.95.
  3. MARKË + MODEL + SPECIFIKA — p.sh. Lenovo + ThinkPad T14 + 16GB + 512GB.
     Siguri 0.82–0.92 sipas sa specifika përputhen.
  4. FUZZY mbi emrin e njësuar, vetëm brenda të njëjtës markë/kategori.
     Siguri 0.60–0.80.
  5. AI — vetëm për brezin e dyshimtë 0.55–0.75, dhe jo vetë: propozon, dhe
     rasti shkon te radha e rishikimit me dorë.

Variantet (ngjyra, kapaciteti, madhësia) nuk janë i njëjti produkt kur
ndryshojnë çmimin: 'iPhone 15 128GB' dhe 'iPhone 15 256GB' mbeten dy identitete,
por të lidhura si variante të së njëjtës familje.

Përdorimi:
    python3 -I src/identiteti.py ../docs/produktet.json          # simulim
    python3 -I src/identiteti.py ../docs/produktet.json --sql dalja.sql
"""
import hashlib, io, json, os, re, sqlite3, sys, unicodedata
from collections import defaultdict

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- njësimi ---

# fjalë që nuk thonë asgjë për identitetin e produktit
MBETURINA = {
    "new", "e", "re", "i", "ri", "origjinal", "original", "orig", "genuine",
    "me", "per", "për", "dhe", "ne", "në", "nga", "te", "tek", "the", "for",
    "with", "and", "of", "pcs", "pc", "cope", "copë", "set", "kit", "box",
    "garanci", "garancia", "stok", "oferta", "ofertë", "promo", "zbritje",
    "ulje", "shitje", "produkt", "produkti", "model", "modeli", "kodi",
    "gjeneratë", "gjenerata", "gen", "ngjyrë", "ngjyra", "color", "colour",
}

# njëjtësime: fjala e majtë zëvendësohet me atë të djathtë
SINONIME = {
    "notebook": "laptop", "laptopi": "laptop", "laptope": "laptop",
    "kompjuter": "pc", "kompjuteri": "pc", "desktop": "pc", "komputer": "pc",
    "maus": "mouse", "mi": "mouse", "miu": "mouse", "mausi": "mouse",
    "tastiere": "keyboard", "tastiera": "keyboard", "tastierë": "keyboard",
    "kufje": "headphones", "kufjet": "headphones", "headset": "headphones",
    "ngjyre": "toner", "bojë": "toner", "boje": "toner", "cartridge": "toner",
    "kartrixh": "toner", "kasete": "toner", "kasetë": "toner",
    "lavatrice": "lavatrice", "lavatriçe": "lavatrice",
    "frigorifer": "frigorifer", "frigoriferi": "frigorifer",
    "telefon": "telefon", "celular": "telefon", "smartphone": "telefon",
    "monitor": "monitor", "monitori": "monitor", "ekran": "monitor",
    "printeri": "printer", "printera": "printer", "stampant": "printer",
    "kabllo": "kabell", "kabull": "kabell", "kavo": "kabell", "cable": "kabell",
    "adaptor": "adapter", "adaptori": "adapter", "adapter": "adapter",
    "karikues": "charger", "karikuesi": "charger",
    "cante": "cante", "çantë": "cante", "canta": "cante", "bag": "cante",
    "zi": "zeze", "zezë": "zeze", "black": "zeze",
    "bardhe": "bardhe", "bardhë": "bardhe", "white": "bardhe",
}

# markat e njohura — nxirren nga vetë të dhënat, kjo është vetëm nisja
MARKA_ALIAS = {
    "hewlett": "HP", "hewlett-packard": "HP", "hp": "HP",
    "apple": "APPLE", "iphone": "APPLE", "ipad": "APPLE", "macbook": "APPLE",
    "samsung": "SAMSUNG", "lenovo": "LENOVO", "dell": "DELL", "asus": "ASUS",
    "acer": "ACER", "msi": "MSI", "canon": "CANON", "epson": "EPSON",
    "brother": "BROTHER", "xerox": "XEROX", "kyocera": "KYOCERA",
    "lexmark": "LEXMARK", "ricoh": "RICOH", "konica": "KONICA", "oki": "OKI",
    "pantum": "PANTUM", "sony": "SONY", "lg": "LG", "philips": "PHILIPS",
    "logitech": "LOGITECH", "toshiba": "TOSHIBA", "sharp": "SHARP",
    "panasonic": "PANASONIC", "zebra": "ZEBRA", "bosch": "BOSCH",
    "indesit": "INDESIT", "whirlpool": "WHIRLPOOL", "candy": "CANDY",
    "ariston": "ARISTON", "miele": "MIELE", "beko": "BEKO", "vivax": "VIVAX",
    "xiaomi": "XIAOMI", "huawei": "HUAWEI", "nokia": "NOKIA", "tplink": "TP-LINK",
    "tp-link": "TP-LINK", "ubiquiti": "UBIQUITI", "mikrotik": "MIKROTIK",
    "kingston": "KINGSTON", "crucial": "CRUCIAL", "seagate": "SEAGATE",
    "western": "WD", "wd": "WD", "sandisk": "SANDISK", "corsair": "CORSAIR",
    "gigabyte": "GIGABYTE", "intel": "INTEL", "amd": "AMD", "nvidia": "NVIDIA",
    "niimbot": "NIIMBOT", "rongta": "RONGTA", "bixolon": "BIXOLON",
}


def pa_thekse(t):
    t = (t or "").replace("ë", "e").replace("Ë", "E").replace("ç", "c").replace("Ç", "C")
    return "".join(c for c in unicodedata.normalize("NFKD", t)
                   if not unicodedata.combining(c))


def normalizo(emri):
    """Emri → tekst i njësuar: pa thekse, pa shenja, njësi të ngjitura."""
    t = pa_thekse(emri or "").lower()
    t = t.replace("″", '"').replace("”", '"').replace("’", "'")
    # njësitë ngjiten: '16 gb' → '16gb', '1 tb' → '1tb', '15.6 inch' → '15.6"'
    t = re.sub(r"(\d+(?:[.,]\d+)?)\s*(gb|tb|mb|kb|ghz|mhz|watt|w|v|mah|ml|l|kg|g|mm|cm|mt|m)\b",
               lambda m: m.group(1)
               + {"watt": "w", "mt": "m"}.get(m.group(2), m.group(2)), t)
    t = re.sub(r"(\d+(?:[.,]\d+)?)\s*(?:inch|inç|inc|''|\")",
               lambda m: m.group(1).replace(",", ".") + '"', t)
    t = re.sub(r"(\d)(magenta|cyan|yellow|black|bk)\b", r"\1 \2", t)
    t = re.sub(r"[^\w\".\-/+]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def shenjat(teksti):
    """Teksti i njësuar → bashkësia e fjalëve që vlejnë."""
    f = []
    for x in teksti.split():
        x = x.strip(".-/+\"")
        if not x or x in MBETURINA:
            continue
        x = SINONIME.get(x, x)
        if x in MBETURINA:
            continue
        f.append(x)
    return f


# ------------------------------------------------------------- nxjerrësit ---

BARKOD = re.compile(r"(?<!\d)(\d{13}|\d{12}|\d{8})(?!\d)")
# kod modeli: shkronja+shifra të përziera, p.sh. CE505A, W1106A, ANV16-A71-R0YK,
# MK1E3LL/A, SR630V2. Jo matje (16GB, 512GB, 1TB) dhe jo vite.
NJESITE = ("gbps|mbps|kbps|gb|tb|mb|ghz|mhz|khz|hz|wh|mah|w|v|a|ml|l|kg|gr|g|"
           "mm|cm|m|dpi|ppm|rpm|nits|lumen|bit|ms|faqe|flete|fletë|cope|copë|"
           "pack|pako|ks|x|k|p|\"")
MATJE = re.compile(r"^\d+(?:[.,]\d+)?(?:" + NJESITE + r")?$")


def barkodi_i(p):
    """Barkod nga fusha 'kodi' ose nga emri. Kontrollon shifrën e kontrollit.

    Nga emri pranohen vetëm 13 ose 12 shifra. Një numër me 8 shifra brenda
    emrit është pothuajse gjithmonë kod pjese (p.sh. toneri Oki 44844616) dhe
    një në dhjetë prej tyre e kalon rastësisht provën e barkodit — kjo i
    bashkonte produkte krejt të ndryshme.
    """
    for burim, lejo_8 in ((p.get("kodi") or "", True), (p.get("emri") or "", False)):
        for m in BARKOD.finditer(str(burim)):
            k = m.group(1)
            if len(k) == 8 and not lejo_8:
                continue
            if kontrolli_i_barkodit(k):
                return k
    return None


def kontrolli_i_barkodit(k):
    """Shifra e fundit e EAN/UPC llogaritet nga të tjerat — kjo i heq numrat
    e rastësishëm (kode të brendshme dyqani) që duken si barkod."""
    if len(k) not in (8, 12, 13) or not k.isdigit():
        return False
    shifrat = [int(c) for c in k]
    kontrolli = shifrat.pop()
    shuma, pesha = 0, 3
    for c in reversed(shifrat):
        shuma += c * pesha
        pesha = 1 if pesha == 3 else 3
    return (10 - shuma % 10) % 10 == kontrolli


# Kode që duken si modele por janë aftësi teknike: AC600 (shpejtësia e WiFi-t),
# 600D (trashësia e fijes), DDR4, PCIE4, USB3. I ndajnë me dhjetëra produkte,
# ndaj si kod modeli bashkojnë gjëra që s'kanë lidhje.
AFTESI = re.compile(r"^(ac|ax|ad|bt|ddr|pcie|sata|usb|hd|fhd|uhd|wifi|n|g|cat)?"
                    r"\d+[a-z]?$")
# procesorët: i5-8265U, i7-13620H, R5-5600 — kod i vërtetë, por i pjesës, jo i
# produktit; i njëjti procesor del te dhjetëra makina të ndryshme
PROCESOR = re.compile(r"^(i[3579]|m[1-4]|r[3579]|ryzen|ultra)-?\d{3,5}[a-z]{0,3}$")
# fjalë që tregojnë veti, jo model: 24-port, 2r-460, 4-bay
FJALE_JO_KOD = {"port", "ports", "pin", "pins", "core", "cores", "bay", "bays",
                "slot", "way", "pack", "pako", "white", "black", "round", "led",
                "usb", "hdmi", "vga", "rgb", "dpi", "rack", "desktop", "watt",
                "volt", "set", "key", "keys", "r", "x", "cdn", "dn", "dw",
                # '12th Gen', '3rd Gen' — brezi i procesorit, jo modeli
                "th", "st", "nd", "rd", "gen", "generation", "v", "ver"}


def kodi_i_modelit(teksti, marka=None):
    """Kodet e mundshme të modelit brenda emrit, nga më i gjati te më i shkurti."""
    kandidate = []
    pa_marre = matjet(teksti)
    for x in re.split(r"[\s,;()\[\]]+", teksti):
        x = x.strip(".-/")
        if len(x) < 4 or len(x) > 24:
            continue
        if MATJE.match(x) or x in pa_marre:
            continue
        ka_shkronje = any(c.isalpha() for c in x)
        ka_shifer = any(c.isdigit() for c in x)
        if not (ka_shkronje and ka_shifer):
            continue
        # një shkronjë e vetme s'mjafton për kod: '600d' është trashësi, jo model
        if sum(c.isalpha() for c in x) < 2:
            continue
        if PROCESOR.match(x):
            continue
        shkronjat = [y for y in re.split(r"[\d\W_]+", x) if y]
        if shkronjat and all(y in FJALE_JO_KOD for y in shkronjat):
            continue
        if AFTESI.match(x):
            continue
        pjeset = [y for y in re.split(r"[/\-]", x) if y]
        if pjeset and all(MATJE.match(y) or y in pa_marre for y in pjeset):
            continue
        if marka and x == marka.lower():
            continue
        if re.match(r"^(19|20)\d{2}$", x):
            continue
        kandidate.append(x)
    # kodi i vërtetë është zakonisht ai me më shumë shifra dhe më i gjatë
    kandidate.sort(key=lambda x: (sum(c.isdigit() for c in x), len(x)), reverse=True)
    return kandidate


def marka_e(p, teksti):
    """Marka: nga fusha e dyqanit po pati, përndryshe nga emri."""
    m = (p.get("marka") or "").strip()
    if m:
        return MARKA_ALIAS.get(pa_thekse(m).lower(), pa_thekse(m).upper())
    for x in teksti.split()[:5]:
        if x in MARKA_ALIAS:
            return MARKA_ALIAS[x]
    return None


SPECIFIKA = [
    ("ram",     re.compile(r"\b(\d{1,3})gb\s*(?:ram|ddr\d?|memorie)\b")),
    ("disk",    re.compile(r"\b(\d{1,4})(gb|tb)\s*(?:ssd|hdd|nvme|m\.?2|disk)\b")),
    ("ekran",   re.compile(r"\b(\d{1,2}(?:\.\d)?)\"")),
    ("cpu",     re.compile(r"\b(i[3579]|ultra\s?[3579]|ryzen\s?[3579]|celeron|pentium|xeon|m[1-4])\b")),
    ("brezi",   re.compile(r"\b(\d{4,5})(?:h|u|hx|hq|k|kf|g7)\b")),
    ("faqe",    re.compile(r"\b(\d{3,6})\s*faqe\b")),
    ("kapacitet", re.compile(r"\b(\d{1,3})\s*(?:kg|litra|l)\b")),
    # gjatësia e kabllos dhe fuqia e ushqyesit: dy produkte që ndryshojnë
    # vetëm këtu NUK janë i njëjti produkt, sado i njëjtë të jetë emri
    ("gjatesia", re.compile(r"\b(\d{1,3}(?:\.\d)?)(m|cm)\b")),
    ("fuqia",    re.compile(r"\b(\d{2,4})w\b")),
]

# specifikat ku një ndryshim do të thotë produkt tjetër, jo i njëjti
PERPLASJE = ("ram", "disk", "ekran", "faqe", "kapacitet", "gjatesia", "fuqia", "cpu")

NGJYRAT = {"zeze", "bardhe", "blu", "blue", "kuq", "kuqe", "red", "gri", "grey",
           "gray", "argjend", "argjendi", "silver", "arte", "artë", "gold",
           "jeshil", "jeshile", "green", "roze", "rozë", "pink", "vjollce",
           "portokalli", "orange", "verdhe", "yellow", "cyan", "magenta",
           "black", "white", "titanium", "titan", "grafit", "bezhe", "kafe",
           "hiri", "ngjyre-hiri",
           # kodet e ngjyrave te tonerët
           "bk", "b", "c", "m", "y", "k", "kaltër", "kalter", "e-zeze"}


MATJET = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*(" + NJESITE + r")\b")


def numrat_e_matjeve(teksti):
    """Vetëm numrat e matjeve: 7000 nga '7000 faqe', 200 nga '200gr'."""
    return {v.replace(",", ".").rstrip("0").rstrip(".") or v
            for v, _ in MATJET.findall(teksti)} | {v for v, _ in MATJET.findall(teksti)}


def matjet(teksti):
    """Të gjitha matjet e emrit si bashkësi: 16gb, 512gb, 15.6", 90w…
    Njësohen tb→gb që '1tb' dhe '1000gb' të mos dalin të ndryshme."""
    dalje = set()
    for v, nj in MATJET.findall(teksti):
        try:
            n = float(v.replace(",", "."))
        except ValueError:
            continue
        if nj == "tb":
            n, nj = n * 1024, "gb"
        elif nj in ("flete", "fletë"):
            nj = "flete"
        elif nj in ("cope", "copë", "ks", "pack", "pako"):
            nj = "cope"
        elif nj == "g":
            nj = "gr"
        dalje.add(f"{n:g}{nj}")
    return dalje


def specifikat(teksti):
    s = {}
    for emri, rx in SPECIFIKA:
        m = rx.search(teksti)
        if m:
            s[emri] = "".join(x for x in m.groups() if x).replace(" ", "")
    return s


def gjurma_e_fotos(adresa):
    """Shenja e figurës: emri i skedarit pa shtegun dhe pa parametrat.

    Dy dyqane që shesin të njëjtin produkt shkarkojnë shpesh të njëjtën figurë
    nga prodhuesi. Kur emri i skedarit përputhet, kjo është provë shumë më e
    fortë se çdo ngjashmëri emri — dhe deri tani nuk përdorej fare.
    """
    if not adresa:
        return None
    emri = str(adresa).split("?")[0].rstrip("/").rsplit("/", 1)[-1].lower()
    emri = re.sub(r"[-_]?\d{2,4}x\d{2,4}", "", emri)      # madhësitë: -600x600
    emri = re.sub(r"[-_](thumb|small|large|medium|big)\b", "", emri)
    emri = re.sub(r"\.(jpe?g|png|webp|gif|avif)$", "", emri)
    emri = re.sub(r"[^a-z0-9]+", "", emri)
    return emri if len(emri) >= 8 else None


def varianti(fjalet):
    """Ngjyra/variantet — nuk e ndajnë familjen, por e ndajnë identitetin."""
    return sorted(x for x in fjalet if x in NGJYRAT)


# ------------------------------------------------------------- identiteti ---

class Produkt:
    __slots__ = ("nr", "dyqani", "emri", "kategoria", "cmimi", "kodi", "link",
                 "teksti", "fjalet", "marka", "barkodi", "kodet", "spec",
                 "matjet", "nr_matjeve", "variant", "celesi", "metoda", "siguria",
                 "baza_id", "marka_id", "kategoria_id", "cmimi_max", "dyqane",
                 "gjurma_fotos")

    def __init__(self, nr, p):
        self.nr = nr
        self.dyqani = p.get("dyqani") or ""
        self.emri = p.get("emri") or ""
        self.kategoria = p.get("kategoria") or ""
        self.cmimi = p.get("cmimi")
        self.kodi = (p.get("kodi") or "").strip()
        self.link = p.get("link") or ""
        self.teksti = normalizo(self.emri)
        self.fjalet = shenjat(self.teksti)
        self.marka = marka_e(p, self.teksti)
        self.barkodi = barkodi_i(p)
        self.kodet = kodi_i_modelit(self.teksti, self.marka)
        # Dyqanet e mirë e vënë kodin e prodhuesit te fusha e vet — ai vlen më
        # shumë se çdo kod i nxjerrë nga emri, por vetëm kur s'është barkod.
        vet = re.sub(r"[^\w\-/]", "", self.kodi).lower()
        if (4 <= len(vet) <= 24 and not vet.isdigit()
                and any(c.isdigit() for c in vet) and any(c.isalpha() for c in vet)):
            self.kodet = [vet] + [x for x in self.kodet if x != vet]
        self.spec = specifikat(self.teksti)
        self.matjet = matjet(self.teksti)
        self.nr_matjeve = numrat_e_matjeve(self.teksti)
        self.variant = varianti(self.fjalet)
        self.celesi = None
        self.metoda = None
        self.siguria = 0.0
        self.baza_id = None
        self.marka_id = None
        self.kategoria_id = None
        self.cmimi_max = None
        self.dyqane = 0
        self.gjurma_fotos = None


class Bashkimi:
    """Union-find: bashkon produktet në grupe pa i prekur të dhënat."""

    def __init__(self, n):
        self.p = list(range(n))
        self.pse = {}

    def gjej(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def bashko(self, a, b, metoda, siguria):
        ra, rb = self.gjej(a), self.gjej(b)
        if ra == rb:
            return False
        self.p[rb] = ra
        self.pse[(min(a, b), max(a, b))] = (metoda, siguria)
        return True

    def grupet(self):
        g = defaultdict(list)
        for i in range(len(self.p)):
            g[self.gjej(i)].append(i)
        return g


def shenje_dalluese(a, c, vetem_me_shkronja=False):
    """A ndajnë të dy një shenjë që vërtet identifikon një model?

    Pa këtë, fuzzy-ja bashkon çdo dy emra që ndajnë shumë fjalë: 'DESPAR
    SFOGLIATINE 200GR' me 'DESPAR COKOKREM 200GR' — i njëjti dyqan, i njëjti
    peshë, produkt krejt tjetër. Matjet nuk vlejnë si shenjë: 200GR e ka gjysma
    e dyqanit. Vlen vetëm kodi: shkronja+shifra (G10, CF287A) ose një numër i
    gjatë (45488802).
    """
    bashke = set(a.fjalet) & set(c.fjalet)
    for x in bashke:
        if (x in a.matjet or x in c.matjet or MATJE.match(x)
                or x in a.nr_matjeve or x in c.nr_matjeve):
            continue
        # Të njëjtat përjashtime si te kodi i modelit: 'AC750' është shpejtësi
        # WiFi-je, '2R-460' lloj rrotulle, 'i5-8265U' procesor — secila e
        # përbashkët për dhjetëra produkte të ndryshme.
        if AFTESI.match(x) or PROCESOR.match(x):
            continue
        shkronjat = [y for y in re.split(r"[\d\W_]+", x) if y]
        if shkronjat and all(y in FJALE_JO_KOD for y in shkronjat):
            continue
        ka_shifer = any(ch.isdigit() for ch in x)
        sa_shkronja = sum(ch.isalpha() for ch in x)
        if ka_shifer and sa_shkronja >= 2 and len(x) >= 3:
            return x
        if not vetem_me_shkronja and x.isdigit() and len(x) >= 4:
            return x
    return None


def ngjashmeria(a, b):
    """Jaccard mbi fjalët, me peshë te fjalët e rralla. 0–1."""
    if a.marka and b.marka and a.marka != b.marka:
        return 0.0
    sa, sb = set(a.fjalet), set(b.fjalet)
    if not sa or not sb:
        return 0.0
    bashke = sa & sb
    gjithsej = sa | sb
    baza = len(bashke) / len(gjithsej)
    # specifikat që përplasen e ndalin menjëherë: 8GB nuk është 16GB
    for k in PERPLASJE:
        if k in a.spec and k in b.spec and a.spec[k] != b.spec[k]:
            return 0.0
    if a.matjet != b.matjet and (a.matjet or b.matjet):
        # njëri thotë 16GB e tjetri 32GB: s'është i njëjti produkt. Kur njëri
        # s'ka fare matje, mund të jetë thjesht emër i shkurtër — atëherë
        # vetëm zbritet, nuk ndalohet.
        if a.matjet and b.matjet:
            return 0.0
        baza -= 0.2
    if a.variant and b.variant and a.variant != b.variant:
        baza -= 0.15
    return max(0.0, baza)


def grupo(produktet, prag_fuzzy=0.70):
    """Kalon shtresat një nga një dhe kthen bashkimin plus statistikat."""
    b = Bashkimi(len(produktet))
    familja = Bashkimi(len(produktet))
    stat = defaultdict(int)
    te_dyshimta = []

    # --- 1. barkodi ---------------------------------------------------------
    sipas_barkodit = defaultdict(list)
    for p in produktet:
        if p.barkodi:
            sipas_barkodit[p.barkodi].append(p.nr)
    for k, lista in sorted(sipas_barkodit.items()):
        kryesori = lista[0]
        for x in lista[1:]:
            a, c = produktet[kryesori], produktet[x]
            sa, sc = set(a.fjalet), set(c.fjalet)
            afersia = len(sa & sc) / max(1, len(sa | sc))
            if afersia >= 0.75 and a.matjet == c.matjet and a.variant == c.variant:
                if b.bashko(kryesori, x, "barkod", 1.00):
                    stat["barkod"] += 1
            else:
                familja.bashko(kryesori, x, "barkod-familje", 0.80)
                stat["barkod-familje"] += 1
                te_dyshimta.append((round(afersia, 2), kryesori, x))

    # --- 1.5 e njëjta figurë ------------------------------------------------
    # Dy dyqane që shesin të njëjtin produkt marrin po atë figurë nga prodhuesi.
    # Kërkohet edhe përputhje e matjeve, që një figurë e përbashkët familjeje
    # (p.sh. e njëjta pamje për të gjitha kapacitetet) të mos i bashkojë.
    sipas_fotos = defaultdict(list)
    for p in produktet:
        if p.gjurma_fotos:
            sipas_fotos[p.gjurma_fotos].append(p.nr)
    for k, lista in sorted(sipas_fotos.items()):
        if len(lista) < 2 or len(lista) > 12:
            continue
        kryesori = lista[0]
        for x in lista[1:]:
            a, c = produktet[kryesori], produktet[x]
            if a.matjet != c.matjet or a.variant != c.variant:
                continue
            if a.marka and c.marka and a.marka != c.marka:
                continue
            # Figura e përbashkët NUK mjafton: dyqanet vënë një foto për gjithë
            # familjen — e njëjta pamje për çdo madhësi etiketash dhe për çdo
            # telekomandë. Duhet edhe një kod modeli i përbashkët, si te fuzzy.
            if not shenje_dalluese(a, c, True) or ngjashmeria(a, c) < 0.85:
                continue
            if b.bashko(kryesori, x, "foto", 0.92):
                stat["foto"] += 1

    # --- 2. markë + kod modeli ---------------------------------------------
    sa_kodi = defaultdict(int)
    for p in produktet:
        if p.kodet:
            sa_kodi[p.kodet[0]] += 1
    KUFIRI_I_KODIT = 20

    sipas_kodit = defaultdict(list)
    for p in produktet:
        if p.marka and p.kodet and sa_kodi[p.kodet[0]] <= KUFIRI_I_KODIT:
            gjurma = tuple(sorted(p.matjet))
            sipas_kodit[(p.marka, p.kodet[0], gjurma, tuple(p.variant))].append(p.nr)
    for k, lista in sorted(sipas_kodit.items(), key=lambda kv: str(kv[0])):
        if len(lista) < 2:
            continue
        for x in lista[1:]:
            if b.bashko(lista[0], x, "marka+kod", 0.95):
                stat["marka+kod"] += 1

    # --- 3. markë + model + specifika --------------------------------------
    sipas_specifikave = defaultdict(list)
    for p in produktet:
        if not p.marka or not p.spec:
            continue
        thelbi = tuple(sorted(x for x in p.fjalet
                              if x not in p.matjet and x not in p.nr_matjeve))
        celes = (p.marka, thelbi, tuple(sorted(p.matjet)), tuple(p.variant))
        sipas_specifikave[celes].append(p.nr)
    for k, lista in sorted(sipas_specifikave.items(), key=lambda kv: str(kv[0])):
        if len(lista) < 2:
            continue
        for x in lista[1:]:
            if b.bashko(lista[0], x, "marka+specifika", 0.88):
                stat["marka+specifika"] += 1

    # --- 4. fuzzy, vetëm brenda bllokut (markë ose kategori + fjalë e rrallë)
    # Pa blloqe do duheshin 2 miliardë krahasime; me blloqe janë disa milionë.
    sa_del = defaultdict(int)
    for p in produktet:
        for f in set(p.fjalet):
            sa_del[f] += 1
    blloqe = defaultdict(list)
    for p in produktet:
        te_rralla = sorted((sa_del[f], f) for f in set(p.fjalet)
                           if 1 < sa_del[f] < 400)[:2]
        for _, f in te_rralla:
            blloqe[(p.marka or p.kategoria, f)].append(p.nr)

    for celes, lista in sorted(blloqe.items(), key=lambda kv: str(kv[0])):
        lista = sorted(lista)
        if len(lista) < 2 or len(lista) > 160:      # blloqe gjigante s'kanë kuptim
            continue
        for i in range(len(lista)):
            a = produktet[lista[i]]
            for j in range(i + 1, len(lista)):
                c = produktet[lista[j]]
                if b.gjej(a.nr) == b.gjej(c.nr):
                    continue
                # ngjyra hiqet nga llogaria: po ndryshojnë vetëm te ajo, janë
                # variante të së njëjtës familje, jo dy produkte të ndryshme
                ndA = set(a.fjalet) - set(c.fjalet)
                ndC = set(c.fjalet) - set(a.fjalet)
                fjale_te_thjeshta = (
                    0 < len(ndA) <= 2 and 0 < len(ndC) <= 2
                    and all(x.isalpha() for x in ndA | ndC))
                vetem_ngjyra = (ndA <= NGJYRAT and ndC <= NGJYRAT and (ndA or ndC)) \
                    or fjale_te_thjeshta
                if vetem_ngjyra:
                    if familja.bashko(a.nr, c.nr, "variant", 0.90):
                        stat["variant"] += 1
                    continue
                n = ngjashmeria(a, c)
                if n < prag_fuzzy:
                    continue
                # FUZZY NUK KRIJON IDENTITET. Vetëm barkodi, marka+kodi dhe
                # marka+specifikat e krijojnë atë. Arsyeja: 'Archer T2U Nano'
                # dhe 'Archer T2U Plus' ndajnë çdo fjalë të rëndësishme dhe
                # prapë janë dy produkte. Ngjashmëria e lartë hyn te familja
                # dhe te radha e rishikimit, ku vendos njeriu ose AI-ja.
                familja.bashko(a.nr, c.nr, "afer", n)
                stat["fuzzy"] += 1
                te_dyshimta.append((round(n, 2), a.nr, c.nr))

    # --- 5. vendimi mbi çiftet e dyshimta -----------------------------------
    # Çiftet që fuzzy-ja i la pezull rishikohen me prova që ajo nuk i sheh:
    # e njëjta figurë, ose çmime që përputhen. Dy dyqane që shesin produkte të
    # ndryshme rrallë kanë çmim brenda 12% të njëri-tjetrit; kur kjo ndodh bashkë
    # me markë e matje të njëjta, është i njëjti produkt.
    mbeten = []
    for n, a_nr, c_nr in te_dyshimta:
        a, c = produktet[a_nr], produktet[c_nr]
        if b.gjej(a_nr) == b.gjej(c_nr):
            continue
        if a.marka and c.marka and a.marka != c.marka:
            mbeten.append((n, a_nr, c_nr)); continue
        if a.matjet != c.matjet or a.variant != c.variant:
            mbeten.append((n, a_nr, c_nr)); continue
        e_njejta_foto = (a.gjurma_fotos and a.gjurma_fotos == c.gjurma_fotos)
        afer_cmimi = False
        if a.cmimi and c.cmimi:
            m, M = min(a.cmimi, c.cmimi), max(a.cmimi, c.cmimi)
            afer_cmimi = M <= m * 1.12
        if e_njejta_foto and n >= 0.85 and shenje_dalluese(a, c, True):
            if b.bashko(a_nr, c_nr, "foto+emer", 0.90):
                stat["vendim-foto"] += 1
            continue
        if afer_cmimi and n >= 0.78 and shenje_dalluese(a, c):
            if b.bashko(a_nr, c_nr, "cmim+kod", 0.85):
                stat["vendim-cmimi"] += 1
            continue
        mbeten.append((n, a_nr, c_nr))
    te_dyshimta = mbeten

    # çdo identitet i grupuar bën pjesë edhe te familja e vet
    for rrenja, lista in b.grupet().items():
        for x in lista[1:]:
            familja.bashko(lista[0], x, "identitet", 1.0)

    return b, familja, stat, te_dyshimta




def vlereso(produktet, shume):
    """Për çdo grup: diferenca e çmimit, dublikatat brenda dyqanit, dhe grupet
    që roja e çmimit i ndalon.

    ROJA E ÇMIMIT: po qe çmimi më i lartë mbi 4 herë sa më i ulëti, ka shumë
    gjasa të mos jetë i njëjti produkt — ose një nga çmimet të jetë i pavlefshëm
    (njoftim, kapar, çmim për copë ndaj kutie). Nuk tregohet si kursim: shkon
    te rishikimi. Një gabim i tillë te faqja do të ishte më i keq se mosgrupimi.
    """
    kursimi, pa_kuptim, brenda_dyqanit = [], [], 0
    for v in shume.values():
        dyqanet = defaultdict(int)
        cmimet = []
        for x in v:
            p = produktet[x]
            dyqanet[p.dyqani] += 1
            if p.cmimi:
                cmimet.append((p.cmimi, p.dyqani, p.emri, x))
        if any(n > 1 for n in dyqanet.values()):
            brenda_dyqanit += 1
        nd = len(dyqanet) if any(d for d in dyqanet) else len(v)
        if len(cmimet) > 1 and nd > 1:
            cmimet.sort()
            if cmimet[-1][0] > 4 * max(1, cmimet[0][0]):
                pa_kuptim.append((cmimet[0], cmimet[-1], len(v),
                                  cmimet[0][3], cmimet[-1][3]))
                continue
            kursimi.append((cmimet[-1][0] - cmimet[0][0], cmimet[0], cmimet[-1], nd))
    kursimi.sort(reverse=True)
    pa_kuptim.sort(key=lambda x: x[1][0] / max(1, x[0][0]), reverse=True)
    return kursimi, pa_kuptim, brenda_dyqanit


# ------------------------------------------------- shkrimi te baza vendore ---

def nr(*pjese):
    """E njëjta mënyrë si te mbush.py: ID e qëndrueshme nga çelësi natyror,
    6 bajt, që të mos kalojë kufirin e sigurt të numrave në JavaScript."""
    k = "\x1f".join("" if x is None else str(x) for x in pjese).encode("utf-8")
    return int.from_bytes(hashlib.blake2b(k, digest_size=6).digest(), "big")


def nga_baza(shtegu):
    """Produktet lexohen nga baza vendore, jo nga JSON-i: atje ID-të janë ato
    që njeh faqja, dhe lidhja duhet të tregojë pikërisht te ato."""
    db = sqlite3.connect(shtegu)
    db.row_factory = sqlite3.Row
    rreshtat = db.execute(
        "SELECT p.id, p.emri, p.modeli, p.barkodi, p.marka_id, p.kategoria_id, "
        "       p.cmimi_min, p.cmimi_max, p.dyqane, p.foto, m.emri AS marka_emri, "
        "       k.emri AS kategoria_emri "
        "FROM produkti p LEFT JOIN marka m ON m.id = p.marka_id "
        "LEFT JOIN kategoria k ON k.id = p.kategoria_id ORDER BY p.id").fetchall()
    produktet = []
    for i, rr in enumerate(rreshtat):
        p = Produkt(i, {
            "dyqani": "", "emri": rr["emri"], "kategoria": rr["kategoria_emri"] or "",
            "cmimi": rr["cmimi_min"], "kodi": rr["modeli"] or rr["barkodi"] or "",
            "marka": rr["marka_emri"] or "", "link": "",
        })
        p.baza_id = rr["id"]
        p.marka_id = rr["marka_id"]
        p.kategoria_id = rr["kategoria_id"]
        p.cmimi_max = rr["cmimi_max"]
        p.dyqane = rr["dyqane"] or 0
        p.gjurma_fotos = gjurma_e_fotos(rr["foto"])
        if rr["barkodi"]:
            p.barkodi = rr["barkodi"]
        produktet.append(p)
    db.close()
    return produktet


def shkruaj_identitetet(shtegu, produktet, b, familja, te_dyshimta, pa_kuptim,
                        kufiri_i_rishikimit=3000):
    """Shkruan identitetin, lidhjen dhe radhën e rishikimit te baza vendore.

    Vetëm këto tri tabela preken. Para e pas shkrimit numërohen produktet,
    ofertat dhe historia: po ndryshoi qoftë edhe një rresht prej tyre, puna
    ndalet dhe asgjë nuk ruhet.
    """
    db = sqlite3.connect(shtegu)
    db.executescript(io.open(os.path.join(RRENJA, "db", "skema.sql"),
                             encoding="utf-8").read())
    para = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("produkti", "oferta", "historia_cmimit")}

    db.execute("DELETE FROM lidhja_identitetit")
    db.execute("DELETE FROM identiteti")
    db.execute("DELETE FROM rishikimi WHERE vendimi IS NULL")   # vendimet mbeten

    grupet = b.grupet()
    familjet = familja.grupet()
    rrenja_e_familjes = {}
    for rrenje, lista in familjet.items():
        emri = min((produktet[x].teksti for x in lista), key=len)
        for x in lista:
            rrenja_e_familjes[x] = nr("familje", emri)

    ident, lidhje = [], []
    for rrenje, lista in grupet.items():
        # përfaqësuesi: emri më i pasur, se ai mban më shumë të dhëna
        kryesori = max(lista, key=lambda x: len(produktet[x].emri))
        p = produktet[kryesori]
        celesi = (f"ean:{p.barkodi}" if p.barkodi else
                  f"mpn:{p.marka}:{p.kodet[0]}" if (p.marka and p.kodet) else
                  f"sh:{nr('shenje', p.marka or '', ' '.join(sorted(set(p.fjalet))))}")
        iid = nr("identitet", celesi)
        ident.append((iid, celesi, p.emri, p.marka_id, p.kategoria_id, p.barkodi,
                      p.kodet[0] if p.kodet else None,
                      str(rrenja_e_familjes.get(kryesori, "")) or None,
                      ",".join(p.variant) or None,
                      json.dumps(p.spec, ensure_ascii=False) if p.spec else None,
                      len(lista)))
        for x in lista:
            metoda, siguria = ("vetem", 1.0) if len(lista) == 1 else \
                b.pse.get((min(kryesori, x), max(kryesori, x)), ("grup", 0.85))
            lidhje.append((nr("lidhje", iid, produktet[x].baza_id), iid,
                           produktet[x].baza_id, metoda, round(float(siguria), 2),
                           "aktive"))

    db.executemany(
        "INSERT OR REPLACE INTO identiteti(id,celesi,emri,marka_id,kategoria_id,"
        "barkodi,modeli,familja,varianti,specifika,produkte) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?)", ident)
    db.executemany(
        "INSERT OR REPLACE INTO lidhja_identitetit(id,identiteti_id,produkti_id,"
        "metoda,siguria,gjendja) VALUES(?,?,?,?,?,?)", lidhje)

    # radha e rishikimit: më të fortat e para, plus çdo grup që roja e çmimit e ndali
    radha = []
    for n, a, c in sorted(te_dyshimta, reverse=True)[:kufiri_i_rishikimit]:
        pa, pb = produktet[a].baza_id, produktet[c].baza_id
        radha.append((nr("rishikim", min(pa, pb), max(pa, pb)), min(pa, pb),
                      max(pa, pb), float(n), "fuzzy", None))
    for cift in pa_kuptim:
        (ul, lart, _sa, a, c) = cift
        pa, pb = produktet[a].baza_id, produktet[c].baza_id
        radha.append((nr("rishikim", min(pa, pb), max(pa, pb)), min(pa, pb),
                      max(pa, pb), 0.0, "roja_cmimit",
                      f"{ul[0]} ndaj {lart[0]} lekë"))
    db.executemany(
        "INSERT OR REPLACE INTO rishikimi(id,produkti_a,produkti_b,ngjashmeria,"
        "arsyeja,shenim) VALUES(?,?,?,?,?,?)", radha)

    # Numrat e krahasimit: sa dyqane e shesin këtë identitet dhe sa kursen.
    # Llogariten këtu, mbi ofertat reale, që faqja t'i lexojë gati.
    db.execute("""
      UPDATE identiteti SET
        dyqane = COALESCE((SELECT COUNT(DISTINCT o.biznesi_id)
                           FROM lidhja_identitetit l JOIN oferta o ON o.produkti_id = l.produkti_id
                           WHERE l.identiteti_id = identiteti.id AND o.cmimi IS NOT NULL), 0),
        cmimi_min = (SELECT MIN(o.cmimi) FROM lidhja_identitetit l
                     JOIN oferta o ON o.produkti_id = l.produkti_id
                     WHERE l.identiteti_id = identiteti.id AND o.cmimi IS NOT NULL),
        cmimi_max = (SELECT MAX(o.cmimi) FROM lidhja_identitetit l
                     JOIN oferta o ON o.produkti_id = l.produkti_id
                     WHERE l.identiteti_id = identiteti.id AND o.cmimi IS NOT NULL),
        slug = (SELECT p.slug FROM lidhja_identitetit l JOIN produkti p ON p.id = l.produkti_id
                WHERE l.identiteti_id = identiteti.id ORDER BY LENGTH(p.emri) DESC LIMIT 1),
        foto = (SELECT p.foto FROM lidhja_identitetit l JOIN produkti p ON p.id = l.produkti_id
                WHERE l.identiteti_id = identiteti.id AND p.foto IS NOT NULL AND p.foto <> ''
                ORDER BY LENGTH(p.emri) DESC LIMIT 1)
    """)
    # ROJA E ÇMIMIT edhe këtu, jo vetëm te raporti: kur më i shtrenjti është mbi
    # dy herë e gjysmë sa më i liri, ka shumë gjasa të mos jetë i njëjti produkt ose
    # njëri çmim të jetë i pavlefshëm. Nuk tregohet si kursim — shkon te
    # rishikimi. Një krahasim i rremë te faqja është më i dëmshëm se asnjë.
    db.execute("UPDATE identiteti SET kursimi = CASE "
               "WHEN cmimi_max > cmimi_min AND cmimi_max <= 2.5 * MAX(cmimi_min, 1) "
               "THEN cmimi_max - cmimi_min ELSE 0 END")
    db.execute("""
      INSERT OR REPLACE INTO rishikimi(id, produkti_a, produkti_b, ngjashmeria, arsyeja, shenim)
      SELECT MIN(l.produkti_id) * 1000 + 7, MIN(l.produkti_id), MAX(l.produkti_id), 0.0,
             'roja_cmimit', i.cmimi_min || ' ndaj ' || i.cmimi_max || ' lekë'
      FROM identiteti i JOIN lidhja_identitetit l ON l.identiteti_id = i.id
      WHERE i.dyqane > 1 AND i.cmimi_max > 2.5 * MAX(i.cmimi_min, 1)
      GROUP BY i.id HAVING MIN(l.produkti_id) <> MAX(l.produkti_id)
    """)

    pas = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
           for t in ("produkti", "oferta", "historia_cmimit")}
    if para != pas:
        db.rollback(); db.close()
        raise SystemExit(f"NDALOVA: të dhënat u prekën {para} → {pas}")
    db.commit()
    # Përmbledhja që lexon faqja: numri i vërtetë i krahasimeve dhe dymbëdhjetë
    # më të mirët. Pa këtë, kryefaqja do të nxirrte vetë një pyetje të rëndë.
    rr = db.execute("""
        SELECT COUNT(*) n, CAST(AVG(kursimi) AS INT) mesatarja,
               (SELECT COUNT(DISTINCT o.biznesi_id) FROM identiteti i2
                JOIN lidhja_identitetit l ON l.identiteti_id = i2.id
                JOIN oferta o ON o.produkti_id = l.produkti_id
                WHERE i2.dyqane > 1 AND i2.kursimi > 0) dyqane,
               (SELECT SUM(kursimi) FROM identiteti WHERE dyqane > 1 AND kursimi > 0) gjithsej
        FROM identiteti WHERE dyqane > 1 AND kursimi > 0""").fetchone()
    db.execute("INSERT OR REPLACE INTO permbledhje(id,celesi,vlera) VALUES(?,?,?)",
               (nr("permbledhje", "krahasimet_numrat"), "krahasimet_numrat",
                json.dumps({"n": rr[0], "mesatarja": rr[1], "dyqane": rr[2],
                            "gjithsej": rr[3]}, ensure_ascii=False)))
    me_te_mirat = [dict(zip(("emri", "slug", "foto", "dyqane", "cmimi_min",
                             "cmimi_max", "kursimi"), x))
                   for x in db.execute(
        "SELECT emri, slug, foto, dyqane, cmimi_min, cmimi_max, kursimi "
        "FROM identiteti WHERE dyqane > 1 AND kursimi > 0 "
        "ORDER BY kursimi DESC LIMIT 12")]
    db.execute("INSERT OR REPLACE INTO permbledhje(id,celesi,vlera) VALUES(?,?,?)",
               (nr("permbledhje", "krahasimet_top"), "krahasimet_top",
                json.dumps(me_te_mirat, ensure_ascii=False)))

    db.commit()          # përmbledhja shkruhet pas kontrollit, ndaj ruhet këtu

    krahasueshme = db.execute(
        "SELECT COUNT(*) FROM identiteti WHERE dyqane > 1").fetchone()[0]
    print(f"identitete q\u00eb krahasohen (2+ dyqane): {krahasueshme}")
    sa = (db.execute("SELECT COUNT(*) FROM identiteti").fetchone()[0],
          db.execute("SELECT COUNT(*) FROM lidhja_identitetit").fetchone()[0],
          db.execute("SELECT COUNT(*) FROM rishikimi").fetchone()[0])
    db.close()
    return sa, para


# ---------------------------------------------------------------- raporti ---

def lexo(shtegu):
    d = json.load(io.open(shtegu, encoding="utf-8"))
    # Numërimi bëhet PAS filtrit: numri i produktit është vendi i tij te lista
    # që kthehet, se mbi të punon union-find-i.
    nxjerre = [p for p in d["produktet"] if not p.get("mungon")]
    return [Produkt(i, p) for i, p in enumerate(nxjerre)], d.get("rifreskuar")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    # Mënyra e bazës: lexon produktet nga krahaso.db, llogarit identitetet dhe
    # i shkruan po aty. Mënyra e JSON-it: vetëm simulim, pa prekur asgjë.
    if sys.argv[1].endswith(".db"):
        shtegu = sys.argv[1]
        produktet = nga_baza(shtegu)
        print(f"produkte nga baza: {len(produktet)}")
        b, familja, stat, te_dyshimta = grupo(produktet)
        grupet = b.grupet()
        shume = {k: v for k, v in grupet.items() if len(v) > 1}
        _, pa_kuptim, _ = vlereso(produktet, shume)
        (sa_ident, sa_lidhje, sa_rishikim), para = shkruaj_identitetet(
            shtegu, produktet, b, familja, te_dyshimta, pa_kuptim)
        print(f"identitete: {sa_ident}  lidhje: {sa_lidhje}  rishikime: {sa_rishikim}")
        print(f"grupe me 2+: {len(shume)}  metodat: {dict(stat)}")
        print(f"të dhënat e prekura: asnjë ({para['produkti']} produkte, "
              f"{para['oferta']} oferta, {para['historia_cmimit']} pika historie)")
        return 0

    produktet, kur = lexo(sys.argv[1])
    print(f"produkte të lexuara: {len(produktet)}  (nga {kur})")

    b, familja, stat, te_dyshimta = grupo(produktet)
    grupet = b.grupet()
    familjet = {k: v for k, v in familja.grupet().items() if len(v) > 1}
    shume = {k: v for k, v in grupet.items() if len(v) > 1}

    ne_grupe = sum(len(v) for v in shume.values())
    kursimi, pa_kuptim, brenda_dyqanit = vlereso(produktet, shume)

    def num(n):
        return format(n, ",").replace(",", ".")

    rr = []
    def w(x=""):
        print(x)
        rr.append(x)

    import time
    w(f"# Simulim i grupimit — {time.strftime('%d.%m.%Y %H:%M')} UTC")
    w()
    w(f"Lexuar nga `docs/produktet.json` ({kur}). **Asnjë e dhënë nuk u ndryshua.**")
    w()
    w("## Rezultati")
    w()
    w("| çfarë | sa |")
    w("|---|---:|")
    w(f"| produkte në hyrje | {num(len(produktet))} |")
    w(f"| identitete të veçanta pas grupimit | {num(len(grupet))} |")
    w(f"| grupe me 2+ produkte | {num(len(shume))} |")
    w(f"| produkte që hyjnë në një grup | {num(ne_grupe)} |")
    w(f"| dublikata të vërteta (të njëjta brenda një dyqani) | {num(brenda_dyqanit)} |")
    w(f"| çifte të dyshimta → rishikim me dorë | {num(len(te_dyshimta))} |")
    w(f"| familje produktesh (i njëjti model, ngjyra/variante të ndryshme) | {num(len(familjet))} |")
    w(f"| grupe që roja e çmimit i ndaloi (mbi 4× diferencë) | {num(len(pa_kuptim))} |")
    w()
    w(f"Dmth. {num(len(produktet))} oferta zbresin te {num(len(grupet))} produkte të vërteta — "
      f"një rënie prej {100 - round(100 * len(grupet) / max(1, len(produktet)))}%.")
    w()
    w("## Sipas metodës")
    w()
    w("| metoda | bashkime | siguria |")
    w("|---|---:|---:|")
    sigurite = {"barkod": "1.00", "marka+kod": "0.95",
                "marka+specifika": "0.88", "fuzzy": "vetëm familje + rishikim",
                "variant": "0.90 (familje, jo identitet)"}
    for k in ("barkod", "marka+kod", "marka+specifika", "fuzzy", "variant"):
        w(f"| {k} | {num(stat.get(k, 0))} | {sigurite[k]} |")
    w()
    w("## Ku fitohet më shumë (10 grupet me diferencën më të madhe)")
    w()
    w("| produkti | më i liri | më i shtrenjti | diferenca | dyqane |")
    w("|---|---|---|---:|---:|")
    for dif, ul, lart, nd in kursimi[:10]:
        emri = ul[2][:58].replace("|", "/")
        w(f"| {emri} | {num(ul[0])} ({ul[1]}) | {num(lart[0])} ({lart[1]}) | {num(dif)} | {nd} |")
    w()
    w("## Grupet që roja e çmimit i ndaloi")
    w()
    if pa_kuptim:
        w("| produkti | më i liri | më i shtrenjti | herë |")
        w("|---|---|---|---:|")
        for ul, lart, sa in pa_kuptim[:6]:
            w(f"| {ul[2][:52].replace('|', '/')} | {num(ul[0])} ({ul[1]}) | {num(lart[0])} ({lart[1]}) "
              f"| {round(lart[0] / max(1, ul[0]))}× |")
    else:
        w("Asnjë — asnjë grup nuk ka diferencë çmimi të pabesueshme.")
    w()
    w("## Shembuj çiftesh të dyshimta (shkojnë te rishikimi, jo te grupimi)")
    w()
    for n, a, c in te_dyshimta[:8]:
        w(f"- `{n}` — **{produktet[a].emri[:60]}** ({produktet[a].dyqani}) ‖ "
          f"**{produktet[c].emri[:60]}** ({produktet[c].dyqani})")
    w()
    w("---")
    w("Siguria < 0.80 nuk grupohet vetë. Shkon te radha e rishikimit, dhe atje "
      "vendoset me dorë ose me ndihmë AI. Asnjë produkt, ofertë apo pikë historie "
      "nuk fshihet në asnjë rast — grupimi është lidhje, jo bashkim.")

    dalja = os.path.join(RRENJA, "raporte", "grupimi.md")
    os.makedirs(os.path.dirname(dalja), exist_ok=True)
    io.open(dalja, "w", encoding="utf-8").write("\n".join(rr) + "\n")
    print(f"\nraporti: {dalja}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
