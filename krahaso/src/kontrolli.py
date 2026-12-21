#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kontroll i integritetit të bazës te Turso — pas rikrijimit të tabelave.

Nuk ndryshon asgjë. Lexon, krahason dhe shkruan raportin te
krahaso/raporte/kontrolli.md, që të mbetet gjurmë e çdo kontrolli.

Çfarë kontrollon:
  1. tabelat dhe numrat e rreshtave;
  2. provat e vetë SQLite-it (integrity_check, foreign_key_check);
  3. çdo çelës i huaj një nga një — rreshta fëmijë pa prind;
  4. indekset e skemës që mungojnë te baza;
  5. dublikatat: produkte me të njëjtin barkod, emër, model; oferta të dyfishta;
  6. historia e çmimeve — sa pika, sa oferta, nga kur deri kur, jetimet;
  7. çmimet e parallogaritura te produkti ndaj ofertave reale.
"""
import io, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lidhja

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKEMA = os.path.join(RRENJA, "db", "skema.sql")
RAPORTI = os.path.join(RRENJA, "raporte", "kontrolli.md")

# fëmija → (kolona, prindi, kolona e prindit)
CELESAT = [
    ("dega", "biznesi_id", "biznesi", "id"),
    ("produkti", "marka_id", "marka", "id"),
    ("produkti", "kategoria_id", "kategoria", "id"),
    ("kodi_i_barabarte", "produkti_id", "produkti", "id"),
    ("pershtatshmeria", "produkti_id", "produkti", "id"),
    ("oferta", "produkti_id", "produkti", "id"),
    ("oferta", "biznesi_id", "biznesi", "id"),
    ("oferta", "dega_id", "dega", "id"),
    ("historia_cmimit", "oferta_id", "oferta", "id"),
    ("lajmerimi", "perdoruesi_id", "perdoruesi", "id"),
    ("raportimi", "oferta_id", "oferta", "id"),
    ("profili", "biznesi_id", "biznesi", "id"),
    ("postimi", "profili_id", "profili", "id"),
    ("postimi", "produkti_id", "produkti", "id"),
    ("gjurma_fotos", "postimi_id", "postimi", "id"),
]

rreshtat_e_raportit = []


def num(n):
    """Numri me pika për mijëshet — pa prekur presjet e tekstit."""
    return format(n, ",")


def shkruaj(rr=""):
    print(rr)
    rreshtat_e_raportit.append(rr)


def ka(emri, te_gjitha):
    return emri in te_gjitha


def main():
    if not lidhja.ka_lidhje():
        print("TURSO_URL/TURSO_TOKEN s'janë vendosur — s'ka ç'të kontrollohet.")
        return 1

    probleme = 0
    shkruaj(f"# Kontroll i bazës — {time.strftime('%d.%m.%Y %H:%M')} UTC")
    shkruaj()

    # ---- 1. tabelat dhe rreshtat -------------------------------------------
    _, r = lidhja.pyet("SELECT name FROM sqlite_master WHERE type='table' "
                       "AND name NOT LIKE 'sqlite_%' ORDER BY name")
    tab = [x[0] for x in r]
    reale = [t for t in tab if not t.startswith("kerkimi_")]
    shkruaj(f"## 1. Tabelat — {len(reale)} (plus {len(tab) - len(reale)} të brendshme të FTS-së)")
    shkruaj()
    shkruaj("| tabela | rreshta |")
    shkruaj("|---|---:|")
    numrat = {}
    for t in reale:
        numrat[t] = lidhja.numri(f"SELECT COUNT(*) FROM {t}")
        shkruaj(f"| {t} | {num(numrat[t])} |")
    shkruaj()

    bosh = [t for t in ("biznesi", "produkti", "oferta") if not numrat.get(t)]
    if bosh:
        shkruaj(f"**PROBLEM:** tabela bosh që s'duhej të ishte: {', '.join(bosh)}")
        probleme += 1
        shkruaj()

    # ---- 2. provat e vetë SQLite-it ----------------------------------------
    shkruaj("## 2. Provat e SQLite-it")
    shkruaj()
    for p, emri in (("PRAGMA integrity_check", "integrity_check"),
                    ("PRAGMA foreign_key_check", "foreign_key_check")):
        try:
            _, rr = lidhja.pyet(p)
            if not rr or (len(rr) == 1 and str(rr[0][0]).lower() == "ok"):
                shkruaj(f"- `{emri}`: në rregull")
            else:
                shkruaj(f"- `{emri}`: **{len(rr)} shenjime** — {str(rr[:3])[:200]}")
                probleme += 1
        except lidhja.Gabim as e:
            shkruaj(f"- `{emri}`: s'u krye ({str(e)[:90]}) — kontrollohet me dorë te pika 3")
    shkruaj()

    # ---- 3. çelësat e huaj, një nga një ------------------------------------
    shkruaj("## 3. Çelësat e huaj")
    shkruaj()
    gjetur = 0
    for femija, kol, prindi, kolp in CELESAT:
        if not ka(femija, reale) or not ka(prindi, reale):
            continue
        sa = lidhja.numri(
            f"SELECT COUNT(*) FROM {femija} f LEFT JOIN {prindi} p "
            f"ON p.{kolp} = f.{kol} WHERE f.{kol} IS NOT NULL AND p.{kolp} IS NULL")
        if sa:
            shkruaj(f"- **{femija}.{kol} → {prindi}.{kolp}: {sa} rreshta pa prind**")
            gjetur += 1
            probleme += 1
    if not gjetur:
        shkruaj(f"- të {len(CELESAT)} lidhjet janë të plota, asnjë rresht jetim")
    shkruaj()

    # ---- 4. indekset -------------------------------------------------------
    shkruaj("## 4. Indekset")
    shkruaj()
    teksti = io.open(SKEMA, encoding="utf-8").read()
    duhen = set(re.findall(
        r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF NOT EXISTS\s+)?(\w+)", teksti, re.I))
    _, r = lidhja.pyet("SELECT name FROM sqlite_master WHERE type='index'")
    ka_tani = {x[0] for x in r}
    mungojne = sorted(duhen - ka_tani)
    if mungojne:
        shkruaj(f"- **mungojnë {len(mungojne)} nga {len(duhen)}:** {', '.join(mungojne)}")
        probleme += 1
    else:
        shkruaj(f"- të {len(duhen)} indekset e skemës janë te baza")
    shkruaj()

    # ---- 5. dublikatat -----------------------------------------------------
    shkruaj("## 5. Dublikatat")
    shkruaj()
    provat = [
        ("produkte me të njëjtin slug",
         "SELECT COUNT(*) FROM (SELECT slug FROM produkti GROUP BY slug HAVING COUNT(*)>1)"),
        ("produkte me të njëjtin barkod",
         "SELECT COUNT(*) FROM (SELECT barkodi FROM produkti WHERE barkodi IS NOT NULL "
         "AND barkodi<>'' GROUP BY barkodi HAVING COUNT(*)>1)"),
        ("produkte me emër fiks të njëjtë",
         "SELECT COUNT(*) FROM (SELECT lower(emri) e FROM produkti GROUP BY e HAVING COUNT(*)>1)"),
        ("oferta të dyfishta (i njëjti biznes, i njëjti link)",
         "SELECT COUNT(*) FROM (SELECT biznesi_id, linku FROM oferta WHERE linku IS NOT NULL "
         "AND linku<>'' GROUP BY biznesi_id, linku HAVING COUNT(*)>1)"),
        ("i njëjti produkt dy herë te i njëjti dyqan",
         "SELECT COUNT(*) FROM (SELECT produkti_id, dega_id FROM oferta "
         "GROUP BY produkti_id, dega_id HAVING COUNT(*)>1)"),
    ]
    for emri, sql in provat:
        try:
            sa = lidhja.numri(sql)
        except lidhja.Gabim as e:
            shkruaj(f"- {emri}: s'u lexua ({str(e)[:70]})")
            continue
        shkruaj(f"- {emri}: **{num(sa)}**" if sa else f"- {emri}: 0")
    shkruaj()
    shkruaj("> Dublikata këtu do të thotë rreshta identikë te e njëjta tabelë. "
            "I njëjti produkt me emra të ndryshëm nëpër dyqane nuk kapet kështu — "
            "atë e bën grupimi (identiteti kanonik).")
    shkruaj()

    # ---- 6. historia -------------------------------------------------------
    shkruaj("## 6. Historia e çmimeve")
    shkruaj()
    if numrat.get("historia_cmimit"):
        k, r = lidhja.pyet(
            "SELECT COUNT(*), COUNT(DISTINCT oferta_id), MIN(data), MAX(data) "
            "FROM historia_cmimit")
        sa, oferta_t, nga, deri = r[0]
        shkruaj(f"- {num(sa)} pika për {num(oferta_t)} oferta")
        shkruaj(f"- nga {nga} deri {deri}")
        jetime = lidhja.numri(
            "SELECT COUNT(*) FROM historia_cmimit h LEFT JOIN oferta o ON o.id=h.oferta_id "
            "WHERE o.id IS NULL")
        shkruaj(f"- pika pa ofertë prapa: {jetime}")
        if jetime:
            probleme += 1
        me_shume = lidhja.numri(
            "SELECT COUNT(*) FROM (SELECT oferta_id FROM historia_cmimit "
            "GROUP BY oferta_id HAVING COUNT(*)>1)")
        shkruaj(f"- oferta me 2+ pika (ku grafiku vizatohet): {num(me_shume)}")
    else:
        shkruaj("- **bosh** — grafiku s'ka ç'të tregojë")
        probleme += 1
    shkruaj()

    # ---- 7. çmimet e parallogaritura ---------------------------------------
    shkruaj("## 7. Çmimet te produkti ndaj ofertave")
    shkruaj()
    pa_cmim = lidhja.numri(
        "SELECT COUNT(*) FROM produkti p WHERE p.cmimi_min IS NULL "
        "AND EXISTS(SELECT 1 FROM oferta o WHERE o.produkti_id=p.id AND o.cmimi IS NOT NULL)")
    prapthi = lidhja.numri(
        "SELECT COUNT(*) FROM produkti WHERE cmimi_min IS NOT NULL "
        "AND cmimi_max IS NOT NULL AND cmimi_min > cmimi_max")
    shkruaj(f"- produkte me ofertë me çmim por pa `cmimi_min`: {num(pa_cmim)}")
    shkruaj(f"- produkte ku minimumi del më i madh se maksimumi: {prapthi}")
    if pa_cmim or prapthi:
        probleme += 1
    me_cmim = lidhja.numri("SELECT COUNT(*) FROM produkti WHERE cmimi_min IS NOT NULL")
    shkruaj(f"- produkte që dalin te faqja (kanë çmim): {num(me_cmim)}")
    shkruaj()

    shkruaj("---")
    shkruaj(f"**Përfundimi: {probleme} probleme.**" if probleme
            else "**Përfundimi: asnjë problem.**")

    os.makedirs(os.path.dirname(RAPORTI), exist_ok=True)
    io.open(RAPORTI, "w", encoding="utf-8").write("\n".join(rreshtat_e_raportit) + "\n")
    print(f"\nraporti: {RAPORTI}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
