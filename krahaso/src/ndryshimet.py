#!/usr/bin/env python3
"""Nxjerr VETËM atë që ka ndryshuar nga ngarkimi i fundit.

Pse: Cloudflare D1 falas lejon 100.000 rreshta të shkruar në ditë, dhe që nga
shtatori 2026 pyetjet dështojnë kur e kalon kufirin. Baza jonë ka rreth 113 mijë
rreshta. Po ta ngarkonim të plotë 6 herë në ditë, do ta vrisnim bazën qysh në
orën e parë. Kështu ngarkojmë vetëm çmimet që lëvizën — zakonisht pak mijëra.

Çdo copë SQL shoqërohet me një skedar .gjendje: pasi një copë ngarkohet me
sukses, ajo gjendje shkrihet te gjendja.tsv.gz. Nëse ngarkimi ndërpritet në mes
(mbaroi kuota e ditës), xhirimi tjetër vazhdon nga aty ku mbeti.

Përdorimi:  python3 src/ndryshimet.py krahaso.db gjendja.tsv.gz d1
"""
import sqlite3, hashlib, gzip, io, os, re, sys

BAZA = sys.argv[1] if len(sys.argv) > 1 else "krahaso.db"
GJENDJA = sys.argv[2] if len(sys.argv) > 2 else "gjendja.tsv.gz"
DALJA = sys.argv[3] if len(sys.argv) > 3 else "d1"

# Radha ka rëndësi kur ngarkimi ndahet në ditë: pa treguesin e kërkimit faqja
# duket bosh sado produkte të ketë. Prandaj kërkimi hyn para ofertave.
TABELAT = ["biznesi", "dega", "kategoria", "marka", "produkti", "kodi_i_barabarte",
           "permbledhje",
           # shtresa e identitetit kanonik; prindërit e saj janë më lart
           "identiteti", "lidhja_identitetit", "rishikimi"]
TABELAT_PAS = ["oferta"]
# Orët shkruhen rishtaz në çdo rindërtim. Po t'i numëronim si ndryshim,
# çdo xhirim do të dukej sikur ndryshoi e gjithë baza.
ORET = {"krijuar", "perditesuar", "pare_me"}
# Ora kur u lexua dyqani ndryshon në çdo lexim. Po ta llogarisim brenda gjurmës
# së ofertës, çdo ofertë del "e ndryshuar" sa herë dhe rishkruhen të 190 mijët.
# Ajo orë mbahet te rreshti i dyqanit — 36 rreshta në vend të 190 mijëve.
ORET_E_TABELES = {"oferta": {"lexuar_me"}}
PER_COPE = 2000
# Renditja brenda tabelës ka rëndësi: një kategori e nivelit 2 nuk futet dot
# para prindit të saj. Me ID-të e qëndrueshme radha s'është më sipas krijimit.
RENDI = {"kategoria": "ORDER BY niveli, id"}


def cit(v):
    if v is None: return "NULL"
    if isinstance(v, (int, float)): return str(v)
    # Vlerat NUK preken. Një provë e hershme i hoqi zbrazëtirat e tepërta dhe
    # dy oferta me emra që ndryshonin vetëm nga një hapësirë u bënë një e vetme,
    # duke fshirë rreshta. Numërimi i urdhrave bëhet veçmas, te skedari .numri.
    return "'" + str(v).replace("'", "''") + "'"


def perditeso(kolonat):
    """Përditëson rreshtin pa e fshirë. 'INSERT OR REPLACE' e fshin të vjetrin
    para se të vërë të riun, dhe fshirja e një dyqani merr me vete degët dhe
    ofertat e tij (ON DELETE CASCADE). Derisa rreshtat e dyqaneve nuk preknin
    njeri, kjo rrinte e fjetur; sot ora e leximit i prek çdo herë."""
    return (" ON CONFLICT(id) DO UPDATE SET "
            + ",".join(f"{k}=excluded.{k}" for k in kolonat if k != "id"))


def gjurma(vlerat):
    k = "\x1f".join("" if v is None else str(v) for v in vlerat).encode("utf-8")
    return hashlib.blake2b(k, digest_size=6).hexdigest()


def lexo_gjendjen(shtegu):
    e = {}
    if not os.path.exists(shtegu): return e
    with gzip.open(shtegu, "rt", encoding="utf-8") as f:
        for rr in f:
            p = rr.rstrip("\n").split("\t")
            if len(p) == 3:
                celesi = p[1] if p[1] == "__kolonat__" else int(p[1])
                e.setdefault(p[0], {})[celesi] = p[2]
    return e


SKEMA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "db", "skema.sql")
RENDI_FSHIRJES = ["historia_cmimit", "pershtatshmeria", "kodi_i_barabarte", "oferta",
                  "produkti", "dega", "biznesi", "marka", "kategoria", "permbledhje",
                  "lajmerimi", "raportimi", "importi", "kerkimi"]


def urdhrat_e_tabeles(emri):
    """CREATE-i i një tabele të vetme (plus indekset e saj) nga skema."""
    teksti = io.open(SKEMA, encoding="utf-8").read()
    pa_komente = "\n".join(r for r in teksti.splitlines()
                           if not r.strip().startswith("--"))
    krijo, indekset = None, []
    for urdher in pa_komente.split(";"):
        urdher = urdher.strip()
        if not urdher:
            continue
        m = re.match(r"CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF NOT EXISTS\s+)?(\w+)",
                     urdher, re.I)
        if m and m.group(1) == emri:
            krijo = urdher + ";"
        mi = re.match(r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF NOT EXISTS\s+)?\w+\s+ON\s+(\w+)",
                      urdher, re.I)
        if mi and mi.group(1) == emri:
            indekset.append(urdher + ";")
    return krijo, indekset


def rindertimi():
    """Urdhrat që rikrijojnë tabelat nga e para.

    Përdoret kur s'ka gjendje: atëherë gjithçka ngarkohet sidoqoftë, dhe kjo
    siguron që struktura të jetë ajo e skemës së sotme. ALTER TABLE mbi D1 nuk
    kaloi (kolonat e reja nuk shtoheshin), ndaj rruga e sigurt është rikrijimi.
    """
    teksti = io.open(SKEMA, encoding="utf-8").read()
    # Rendi i fshirjes merret nga vetë skema, së prapthi: fëmijët para prindërve.
    # Kur mbetet qoftë edhe një tabelë që i referohet një tabele të fshirë,
    # SQLite e ndal fshirjen tjetër me "no such table" — prandaj hiqen të gjitha.
    ne_skeme = re.findall(
        r"CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF NOT EXISTS\s+)?(\w+)", teksti, re.I)
    rendi = [t for t in reversed(ne_skeme) if t != "perdoruesi"]
    for t in RENDI_FSHIRJES:          # emra të vjetër që s'janë më në skemë
        if t not in rendi and t != "perdoruesi":
            rendi.append(t)
    u = [("PRAGMA foreign_keys = OFF;", [])]
    u += [(f"DROP TABLE IF EXISTS {t};", []) for t in rendi]
    pa_komente = "\n".join(r for r in teksti.splitlines()
                           if not r.strip().startswith("--"))
    indekset = []
    for urdher in pa_komente.split(";"):
        urdher = urdher.strip()
        if not urdher:
            continue
        # Indekset krijohen NË FUND. Po të ekzistojnë gjatë mbushjes, çdo rresht
        # i futur kontrollon secilin prej tyre, dhe ato kontrolle numërohen si
        # lexime — pikërisht ato që e shpojnë kuotën.
        (indekset if urdher.upper().startswith("CREATE INDEX") else u).append(
            (urdher + ";", []))
    return u, indekset


PER_URDHER = 120    # sa rreshta në një INSERT; D1 e pret urdhrin te 100 KB


def shkarko(t, grumbull):
    kolonat, rreshtat, gjendja = grumbull[t]
    sql = f"INSERT INTO {t}({','.join(kolonat)}) VALUES" + ",".join(rreshtat) + ";"
    grumbull[t] = (kolonat, [], [])
    return (sql, gjendja)


def main():
    db = sqlite3.connect(BAZA)
    db.row_factory = sqlite3.Row
    vjeter = lexo_gjendjen(GJENDJA)
    punet = []                      # (sql, [rreshta gjendjeje])
    grumbull = {}                   # tabela → (kolonat, rreshtat, gjendja)
    prekur, cmimi_ri = set(), {}
    indekset_ne_fund = []
    nga_fillimi = not vjeter
    if nga_fillimi:
        fillimi, indekset_ne_fund = rindertimi()
        punet += fillimi

    for t in TABELAT:
        kolonat = [r[1] for r in db.execute(f"PRAGMA table_info({t})")]
        pa_ore = [i for i, k in enumerate(kolonat) if k not in (ORET | ORET_E_TABELES.get(t, set()))]
        v, tani, ndryshuar = vjeter.get(t, {}), set(), []
        kolonat_tani = [x[1] for x in db.execute(f"PRAGMA table_info({t})")]
        shenja_e_kolonave = ",".join(kolonat_tani)
        te_vjetrat = v.get("__kolonat__")
        skema_ndryshoi = bool(v) and te_vjetrat is not None and te_vjetrat != shenja_e_kolonave
        if skema_ndryshoi:
            kol_vjetra = te_vjetrat.split(",")
            vetem_shtuan = all(k in kolonat_tani for k in kol_vjetra)
            if vetem_shtuan:
                # Rruga e butë: kolonat e reja shtohen te tabela që ekziston.
                # Faqja nuk e ndien fare — rreshtat rrinë në vend.
                tipat = {x[1]: (x[2] or "TEXT") for x in db.execute(f"PRAGMA table_info({t})")}
                for k in kolonat_tani:
                    if k not in kol_vjetra:
                        print(f"  {t}: kolonë e re '{k}' — shtohet pa e prekur tabelën")
                        punet.append((f"ALTER TABLE {t} ADD COLUMN {k} {tipat[k]};", []))
                _, indekset_e_saj = urdhrat_e_tabeles(t)
                indekset_ne_fund += [(x, []) for x in indekset_e_saj]
            else:
                krijo, indekset_e_saj = urdhrat_e_tabeles(t)
                if krijo:
                    print(f"  skema e {t} ndryshoi rrënjësisht — rikrijohet")
                    punet.append(("PRAGMA foreign_keys = OFF;", []))
                    punet.append((f"DROP TABLE IF EXISTS {t};",
                                  [f"-\t{t}\t{oid}\t" for oid in v if oid != "__kolonat__"]))
                    punet.append((krijo, []))
                    punet.append(("PRAGMA foreign_keys = ON;", []))
                    indekset_ne_fund += [(x, []) for x in indekset_e_saj]
                    v = {}
        if v.get("__kolonat__") != shenja_e_kolonave:
            punet.append(("SELECT 1;", [f"+\t{t}\t__kolonat__\t{shenja_e_kolonave}"]))
        for rr in db.execute(f"SELECT * FROM {t} {RENDI.get(t, '')}"):
            vlerat = [rr[k] for k in kolonat]
            oid = rr["id"]
            tani.add(oid)
            g = gjurma([vlerat[i] for i in pa_ore])
            e_vjetra = v.get(oid)
            # Te oferta, pas gjurmës mbahet edhe vetë çmimi, që historia të
            # shkruhet vetëm kur çmimi lëviz — jo kur lëviz stoku. Krahasimi
            # bëhet vetëm mbi gjurmën, ndaj gjendjet e vjetra pa çmim vlejnë.
            if t == "oferta":
                g = g + "|" + ("" if rr["cmimi"] is None else str(rr["cmimi"]))
            if e_vjetra is not None and e_vjetra.split("|")[0] == g.split("|")[0]:
                continue
            rreshti = f"({','.join(cit(x) for x in vlerat)})"
            if nga_fillimi:
                # Tabela sapo u krijua: s'ka ç'të zëvendësohet, ndaj hiqet
                # kontrolli "OR REPLACE" — pikërisht ai kontroll numërohet si
                # lexim. Dhe shumë rreshta shkojnë në një urdhër të vetëm.
                grumbull.setdefault(t, (kolonat, [], []))
                grumbull[t][1].append(rreshti)
                grumbull[t][2].append(f"+\t{t}\t{oid}\t{g}")
                if len(grumbull[t][1]) >= PER_URDHER:
                    punet.append(shkarko(t, grumbull))
            else:
                ndryshuar.append((oid, rreshti, g))
            if t == "produkti":
                prekur.add(oid)
            if t == "oferta" and rr["cmimi"]:
                pjeset = (e_vjetra or "").split("|")
                cm_vjeter = pjeset[1] if len(pjeset) > 1 else None
                if cm_vjeter != str(rr["cmimi"]):
                    cmimi_ri[oid] = (rr["cmimi"], rr["stoku"])
        if nga_fillimi and grumbull.get(t) and grumbull[t][1]:
            punet.append(shkarko(t, grumbull))

        # Një urdhër për rresht është i drejtë kur ndryshojnë pak çmime, dhe i
        # gabuar kur hyn një tabelë e re: shtresa e identitetit dha 118 mijë
        # urdhra dhe ngarkimi zgjati një orë. Kur ndryshon gati e gjithë tabela,
        # rreshtat shkojnë në grupe, si te mbushja e parë.
        if ndryshuar:
            ne_grupe = (not v) or len(ndryshuar) > 0.4 * max(1, len(tani))
            if ne_grupe:
                for i in range(0, len(ndryshuar), PER_URDHER):
                    grup = ndryshuar[i:i + PER_URDHER]
                    punet.append((
                        f"INSERT INTO {t}({','.join(kolonat)}) VALUES"
                        + ",".join(x[1] for x in grup) + perditeso(kolonat) + ";",
                        [f"+\t{t}\t{x[0]}\t{x[2]}" for x in grup]))
            else:
                for oid_x, rreshti_x, g_x in ndryshuar:
                    punet.append((
                        f"INSERT INTO {t}({','.join(kolonat)}) "
                        f"VALUES{rreshti_x}{perditeso(kolonat)};",
                        [f"+\t{t}\t{oid_x}\t{g_x}"]))
        for oid in v.keys() - tani - {"__kolonat__"}:
            punet.append((f"DELETE FROM {t} WHERE id={oid};", [f"-\t{t}\t{oid}\t"]))

    # Treguesi i kërkimit (FTS). Mbahet me gjendje si çdo tabelë tjetër: po u ndërpre
    # ngarkimi në mes, produktet pa tregues rikthehen vetvetiu në xhirimin tjetër.
    # Pa këtë, kërkimi do të mbetej i verbër për ato produkte, pa na e thënë kush.
    vf = vjeter.get("kerkimi", {})
    rreshtat_fts, tani_fts = {}, set()
    for rr in db.execute("""
        SELECT p.id, p.emri, COALESCE(m.emri,'') mm, COALESCE(p.modeli,'') mo,
               COALESCE((SELECT group_concat(kodi,' ') FROM kodi_i_barabarte
                         WHERE produkti_id=p.id),'') kk, COALESCE(k.emri,'') ke
        FROM produkti p LEFT JOIN marka m ON m.id=p.marka_id
                        LEFT JOIN kategoria k ON k.id=p.kategoria_id"""):
        g = gjurma([rr["emri"], rr["mm"], rr["mo"], rr["kk"], rr["ke"]])
        tani_fts.add(rr["id"])
        if vf.get(rr["id"]) != g:
            rreshtat_fts[rr["id"]] = (rr, g)
    # Kur treguesi rishkruhet gati i tëri, rikrijoje nga e para. Kjo e heq edhe
    # formën e vjetër "contentless", që nuk pranon DELETE dhe e ndalte ngarkimin.
    # Rikrijimi shkon brenda vetë SQL-së, pa varësi nga mjete të jashtme.
    rikrijo = len(rreshtat_fts) > 0.5 * max(1, len(tani_fts))
    if rikrijo:
        punet.append(("DROP TABLE IF EXISTS kerkimi;", []))
        punet.append(("""CREATE VIRTUAL TABLE kerkimi USING fts5(
            emri, marka, modeli, kodet, kategoria,
            tokenize='unicode61 remove_diacritics 2');""",
                      [f"-\tkerkimi\t{oid}\t" for oid in vf]))

    if rikrijo and rreshtat_fts:
        gjendja_f = [f"+\tkerkimi\t{pid}\t{rreshtat_fts[pid][1]}"
                     for pid in sorted(rreshtat_fts)]
        punet.append(("""INSERT INTO kerkimi(rowid,emri,marka,modeli,kodet,kategoria)
            SELECT p.id, p.emri, COALESCE(m.emri,''), COALESCE(p.modeli,''),
                   COALESCE((SELECT group_concat(kodi,' ') FROM kodi_i_barabarte
                             WHERE produkti_id=p.id),''), COALESCE(k.emri,'')
            FROM produkti p LEFT JOIN marka m ON m.id=p.marka_id
                            LEFT JOIN kategoria k ON k.id=p.kategoria_id;""",
                      gjendja_f))
    elif rreshtat_fts:
        lista = sorted(rreshtat_fts)
        for i in range(0, len(lista), 400):
            grup = lista[i:i + 400]
            if not rikrijo:
                punet.append((f"DELETE FROM kerkimi WHERE rowid IN ({','.join(str(x) for x in grup)});", []))
            vlerat_f, gjendja_f = [], []
            for pid in grup:
                rr, g = rreshtat_fts[pid]
                vlerat_f.append(f"({pid},{cit(rr['emri'])},{cit(rr['mm'])},"
                                f"{cit(rr['mo'])},{cit(rr['kk'])},{cit(rr['ke'])})")
                gjendja_f.append(f"+\tkerkimi\t{pid}\t{g}")
                if len(vlerat_f) >= PER_URDHER:
                    punet.append(("INSERT INTO kerkimi(rowid,emri,marka,modeli,kodet,kategoria) "
                                  "VALUES" + ",".join(vlerat_f) + ";", gjendja_f))
                    vlerat_f, gjendja_f = [], []
            if vlerat_f:
                punet.append(("INSERT INTO kerkimi(rowid,emri,marka,modeli,kodet,kategoria) "
                              "VALUES" + ",".join(vlerat_f) + ";", gjendja_f))
    if not rikrijo:
        for pid in vf.keys() - tani_fts:
            punet.append((f"DELETE FROM kerkimi WHERE rowid={pid};", [f"-\tkerkimi\t{pid}\t"]))

    for t in TABELAT_PAS:
        kolonat = [r[1] for r in db.execute(f"PRAGMA table_info({t})")]
        pa_ore = [i for i, k in enumerate(kolonat) if k not in (ORET | ORET_E_TABELES.get(t, set()))]
        v, tani, ndryshuar = vjeter.get(t, {}), set(), []
        kolonat_tani = [x[1] for x in db.execute(f"PRAGMA table_info({t})")]
        shenja_e_kolonave = ",".join(kolonat_tani)
        te_vjetrat = v.get("__kolonat__")
        skema_ndryshoi = bool(v) and te_vjetrat is not None and te_vjetrat != shenja_e_kolonave
        if skema_ndryshoi:
            kol_vjetra = te_vjetrat.split(",")
            vetem_shtuan = all(k in kolonat_tani for k in kol_vjetra)
            if vetem_shtuan:
                # Rruga e butë: kolonat e reja shtohen te tabela që ekziston.
                # Faqja nuk e ndien fare — rreshtat rrinë në vend.
                tipat = {x[1]: (x[2] or "TEXT") for x in db.execute(f"PRAGMA table_info({t})")}
                for k in kolonat_tani:
                    if k not in kol_vjetra:
                        print(f"  {t}: kolonë e re '{k}' — shtohet pa e prekur tabelën")
                        punet.append((f"ALTER TABLE {t} ADD COLUMN {k} {tipat[k]};", []))
                _, indekset_e_saj = urdhrat_e_tabeles(t)
                indekset_ne_fund += [(x, []) for x in indekset_e_saj]
            else:
                krijo, indekset_e_saj = urdhrat_e_tabeles(t)
                if krijo:
                    print(f"  skema e {t} ndryshoi rrënjësisht — rikrijohet")
                    punet.append(("PRAGMA foreign_keys = OFF;", []))
                    punet.append((f"DROP TABLE IF EXISTS {t};",
                                  [f"-\t{t}\t{oid}\t" for oid in v if oid != "__kolonat__"]))
                    punet.append((krijo, []))
                    punet.append(("PRAGMA foreign_keys = ON;", []))
                    indekset_ne_fund += [(x, []) for x in indekset_e_saj]
                    v = {}
        if v.get("__kolonat__") != shenja_e_kolonave:
            punet.append(("SELECT 1;", [f"+\t{t}\t__kolonat__\t{shenja_e_kolonave}"]))
        for rr in db.execute(f"SELECT * FROM {t} {RENDI.get(t, '')}"):
            vlerat = [rr[k] for k in kolonat]
            oid = rr["id"]
            tani.add(oid)
            g = gjurma([vlerat[i] for i in pa_ore])
            e_vjetra = v.get(oid)
            # Te oferta, pas gjurmës mbahet edhe vetë çmimi, që historia të
            # shkruhet vetëm kur çmimi lëviz — jo kur lëviz stoku. Krahasimi
            # bëhet vetëm mbi gjurmën, ndaj gjendjet e vjetra pa çmim vlejnë.
            if t == "oferta":
                g = g + "|" + ("" if rr["cmimi"] is None else str(rr["cmimi"]))
            if e_vjetra is not None and e_vjetra.split("|")[0] == g.split("|")[0]:
                continue
            rreshti = f"({','.join(cit(x) for x in vlerat)})"
            if nga_fillimi:
                # Tabela sapo u krijua: s'ka ç'të zëvendësohet, ndaj hiqet
                # kontrolli "OR REPLACE" — pikërisht ai kontroll numërohet si
                # lexim. Dhe shumë rreshta shkojnë në një urdhër të vetëm.
                grumbull.setdefault(t, (kolonat, [], []))
                grumbull[t][1].append(rreshti)
                grumbull[t][2].append(f"+\t{t}\t{oid}\t{g}")
                if len(grumbull[t][1]) >= PER_URDHER:
                    punet.append(shkarko(t, grumbull))
            else:
                ndryshuar.append((oid, rreshti, g))
            if t == "produkti":
                prekur.add(oid)
            if t == "oferta" and rr["cmimi"]:
                pjeset = (e_vjetra or "").split("|")
                cm_vjeter = pjeset[1] if len(pjeset) > 1 else None
                if cm_vjeter != str(rr["cmimi"]):
                    cmimi_ri[oid] = (rr["cmimi"], rr["stoku"])
        if nga_fillimi and grumbull.get(t) and grumbull[t][1]:
            punet.append(shkarko(t, grumbull))

        # Një urdhër për rresht është i drejtë kur ndryshojnë pak çmime, dhe i
        # gabuar kur hyn një tabelë e re: shtresa e identitetit dha 118 mijë
        # urdhra dhe ngarkimi zgjati një orë. Kur ndryshon gati e gjithë tabela,
        # rreshtat shkojnë në grupe, si te mbushja e parë.
        if ndryshuar:
            ne_grupe = (not v) or len(ndryshuar) > 0.4 * max(1, len(tani))
            if ne_grupe:
                for i in range(0, len(ndryshuar), PER_URDHER):
                    grup = ndryshuar[i:i + PER_URDHER]
                    punet.append((
                        f"INSERT INTO {t}({','.join(kolonat)}) VALUES"
                        + ",".join(x[1] for x in grup) + perditeso(kolonat) + ";",
                        [f"+\t{t}\t{x[0]}\t{x[2]}" for x in grup]))
            else:
                for oid_x, rreshti_x, g_x in ndryshuar:
                    punet.append((
                        f"INSERT INTO {t}({','.join(kolonat)}) "
                        f"VALUES{rreshti_x}{perditeso(kolonat)};",
                        [f"+\t{t}\t{oid_x}\t{g_x}"]))
        for oid in v.keys() - tani - {"__kolonat__"}:
            punet.append((f"DELETE FROM {t} WHERE id={oid};", [f"-\t{t}\t{oid}\t"]))

    # Historia ngarkohet gjithmonë, edhe te mbushja e parë: ato 63 mijë pika
    # janë pika e nisjes, dhe pa to grafiku do të priste edhe një ditë tjetër
    # për të pasur dy lexime. Te D1 kjo e shponte kuotën e shkrimeve; te Turso
    # (10 milionë rreshta në muaj) s'ka rëndësi.
    if nga_fillimi:
        punet.append(("INSERT INTO historia_cmimit(oferta_id,cmimi,stoku) "
                      "SELECT id, cmimi, stoku FROM oferta WHERE cmimi IS NOT NULL;", []))
    else:
        rreshtat_h = [f"({oid},{cm},{cit(stoku)})"
                      for oid, (cm, stoku) in cmimi_ri.items()]
        for i in range(0, len(rreshtat_h), PER_URDHER):
            punet.append(("INSERT INTO historia_cmimit(oferta_id,cmimi,stoku) VALUES"
                          + ",".join(rreshtat_h[i:i + PER_URDHER]) + ";", []))

    punet += indekset_ne_fund

    os.makedirs(DALJA, exist_ok=True)
    for f in os.listdir(DALJA):
        if f.startswith("ndr-"):
            os.remove(os.path.join(DALJA, f))
    cope = 0
    for i in range(0, len(punet), PER_COPE):
        cope += 1
        grup = punet[i:i + PER_COPE]
        io.open(f"{DALJA}/ndr-{cope:04d}.sql", "w", encoding="utf-8").write(
            "\n".join(s for s, _ in grup) + "\n")
        io.open(f"{DALJA}/ndr-{cope:04d}.gjendje", "w", encoding="utf-8").write(
            "".join(x + "\n" for _, gj in grup for x in gj))
        io.open(f"{DALJA}/ndr-{cope:04d}.numri", "w", encoding="utf-8").write(str(len(grup)))

    print(f"urdhra:{len(punet)} copa:{cope} cmime-te-levizura:{len(cmimi_ri)}")
    db.close()


main()
