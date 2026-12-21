#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ngarkon bazën te Turso përmes API-t të tij HTTP.

Pse Turso: kufijtë e Cloudflare D1-së falas janë DITORË — 100 mijë rreshta të
shkruar dhe 5 milionë të lexuar në ditë. Mbushja jonë e parë do rreth 186 mijë
rreshta përnjëherë, ndaj te D1 falas ajo nuk mbaron dot kurrë brenda një dite.
Turso i ka kufijtë MUJORË: 10 milionë shkrime dhe 500 milionë lexime në muaj,
dhe mund të shpenzohen të gjitha brenda një ore.

Nuk përdor wrangler as bibliotekë të jashtme — vetëm urllib mbi API-n e Turso-s.
Kërkon dy sekrete: TURSO_URL dhe TURSO_TOKEN.
"""
import json, os, sys, io, glob, gzip, urllib.request, urllib.error, time

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D1 = os.path.join(RRENJA, "d1")
GJENDJA = os.path.join(RRENJA, "gjendja.tsv.gz")
# Turso e jep adresën si libsql://… ; API-ja e tij flitet mbi https://
URL = (os.environ.get("TURSO_URL") or "").strip().rstrip("/")
if URL.startswith("libsql://"):
    URL = "https://" + URL[len("libsql://"):]
TOKEN = (os.environ.get("TURSO_TOKEN") or "").strip()
PER_KERKESE = 40          # sa urdhra në një kërkesë


KOHA = {"kerkesa": 0, "sekonda": 0.0, "bajte": 0}
NGJESH = [True]      # provohet njëherë; po s'e pranoi serveri, fiket përgjithmonë


def pipeline(urdhrat):
    """Dërgon një varg urdhrash dhe kthen (ok, mesazhi i gabimit)."""
    nisi = time.time()
    trupi = {"requests": [{"type": "execute", "stmt": {"sql": u}} for u in urdhrat]}
    trupi["requests"].append({"type": "close"})
    lenda = json.dumps(trupi).encode("utf-8")
    koka = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    # Mbushja e plotë është rreth 40 MB SQL. E dërguar ashtu siç është, ajo
    # merr dhjetëra minuta; e ngjeshur bie gati gjashtë herë. Po s'e pranoi
    # serveri ngjeshjen, provohet një herë dhe fiket — pa e ndalur punën.
    if NGJESH[0] and len(lenda) > 64_000:
        lenda = gzip.compress(lenda, 6)
        koka["Content-Encoding"] = "gzip"
    k = urllib.request.Request(f"{URL}/v2/pipeline", data=lenda,
                               headers=koka, method="POST")
    KOHA["kerkesa"] += 1
    KOHA["bajte"] += len(k.data or b"")
    try:
        with urllib.request.urlopen(k, timeout=180) as p:
            d = json.loads(p.read())
        KOHA["sekonda"] += time.time() - nisi
        for nr, r in enumerate(d.get("results", [])):
            # gabimi mund të vijë si rezultat i tipit "error", ose brenda një
            # përgjigjeje "ok" — kontrollohen të dyja, që asnjë të mos kalojë heshtur
            gab = None
            if r.get("type") == "error":
                gab = r.get("error", {}).get("message")
            elif isinstance(r.get("response"), dict) and r["response"].get("type") == "error":
                gab = r["response"].get("error", {}).get("message")
            if gab:
                cili = urdhrat[nr] if nr < len(urdhrat) else "?"
                return False, f"urdhri {nr + 1} [{cili[:70].replace(chr(10), ' ')}] → {str(gab)[:200]}"
        return True, ""
    except urllib.error.HTTPError as e:
        if koka.get("Content-Encoding") == "gzip" and e.code in (400, 405, 411, 415):
            NGJESH[0] = False
            print("   (serveri s'e pranon ngjeshjen — vazhdoj pa të)", flush=True)
            return pipeline(urdhrat)
        return False, f"HTTP {e.code}: {e.read()[:260].decode('utf-8', 'replace')}"
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[:200]}"


def ndaj(teksti):
    """Ndan SQL-në në urdhra, një nga një — Turso pranon vetëm një për kërkesë.
    Shkon shkronjë për shkronjë: brenda thonjëzave pikëpresja s'është fund
    urdhri, dhe komentet '--' hiqen që të mos ngjiten te urdhri pasues."""
    urdhra, tani = [], []
    i, n, ne_thonjeza = 0, len(teksti), False
    while i < n:
        c = teksti[i]
        if ne_thonjeza:
            tani.append(c)
            if c == "'":
                if i + 1 < n and teksti[i + 1] == "'":
                    tani.append("'"); i += 1       # thonjëz e dyfishtë brenda tekstit
                else:
                    ne_thonjeza = False
        elif c == "'":
            ne_thonjeza = True; tani.append(c)
        elif c == "-" and i + 1 < n and teksti[i + 1] == "-":
            while i < n and teksti[i] != "\n":
                i += 1
            tani.append("\n")
        elif c == ";":
            u = "".join(tani).strip()
            if u:
                urdhra.append(u + ";")
            tani = []
        else:
            tani.append(c)
        i += 1
    u = "".join(tani).strip()
    if u:
        urdhra.append(u)
    return urdhra


def shkri_gjendjen(rreshtat):
    e = {}
    if os.path.exists(GJENDJA):
        with gzip.open(GJENDJA, "rt", encoding="utf-8") as f:
            for rr in f:
                p = rr.rstrip("\n").split("\t")
                if len(p) == 3:
                    e[(p[0], p[1])] = p[2]
    for rr in rreshtat:
        p = rr.rstrip("\n").split("\t")
        if len(p) != 4:
            continue
        shenja, t, oid, g = p
        if shenja == "+":
            e[(t, oid)] = g
        else:
            e.pop((t, oid), None)
    perkoh = GJENDJA + ".tmp"
    with gzip.open(perkoh, "wt", encoding="utf-8", compresslevel=9) as f:
        for (t, oid), g in e.items():
            f.write(f"{t}\t{oid}\t{g}\n")
    os.replace(perkoh, GJENDJA)


def main():
    if not URL or not TOKEN:
        print("TURSO_URL ose TURSO_TOKEN s'janë vendosur — nuk ngarkohet asgjë.")
        print("Vendosi te Settings → Secrets and variables → Actions.")
        return 0

    print("1) skema")
    # Indekset ndahen nga tabelat dhe krijohen NË FUND. Arsyeja: kur skema
    # shton një kolonë, CREATE TABLE IF NOT EXISTS nuk e prek tabelën që
    # ekziston, ndaj një indeks mbi kolonën e re dështon këtu — ndërsa tabela
    # rikrijohet më vonë, te të dhënat. Në fund kolona është aty.
    te_gjitha = ndaj(io.open(os.path.join(RRENJA, "db", "skema.sql"),
                             encoding="utf-8").read())
    indekset = [u for u in te_gjitha if u.upper().lstrip().startswith("CREATE INDEX")
                or u.upper().lstrip().startswith("CREATE UNIQUE INDEX")]
    ok, gab = pipeline([u for u in te_gjitha if u not in indekset])
    if not ok:
        print("   ", gab); return 1

    copat = sorted(f for f in os.listdir(D1) if f.startswith("ndr-") and f.endswith(".sql"))
    print(f"2) të dhënat — {len(copat)} copa")
    ngarkuar = 0
    for c in copat:
        sql = os.path.join(D1, c)
        urdhrat = ndaj(io.open(sql, encoding="utf-8").read())
        mire = True
        gjithsej = (len(urdhrat) + PER_KERKESE - 1) // PER_KERKESE
        for nr_k, i in enumerate(range(0, len(urdhrat), PER_KERKESE), 1):
            ok, gab = pipeline(urdhrat[i:i + PER_KERKESE])
            if nr_k == 1 or nr_k % 10 == 0 or nr_k == gjithsej:
                mes = KOHA["sekonda"] / max(1, KOHA["kerkesa"])
                print(f"   {c}: kërkesa {nr_k}/{gjithsej} · "
                      f"{mes:.1f}s mesatarja · {KOHA['bajte'] // 1024} KB", flush=True)
            if not ok:
                print(f"   ndalova te {c}: {gab}")
                mire = False
                break
        if not mire:
            break
        gj = sql[:-4] + ".gjendje"
        if os.path.exists(gj):
            shkri_gjendjen(io.open(gj, encoding="utf-8").readlines())
        ngarkuar += 1
        if ngarkuar % 5 == 0 or ngarkuar == len(copat):
            print(f"   {ngarkuar}/{len(copat)} copa")
    print(f"   u ngarkuan {ngarkuar} nga {len(copat)}")
    # Indekset krijohen tani, kur tabelat kanë marrë formën e sotme.
    if indekset:
        deshtuan = 0
        for u in indekset:
            ok, gab = pipeline([u])
            if not ok:
                deshtuan += 1
                print(f"   indeksi s'u krijua: {gab[:120]}")
        print(f"3) indekset: {len(indekset) - deshtuan}/{len(indekset)}")
    return 0 if ngarkuar == len(copat) else 1


sys.exit(main())

# Gjendja u hoq me dore me 21.12.2026 qe historia te marre piken e nisjes.
