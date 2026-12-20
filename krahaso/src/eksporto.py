#!/usr/bin/env python3
"""Nxjerr bazën në copa SQL të gatshme për Cloudflare D1 (wrangler d1 execute --file)."""
import sqlite3, os, sys, io

BAZA = sys.argv[1] if len(sys.argv) > 1 else "krahaso.db"
DALJA = sys.argv[2] if len(sys.argv) > 2 else "d1"
PER_COPE = 3000           # urdhra për skedar — sa duron wrangler-i në telefon

def cit(v):
    if v is None: return "NULL"
    if isinstance(v, (int, float)): return str(v)
    return "'" + str(v).replace("'", "''") + "'"

def main():
    os.makedirs(DALJA, exist_ok=True)
    for f in os.listdir(DALJA):
        if f.endswith(".sql"): os.remove(os.path.join(DALJA, f))
    db = sqlite3.connect(BAZA); db.row_factory = sqlite3.Row

    # 1) skema
    skema = io.open("db/skema.sql", encoding="utf-8").read()
    io.open(f"{DALJA}/00-skema.sql", "w", encoding="utf-8").write(skema)

    # 2) vetëm bërthama me çmim — që të hyjë brenda kufirit falas të një dite.
    #    Historia e çmimeve nis të mbushet vetë nga leximi i radhës.
    me_cmim = "(SELECT DISTINCT produkti_id FROM oferta WHERE cmimi > 0)"
    tabelat = [
        ("biznesi",          "SELECT * FROM biznesi"),
        ("dega",             "SELECT * FROM dega"),
        ("kategoria",        "SELECT * FROM kategoria"),
        ("marka",            "SELECT * FROM marka"),
        ("produkti",        f"SELECT * FROM produkti WHERE id IN {me_cmim}"),
        ("kodi_i_barabarte",f"SELECT * FROM kodi_i_barabarte WHERE produkti_id IN {me_cmim}"),
        ("pershtatshmeria", f"SELECT * FROM pershtatshmeria WHERE produkti_id IN {me_cmim}"),
        ("oferta",           "SELECT * FROM oferta WHERE cmimi > 0"),
    ]
    urdhra, gjithsej = [], 0
    for emri, sql in tabelat:
        rr = db.execute(sql).fetchall()
        if not rr: continue
        kol = rr[0].keys()
        kol_s = ",".join(kol)
        for r in rr:
            urdhra.append(f"INSERT OR REPLACE INTO {emri}({kol_s}) VALUES({','.join(cit(r[k]) for k in kol)});")
        gjithsej += len(rr)
        print(f"   {emri:<18} {len(rr):>7}")

    # 3) kërkimi ndërtohet në fund, me një urdhër të vetëm
    urdhra.append("DELETE FROM kerkimi;")
    urdhra.append("""INSERT INTO kerkimi(rowid,emri,marka,modeli,kodet,kategoria)
 SELECT p.id,p.emri,COALESCE(m.emri,''),COALESCE(p.modeli,''),
 COALESCE((SELECT group_concat(kodi,' ') FROM kodi_i_barabarte WHERE produkti_id=p.id),''),
 COALESCE(k.emri,'') FROM produkti p LEFT JOIN marka m ON m.id=p.marka_id
 LEFT JOIN kategoria k ON k.id=p.kategoria_id;""")

    n = 0
    for i in range(0, len(urdhra), PER_COPE):
        n += 1
        io.open(f"{DALJA}/{n:02d}-te-dhenat.sql", "w", encoding="utf-8").write("\n".join(urdhra[i:i+PER_COPE]) + "\n")
    madhesia = sum(os.path.getsize(os.path.join(DALJA, f)) for f in os.listdir(DALJA))
    print(f"\nrreshta: {gjithsej} | copa: {n+1} | madhësia: {madhesia/1048576:.1f} MB")

main()
