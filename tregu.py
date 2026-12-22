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


KRYE = re.compile(r"part\s*number|kod[ie]?\b|emërtimi|emertimi|përshkrim|pershkrim|artikull", re.I)
SASIA = re.compile(r"sasi", re.I)


def artikujt(rruga):
    """Nxjerr rreshtat e artikujve nga tabelat e një dokumenti .docx."""
    import docx
    try:
        doc = docx.Document(rruga)
    except Exception:
        return []
    out = []
    for t in doc.tables:
        rr = [[c.text.strip() for c in row.cells] for row in t.rows]
        if len(rr) < 3:
            continue
        krye = rr[0]
        if not any(KRYE.search(x) for x in krye):
            continue
        ikod = next((i for i, x in enumerate(krye) if re.search(r"part\s*number|kod", x, re.I)), None)
        iemri = next((i for i, x in enumerate(krye) if re.search(r"emërtimi|emertimi|përshkrim|pershkrim|artikull", x, re.I)), None)
        isasi = next((i for i, x in enumerate(krye) if SASIA.search(x)), None)
        for r in rr[1:]:
            if len(set(r)) <= 1:          # rresht titulli brenda tabelës
                continue
            kod = r[ikod].strip() if ikod is not None and ikod < len(r) else ""
            emri = r[iemri].strip() if iemri is not None and iemri < len(r) else ""
            sasi = r[isasi].strip() if isasi is not None and isasi < len(r) else ""
            if not kod and not emri:
                continue
            out.append((kod[:120], emri[:200], sasi[:20]))
    return out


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
                if not emri.lower().endswith((".docx", ".doc")):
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
