#!/usr/bin/env python3
"""Roja — lë një gjurmë mbi çdo tender dhe njofton sapo ndryshon diçka.

Çdo orë kalon nëpër tenderat e fushës sonë dhe mban një gjurmë për secilin:
fondin, afatin, pezullimin, sa dokumente ka, fituesin dhe vlerën me të cilën
u fitua. Kur gjurma ndryshon, del një rresht në Telegram që thotë çfarë ndryshoi.

Çmimet e ofertave bëhen publike vetëm te njoftimi i fituesit, prandaj kontrollohen
të dyja faqet: njoftimet e kontratave dhe njoftimet e fituesve.
"""
import hashlib
import html as H
import os
import re
import sqlite3
import sys
import time
import urllib.parse

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tregu

RRUGA = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(RRUGA, "roja.db")
FITUESIT = tregu.BAZA + "/njoftimi-i-fituesit/"
TOKEN = os.environ.get("TG_TOKEN") or os.environ.get("TELEGRAM_TOKEN", "")
CHAT = os.environ.get("TG_CHAT") or os.environ.get("TELEGRAM_CHAT", "")

SKEMA = """
CREATE TABLE IF NOT EXISTS gjurma (
  cn        TEXT PRIMARY KEY,
  referenca TEXT,
  objekti   TEXT,
  autoriteti TEXT,
  fondi     TEXT,
  mbyllet   TEXT,
  pezulluar TEXT,
  dokumente INTEGER,
  fituesi   TEXT,
  vlera     TEXT,
  gjurma    TEXT,
  pare_me   TEXT,
  ndryshuar TEXT
);
"""


def baza():
    db = sqlite3.connect(DB)
    db.executescript(SKEMA)
    return db


def gjurme(d):
    çelësi = "|".join(str(d.get(k) or "") for k in
                      ("fondi", "mbyllet", "pezulluar", "doksha", "fituesi", "vlera"))
    return hashlib.sha1(çelësi.encode("utf-8")).hexdigest()[:16]


# Fushat ndahen nga etiketat e tyre, jo nga hapësirat: prerja bëhet
# nga njëra etiketë te tjetra, ndryshe objekti me dy rreshta humbet.
ETIKETAT = ["Objekti i tenderit", "Autoriteti kontraktues", "Fituesi", "Rezultati",
            "NIPT", "Proçedura", "Procedura", "Tipi i kontratës", "Numri i referencës",
            "Numri i Njoftimit", "Fondi limit", "Data e publikimit", "Data e hapjes",
            "Data e mbylljes", "Ora", "Pezulluar", "Anulluar", "Kodi CPV",
            "Vlera e fituesit", "Operatori fitues"]
NDARJA = re.compile("(" + "|".join(re.escape(e) for e in ETIKETAT) + r")\s*:")


def fushat(koka):
    """Kthen {etiketa: vlera} duke e prerë tekstin nga etiketa te etiketa."""
    t = re.sub(r"\s+", " ", H.unescape(koka))
    copat = NDARJA.split(t)
    out = {}
    for i in range(1, len(copat) - 1, 2):
        emri, vlera = copat[i], copat[i + 1].strip(" |·\u201c\u201d\"")
        if emri not in out and vlera:
            out[emri] = vlera[:170].strip()
    return out


def fusha(koka, etiketa):
    return fushat(koka).get(etiketa, "")


def nga_faqja(txt, me_fitues=False):
    """Çdo tender i faqes, me fushat që na duhen për gjurmën."""
    copat = re.split(r'(?=<div id="tenderdocuments_CN-)', txt)
    out = []
    for i in range(1, len(copat)):
        c = copat[i]
        m = re.match(r'<div id="tenderdocuments_(CN-[0-9-]+)"', c)
        if not m:
            continue
        cn = m.group(1)
        j = txt.find('id="mainData_' + cn + '"')
        koka = re.sub(r"<[^>]+>", " ", txt[j:j + 9000]) if j >= 0 else ""
        doks = sorted(set(re.findall(r"documentId=([0-9a-fA-F-]{10,})", c[:14000])))
        f0 = fushat(koka)
        d = {
            "cn": cn,
            "referenca": f0.get("Numri i referencës", ""),
            "objekti": f0.get("Objekti i tenderit", ""),
            "autoriteti": f0.get("Autoriteti kontraktues", ""),
            "fondi": f0.get("Fondi limit", ""),
            "mbyllet": f0.get("Data e mbylljes", ""),
            "pezulluar": f0.get("Pezulluar", ""),
            "dokumente": len(doks),
            "doksha": hashlib.sha1("|".join(doks).encode()).hexdigest()[:12],
        }
        if me_fitues:
            f_ = fushat(koka)
            d["fituesi"] = f_.get("Fituesi") or f_.get("Operatori fitues", "")
            # te njoftimi i fituesit vlera e ofruar quhet "Rezultati"
            d["vlera"] = f_.get("Rezultati") or f_.get("Vlera e fituesit", "")
        if d["referenca"]:
            out.append(d)
    return out


def kalo(s, faqja, cpv_id, me_fitues=False, max_faqe=6):
    g = s.get(faqja, timeout=90)
    c = tregu.celesat(g.text)
    if not c:
        return []
    tok, uf = c
    f = {"TenderSubject": "", "ContractAuthorityName": "", "ContractAuthorityID": "",
         "ReferenceNumber": "", "DateFrom": "", "DateTo": "30.12.9999", "FundFrom": "",
         "FundTo": "", "CPV": str(cpv_id), "ContractTypeID": "", "ProcedureID": "",
         "__RequestVerificationToken": tok, "ufprt": uf}
    if me_fitues:
        f["Fituesi"] = ""
    p = s.post(faqja, files={k: (None, v) for k, v in f.items()}, timeout=120)
    out, faqe = [], 1
    while True:
        out += nga_faqja(p.text, me_fitues)
        tjetra = tregu.forma_e_faqes(p.text, faqe + 1)
        if not tjetra or faqe >= max_faqe:
            return out
        time.sleep(1.2)
        p = s.post(faqja, files={k: (None, v) for k, v in tjetra.items()}, timeout=120)
        faqe += 1


def dergo(rreshtat):
    if not (TOKEN and CHAT and rreshtat):
        print("\n".join(rreshtat) if rreshtat else "asgjë e re")
        return
    teksti = "\n".join(rreshtat)[:3900]
    try:
        requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                      data={"chat_id": CHAT, "text": teksti, "parse_mode": "HTML",
                            "disable_web_page_preview": "true"}, timeout=60)
    except Exception as e:
        print("telegrami:", e)


def lidhja(ref):
    return tregu.BAZA + "/njoftimi-i-kontrat%C3%ABs-s%C3%AB-shpallur/?ReferenceNumber=" + \
        urllib.parse.quote(ref)


def main():
    db = baza()
    s = tregu.seanca()
    kodet = tregu.kodet_e_app(s)
    print(f"{len(kodet)} kode CPV", flush=True)

    tani = time.strftime("%Y-%m-%d %H:%M")
    # Hera e parë vetëm ruan: ndryshe do të vinin mijëra njoftime përnjëherë.
    e_para = db.execute("SELECT COUNT(*) FROM gjurma").fetchone()[0] == 0
    gjetur = {}
    for kodi, idja in kodet.items():
        for faqja, mf in ((tregu.FAQJA, False), (FITUESIT, True)):
            try:
                for d in kalo(s, faqja, idja, me_fitues=mf):
                    # një tender ka disa njoftime (kontrata, fituesi, anulimi);
                    # secili njoftim mban gjurmën e vet
                    e = gjetur.setdefault(d["cn"], {})
                    for k, v in d.items():
                        if v not in ("", None) or k not in e:
                            e[k] = v
            except Exception as ex:
                print(f"   {kodi} {('fituesit' if mf else 'kontratat')}: {ex}", flush=True)
            time.sleep(1.0)
    print(f"{len(gjetur)} tendera të parë", flush=True)

    lajme = []
    sot = time.strftime("%d-%m-%Y")

    def e_gjalle(d):
        """Tenderat e vjetër rrinë në listë për vite — ata nuk janë lajm."""
        m = re.match(r"(\d{2})-(\d{2})-(\d{4})", d.get("mbyllet") or "")
        if not m:
            return bool(d.get("fituesi"))      # njoftimi i fituesit është gjithnjë lajm
        dita, muaji, viti = m.groups()
        return f"{viti}{muaji}{dita}" >= time.strftime("%Y%m%d", time.localtime(
            time.time() - 45 * 86400))

    for cn, d in gjetur.items():
        ref = d.get("referenca") or cn
        g = gjurme(d)
        v = db.execute("SELECT fondi, mbyllet, pezulluar, dokumente, fituesi, vlera, gjurma"
                       " FROM gjurma WHERE cn=?", (cn,)).fetchone()
        if v is None and not e_para and e_gjalle(d):
            lajme.append(f'🆕 <b>{d["autoriteti"][:46]}</b> — {d["objekti"][:64]}\n'
                         f'   fondi {d["fondi"]} · mbyllet {d["mbyllet"]}\n'
                         f'   <a href="{lidhja(ref)}">{ref}</a>')
        elif v is not None and v[6] != g:
            cfare = []
            if (v[0] or "") != (d.get("fondi") or ""):
                cfare.append(f'fondi: {v[0]} → {d.get("fondi")}')
            if (v[1] or "") != (d.get("mbyllet") or ""):
                cfare.append(f'afati: {v[1]} → {d.get("mbyllet")}')
            if (v[2] or "") != (d.get("pezulluar") or ""):
                cfare.append(f'pezullimi: {v[2]} → {d.get("pezulluar")}')
            # vetëm shtimi i dokumenteve është lajm (sqarime, shtojca, ndryshime)
            if (d.get("dokumente") or 0) > (v[3] or 0):
                cfare.append(f'dokument i ri: {v[3]} → {d.get("dokumente")}')
            if (v[4] or "") != (d.get("fituesi") or "") and d.get("fituesi"):
                cfare.append(f'<b>fituesi: {d.get("fituesi")}</b>')
            if (v[5] or "") != (d.get("vlera") or "") and d.get("vlera"):
                cfare.append(f'<b>vlera e ofruar: {d.get("vlera")}</b>')
            if cfare:
                lajme.append(f'🔔 <b>{d["autoriteti"][:46]}</b> — {d["objekti"][:56]}\n'
                             + "\n".join("   " + x for x in cfare)
                             + f'\n   <a href="{lidhja(ref)}">{ref}</a>')
        db.execute("""INSERT INTO gjurma
            (cn, referenca, objekti, autoriteti, fondi, mbyllet, pezulluar, dokumente,
             fituesi, vlera, gjurma, pare_me, ndryshuar)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(cn) DO UPDATE SET
              referenca=excluded.referenca, objekti=excluded.objekti,
              autoriteti=excluded.autoriteti,
              fondi=excluded.fondi, mbyllet=excluded.mbyllet, pezulluar=excluded.pezulluar,
              dokumente=excluded.dokumente, fituesi=excluded.fituesi, vlera=excluded.vlera,
              gjurma=excluded.gjurma, ndryshuar=excluded.ndryshuar""",
                   (cn, ref, d.get("objekti", "")[:300], d.get("autoriteti", "")[:160],
                    d.get("fondi"), d.get("mbyllet"), d.get("pezulluar"), d.get("dokumente"),
                    d.get("fituesi"), d.get("vlera"), g, tani, tani))
    db.commit()

    if e_para:
        print(f"hera e parë: u ruajtën {len(gjetur)} gjurmë, pa njoftim", flush=True)
    elif lajme:
        dergo([f"👁️ <b>ROJA E TENDERAVE</b> — {tani}", ""] + lajme[:28])
        print(f"{len(lajme)} ndryshime u dërguan", flush=True)
    else:
        print("asnjë ndryshim", flush=True)


if __name__ == "__main__":
    main()
