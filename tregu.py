#!/usr/bin/env python3
"""Tregu — çfarë kërkon vërtet sektori publik, nxjerrë nga vetë dokumentet e tenderit.

Deri tani radari lexonte vetëm titullin e tenderit ("Blerje tonera"), që nuk të
thotë as cilat kode, as sa copë. Dokumentet standarde të tenderit (DST) janë
publike te app.gov.al dhe brenda tyre ka tabelën me artikujt. Ky program i gjen
tenderat sipas kodit zyrtar CPV, shkarkon dokumentet, nxjerr tabelën dhe mban
një bazë me: cili kod artikulli kërkohet, nga kush, sa herë dhe me ç'fond.

Prej saj dalin dy përgjigje që na duhen:
  • çfarë të furnizojmë — kodet që kërkohen më shpesh;
  • me sa të futemi — fondi i tenderit dhe, nga historiku, zbritja e fituesit.
"""
import io
import os
import re
import sys
import json
import time
import html as H
import sqlite3
import requests

BAZA = "https://www.app.gov.al"
FAQJA = BAZA + "/njoftimi-i-kontrat%C3%ABs-s%C3%AB-shpallur/"
ARKIVA = BAZA + "/arkiva/"
FITUESI = BAZA + "/njoftimi-i-fituesit/"
KOKA = {"User-Agent": "PM-Servis/1.0 (radar tenderash; kontakt: printertechn@gmail.com)"}
BAZA_E_TE_DHENAVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tregu.db")

# Kodet zyrtare që na interesojnë. ID-të e brendshme merren nga vetë faqja.
KODET = {
    "30125120": "Toner për fotokopje",
    "30125110": "Toner për printer lazer",
    "30125100": "Fishekë toner",
    "30125000": "Pjesë e aksesorë fotokopjeje",
    "30124140": "Fuser, drum e pjesë të tjera",
    "50313100": "Riparim fotokopjesh",
    "50313200": "Mirëmbajtje fotokopjesh",
    "30232110": "Printera lazer",
    # Shumica e tonerave blihen brenda tenderave të kancelarisë, jo me kodin e tonerit
    "30192000": "Artikuj zyre",
    "30197000": "Pajisje të vogla zyre",
    "30199000": "Artikuj letre zyre",
    "22852000": "Dosje dhe kancelari",
    "30237000": "Pjesë e aksesorë kompjuterash",
    "30237200": "Aksesorë kompjuterash",
    "30121100": "Fotokopje",
    # Faqja jep rreth 60 tendera për çdo kod, prandaj sa më shumë kode, aq më
    # shumë dokumente të vërteta — ky është i vetmi lever që e rrit mbulimin.
    "30121200": "Pajisje fotokopjimi",
    "30121300": "Pajisje riprodhimi",
    "30120000": "Makineri fotokopjimi e printimi",
    "30232100": "Printera e plloterë",
    "30232130": "Printera me ngjyra",
    "30232150": "Printera me bojë",
    "30216110": "Skanerë kompjuteri",
    "30232000": "Pajisje periferike",
    "30124000": "Pjesë e aksesorë makinerish zyre",
    "30124300": "Tamburë për makineri zyre",
    "30124500": "Aksesorë skanerësh",
    "30192300": "Shirita bojë",
    "30192113": "Fishekë boje",
    "30192320": "Shirita printeri",
    "30237310": "Fonte për printera",
    "30237320": "Disqe për ruajtje",
    "50310000": "Mirëmbajtje pajisjesh zyre",
    "50313000": "Mirëmbajtje e riparim riprodhuesish",
    "50320000": "Riparim kompjuterash personalë",
    "50323000": "Mirëmbajtje periferikësh",
    "30197600": "Letër e përpunuar",
    "30197630": "Letër printimi",
    "30197643": "Letër fotokopjimi",
    "22600000": "Bojëra shkrimi",
    "30234000": "Media ruajtjeje",
}


def seanca():
    s = requests.Session()
    s.headers.update(KOKA)
    return s


def celesat(txt, shenje="ReferenceNumber"):
    """Çdo formë e faqes ka dy fusha të fshehura; pa to kërkimi kthehet bosh."""
    format_ = [m.group(0) for m in re.finditer(r"<form[^>]*>.*?</form>", txt, re.S)
               if shenje in m.group(0)]
    if not format_:
        return None
    f = format_[0]
    tok = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', f)
    uf = re.search(r"name='ufprt' type='hidden' value='([^']+)'", f) or \
        re.search(r'name="ufprt"[^>]*value="([^"]+)"', f)
    return (tok.group(1), uf.group(1)) if tok and uf else None


def kodet_e_app(s):
    """Kthen {kodi CPV: id e brendshme} — kërkimi punon me id, jo me kodin."""
    d = s.get(BAZA + "/GetData/GetCPVCodes", params={"term": "x"}, timeout=90).json()
    out = {}
    for x in d.get("Data", []):
        m = re.match(r"(\d{8})-\d", x.get("Description", ""))
        if m and m.group(1) in KODET:
            out[m.group(1)] = x["ID"]
    return out


def tenderat(s, cpv_id, max_faqe=400, faqja=FAQJA):
    """Jep tenderat për një kod, faqe pas faqeje (njoftimet e hapura ose arkiva)."""
    g = s.get(faqja, timeout=90)
    c = celesat(g.text)
    if not c:
        return
    tok, uf = c
    fusha = {"TenderSubject": "", "ContractAuthorityName": "", "ContractAuthorityID": "",
             "ReferenceNumber": "", "DateFrom": "", "DateTo": "30.12.9999", "FundFrom": "",
             "FundTo": "", "CPV": str(cpv_id), "ContractTypeID": "", "ProcedureID": "",
             "__RequestVerificationToken": tok, "ufprt": uf}
    p = s.post(faqja, files={k: (None, v) for k, v in fusha.items()}, timeout=120)
    faqe = 1
    while True:
        for t in nga_faqja(p.text):
            yield t
        # butoni i faqes tjetër është një formë më vete, me çelësat e vet
        tjetra = forma_e_faqes(p.text, faqe + 1)
        if not tjetra or faqe >= max_faqe:
            return
        time.sleep(1.2)
        p = s.post(faqja, files={k: (None, v) for k, v in tjetra.items()}, timeout=120)
        faqe += 1


def forma_e_faqes(txt, nr):
    for m in re.finditer(r"<form[^>]*>(.*?)</form>", txt, re.S):
        f = m.group(1)
        b = re.search(r'<button[^>]*>\s*(\d+)\s*</button>', f)
        if not b or int(b.group(1)) != nr:
            continue
        tok = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', f)
        uf = re.search(r"name='ufprt' type='hidden' value='([^']+)'", f)
        if tok and uf:
            return {"__RequestVerificationToken": tok.group(1), "ufprt": uf.group(1)}
    return None


def nga_faqja(txt):
    """Ndan faqen në tenderë dhe nxjerr të dhënat bazë bashkë me dokumentet."""
    copat = re.split(r'(?=<div id="tenderdocuments_CN-)', txt)
    for i in range(1, len(copat)):
        c = copat[i]
        cn = re.match(r'<div id="tenderdocuments_(CN-[0-9-]+)"', c)
        if not cn:
            continue
        # të dhënat kryesore rrinë në një fletë më vete të së njëjtës dritare
        nr = cn.group(1)
        j = txt.find('id="mainData_' + nr + '"')
        koka = txt[j:j + 6000] if j >= 0 else ""
        koka = re.sub(r"<[^>]+>", " ", koka)
        def fush(etiketa, ku=koka):
            m = re.search(etiketa + r"\s*:\s*([^:]{2,170}?)\s{2,}", ku)
            return H.unescape(m.group(1)).strip() if m else ""
        doks = []
        pare = set()
        for adresa, emri in re.findall(
                r'href="(/GetData/DownloadDocument\?documentId=[^"]+)"[^>]*>\s*<small>([^<]+)</small>',
                c[:12000]):
            emri = H.unescape(emri).strip()
            if emri in pare:
                continue
            pare.add(emri)
            doks.append((emri, BAZA + H.unescape(adresa)))
        yield {
            "cn": cn.group(1),
            "referenca": fush("Numri i referencës"),
            "objekti": fush("Objekti i tenderit"),
            "autoriteti": fush("Autoriteti Kontraktues"),
            "fondi": fush("Fondi limit"),
            "mbyllet": fush("Data e mbylljes"),
            "dokumente": doks,
        }


# Kodet e vërteta të tonerave dhe pjesëve, sipas prodhuesit. Kjo mënyrë nuk
# gabon si gjetja "me sy" e kolonës: data, dpi dhe numra llogarie nuk kalojnë.
PRODHUESIT = {
    "HP":       r"\b(?:C[EBF]|Q|W)\d{3,4}[A-Z]{0,2}\b",
    "Brother":  r"\b(?:TN|DR)[- ]?\d{3,4}[A-Z]{0,3}\b",
    "Samsung":  r"\b(?:MLT|CLT)[- ]?[DRCKMY]\d{3}[A-Z]?\b",
    "Kyocera":  r"\b(?:TK|DK|MK)[- ]?\d{3,4}[A-Z]?\b",
    "Xerox":    r"\b\d{3}[RSK]\d{4,5}\b|\b\d{3}K\d{5}\b|\b\d{2}[EK]\d{5}\b",
    "Lexmark":  r"\b\d{2}[A-Z]\d[A-Z0-9]{3,4}\b|\b\d{2}[A-Z]\d{4}\b|\b\d{3}Z[A-Z]?\d?\b",
    "Canon":    r"\bC-?EXV\s?\d{1,2}\b|\bNPG[- ]?\d{1,2}\b|\bGPR[- ]?\d{1,2}\b",
    "OKI":      r"\b4[45]\d{6}\b|\b900\d{4}\b",
    "Epson":    r"\bT\d{4}\b|\bC13T\d{5}\b",
    "Ricoh":    r"\bSP\s?\d{3,4}[A-Z]{0,2}\b|\bMP\s?C?\d{3,4}\b",
}
NJOHUR = re.compile("|".join(f"(?P<{m}>{rx})" for m, rx in PRODHUESIT.items()), re.I)
MALLI = re.compile(r"toner|bojr?[ëae]|fishek|kartrix|cartridge|drum|fuser|imaging|developer|kit|rul|ngjyr", re.I)
RREME = re.compile(r"\bREF-|\bdpi\b|\bISO\b|\bnr\.|datë|lek[ëe]?\b", re.I)


def kodet_ne(tekst):
    """Kodet e njohura brenda një rreshti, bashkë me prodhuesin."""
    if not tekst or RREME.search(tekst):
        return []
    out = []
    for m in NJOHUR.finditer(tekst):
        kod = " ".join(m.group(0).split()).upper().replace(" ", "")
        prodhuesi = m.lastgroup
        if (kod, prodhuesi) not in out:
            out.append((kod, prodhuesi))
    return out


def nga_rreshtat(rreshtat):
    """Nga çdo rresht teksti nxjerr kodet e njohura; rreshti bëhet përshkrimi."""
    out = []
    for r in rreshtat:
        r = " ".join((r or "").split())
        if len(r) < 6:
            continue
        for kod, prodhuesi in kodet_ne(r):
            out.append((kod[:60], (prodhuesi + " · " + r)[:200], ""))
    return out


KOL_SASI = re.compile(r"sasi|cop[ëe]|quantity|nr\.?\s*i\s*cop", re.I)
KOL_CMIM = re.compile(r"çmim|cmim|vler[ëa].*njësi|price", re.I)
KOL_NJESI = re.compile(r"njësi|njesi|unit", re.I)


def kolona(krye, rx):
    """Indeksi i kolonës sipas kokës së tabelës, jo sipas pozicionit."""
    for i, c in enumerate(krye):
        if rx.search(c or ""):
            return i
    return None


def numri(x):
    x = re.sub(r"[^\d]", "", (x or "").split("\n")[0])
    return int(x) if x.isdigit() and 0 < int(x) <= 10 ** 7 else None


def nga_tabela(rr):
    """Kodi gjendet nga forma e prodhuesit; sasia dhe çmimi nga koka e tabelës.
    Rendi i kolonave ndryshon nga institucioni në institucion, prandaj pozicioni
    fiks nuk vlen — por emri i kolonës po."""
    if not rr:
        return []
    # Koka rrallë rri në rreshtin e parë: mbi të ka tituj, logo, numra kontrate.
    # Prandaj kërkohet te gjashtë rreshtat e parë, dhe të dhënat nisin pas saj.
    i_krye, i_sasi, i_cmim = None, None, None
    for n in range(min(6, len(rr))):
        a = kolona(rr[n], KOL_SASI)
        b = kolona(rr[n], KOL_CMIM)
        if a is not None or b is not None:
            i_krye, i_sasi, i_cmim = n, a, b
            break
    out = []
    for row in (rr[i_krye + 1:] if i_krye is not None else rr):
        teksti = " | ".join(c for c in row if c)
        if len(teksti) < 6:
            continue
        sasi = numri(row[i_sasi]) if i_sasi is not None and i_sasi < len(row) else None
        cm = numri(row[i_cmim]) if i_cmim is not None and i_cmim < len(row) else None
        for kod, prodhuesi in kodet_ne(teksti):
            out.append((kod[:60], (prodhuesi + " · " + teksti)[:200],
                        f"{sasi or ''}|{cm or ''}"))
    return out


def nga_teksti(t):
    return nga_rreshtat(t.split("\n"))


def tabelat(rruga):
    """Tabelat e papërpunuara të dokumentit — që t'i lexojë dhe kush kërkon makina."""
    e = rruga.lower()
    try:
        if e.endswith(".doc") and not e.endswith(".docx"):
            rruga = ne_docx(rruga) or rruga
            e = rruga.lower()
        if e.endswith((".docx", ".doc")):
            import docx
            doc = docx.Document(rruga)
            return [[[c.text.strip() for c in row.cells] for row in t.rows]
                    for t in doc.tables]
        if e.endswith(".pdf"):
            import pdfplumber
            out = []
            with pdfplumber.open(rruga) as pdf:
                for f in pdf.pages[:60]:
                    for tab in (f.extract_tables() or []):
                        out.append([[(c or "").strip() for c in r] for r in tab])
            return out
    except Exception as ex:
        print("   tabelat:", ex)
    return []


def artikujt(rruga):
    """Nxjerr artikujt nga .docx ose .pdf; te PDF-të e skanuara përdor OCR."""
    e = rruga.lower()
    try:
        if e.endswith(".doc") and not e.endswith(".docx"):
            rruga = ne_docx(rruga) or rruga
            e = rruga.lower()
        if e.endswith((".docx", ".doc")):
            import docx
            doc = docx.Document(rruga)
            out = []
            for t in doc.tables:
                out += nga_tabela([[c.text.strip() for c in row.cells] for row in t.rows])
            if not out:
                out = nga_teksti("\n".join(p.text for p in doc.paragraphs))
            return out
        if e.endswith(".pdf"):
            import pdfplumber
            out, teksti = [], ""
            with pdfplumber.open(rruga) as pdf:
                for f in pdf.pages[:60]:
                    for tab in (f.extract_tables() or []):
                        out += nga_tabela([[(c or "").strip() for c in r] for r in tab])
                    teksti += (f.extract_text() or "") + "\n"
            if not out:
                out = nga_teksti(teksti)
            if not out and len(teksti.strip()) < 200:      # faqe të skanuara
                out = nga_teksti(ocr(rruga))
            return out
    except Exception:
        return []
    return []


def ne_docx(rruga):
    """Word-i i vjetër (.doc) nuk lexohet drejtpërdrejt; e kthen në .docx."""
    import subprocess
    i_ri = rruga + "x"
    if os.path.exists(i_ri):
        return i_ri
    try:
        subprocess.run(["soffice", "--headless", "--convert-to", "docx",
                        "--outdir", os.path.dirname(rruga) or ".", rruga],
                       capture_output=True, timeout=120)
        kandidat = os.path.join(os.path.dirname(rruga),
                                os.path.splitext(os.path.basename(rruga))[0] + ".docx")
        return kandidat if os.path.exists(kandidat) else None
    except Exception:
        return None


def ocr(rruga, faqe=12):
    """Lexon me sy një PDF të skanuar."""
    try:
        import pytesseract
        from pdf2image import convert_from_path
        t = []
        for img in convert_from_path(rruga, dpi=200, first_page=1, last_page=faqe):
            t.append(pytesseract.image_to_string(img, lang="sqi+eng"))
        return "\n".join(t)
    except Exception:
        return ""


def baza():
    db = sqlite3.connect(BAZA_E_TE_DHENAVE)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tenderi(
      cn TEXT PRIMARY KEY, referenca TEXT, objekti TEXT, autoriteti TEXT,
      fondi TEXT, mbyllet TEXT, kodi_cpv TEXT, pare_me TEXT);
    CREATE TABLE IF NOT EXISTS artikulli(
      id INTEGER PRIMARY KEY, cn TEXT, kodi TEXT, emri TEXT, sasia TEXT,
      dokumenti TEXT,
      UNIQUE(cn, kodi, emri, dokumenti));
    CREATE INDEX IF NOT EXISTS idx_kodi ON artikulli(kodi);
    """)
    return db


def main():
    s = seanca()
    idte = kodet_e_app(s)
    print("kodet e gjetura:", {k: idte[k] for k in sorted(idte)})
    db = baza()
    sot = time.strftime("%Y-%m-%d")
    kerko = sys.argv[1:] or list(KODET)
    gjithsej = 0
    os.makedirs("dok", exist_ok=True)
    for kod in kerko:
        if kod not in idte:
            continue
        print(f"\n=== {kod} — {KODET[kod]}")
        burimet = [("hapur", FAQJA)] if os.environ.get("VETEM_HAPUR") else [("hapur", FAQJA), ("arkiv", ARKIVA)]
        for etiketa, faqja_e in burimet:
          print(f"  -- {etiketa}")
          for t in tenderat(s, idte[kod], faqja=faqja_e):
            db.execute("INSERT OR REPLACE INTO tenderi VALUES(?,?,?,?,?,?,?,?)",
                       (t["cn"], t["referenca"], t["objekti"][:300], t["autoriteti"][:160],
                        t["fondi"], t["mbyllet"], kod, sot))
            n = 0
            for emri, adresa in t["dokumente"]:
                if not emri.lower().endswith((".docx", ".doc", ".pdf")):
                    continue
                if not re.search(r"dst|specifik|preventiv|kriter|ftes|shtoj|formular", emri, re.I):
                    continue
                rruga = os.path.join("dok", re.sub(r"[^A-Za-z0-9._-]", "_", t["cn"] + "_" + emri)[:90])
                try:
                    if not os.path.exists(rruga):
                        d = s.get(adresa, timeout=180)
                        open(rruga, "wb").write(d.content)
                        time.sleep(0.8)
                except Exception as e:
                    print("   s'u shkarkua", emri[:30], e)
                    continue
                for kodi, em, sasi in artikujt(rruga):
                    db.execute("INSERT OR IGNORE INTO artikulli(cn,kodi,emri,sasia,dokumenti) VALUES(?,?,?,?,?)",
                               (t["cn"], kodi, em, sasi, emri[:80]))
                    n += 1
            gjithsej += n
            db.commit()
            print(f"   {t['mbyllet'][:10]:<12} {t['autoriteti'][:30]:<32} {n:>4} artikuj | {t['objekti'][:40]}")
    print(f"\ngjithsej artikuj të rinj: {gjithsej}")
    print("baza:", BAZA_E_TE_DHENAVE)


if __name__ == "__main__":
    main()
