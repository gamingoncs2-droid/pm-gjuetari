#!/usr/bin/env python3
"""Fituesit — kush del në çdo tender, me sa ofron, dhe kush skualifikohet e pse.

Njoftimi i fituesit është publik dhe brenda tij shkruhet e gjithë gara:
emri dhe NIPT-i i çdo ofertuesi, vlera që ofroi secili, bashkimet e operatorëve,
dhe arsyet e skualifikimit. Prej tyre ndërtohet libri i çmimeve të referencës dhe
harta e konkurrentëve — kush del ku, sa zbret, dhe me kë bashkohet.
"""
import io
import os
import re
import sys
import time
import html as H
import sqlite3
import requests

BAZA = "https://www.app.gov.al"
FAQJA = BAZA + "/njoftimi-i-fituesit/"
KOKA = {"User-Agent": "PM-Servis/1.0 (radar tenderash; kontakt: printertechn@gmail.com)"}
RRUGA = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(RRUGA, "tregu.db")

VLERA = re.compile(r"Vlera e ofruar\s*/?\s*Totali i çmimeve për njësi[^:]*:\s*([\d.,]+)", re.I)
SHOQERIA = re.compile(r'^(?:OE|BOE)?\s*[“"]([^”"]{2,70})[”"]\s*(?:sh\.?p\.?k|shpk|sha|sh\.a)?\.?\s*([A-Z]\d{8}[A-Z])?', re.I)
NIPT = re.compile(r"\b([A-Z]\d{8}[A-Z])\b")


def seanca():
    s = requests.Session()
    s.headers.update(KOKA)
    return s


def celesat(txt):
    f = [m.group(0) for m in re.finditer(r"<form[^>]*>.*?</form>", txt, re.S)
         if "ReferenceNumber" in m.group(0)][0]
    return (re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', f).group(1),
            re.search(r"name='ufprt' type='hidden' value='([^']+)'", f).group(1))


def kerko(s, cpv_id="", lenda="", max_faqe=400):
    g = s.get(FAQJA, timeout=90)
    tok, uf = celesat(g.text)
    fusha = {"TenderSubject": lenda, "ContractAuthorityName": "", "ContractAuthorityID": "",
             "ReferenceNumber": "", "Fituesi": "", "DateFrom": "", "DateTo": "30.12.9999",
             "FundFrom": "", "FundTo": "", "CPV": str(cpv_id), "ContractTypeID": "",
             "ProcedureID": "", "__RequestVerificationToken": tok, "ufprt": uf}
    p = s.post(FAQJA, files={k: (None, v) for k, v in fusha.items()}, timeout=120)
    faqe = 1
    while True:
        yield p.text
        tjetra = forma_e_faqes(p.text, faqe + 1)
        if not tjetra or faqe >= max_faqe:
            return
        time.sleep(1.2)
        p = s.post(FAQJA, files={k: (None, v) for k, v in tjetra.items()}, timeout=120)
        faqe += 1


def forma_e_faqes(txt, nr):
    for m in re.finditer(r"<form[^>]*>(.*?)</form>", txt, re.S):
        f = m.group(1)
        b = re.search(r"<button[^>]*>\s*(\d+)\s*</button>", f)
        if not b or int(b.group(1)) != nr:
            continue
        tok = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', f)
        uf = re.search(r"name='ufprt' type='hidden' value='([^']+)'", f)
        if tok and uf:
            return {"__RequestVerificationToken": tok.group(1), "ufprt": uf.group(1)}
    return None


def dokumentet(txt):
    """Njoftimet në faqe. Dokumentet e fituesit rrinë te 'Dokumentet e Njoftimit',
    jo te ato të tenderit — prandaj merren të dyja dritaret."""
    for cn in dict.fromkeys(re.findall(r'id="mainData_(CN-[0-9-]+)"', txt)):
        j = txt.find('id="mainData_' + cn + '"')
        koka = re.sub(r"<[^>]+>", " ", txt[j:j + 6000]) if j >= 0 else ""

        def fush(et):
            x = re.search(et + r"\s*:\s*([^:]{2,170}?)\s{2,}", koka)
            return H.unescape(x.group(1)).strip() if x else ""

        doks, pare = [], set()
        for pre in ("noticedocuments_", "tenderdocuments_"):
            k = txt.find('id="' + pre + cn + '"')
            if k < 0:
                continue
            for adresa, emri in re.findall(
                    r'href="(/GetData/DownloadDocument\?documentId=[^"]+)"[^>]*>\s*<small>([^<]+)</small>',
                    txt[k:k + 12000]):
                emri = H.unescape(emri).strip()
                if emri in pare:
                    continue
                pare.add(emri)
                doks.append((emri, BAZA + H.unescape(adresa)))
        yield {"cn": cn, "referenca": fush("Numri i referencës"), "objekti": fush("Objekti i tenderit"),
               "autoriteti": fush("Autoriteti Kontraktues"), "fondi": fush("Fondi limit"), "dokumente": doks}


def tekst(rruga):
    e = rruga.lower()
    try:
        if e.endswith(".doc") and not e.endswith(".docx"):
            import subprocess
            subprocess.run(["soffice", "--headless", "--convert-to", "docx",
                            "--outdir", os.path.dirname(rruga) or ".", rruga],
                           capture_output=True, timeout=150)
            kand = os.path.splitext(rruga)[0] + ".docx"
            if os.path.exists(kand):
                rruga, e = kand, kand.lower()
        if e.endswith(".docx"):
            import docx
            d = docx.Document(rruga)
            t = [x.text for x in d.paragraphs]
            for tb in d.tables:
                for r in tb.rows:
                    t.append(" | ".join(c.text.strip() for c in r.cells))
            return "\n".join(t)
        if e.endswith(".pdf"):
            import pdfplumber
            with pdfplumber.open(rruga) as pdf:
                return "\n".join((f.extract_text() or "") for f in pdf.pages[:25])
    except Exception:
        return ""
    return ""


def gara(t):
    """Nga teksti i njoftimit nxjerr ofertuesit me vlerat, dhe skualifikimet."""
    rreshtat = [" ".join(x.split()) for x in t.split("\n") if x.strip()]
    ofertuesit = []
    emri_tani, nipt_tani = None, None
    skual, ne_skual = [], False
    # Fjala "skualifikuar" del edhe te titujt dhe te shtojcat; po u mor ashtu,
    # del sikur janë skualifikuar të gjithë. Prandaj kërkohet titull i qartë,
    # dhe çdo titull fituesi e mbyll atë seksion.
    HYRJE_SKUAL = re.compile(r"(operator|ofertues|subjekt)[^.]{0,60}skualifikuar|"
                             r"skualifikohet|t[ëe]\s+skualifikuar", re.I)
    DALJE_SKUAL = re.compile(r"shpallet?\s+fitues|ofert[ëa]\s+fituese|"
                             r"klasifikim[^.]{0,30}p[ëe]rfundimtar", re.I)
    for i, r in enumerate(rreshtat):
        if HYRJE_SKUAL.search(r):
            ne_skual = True
        elif DALJE_SKUAL.search(r):
            ne_skual = False
        m = SHOQERIA.match(r)
        if m and not re.search(r"vlera e ofruar", r, re.I):
            emri = " ".join(m.group(1).split()).upper()
            # NIPT-i merret vetëm nga i njëjti rresht; ndryshe mbetet bosh
            nip = m.group(2)
            if not nip:
                n2 = NIPT.search(r)
                nip = n2.group(1) if n2 else None
            # bashkim operatorësh: "BOE X … Dhe Y …" — mbahen të dy
            if emri_tani and re.match(r"^dhe$", rreshtat[i - 1].strip(), re.I) if i else False:
                emri_tani = emri_tani + " + " + emri
            else:
                emri_tani, nipt_tani = emri, nip
            if nip and not nipt_tani:
                nipt_tani = nip
            if ne_skual:
                skual.append((emri_tani, nipt_tani))
            continue
        v = VLERA.search(r)
        if v and emri_tani:
            try:
                vlera = int(float(v.group(1).replace(".", "").replace(",", "")))
            except Exception:
                vlera = 0
            ofertuesit.append((emri_tani, nipt_tani, vlera))
            emri_tani, nipt_tani = None, None
    arsyet = [r for r in rreshtat if re.search(r"Arsyet e skualifikimit", r, re.I)]
    return ofertuesit, skual, arsyet


def baza():
    db = sqlite3.connect(DB)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS gara(
      cn TEXT, referenca TEXT, autoriteti TEXT, objekti TEXT, fondi TEXT,
      ofertuesi TEXT, nipt TEXT, vlera INTEGER, skualifikuar INTEGER DEFAULT 0,
      UNIQUE(referenca, ofertuesi));
    CREATE INDEX IF NOT EXISTS idx_ofertuesi ON gara(ofertuesi);
    """)
    return db


def main():
    s = seanca()
    db = baza()
    # Kërkimi sipas fjalës gjen pak; sipas kodit CPV gjen gjithë kategorinë.
    sipas_kodit = not sys.argv[1:] or sys.argv[1] == "cpv"
    lendet = [x for x in sys.argv[1:] if x != "cpv"]
    os.makedirs("fit", exist_ok=True)
    gjet = 0
    kerkimet = [("lenda", x) for x in lendet]
    if sipas_kodit:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import tregu
        kodet = tregu.kodet_e_app(s)
        print(f"{len(kodet)} kode CPV")
        kerkimet += [("cpv", v) for v in kodet.values()]

    for lloji, vlera in kerkimet:
        print(f"\n=== {lloji} {vlera}")
        rrjedha = (kerko(s, cpv_id=vlera, max_faqe=8) if lloji == "cpv"
                   else kerko(s, lenda=vlera, max_faqe=8))
        for faqja in rrjedha:
            for t in dokumentet(faqja):
                doks = [(e, a) for e, a in t["dokumente"]
                        if re.search(r"fitues|klasifik|vler[ëe]sim|procesverbal|raport",
                                     e, re.I)
                        and e.lower().endswith((".doc", ".docx", ".pdf"))]
                for emri, adresa in doks[:2]:
                    rruga = os.path.join("fit", re.sub(r"[^A-Za-z0-9._-]", "_", t["cn"] + "_" + emri)[:90])
                    try:
                        if not os.path.exists(rruga):
                            r = s.get(adresa, timeout=180)
                            open(rruga, "wb").write(r.content)
                            time.sleep(0.7)
                    except Exception:
                        continue
                    of, sk, arsyet = gara(tekst(rruga))
                    emrat_sk = {x[0] for x in sk}
                    for emri_oe, nipt, vlera in of:
                        db.execute("INSERT OR IGNORE INTO gara VALUES(?,?,?,?,?,?,?,?,?)",
                                   (t["cn"], t["referenca"], t["autoriteti"][:160], t["objekti"][:300],
                                    t["fondi"], emri_oe[:90], nipt, vlera, 1 if emri_oe in emrat_sk else 0))
                        gjet += 1
                    if of:
                        db.commit()
                        print(f"   {t['autoriteti'][:30]:<32} {len(of):>2} ofertues | {t['objekti'][:38]}")
    print(f"\nrreshta gare të ruajtur: {gjet}")


if __name__ == "__main__":
    main()
