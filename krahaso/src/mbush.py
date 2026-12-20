#!/usr/bin/env python3
"""Mbush bazën e re nga të dhënat e vëzhguesit (produktet.json)."""
import json, re, sqlite3, sys, unicodedata, io, os

BAZA = sys.argv[2] if len(sys.argv) > 2 else "krahaso.db"
BURIMI = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/pm-gjuetari/docs/produktet.json"

def slug(t, gjate=80):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:gjate] or "x"

MARKAT = ["HP","Canon","Epson","Brother","Samsung","Xerox","Lexmark","Kyocera","Ricoh","Pantum","OKI",
          "Konica","Toshiba","Sharp","Panasonic","Zebra","Bixolon","Rongta","Niimbot","Dell","Lenovo",
          "Asus","Acer","Apple","MSI","Logitech","Philips","LG","Sony","Bosch","Beko","Samsung","Candy",
          "Miele","Hoobart","Vivax","Whirlpool","Indesit","Ariston","Despar","Spar","Barilla","Nestle"]
RX_MARKA = re.compile(r"\b(" + "|".join(re.escape(m) for m in MARKAT) + r")\b", re.I)
# Modeli i vërtetë: shkronja + shifra, i gjatë sa duhet. Jo specifikime si 16GB, DDR4, AC1200.
RX_MODEL = re.compile(r"\b([A-Z]{2,5}[-\s]?\d{3,6}[A-Z]{0,3}|[A-Z]{1,3}\d{2,5}[A-Z]{1,3})\b")
RX_SPEC = re.compile(r"^(DDR\d|AC\d+|N\d{3}|USB\d?|HDMI\d?|CAT\d|RJ\d+|WIFI\d?|\d+GB|\d+TB|\d+MB|\d+MHZ|"
                     r"\d+W|\d+V|\d+MM|\d+CM|A\d|M\d|X\d+|V\d+|PRO\d*|MAX\d*|PLUS\d*|LED\d*|"
                     r"[A-Z]\d{1,2})$", re.I)

def modeli_i_forte(m):
    """Pranon vetëm kode modeli që vërtet e dallojnë produktin."""
    if not m: return None
    m = m.upper().replace(" ", "-")
    if RX_SPEC.match(m.replace("-", "")): return None
    pa = m.replace("-", "")
    if len(pa) < 5: return None
    if not (re.search(r"\d", pa) and re.search(r"[A-Z]", pa)): return None
    return m
RX_EAN   = re.compile(r"\b(\d{13}|\d{12})\b")
# CF259A = 59A
def kodet_e_barabarta(modeli):
    out = []
    m = re.match(r"^(CF|CE|CB|Q)(\d{3,4})([AXY])$", (modeli or "").upper().replace("-", ""))
    if m: out.append(m.group(2)[-2:] + m.group(3))
    return out

def cmimi_larg(db, pid, p):
    """True kur çmimi i ri është aq larg atyre të grupit sa s'mund të jetë i njëjti produkt."""
    c = p.get("cmimi")
    if not isinstance(c, (int, float)) or c <= 0: return False
    if p.get("monedha") == "EUR": c = c * 91
    rr = db.execute("SELECT cmimi FROM oferta WHERE produkti_id=? AND cmimi>0", (pid,)).fetchall()
    if not rr: return False
    cm = sorted(x[0] for x in rr)
    mes = cm[len(cm)//2]
    return c > mes * 4 or c * 4 < mes


def main():
    nd = {}
    db = sqlite3.connect(BAZA)
    db.executescript(io.open(os.path.join(os.path.dirname(__file__), "..", "db", "skema.sql"),
                             encoding="utf-8").read())
    d = json.load(io.open(BURIMI, encoding="utf-8"))
    rreshta = d["produktet"]

    # --- bizneset dhe degët ---
    for p in rreshta:
        emri = p["dyqani"]
        if emri in nd: continue
        online = 1
        cur = db.execute("INSERT OR IGNORE INTO biznesi(emri,slug,lloji,faqja) VALUES(?,?,?,?)",
                         (emri, slug(emri), "njoftime" if "MerrJep" in emri else "dyqan",
                          (p.get("link") or "").split("/")[2] if p.get("link","").startswith("http") else None))
        bid = db.execute("SELECT id FROM biznesi WHERE slug=?", (slug(emri),)).fetchone()[0]
        db.execute("INSERT INTO dega(biznesi_id,emri,eshte_online) VALUES(?,?,?)", (bid, "Online", online))
        did = db.execute("SELECT id FROM dega WHERE biznesi_id=? ORDER BY id DESC LIMIT 1", (bid,)).fetchone()[0]
        nd[emri] = (bid, did)

    # --- kategoritë kryesore (prindërit) dhe ku bie secila nënkategori ---
    KRYESORET = [
        ("Supermarkete", "🛒"), ("Elektronikë", "💻"), ("Veshje & Këpucë", "👕"),
        ("Mobilie & Shtëpi", "🛋️"), ("Ndërtim & Vegla", "🔨"), ("Automjete", "🚗"),
        ("Sport & Hobi", "⚽"), ("Produkte për Fëmijë", "🧸"), ("Farmaci & Kujdes Personal", "💊"),
        ("Tjetër", "📦"),
    ]
    NEN_TE = {
        "Supermarkete": ["Bakalli","Fruta & Perime","Mish & Peshk","Bulmet & Vezë","Bukë & Furrë",
                         "Ëmbëlsira & Snacks","Pije joalkoolike","Pije alkoolike","Kafe & Çaj","Të ngrira",
                         "Higjenë & Pastrim","Detergjentë & Pastrues","Duhan & Cigare"],
        "Elektronikë": ["Toner/Bojë","Printer","Printer 3D & Filament","Skaner","POS & Barkod","Laptop",
                        "Aksesorë laptopi","Kompjuter","Monitor","Komponentë PC","Kartë grafike","SSD","RAM",
                        "HDD","Rrjet","Kabllo & Adaptorë","Tastierë & Maus","Kufje & Audio","Kamera web",
                        "Kamera sigurie","Telefon & Tablet","TV & Audio","Gaming","Software","Foto & Video",
                        "UPS & Rrymë","Karikues laptopi","Bateri laptopi","Projektor","USB & Memorie"],
        "Mobilie & Shtëpi": ["Elektroshtëpiake","Lavatriçe & Tharëse","Enë & Kuzhinë","Mbajtëse & Stenda"],
        "Produkte për Fëmijë": ["Bebe"],
        "Farmaci & Kujdes Personal": ["Kujdes personal"],
        "Sport & Hobi": ["Kafshë shtëpiake"],
    }
    PRINDI = {nen: kry for kry, lista in NEN_TE.items() for nen in lista}

    nkry = {}
    for i, (emri, ik) in enumerate(KRYESORET):
        db.execute("""INSERT OR IGNORE INTO kategoria(emri,slug,shtegu,niveli,ikona,renditja)
                      VALUES(?,?,?,1,?,?)""", (emri, slug(emri), slug(emri), ik, i))
        nkry[emri] = db.execute("SELECT id FROM kategoria WHERE slug=?", (slug(emri),)).fetchone()[0]

    # --- kategoritë ---
    nk = {}
    for p in rreshta:
        k = p.get("lloji") or "Tjetër"
        if k in nk: continue
        kry = PRINDI.get(k, "Tjetër")
        db.execute("""INSERT OR IGNORE INTO kategoria(emri,slug,shtegu,niveli,prindi_id)
                      VALUES(?,?,?,2,?)""", (k, slug(k), f"{slug(kry)}/{slug(k)}", nkry[kry]))
        nk[k] = db.execute("SELECT id FROM kategoria WHERE slug=?", (slug(k),)).fetchone()[0]

    # --- markat, produktet, ofertat ---
    nm, npr, nof, nhist = {}, 0, 0, 0
    pare = {}
    for p in rreshta:
        emri = (p.get("emri") or "").strip()
        if not emri: continue
        mm = RX_MARKA.search(emri)
        mid = None
        if mm:
            em = mm.group(1).upper()
            if em not in nm:
                db.execute("INSERT OR IGNORE INTO marka(emri,slug) VALUES(?,?)", (em, slug(em)))
                nm[em] = db.execute("SELECT id FROM marka WHERE slug=?", (slug(em),)).fetchone()[0]
            mid = nm[em]
        mg = RX_MODEL.search(emri)
        modeli = modeli_i_forte(p.get("modeli") or (mg.group(1) if mg else None))
        ean = RX_EAN.search(p.get("kodi") or "")
        kid = nk.get(p.get("lloji") or "Tjetër")

        # produkti i njejte: sipas barkodit, pastaj modeli+marka, pastaj emri
        if ean:
            celes = ("ean", ean.group(1))
        elif modeli and mid:                      # kodi i modelit vlen vetëm brenda së njëjtës markë e kategori
            celes = ("mod", modeli, mid, kid)
        else:
            celes = ("emr", slug(emri), mid, kid)
        # mos i bashko produkte me çmime krejt të papërafërta — s'janë i njëjti produkt
        if celes in pare and cmimi_larg(db, pare[celes], p):
            celes = ("vec", slug(emri), p["dyqani"], p.get("kodi") or "")
        if celes not in pare:
            s = slug(f"{emri}-{modeli or ''}")
            n = 1
            while db.execute("SELECT 1 FROM produkti WHERE slug=?", (s,)).fetchone():
                n += 1; s = slug(f"{emri}-{modeli or ''}") + f"-{n}"
            db.execute("""INSERT INTO produkti(emri,slug,marka_id,kategoria_id,modeli,barkodi)
                          VALUES(?,?,?,?,?,?)""", (emri, s, mid, kid, modeli, ean.group(1) if ean else None))
            pid = db.execute("SELECT id FROM produkti WHERE slug=?", (s,)).fetchone()[0]
            pare[celes] = pid; npr += 1
            for k in kodet_e_barabarta(modeli):
                db.execute("INSERT INTO kodi_i_barabarte(produkti_id,kodi,lloji) VALUES(?,?,'alias')", (pid, k))
        pid = pare[celes]

        bid, did = nd[p["dyqani"]]
        cm = p.get("cmimi")
        if isinstance(cm, (int, float)) and p.get("monedha") == "EUR": cm = round(cm * 91)
        cp = p.get("cmimi_rregullt")
        if isinstance(cp, (int, float)) and p.get("monedha") == "EUR": cp = round(cp * 91)
        # Ulja pranohet vetëm kur është e besueshme. Një "nga 3.911.000 në 39.100"
        # s'është ofertë — është gabim presjeje te dyqani.
        zb = None
        if cm and cp and cp > cm:
            z = round((cp - cm) / cp * 100)
            raporti = cp / cm
            dyshim = z >= 80 or raporti >= 5 or abs(raporti - 10) < 0.5 or abs(raporti - 100) < 5
            if dyshim:
                cp = None            # s'e ruajmë si çmim të mëparshëm, se s'i besojmë
            else:
                zb = z
        stoku = "ne_stok" if p.get("stok") is True else ("pa_stok" if p.get("stok") is False else "i_panjohur")
        try:
            db.execute("""INSERT INTO oferta(produkti_id,biznesi_id,dega_id,emri_te_dyqani,kodi_te_dyqani,
                          cmimi,cmimi_para,zbritja,stoku,linku,burimi)
                          VALUES(?,?,?,?,?,?,?,?,?,?,'vezhgues')""",
                       (pid, bid, did, emri, p.get("kodi"), cm, cp, zb, stoku, p.get("link")))
            oid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            nof += 1
            if cm:
                db.execute("INSERT INTO historia_cmimit(oferta_id,cmimi,stoku) VALUES(?,?,?)", (oid, cm, stoku))
                nhist += 1
        except sqlite3.IntegrityError:
            pass
    db.commit()

    # --- kërkimi ---
    db.execute("DELETE FROM kerkimi")
    db.execute("""INSERT INTO kerkimi(rowid,emri,marka,modeli,kodet,kategoria)
                  SELECT p.id, p.emri, COALESCE(m.emri,''), COALESCE(p.modeli,''),
                         COALESCE((SELECT group_concat(kodi,' ') FROM kodi_i_barabarte WHERE produkti_id=p.id),''),
                         COALESCE(k.emri,'')
                  FROM produkti p LEFT JOIN marka m ON m.id=p.marka_id
                                  LEFT JOIN kategoria k ON k.id=p.kategoria_id""")
    db.commit()
    print(f"biznese:{len(nd)} kategori:{len(nk)} marka:{len(nm)} produkte:{npr} oferta:{nof} histori:{nhist}")
    db.close()

main()
