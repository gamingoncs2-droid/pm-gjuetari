#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backup i plotë i bazës së Turso-s, i provuar me rikthim.

Çfarë ruan: strukturën (CREATE TABLE/INDEX ashtu siç është vërtet te baza) dhe
çdo rresht të çdo tabele. Indeksi i kërkimit (FTS 'kerkimi') nuk ruhet — ai
rindërtohet nga të dhënat, dhe tabelat e tij të brendshme nuk kanë kuptim jashtë.

Pse ka rëndësi: produktet dhe ofertat rilindin nga produktet.json te repo-ja,
por HISTORIA E ÇMIMEVE jo — ajo mblidhet ditë pas dite dhe s'ka burim tjetër.
Humbja e saj s'kthehet kurrë mbrapsht, ndaj backup-i bëhet para çdo migrimi.

Pas shkrimit, skedari ri-ngarkohet në një bazë SQLite bosh dhe numrat
krahasohen me ata të Turso-s. Pa atë provë, backup-i është vetëm një premtim.
"""
import gzip, io, os, sqlite3, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lidhja

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DALJA = os.path.join(RRENJA, "rezerva")
PER_FAQE = 4000           # sa rreshta merren me një pyetje
PER_URDHER = 200          # sa rreshta në një INSERT të dump-it
PA_REZERVE = ("kerkimi",)  # FTS: rindërtohet, nuk ruhet


def tabelat():
    """Emrat dhe struktura e tabelave reale te baza (jo nga skema në disk)."""
    _, r = lidhja.pyet(
        "SELECT name, sql FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY rowid")
    dalje = []
    for emri, sql in r:
        if emri in PA_REZERVE or any(emri.startswith(p + "_") for p in PA_REZERVE):
            continue
        dalje.append((emri, sql))
    return dalje


def indekset():
    _, r = lidhja.pyet(
        "SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL "
        "AND tbl_name NOT LIKE 'kerkimi%' ORDER BY rowid")
    return [x[0] for x in r]


def main():
    if not lidhja.ka_lidhje():
        print("TURSO_URL/TURSO_TOKEN s'janë vendosur — s'ka ç'të ruhet.")
        return 1

    os.makedirs(DALJA, exist_ok=True)
    vula = time.strftime("%Y%m%d-%H%M")
    shtegu = os.path.join(DALJA, f"turso-{vula}.sql.gz")

    tab = tabelat()
    print(f"1) struktura — {len(tab)} tabela")
    numrat_turso = {}
    f = gzip.open(shtegu, "wt", encoding="utf-8", compresslevel=9)
    f.write(f"-- Rezervë e KRAHASO.AL nga Turso, {time.strftime('%d.%m.%Y %H:%M')} UTC\n")
    f.write("PRAGMA foreign_keys = OFF;\n")
    for emri, sql in tab:
        f.write(f"DROP TABLE IF EXISTS {emri};\n{sql.rstrip().rstrip(';')};\n")

    print("2) të dhënat")
    for emri, _ in tab:
        sa = lidhja.numri(f"SELECT COUNT(*) FROM {emri}")
        numrat_turso[emri] = sa
        if not sa:
            print(f"   {emri}: 0")
            continue
        kolonat = None
        shkruar = 0
        for nga in range(0, sa, PER_FAQE):
            k, rreshtat = lidhja.pyet(
                f"SELECT * FROM {emri} LIMIT {PER_FAQE} OFFSET {nga}")
            kolonat = kolonat or k
            for i in range(0, len(rreshtat), PER_URDHER):
                grup = rreshtat[i:i + PER_URDHER]
                vlerat = ",".join(
                    "(" + ",".join(lidhja.cit(v) for v in rr) + ")" for rr in grup)
                f.write(f"INSERT INTO {emri}({','.join(kolonat)}) VALUES{vlerat};\n")
                shkruar += len(grup)
        print(f"   {emri}: {shkruar}")

    for sql in indekset():
        f.write(sql.rstrip().rstrip(";") + ";\n")
    f.close()
    madhesia = os.path.getsize(shtegu)
    print(f"3) u shkrua {os.path.basename(shtegu)} — {madhesia // 1024} KB")

    # 4) PROVA: rikthe gjithçka në një bazë bosh dhe krahaso numrat.
    print("4) prova e rikthimit")
    prove = os.path.join(DALJA, "prove.db")
    if os.path.exists(prove):
        os.remove(prove)
    db = sqlite3.connect(prove)
    with gzip.open(shtegu, "rt", encoding="utf-8") as g:
        db.executescript(g.read())
    gabime = 0
    for emri, sa in numrat_turso.items():
        u = db.execute(f"SELECT COUNT(*) FROM {emri}").fetchone()[0]
        if u != sa:
            print(f"   ✗ {emri}: te rezerva {u}, te Turso {sa}")
            gabime += 1
    db.close()
    os.remove(prove)
    if gabime:
        print(f"   {gabime} tabela nuk përputhen — rezerva NUK është e besueshme")
        return 1
    print(f"   të gjitha {len(numrat_turso)} tabelat përputhen rresht për rresht")

    # mbaj vetëm 10 rezervat e fundit në disk
    tee = sorted(x for x in os.listdir(DALJA) if x.startswith("turso-"))
    for x in tee[:-10]:
        os.remove(os.path.join(DALJA, x))
    print(f"REZERVA_SKEDAR={os.path.basename(shtegu)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
