#!/usr/bin/env python3
"""Ngarkon KRAHASO.AL te Cloudflare: baza D1 + Worker-i. Xhiron në GitHub, jo në PC.

Çfarë bën me radhë:
  1. gjen bazën D1 me emrin 'krahaso'; po s'e pati, e krijon
  2. ia vë ID-në te wrangler.toml
  3. zbaton skemën (CREATE TABLE IF NOT EXISTS — e padëmshme po të jetë e zbatuar)
  4. ngarkon copat e ndryshimeve, por vetëm sa lejon kuota e ditës
  5. vendos Worker-in

Kuota: D1 falas lejon 100.000 rreshta të shkruar në ditë për gjithë llogarinë.
Mbajmë 85.000 si tavan, që të mbetet vend edhe për njoftimet e çmimeve.
Çfarë s'hyn sot, vazhdon vetvetiu në xhirimin e radhës.
"""
import json, os, subprocess, time, sys, io, gzip, datetime, shutil

RRENJA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMRI_BAZES = os.environ.get("D1_EMRI", "krahaso")
KUOTA = int(os.environ.get("D1_KUOTA", "85000"))
D1 = os.path.join(RRENJA, "d1")
GJENDJA = os.path.join(RRENJA, "gjendja.tsv.gz")
SKEDARI_KUOTES = os.path.join(RRENJA, "kuota.json")
WRANGLER = ["npx", "--yes", "wrangler@4"]


def mjedisi():
    """Heq hapësirat e mbetura nga ngjitja e çelësit. Një rresht i ri i mbetur
    brenda vlerës e bën wrangler-in ta refuzojë me 'invalid header value'."""
    e = dict(os.environ)
    for k in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"):
        v = e.get(k)
        if not v:
            continue
        v = "".join(v.split())          # heq çdo zbrazëti, edhe në mes
        v = v.strip('"').strip("'")
        if "Bearer" in v:               # po u ngjit me gjithë "Authorization: Bearer"
            v = v.split("Bearer")[-1]
        e[k] = v.strip('"').strip("'")
    return e


def ekzekuto(args, ku=RRENJA, kap=True):
    p = subprocess.run(args, cwd=ku, capture_output=kap, text=True, env=mjedisi())
    return p


def wrangler(*args, ku=RRENJA, kap=True):
    return ekzekuto(WRANGLER + list(args), ku, kap)


def gjej_ose_krijo():
    p = wrangler("d1", "list", "--json")
    lista = []
    if p.returncode == 0:
        try:
            lista = json.loads(p.stdout[p.stdout.index("["):p.stdout.rindex("]") + 1])
        except (ValueError, json.JSONDecodeError):
            lista = []
    for b in lista:
        if b.get("name") == EMRI_BAZES:
            return b.get("uuid") or b.get("database_id")
    print(f"   baza '{EMRI_BAZES}' s'u gjet — po e krijoj")
    k = wrangler("d1", "create", EMRI_BAZES)
    if k.returncode != 0:
        print(k.stdout, k.stderr); return None
    p = wrangler("d1", "list", "--json")
    try:
        lista = json.loads(p.stdout[p.stdout.index("["):p.stdout.rindex("]") + 1])
    except (ValueError, json.JSONDecodeError):
        return None
    for b in lista:
        if b.get("name") == EMRI_BAZES:
            return b.get("uuid") or b.get("database_id")
    return None


def vendos_iden(ident):
    f = os.path.join(RRENJA, "worker", "wrangler.toml")
    t = io.open(f, encoding="utf-8").read()
    rresht = f'database_id = "{ident}"'
    if rresht in t:
        return
    import re
    t = re.sub(r'database_id\s*=\s*"[^"]*"', rresht, t, count=1)
    io.open(f, "w", encoding="utf-8").write(t)


def lexo_kuoten():
    sot = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    try:
        d = json.load(io.open(SKEDARI_KUOTES, encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    if d.get("dita") != sot:
        d = {"dita": sot, "shkruar": 0}
    return d


def ruaj_kuoten(d):
    json.dump(d, io.open(SKEDARI_KUOTES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def shkri_gjendjen(rreshtat):
    """Shkrin gjendjen e copave të ngarkuara te gjendja.tsv.gz."""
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
    if not os.environ.get("CLOUDFLARE_API_TOKEN"):
        print("CLOUDFLARE_API_TOKEN s'është vendosur — nuk ngarkohet asgjë.")
        print("Vendose te Settings → Secrets and variables → Actions.")
        return 0
    if not shutil.which("npx"):
        print("npx s'u gjet."); return 1

    print("1) baza D1")
    ident = gjej_ose_krijo()
    if not ident:
        print("   s'u gjet dot ID-ja e bazës."); return 1
    print(f"   {EMRI_BAZES} = {ident}")
    vendos_iden(ident)

    # Worker-i vendoset I PARI. Më parë vinte pas të dhënave, dhe kur kuota e
    # D1-së bllokonte ngarkimin, bllokohej edhe një ndreqje kodi që s'ka asnjë
    # lidhje me të dhënat — faqja mbetej me kodin e vjetër pa e ditur kush.
    # Worker-i lexon nga Turso; sekretet i vendosim këtu, pa i shkruar askund
    for emri_s in ("TURSO_URL", "TURSO_TOKEN"):
        vlera = (os.environ.get(emri_s) or "").strip()
        if vlera:
            q = subprocess.run(WRANGLER + ["secret", "put", emri_s],
                               cwd=os.path.join(RRENJA, "worker"),
                               input=vlera, text=True, capture_output=True, env=mjedisi())
            print(f"   sekreti {emri_s}: {'u vendos' if q.returncode == 0 else 'dështoi'}")

    print("2) Worker-i")
    p = wrangler("deploy", ku=os.path.join(RRENJA, "worker"))
    print((p.stdout + p.stderr)[-900:])
    if p.returncode != 0:
        print("   Worker-i nuk u vendos.")
        return 1

    # Shtesat e kolonave duhen PARA skemës: skema krijon indekse mbi to.
    mig = os.path.join(RRENJA, "db", "migrime.sql")
    if os.path.exists(mig):
        for rresht in io.open(mig, encoding="utf-8"):
            rresht = rresht.strip()
            if not rresht or rresht.startswith("--"):
                continue
            # "duplicate column" do të thotë "është bërë më parë" — vazhdo.
            # Çdo dështim tjetër duhet parë, jo gëlltitur në heshtje.
            for prova in (1, 2):
                q = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y", "--command", rresht)
                dalja = (q.stdout or "") + (q.stderr or "")
                if q.returncode == 0:
                    print(f"   {rresht[:52]} → u shtua")
                    break
                if "duplicate column" in dalja.lower():
                    break
                if prova == 2:
                    print(f"   {rresht[:52]} → DËSHTOI: {dalja.strip()[-160:]}")
                else:
                    time.sleep(4)

    # Kur të dhënat rrinë te Turso, D1-ja nuk lexohet më nga faqja: mbetet
    # vetëm si kopje e ftohtë. Hapat e saj kapërcehen, se një kolonë e re te
    # skema e ndalte gjithë vendosjen pa asnjë dobi.
    if os.environ.get("TURSO_URL"):
        print("3) skema te D1 — kapërcehet (baza e gjallë është Turso)")
        return 0

    print("3) skema")
    p = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y",
                 "--file", os.path.join(RRENJA, "db", "skema.sql"))
    if p.returncode != 0:
        print(p.stdout[-1500:], p.stderr[-1500:]); return 1

    # Vetë-ndreqje: nëse tabela e kërkimit është e vjetra "contentless", fshirja
    # e rreshtave është e pamundur dhe ngarkimi ndalet. S'mbështetemi te një
    # skedar shenjë — e pyesim vetë bazën se si është bërë.
    p = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y", "--json",
                 "--command", "SELECT sql FROM sqlite_master WHERE name='kerkimi'")
    if p.returncode == 0 and "content=" in (p.stdout or ""):
        print("3c) treguesi i kërkimit është i formës së vjetër — po e rikrijoj")
        q = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y",
                     "--command", "DROP TABLE IF EXISTS kerkimi")
        if q.returncode != 0:
            print((q.stdout + q.stderr)[-700:]); return 1
        q = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y",
                     "--file", os.path.join(RRENJA, "db", "skema.sql"))
        if q.returncode != 0:
            print((q.stdout + q.stderr)[-700:]); return 1
        print("   u rikrijua; treguesi do rimbushet nga gjendja")
        # gjendja e tij s'vlen më: hiqi rreshtat e kerkimit që të rishkruhen
        if os.path.exists(GJENDJA):
            import gzip as gz
            mbeten = []
            with gz.open(GJENDJA, "rt", encoding="utf-8") as f:
                mbeten = [r for r in f if not r.startswith("kerkimi\t")]
            with gz.open(GJENDJA, "wt", encoding="utf-8", compresslevel=9) as f:
                f.writelines(mbeten)

    shenja = os.path.join(RRENJA, ".pastro")
    if os.path.exists(shenja):
        print("3b) pastrim i plotë (ID-të kanë ndërruar)")
        rendi = ["historia_cmimit", "kodi_i_barabarte", "pershtatshmeria", "oferta",
                 "produkti", "dega", "biznesi", "marka", "kategoria", "permbledhje", "kerkimi"]
        urdhra = "; ".join(f"DELETE FROM {t}" for t in rendi) + ";"
        f = os.path.join(D1, "00-pastro.sql")
        os.makedirs(D1, exist_ok=True)
        io.open(f, "w", encoding="utf-8").write(urdhra + "\n")
        p = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y", "--file", f)
        if p.returncode != 0:
            print((p.stdout + p.stderr)[-900:])
            return 1
        os.remove(shenja)
        print("   tabelat u zbrazën")

    # Çmimi më i ulët llogaritet brenda vetë bazës, me një urdhër të vetëm.
    # Kështu listimi punon edhe kur ngarkimi i të dhënave s'ka më kuotë: faqja
    # nuk mbetet bosh vetëm se radha e copave u ndërpre.
    print("3d) çmimet te produktet")
    q = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y", "--command",
                 "UPDATE produkti SET "
                 "cmimi_min=(SELECT MIN(cmimi) FROM oferta WHERE produkti_id=produkti.id "
                 "AND aktive=1 AND cmimi>0), "
                 "cmimi_max=(SELECT MAX(cmimi) FROM oferta WHERE produkti_id=produkti.id "
                 "AND aktive=1 AND cmimi>0), "
                 "dyqane=(SELECT COUNT(DISTINCT biznesi_id) FROM oferta "
                 "WHERE produkti_id=produkti.id AND aktive=1 AND cmimi>0) "
                 "WHERE EXISTS (SELECT 1 FROM oferta WHERE produkti_id=produkti.id "
                 "AND aktive=1 AND cmimi>0)")
    if q.returncode != 0:
        print("   s'u bë dot:", (q.stdout + q.stderr)[-300:])
    else:
        print("   u shkruan")

    if os.environ.get("TURSO_URL"):
        print("4) të dhënat — i ngarkon Turso, jo D1")
        print("GATI")
        return 0

    print("4) të dhënat")
    copat = sorted(f for f in os.listdir(D1) if f.startswith("ndr-") and f.endswith(".sql"))
    kuota = lexo_kuoten()
    ngarkuar, mbetur = 0, 0
    for c in copat:
        sql = os.path.join(D1, c)
        numri = sql[:-4] + ".numri"
        # numri i urdhrave shkruhet nga ndryshimet.py — vlerat mund të kenë
        # rreshta të rinj brenda, ndaj numërimi i rreshtave do gënjente
        n = int(io.open(numri).read()) if os.path.exists(numri) else \
            sum(1 for _ in io.open(sql, encoding="utf-8"))
        if kuota["shkruar"] + n > KUOTA:
            mbetur = len(copat) - ngarkuar
            print(f"   kuota e ditës u mbush ({kuota['shkruar']}) — mbeten {mbetur} copa për nesër")
            break
        p = wrangler("d1", "execute", EMRI_BAZES, "--remote", "-y", "--file", sql)
        if p.returncode != 0:
            dalja = (p.stdout + p.stderr)[-800:]
            print(f"   ndalova te {c}: {dalja}")
            mbetur = len(copat) - ngarkuar
            break
        gj = sql[:-4] + ".gjendje"
        if os.path.exists(gj):
            shkri_gjendjen(io.open(gj, encoding="utf-8").readlines())
        kuota["shkruar"] += n
        ngarkuar += 1
        if ngarkuar % 10 == 0:
            print(f"   {ngarkuar}/{len(copat)} copa, {kuota['shkruar']} rreshta sot")
    ruaj_kuoten(kuota)
    print(f"   u ngarkuan {ngarkuar} nga {len(copat)} copa; sot {kuota['shkruar']} rreshta")

    print("GATI" + (f" — mbeten {mbetur} copa për xhirimin tjetër" if mbetur else ""))
    return 0


sys.exit(main())
