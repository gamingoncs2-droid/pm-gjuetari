#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mbledh postimet e dyqaneve nga rrjetet sociale dhe i ruan te baza.

Punon vetëm me llogari që kanë dhënë lejen vetë (shih src/rrjetet/baza.py).
Për çdo profil shkruan te tabela 'profili', për çdo postim te 'postimi', dhe
gjurmën e figurës te 'gjurma_fotos' — që të dihet kur e njëjta foto del te disa
dyqane njëherësh (rishitësit e të njëjtit mall).

Çdo postim ruan adresën, datën dhe rrjetin. Çmimi ruhet me burimin e tij
(tekst / koment / foto) dhe me sigurinë, që faqja të mos e tregojë kurrë një
çmim komenti sikur të ishte çmim zyrtar.

Përdorimi:
    python3 -I src/postimet.py krahaso.db profilet.json
ku profilet.json është: [{"rrjeti":"instagram","llogaria":"pcstore.al","biznesi":"PC Store"}, …]
Pa token për një rrjet, ai rrjet kapërcehet dhe shkruhet te raporti pse.
"""
import hashlib, io, json, os, sqlite3, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rrjetet import konektoret, PaAkses                       # noqa: E402
from rrjetet import cmimi as lexuesi_i_cmimit                 # noqa: E402

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def nr(*pjese):
    k = "\x1f".join("" if x is None else str(x) for x in pjese).encode("utf-8")
    return int.from_bytes(hashlib.blake2b(k, digest_size=6).digest(), "big")


def gjurma_e_fotos(adresa):
    """Shenjë e figurës nga adresa e saj. Kur vjen vetë figura, këtu hyn
    gjurma perceptive (dHash) — adresa ndryshon, figura jo."""
    if not adresa:
        return None
    baza = adresa.split("?")[0].rsplit("/", 1)[-1]
    return hashlib.blake2b(baza.encode("utf-8"), digest_size=8).hexdigest()


def biznesi_id(db, emri):
    r = db.execute("SELECT id FROM biznesi WHERE emri = ? COLLATE NOCASE",
                   (emri,)).fetchone()
    return r[0] if r else None


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    shtegu, profilet_e_kerkuara = sys.argv[1], json.load(
        io.open(sys.argv[2], encoding="utf-8"))

    db = sqlite3.connect(shtegu)
    db.executescript(io.open(os.path.join(RRENJA, "db", "skema.sql"),
                             encoding="utf-8").read())
    para = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("produkti", "oferta", "historia_cmimit")}

    njohurit = konektoret()
    raporti = []
    sa_profile = sa_postime = 0

    for kerkesa in profilet_e_kerkuara:
        rrjeti = kerkesa.get("rrjeti")
        llogaria = kerkesa.get("llogaria")
        klasa = njohurit.get(rrjeti)
        if not klasa:
            raporti.append((rrjeti, llogaria, "rrjet i panjohur", 0))
            continue
        k = klasa()
        if not k.ka_akses():
            raporti.append((rrjeti, llogaria, f"pa token ({k.ndryshorja_e_tokenit})", 0))
            continue
        try:
            prof = k.profili(llogaria)
        except PaAkses as e:
            raporti.append((rrjeti, llogaria, f"pa akses: {e}", 0))
            continue
        except Exception as e:
            raporti.append((rrjeti, llogaria, f"gabim: {type(e).__name__}", 0))
            continue

        bid = biznesi_id(db, kerkesa.get("biznesi") or "")
        pid = nr("profil", rrjeti, prof.get("id") or llogaria)
        db.execute(
            "INSERT OR REPLACE INTO profili(id,biznesi_id,rrjeti,emri,adresa,"
            "ndjekes,i_verifikuar) VALUES(?,?,?,?,?,?,?)",
            (pid, bid, rrjeti, prof.get("emri") or llogaria,
             prof.get("faqja"), prof.get("ndjekes"), 0))
        sa_profile += 1

        try:
            postimet = k.postimet(prof.get("id") or llogaria, kufiri=50)
        except PaAkses as e:
            raporti.append((rrjeti, llogaria, f"profili po, postimet jo: {e}", 0))
            continue

        sa = 0
        for p in postimet:
            komentet = []
            try:
                komentet = k.komentet(p["kodi"])
            except PaAkses:
                pass                     # komentet s'janë të hapura — s'është gabim
            except Exception:
                pass
            ck = lexuesi_i_cmimit.lexo(p, komentet,
                                       emri_i_dyqanit=prof.get("titulli"))
            poid = nr("postim", pid, p["kodi"])
            db.execute(
                "INSERT OR REPLACE INTO postimi(id,profili_id,kodi,lloji,teksti,"
                "foto,adresa,botuar_me,pelqime,komente,cmimi,nga_ku,siguria) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (poid, pid, p["kodi"], p["lloji"], p["teksti"], p["foto"],
                 p["adresa"], p["botuar_me"], p["pelqime"], p["komente"],
                 ck["cmimi"], ck["nga_ku"], ck["siguria"]))
            gj = gjurma_e_fotos(p["foto"])
            if gj:
                db.execute("INSERT OR REPLACE INTO gjurma_fotos(id,gjurma,postimi_id) "
                           "VALUES(?,?,?)", (nr("gjurme", gj, poid), gj, poid))
            sa += 1
        sa_postime += sa
        raporti.append((rrjeti, llogaria, "në rregull", sa))

    pas = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
           for t in ("produkti", "oferta", "historia_cmimit")}
    if para != pas:
        db.rollback(); db.close()
        raise SystemExit(f"NDALOVA: të dhënat e produkteve u prekën {para} → {pas}")
    db.commit()
    db.close()

    rr = [f"# Postimet e rrjeteve — {time.strftime('%d.%m.%Y %H:%M')} UTC", "",
          f"Profile: {sa_profile} · postime: {sa_postime}", "",
          "| rrjeti | llogaria | gjendja | postime |", "|---|---|---|---:|"]
    for x in raporti:
        rr.append(f"| {x[0]} | {x[1]} | {x[2]} | {x[3]} |")
    rr += ["", "> Ku shkruhet 'pa token', rrjeti nuk na lejon asgjë derisa vetë "
           "dyqani ta lidhë llogarinë. Asnjë postim nuk merret pa atë leje."]
    os.makedirs(os.path.join(RRENJA, "raporte"), exist_ok=True)
    io.open(os.path.join(RRENJA, "raporte", "postimet.md"), "w",
            encoding="utf-8").write("\n".join(rr) + "\n")
    print("\n".join(rr[2:3] + [f"  {x[0]}/{x[1]}: {x[2]} ({x[3]})" for x in raporti]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
