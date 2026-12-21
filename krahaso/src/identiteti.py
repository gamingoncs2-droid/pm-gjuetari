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
import io, json, os, re, sys, unicodedata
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
MATJE = re.compile(r"^\d+(?:[.,]\d+)?(gb|tb|mb|ghz|mhz|w|v|mah|ml|l|kg|g|mm|cm|k|p)?$")


def barkodi_i(p):
    """Barkod nga fusha 'kodi' ose nga emri. Kontrollon shifrën e kontrollit."""
    for burim in (p.get("kodi") or "", p.get("emri") or ""):
        for m in BARKOD.finditer(str(burim)):
            k = m.group(1)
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


def kodi_i_modelit(teksti, marka=None):
    """Kodet e mundshme të modelit brenda emrit, nga më i gjati te më i shkurti."""
    kandidate = []
    for x in re.split(r"[\s,;()\[\]]+", teksti):
        x = x.strip(".-/")
        if len(x) < 4 or len(x) > 24:
            continue
        if MATJE.match(x):
            continue
        ka_shkronje = any(c.isalpha() for c in x)
        ka_shifer = any(c.isdigit() for c in x)
        if not (ka_shkronje and ka_shifer):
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
           "hiri", "ngjyre-hiri"}


MATJET = re.compile(r"\b(\d+(?:\.\d+)?)(gb|tb|mb|ghz|w|v|mah|ml|l|kg|mm|cm|m|\")")


def matjet(teksti):
    """Të gjitha matjet e emrit si bashkësi: 16gb, 512gb, 15.6", 90w…
    Njësohen tb→gb që '1tb' dhe '1000gb' të mos dalin të ndryshme."""
    dalje = set()
    for v, nj in MATJET.findall(teksti):
        try:
            n = float(v)
        except ValueError:
            continue
        if nj == "tb":
            n, nj = n * 1024, "gb"
        dalje.add(f"{n:g}{nj}")
    return dalje


def specifikat(teksti):
    s = {}
    for emri, rx in SPECIFIKA:
        m = rx.search(teksti)
        if m:
            s[emri] = "".join(x for x in m.groups() if x).replace(" ", "")
    return s


def varianti(fjalet):
    """Ngjyra/variantet — nuk e ndajnë familjen, por e ndajnë identitetin."""
    return sorted(x for x in fjalet if x in NGJYRAT)


# ------------------------------------------------------------- identiteti ---

class Produkt:
    __slots__ = ("nr", "dyqani", "emri", "kategoria", "cmimi", "kodi", "link",
                 "teksti", "fjalet", "marka", "barkodi", "kodet", "spec",
                 "matjet", "variant", "celesi", "metoda", "siguria")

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
        self.variant = varianti(self.fjalet)
        self.celesi = None
        self.metoda = None
        self.siguria = 0.0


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


def ngjashmeria(a, b):
    """Jaccard mbi fjalët, me peshë te fjalët e rralla. 0–1."""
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

    # --- 1. barkodi ---------------------------------------------------------
    sipas_barkodit = defaultdict(list)
    for p in produktet:
        if p.barkodi:
            sipas_barkodit[p.barkodi].append(p.nr)
    for k, lista in sorted(sipas_barkodit.items()):
        for x in lista[1:]:
            if b.bashko(lista[0], x, "barkod", 1.00):
                stat["barkod"] += 1

    # --- 2. markë + kod modeli ---------------------------------------------
    sipas_kodit = defaultdict(list)
    for p in produktet:
        if p.marka and p.kodet:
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
        thelbi = tuple(sorted(x for x in p.fjalet if not MATJE.match(x))[:4])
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

    te_dyshimta = []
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
                vetem_ngjyra = (a.variant != c.variant
                                and set(a.fjalet) - set(c.fjalet) <= NGJYRAT
                                and set(c.fjalet) - set(a.fjalet) <= NGJYRAT)
                if vetem_ngjyra:
                    if familja.bashko(a.nr, c.nr, "variant", 0.90):
                        stat["variant"] += 1
                    continue
                n = ngjashmeria(a, c)
                if n >= 0.80:
                    if b.bashko(a.nr, c.nr, "fuzzy", round(min(0.80, n), 2)):
                        stat["fuzzy"] += 1
                        familja.bashko(a.nr, c.nr, "fuzzy", n)
                elif n >= prag_fuzzy:
                    te_dyshimta.append((round(n, 2), a.nr, c.nr))

    # çdo identitet i grupuar bën pjesë edhe te familja e vet
    for rrenja, lista in b.grupet().items():
        for x in lista[1:]:
            familja.bashko(lista[0], x, "identitet", 1.0)

    return b, familja, stat, te_dyshimta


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
    produktet, kur = lexo(sys.argv[1])
    print(f"produkte të lexuara: {len(produktet)}  (nga {kur})")

    b, familja, stat, te_dyshimta = grupo(produktet)
    grupet = b.grupet()
    familjet = {k: v for k, v in familja.grupet().items() if len(v) > 1}
    shume = {k: v for k, v in grupet.items() if len(v) > 1}

    ne_grupe = sum(len(v) for v in shume.values())
    kursimi, pa_kuptim = [], []
    brenda_dyqanit = 0
    for v in shume.values():
        dyqanet = defaultdict(int)
        cmimet = []
        for x in v:
            p = produktet[x]
            dyqanet[p.dyqani] += 1
            if p.cmimi:
                cmimet.append((p.cmimi, p.dyqani, p.emri))
        if any(n > 1 for n in dyqanet.values()):
            brenda_dyqanit += 1
        if len(cmimet) > 1 and len(dyqanet) > 1:
            cmimet.sort()
            # ROJA E ÇMIMIT: po qe çmimi më i lartë mbi 8 herë sa më i ulëti,
            # ka shumë gjasa të mos jetë i njëjti produkt. Nuk tregohet si
            # kursim — shkon te rishikimi. Një gabim i tillë te faqja do të
            # ishte më i keq se mosgrupimi fare.
            if cmimet[-1][0] > 4 * max(1, cmimet[0][0]):
                pa_kuptim.append((cmimet[0], cmimet[-1], len(v)))
                continue
            kursimi.append((cmimet[-1][0] - cmimet[0][0], cmimet[0], cmimet[-1], len(dyqanet)))
    kursimi.sort(reverse=True)
    pa_kuptim.sort(key=lambda x: x[1][0] / max(1, x[0][0]), reverse=True)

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
                "marka+specifika": "0.88", "fuzzy": "0.70–0.80",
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
