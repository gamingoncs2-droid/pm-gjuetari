# -*- coding: utf-8 -*-
"""
P&M Servis - Gjuetari i klienteve
  1) Radari i tenderave: lexon çdo ditë të gjitha procedurat e APP (Open Data),
     gjen tenderat për tonera / printera / fotokopje / PC / servis / kamera,
     dhe të thotë sa të ofrosh, duke u bazuar te fituesit e mëparshëm.
  2) Gjuetari i kërkesave: kontrollon çdo orë njoftimet "Kërkoj të blej" në merrjep.al
     për printer, PC, laptop, toner, fotokopje, kamera, servis.
Gjithçka të vjen në Telegram.

Kërkon vetëm Python 3 (pa paketa shtesë). Cilësimet janë te config.json.
"""
import csv, io, json, os, re, sys, time, statistics, urllib.request, urllib.parse, urllib.error
from datetime import date, datetime, timedelta
from html.parser import HTMLParser

DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(DIR, "config.json")
STATE = os.path.join(DIR, "gjendja.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
      "Accept-Language": "sq-AL,sq;q=0.9,en;q=0.8"}

# ---------------------------------------------------------------- kategoritë
KATEGORITE = [
    # (emri, fjalët në objekt, kodet CPV që fillojnë me)  — kontrolluar me tenderat e vërtetë të APP
    ("🖨️ TONER / BOJË", r"toner|bo[jr]j?[eë]?r?a? (per|për|printer)|bo[jr]j[eë]ra\b|borja|kartu[cç]|cartridge|konsumab[eë]l.{0,25}(printer|fotokop|zyr)|drum|daulle|material[eë] printimi",
     ("30125", "30192113")),
    ("🔧 SERVIS / MIRËMBAJTJE", r"(mir[eë]mbajtje|riparim|servis|pjes[eë] k[eë]mbimi)\w* .{0,50}(printer|fotokop|kompjuter|pajisje it|informatik|kopjues|zyr)",
     ("50313", "50312", "50320", "50323")),
    ("📠 PRINTER / FOTOKOPJE", r"printer|fotokopj|multifunksional|skaner|plotter",
     ("30120", "30121", "30232", "30216")),
    ("💻 PC / LAPTOP", r"kompjuter|laptop|\bpc\b|desktop|monitor(a|ë|e)?\b|\btablet\b|pajisje informatike|pajisje it\b|\btik\b",
     ("30213", "30214", "30231", "30236", "302")),
    ("📹 KAMERA", r"kamera|video ?survejim|cctv", ("35125", "32323500")),
    ("🌐 RRJET / SERVER / UPS", r"rrjet(i|e|it)? (kompjuterik|informatik|lan|it|interneti)|server|switch|router|\bups\b|wi-?fi|kabllim strukturor|data ?center",
     ("32420", "32424", "32413", "48820", "31154")),
    ("🗂️ SKANIM / DIGJITALIZIM ARKIVE", r"digjitaliz|dixhitaliz|skanim (dokument|arkiv)|arkiv[eë]s? (elektron|digjit)", ("79999100", "79995100")),
    ("🧾 KASË FISKALE / ETIKETA", r"fiskal|let[eë]r termike|barcode|printer etiketash", ("30144", "30199760")),
    ("💿 SOFTUER / LICENSA", r"softuer|software|antivirus|microsoft|windows|licen[cs][aeë]?\w* (software|programe|microsoft|windows|antivirus|office)", ("48",)),
    ("📎 KANCELARI (shpesh ka edhe tonera)", r"kancelari|material[eë] zyre", ("30192", "30190")),
]
# Tendera që s'kanë lidhje (ujësjellës, rrugë, ndërtim, mjekësi...) — hidhen gjithmonë
PA_LIDHJE = (r"uj[eë]sjell|kanaliz|\bkuz\b|rrug|nd[eë]rtim|supervizion|projektim|rehabilit|rikonstruk|\bct\b|shiring|kontrast|"
             r"reagent|cil[eë]si(s[eë])? s[eë] ajrit|monitorim|qendra multifunksion|multifunksional(e)? (zhvillimi|sport)|salla|"
             r"elektrik|ndri[cç]im|radio|kondicion|philips|siemens health|rezonanc|ultratingu|ekograf|rontgen|röntgen|sall[eë]n|sall[eë]s|ngrohje|automjet|karburant|ushqim|mjek[eë]sor|barna|pastrim|uniform|mobilim|"
             r"shtypshkrim|botim|gazet|fotografi|certifikat|[cç]ertifikat|sh[eë]ndet[eë]sor|trares")

def kategoria(objekti, cpv):
    o = (objekti or "").lower()
    c = (cpv or "").strip()
    if re.search(PA_LIDHJE, o):
        return None
    for emri, rx, kode in KATEGORITE:
        if re.search(rx, o) or any(c.startswith(k) for k in kode):
            return emri
    return None

# ---------------------------------------------------------------- mjete
def lexo_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def shkruaj_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)

def merr(url, timeout=60):
    """Shkarkon një faqe; nëse faqja thotë 'jam e zënë' (503/429), pret dhe provon edhe një herë."""
    for prova in range(2):
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and prova == 0:
                time.sleep(15)
                continue
            raise

def numer(s):
    try:
        return float(str(s).replace(",", "").strip() or 0)
    except ValueError:
        return 0.0

def data(s):
    try:
        return datetime.strptime(s.strip(), "%d.%m.%Y").date()
    except Exception:
        return None

def lek(x):
    return f"{x:,.0f} L".replace(",", ".")

def pastro(t):
    """Heq thonjëzat, dy pikat në fillim dhe hapësirat e tepërta, pa e prerë tekstin."""
    t = re.sub(r"[“”„\"«»]", "", t or "")
    t = re.sub(r"\s+", " ", t).strip(" :-–.")
    return t[:1].upper() + t[1:]

def rresht_tenderi(r, f, ofro, shtese=""):
    return (f"{r['_kat'][:2]} {pastro(r.get('Objekti_i_prokurimit'))}\n"
            f"     🏛️ {pastro(r.get('Autoriteti_kontraktues'))}\n"
            f"     💰 {fondi_tekst(f, ofro)}   ⏰ mbyllet {r.get('Data_e_mbylljes','')}{shtese}")

def fondi_tekst(f, ofro):
    """Teksti për fondin dhe ofertën; disa tendera të vegjël s'e publikojnë fondin."""
    if f <= 0:
        return "fondi s'është publikuar"
    return f"{lek(f)} · ofro ~{lek(ofro)}"

PERMBLEDHJA = {}   # seksionet e mesazhit të vetëm ditor

def shto(seksioni, rreshta):
    if rreshta:
        PERMBLEDHJA.setdefault(seksioni, []).extend(rreshta)

def dergo_permbledhjen(cfg):
    if not PERMBLEDHJA:
        return
    msg = f"📋 PËRMBLEDHJA E DITËS – {date.today().strftime('%d.%m.%Y')}\n"
    for sek, rr in PERMBLEDHJA.items():
        msg += f"\n━━━━━━━━━━━━\n{sek}\n\n" + "\n\n".join(rr) + "\n"
    telegram(cfg, msg.strip())
    PERMBLEDHJA.clear()

def telegram(cfg, tekst):
    """Dërgon mesazh; e ndan nëse është shumë i gjatë."""
    if not cfg.get("TG_TOKEN") or "VENDOS" in cfg.get("TG_TOKEN", ""):
        print("\n--- (Telegram s'është vendosur, mesazhi do shkonte kështu) ---\n" + tekst)
        return
    pjeset, cope = [], ""
    for rresht in tekst.split("\n"):
        if len(cope) + len(rresht) > 3800:
            pjeset.append(cope); cope = ""
        cope += rresht + "\n"
    pjeset.append(cope)
    for p in pjeset:
        body = urllib.parse.urlencode({"chat_id": cfg["TG_CHAT"], "text": p,
                                       "disable_web_page_preview": "true"}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{cfg['TG_TOKEN']}/sendMessage",
                                     data=body, headers=UA)
        try:
            urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:
            print("Gabim Telegram:", e)
        time.sleep(1)

# ================================================================ 1) TENDERAT
def lexo_vitet(sot):
    """Viti aktual shkarkohet çdo ditë; 2 vitet e kaluara ruhen në disk (rifreskohen 1 herë në muaj)."""
    def lexo(viti, rifresko):
        path = os.path.join(DIR, f"app_{viti}.csv")
        vjeter = not os.path.exists(path) or (time.time() - os.path.getmtime(path)) > rifresko
        if vjeter:
            print(f"Po shkarkoj procedurat e APP {viti}...")
            try:
                raw = merr(f"https://www.app.gov.al/GetData/ExportDocument?year={viti}", timeout=240)
                with open(path, "wb") as f:
                    f.write(raw)
            except Exception as e:
                print("S'u shkarkua", viti, e)
                if not os.path.exists(path):
                    if viti == sot.year:
                        raise
                    return []
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return list(csv.DictReader(f))
    aktual = lexo(sot.year, 6 * 3600)
    vjeter = []
    for v in (sot.year - 1, sot.year - 2):
        vjeter += lexo(v, 30 * 86400)
    return aktual, vjeter

def radari_tenderave(cfg, gj):
    sot = date.today()
    if gj.get("tender_dita") == sot.isoformat() and "--tani" not in sys.argv:
        return  # një herë në ditë mjafton (APP e rifreskon skedarin një herë në ditë)
    rreshtat, rreshtat_vjeter = lexo_vitet(sot)
    te_gjitha = []
    for r in rreshtat + rreshtat_vjeter:
        kat = kategoria(r.get("Objekti_i_prokurimit"), r.get("Kodet_CPV"))
        if kat:
            r["_kat"] = kat
            te_gjitha.append(r)

    # --- historiku: sa poshtë fondit ofron fituesi, sipas kategorisë dhe autoritetit
    zbritje_kat, hist_aut = {}, {}
    for r in te_gjitha:
        f, v = numer(r.get("Fondi_limit")), numer(r.get("Vlera_e_fituesit"))
        if f > 0 and 0 < v <= f * 1.05 and r.get("Fituesi"):
            z = 1 - v / f
            zbritje_kat.setdefault(r["_kat"], []).append(z)
            hist_aut.setdefault((r["Autoriteti_kontraktues"].strip().lower(), r["_kat"]), []).append(
                (r.get("Data_e_publikimit", ""), r["Fituesi"].strip(), z, numer(r.get("Numri_i_ofertave_te_dorezuara"))))

    def oferta(r):
        f = numer(r.get("Fondi_limit"))
        zk = zbritje_kat.get(r["_kat"], [])
        z = statistics.median(zk) if len(zk) >= 5 else 0.30
        h = hist_aut.get((r["Autoriteti_kontraktues"].strip().lower(), r["_kat"]), [])
        if h:  # nëse ky autoritet ka histori, pesha më e madhe është e tija
            z = (z + statistics.median([x[2] for x in h]) * 2) / 3
        return f, z, h

    pare = set(gj.get("tender_pare", []))
    hera_pare = not pare
    hapur = []
    for r in rreshtat:
        if "_kat" not in r:
            continue
        ref = r.get("Numri_i_references", "").strip()
        mbyllet = data(r.get("Data_e_mbylljes", ""))
        anulluar = r.get("Anulluar", "").strip().lower() == "po" or r.get("Pezulluar", "").strip().lower() == "po"
        if mbyllet and mbyllet >= sot and not anulluar and not r.get("Fituesi"):
            hapur.append(r)
        if ref and ref not in pare and not hera_pare:
            if mbyllet and mbyllet >= sot and not anulluar:
                f, z, h = oferta(r)
                ofro = f * (1 - z - cfg.get("ZBRITJE_SHTESE", 0.02))
                para = f"\n     📊 herën e kaluar e fitoi {pastro(h[-1][1])}" if h else ""
                shto("🆕 TENDERA TË RINJ", [rresht_tenderi(r, f, ofro, para)])
        if ref:
            pare.add(ref)

    # --- rezultatet e reja: kush fitoi (për të mësuar çmimet e konkurrencës)
    fitues_pare = set(gj.get("fitues_pare", []))
    if not hera_pare:
        rez = []
        for r in rreshtat:
            ref = r.get("Numri_i_references", "").strip()
            if "_kat" in r and r.get("Fituesi") and ref not in fitues_pare and r["_kat"].startswith(("🖨️", "📠")):
                f, v = numer(r.get("Fondi_limit")), numer(r.get("Vlera_e_fituesit"))
                if f > 0 and v > 0:
                    rez.append(f"• {pastro(r['Objekti_i_prokurimit'])}\n     🏛️ {pastro(r['Autoriteti_kontraktues'])}\n"
                               f"     🏆 {pastro(r['Fituesi'])} me {lek(v)} ({(1-v/f)*100:.0f}% nën fondin)")
        shto("🏆 KUSH FITOI (tonera/printera)", rez[:6])
    fitues_pare |= {r.get("Numri_i_references", "").strip() for r in rreshtat if r.get("Fituesi")}

    # --- gjithmonë: tenderat që mbyllen së shpejti (kujtesë e përditshme)
    afer = []
    for r in sorted(hapur, key=lambda r: (data(r.get("Data_e_mbylljes", "")) or sot)):
        mb = data(r.get("Data_e_mbylljes", ""))
        if not mb:
            continue
        ditet = (mb - sot).days
        if 0 <= ditet <= 7:
            f, z, h = oferta(r)
            ofro = f * (1 - z - cfg.get("ZBRITJE_SHTESE", 0.02))
            sa = "MBYLLET SOT" if ditet == 0 else ("nesër" if ditet == 1 else f"pas {ditet} ditësh")
            para = f"\n     📊 herën e kaluar e fitoi {pastro(h[-1][1])}" if h else ""
            afer.append(rresht_tenderi(r, f, ofro, f"\n     ⏳ {sa}" + para))
    shto("⏳ MBYLLEN BRENDA JAVËS", afer)

    # Kush pritet ta rishpallë tenderin e vet javën e ardhshme. Një tender
    # shpallet me 10–20 ditë afat; kush e di javën para, e ka mallin gati.
    try:
        # python3 -I e heq dosjen e skriptit nga rruga e importeve
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import kalendari
        p_ = kalendari.parashiko(kalendari.lexo(), dite=10)
        rr_ = []
        for x in p_[:8]:
            z = f"{x['zbritja']}%" if x["zbritja"] is not None else "—"
            rr_.append(f"📅 {x['pritet'].strftime('%d.%m')} · {x['a'][:42]}\n"
                       f"    fondi {x['fondi']:,} L · zbritja zakonisht {z} · {x['here']} herë deri tani\n"
                       f"    e mban: {x['fituesi'][:30] or '—'}")
        shto("🔮 PRITEN TË SHPALLIN BRENDA 10 DITËSH", rr_)
    except Exception as e:
        print("kalendari s'u ndërtua:", e)

    # Libri i çmimeve: sa e kërkon shteti, sa e ka tregu, sa të kushton ty
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import per_cope
        shto("💰 ÇMIMI PËR COPË — shteti · fituesi · dyqanet · ti",
             per_cope.rreshtat_per_telegram(8))
    except Exception as e:
        print("çmimet për copë s'u ndërtuan:", e)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import cmimet
        shto("💰 ÇMIMET — kodet më të kërkuara", cmimet.rreshtat_per_telegram(6))
    except Exception as e:
        print("kalendari s'u ndërtua:", e)

    # --- gjithmonë: një rresht gjendjeje, që heshtja të mos ngatërrohet me prishje
    nga_kat = {}
    for r in hapur:
        nga_kat[r["_kat"]] = nga_kat.get(r["_kat"], 0) + 1
    permbledhje_kat = " · ".join(f"{k} {v}" for k, v in sorted(nga_kat.items(), key=lambda x: -x[1]))
    shto("📡 GJENDJA", [f"{len(hapur)} tendera të hapur · {len(afer)} mbyllen brenda javës"
                       + (f"\n{permbledhje_kat}" if permbledhje_kat else "")
                       + "\nLista e plotë: tenderat_e_hapur.csv"])

    # --- herën e parë: vetëm 10 tenderat e hapur me fondin më të madh
    if hera_pare:
        rreshta = []
        rendi = {k[0]: i for i, k in enumerate(KATEGORITE)}
        for r in sorted(hapur, key=lambda r: (rendi.get(r["_kat"], 99), -numer(r.get("Fondi_limit"))))[:12]:
            f, z, _ = oferta(r)
            rreshta.append(rresht_tenderi(r, f, f * (1 - z - 0.02)))
        shto(f"📂 TENDERA TË HAPUR TANI – {len(hapur)} gjithsej (lista e plotë te tenderat_e_hapur.csv)", rreshta)

    # --- skedar Excel me të hapurit (CSV, hapet me Excel)
    with open(os.path.join(DIR, "tenderat_e_hapur.csv"), "w", encoding="utf-8-sig", newline="") as fo:
        w = csv.writer(fo, delimiter=";")
        w.writerow(["Kategoria", "Mbyllet", "Autoriteti", "Objekti", "Fondi limit", "Oferta e sugjeruar", "Referenca"])
        for r in hapur:
            f, z, _ = oferta(r)
            w.writerow([r["_kat"], r.get("Data_e_mbylljes", ""), r["Autoriteti_kontraktues"].strip(),
                        r["Objekti_i_prokurimit"].strip(), round(f) or "", round(f * (1 - z - 0.02)) or "",
                        r.get("Numri_i_references", "")])

    try:
        analizat(cfg, gj, rreshtat, rreshtat_vjeter, sot, zbritje_kat)
    except Exception as e:
        print("Gabim te analizat:", e)
    gj["tender_pare"] = sorted(pare)
    gj["fitues_pare"] = sorted(fitues_pare)
    gj["tender_dita"] = sot.isoformat()
    print(f"Tenderat: {len(hapur)} të hapur, {len(pare)} gjithsej të parë.")

# ================================================================ 1b) ANALIZAT E APP
KONKURRENTET = ["infosoft", "colombo", "toner", "librari dyrrahu", "marketing & distribution", "office pro",
                "it gjergji", "add group", "blueprint", "alpha procurement", "office center", "albascan",
                "atom", "albamedia", "shpresa", "neptun"]

def _aut(r):
    return r.get("Autoriteti_kontraktues", "").strip()

def analizat(cfg, gj, rreshtat, rreshtat_vjeter, sot, zbritje_kat):
    te_gjitha = [r for r in rreshtat + rreshtat_vjeter if "_kat" in r]
    konsum = ("🖨️", "📎")

    # ---------- 1) KALENDARI: kur blen tonera çdo institucion
    blerjet = {}   # autoriteti -> [(data, fondi, fituesi, zbritja, objekti)]
    for r in te_gjitha:
        if not r["_kat"].startswith(konsum):
            continue
        d = data(r.get("Data_e_publikimit", ""))
        if not d:
            continue
        f, v = numer(r.get("Fondi_limit")), numer(r.get("Vlera_e_fituesit"))
        z = (1 - v / f) if (f > 0 and 0 < v <= f * 1.05) else None
        blerjet.setdefault(_aut(r), []).append((d, f, r.get("Fituesi", "").strip(), z, r.get("Objekti_i_prokurimit", "").strip()))
    kal_rreshta = []
    paralajmeruar = gj.setdefault("kalendari", {})
    sinjale = []
    for aut, lista in blerjet.items():
        vite_kaluara = [x for x in lista if x[0].year < sot.year]
        if not vite_kaluara:
            continue
        # dita e vitit kur e hap zakonisht (mesatarja e viteve të kaluara)
        dite = sorted(x[0].timetuple().tm_yday for x in vite_kaluara)
        dita = dite[len(dite) // 2]
        fond = statistics.median([x[1] for x in vite_kaluara if x[1] > 0] or [0])
        e_fundit = max(vite_kaluara)
        kete_vit = [x for x in lista if x[0].year == sot.year and abs(x[0].timetuple().tm_yday - dita) < 60]
        pritet = date.fromordinal(date(sot.year, 1, 1).toordinal() + dita - 1)
        if pritet < sot - timedelta(days=20):
            pritet = date.fromordinal(date(sot.year + 1, 1, 1).toordinal() + dita - 1)
            kete_vit = []
        kal_rreshta.append([aut, pritet.strftime("%m/%Y"), round(fond), len(vite_kaluara), e_fundit[2],
                            f"{e_fundit[3]*100:.0f}%" if e_fundit[3] is not None else "", e_fundit[4][:80]])
        diff = (pritet - sot).days
        celes = f"{aut}|{pritet.year}"
        if 0 <= diff <= 35 and not kete_vit and celes not in paralajmeruar and fond > 0:
            paralajmeruar[celes] = sot.isoformat()
            sinjale.append((fond, aut, pritet, len(vite_kaluara), e_fundit))
    if sinjale:
        sinjale.sort(reverse=True)
        shto("📆 BLEJNË TONERA SË SHPEJTI (shko para tenderit)",
             [f"• {pastro(aut)}\n     📅 pritet rreth {pritet.strftime('%d.%m.%Y')}   💰 ~{lek(fond)}"
              + (f"\n     🏆 herën e kaluar: {pastro(ef[2])}" if ef[2] else "")
              for fond, aut, pritet, n, ef in sinjale[:6]])
    kal_rreshta.sort(key=lambda x: (x[1][3:], x[1][:2]))
    ruaj_csv("kalendari_i_tonerave.csv",
             ["Institucioni", "Pritet (muaj/vit)", "Fondi zakonisht", "Sa herë ka blerë", "Fituesi i fundit", "Zbritja", "Objekti i fundit"],
             kal_rreshta)

    # ---------- 2) INSTITUCIONET ME PRINTERA/PC 1–3 VJEÇARË (pa garanci, u duhet servis)
    pajisje = {}
    for r in te_gjitha:
        if not r["_kat"].startswith(("📠", "💻")) or not r.get("Fituesi"):
            continue
        d = data(r.get("Data_e_publikimit", ""))
        if not d or not (300 <= (sot - d).days <= 3 * 366):
            continue
        p = pajisje.setdefault(_aut(r), [0.0, [], set()])
        p[0] += numer(r.get("Vlera_e_fituesit")) or numer(r.get("Fondi_limit"))
        p[1].append(f"{d.year}: {r.get('Objekti_i_prokurimit','').strip()[:60]}")
        p[2].add(r["Fituesi"].strip())
    rr = sorted(([a, round(v), " | ".join(o[:4]), ", ".join(sorted(fit))] for a, (v, o, fit) in pajisje.items()),
                key=lambda x: -x[1])
    ruaj_csv("institucionet_per_servis.csv", ["Institucioni", "Vlera e pajisjeve (L)", "Çfarë blenë", "Kush ua shiti"], rr)
    java = sot.isocalendar()[1]

    # ---------- 6) KONKURRENTËT: çdo fitore e tyre me çmim
    konk = [k.lower() for k in cfg.get("KONKURRENTET", KONKURRENTET)]
    rk, stat = [], {}
    for r in te_gjitha:
        fit = r.get("Fituesi", "").strip()
        if not fit or not any(k in fit.lower() for k in konk):
            continue
        f, v = numer(r.get("Fondi_limit")), numer(r.get("Vlera_e_fituesit"))
        z = (1 - v / f) if (f > 0 and 0 < v <= f * 1.05) else None
        rk.append([fit, r.get("Data_e_publikimit", ""), _aut(r), r.get("Objekti_i_prokurimit", "").strip(), round(f), round(v),
                   f"{z*100:.0f}%" if z is not None else "", r.get("Numri_i_ofertave_te_dorezuara", ""), r["_kat"]])
        s_ = stat.setdefault(fit, [0, 0.0, []])
        s_[0] += 1; s_[1] += v
        if z is not None:
            s_[2].append(z)
    rk.sort(key=lambda x: (x[0], x[1][6:] + x[1][3:5] + x[1][:2]), reverse=False)
    ruaj_csv("konkurrentet.csv", ["Fituesi", "Data", "Institucioni", "Objekti", "Fondi", "Vlera fituese", "Zbritja",
                                  "Nr. ofertave", "Kategoria"], rk)

def ruaj_csv(emri, koka, rreshta):
    with open(os.path.join(DIR, emri), "w", encoding="utf-8-sig", newline="") as fo:
        w = csv.writer(fo, delimiter=";")
        w.writerow(koka)
        w.writerows(rreshta)

# ================================================================ 2) KËRKESAT
FAQET_KERKESAVE = [
    "https://www.merrjep.al/njoftime/elektronika/kerkoj-te-blej",
    "https://www.merrjep.al/njoftime/elektronika/kompjutere-komplet/kerkoj-te-blej",
    "https://www.merrjep.al/njoftime/elektronika/pjese-pajisje-per-kompjutere/kerkoj-te-blej",
    "https://www.merrjep.al/njoftime/elektronika/servis-per-kompjutere/kerkoj-te-blej",
]

# Të gjitha fjalët që njerëzit kërkojnë në Google për fushën tonë.
# Programi kërkon me secilën te "Kërkoj të blej" në merrjep. Shto ose hiq sa të duash.
FJALET = [
    # printera dhe fotokopje
    "printer", "printera", "printeri", "stampante", "multifunksional", "fotokopje", "fotokopjuese",
    "fotokopje te perdorura", "printer me ngjyra", "printer laser", "printer a3", "plotter", "skaner",
    "printer etiketash", "printer termik", "printer fiskal", "kase fiskale", "pos", "zebra",
    # markat
    "epson", "canon", "hp", "brother", "xerox", "ricoh", "kyocera", "toshiba", "konica", "samsung printer",
    "lexmark", "pantum", "sharp", "oki", "develop", "olivetti",
    # konsumabël
    "toner", "tonera", "boje printeri", "bojra", "boje", "kartuc", "kartuca", "drum", "ribon",
    "leter a4", "leter termike", "etiketa", "letra",
    # kompjutera
    "laptop", "kompjuter", "pc", "desktop", "monitor", "macbook", "thinkpad", "dell", "lenovo",
    "all in one", "server", "tablet", "pc gaming", "laptop i perdorur",
    # pjesë
    "karikues laptopi", "ekran laptopi", "bateri laptopi", "tastiere laptopi", "ram", "ssd", "hard disk",
    "karte grafike", "motherboard",
    # rrjet dhe kamera
    "kamera sigurie", "kamera", "dvr", "nvr", "router", "switch", "ups", "wifi", "rrjet",
    # shërbime
    "servis", "riparim", "riparim printeri", "riparim laptopi", "formatim", "instalim", "teknik",
    "mirembajtje", "skanim dokumentash", "digjitalizim", "program", "website",
]
PAUZA = 4  # sekonda midis kërkimeve, që të mos e rëndojmë faqen

TEMA = [
    # (emri, fjalët në titull, mesazhi gati për t'i dërguar)
    ("🧴 Toner / Bojë", r"toner|boj[eë]|kartu[cç]|ink\b|drum|ribon",
     "Përshëndetje! Pashë që kërkoni bojë/toner. Më shkruani modelin e printerit dhe jua sjell të njëjtën ditë, "
     "me çmim më të mirë se në dyqan. P&M Servis, 069 773 0230."),
    ("📠 Fotokopje", r"fotokopj|multifunksion|ricoh|kyocera|toshiba|konica|develop|sharp|canon ir|\ba3\b",
     "Përshëndetje! Pashë njoftimin për fotokopje. Kemi makina të rikonditura me garanci, edhe me qira mujore "
     "me bojë e servis brenda. Për sa faqe në muaj ju duhet? P&M Servis, 069 773 0230."),
    ("🧾 Kasë fiskale / POS / etiketa", r"fiskal|\bpos\b|etiket|termik|zebra|barcode|leter termike",
     "Përshëndetje! Pashë njoftimin tuaj. Kemi printera fiskalë, termikë dhe etiketash, plus letër dhe etiketa. "
     "Më thoni për çfarë biznesi e keni dhe jua them çmimin. P&M Servis, 069 773 0230."),
    ("🖨️ Printer", r"printer|stampant|printim|skaner|scanner|plotter|epson|canon|brother|xerox|lexmark|pantum|\boki\b|olivetti|\bhp\b",
     "Përshëndetje! Pashë njoftimin tuaj për printer. Jam nga P&M Servis (servis & shitje printerash). "
     "Kam opsione të reja dhe të përdorura me garanci, dhe jua instaloj vetë. Për çfarë do e përdorni dhe sa është buxheti?"),
    ("🔩 Pjesë PC / Laptop", r"karikues|ekran laptop|bateri|tastier|\bram\b|ssd|hard ?disk|grafik|motherbo|ngarkues",
     "Përshëndetje! Pashë që kërkoni pjesë kompjuteri. Më shkruani modelin e saktë dhe jua gjej me garanci, "
     "edhe me montim. P&M Servis, 069 773 0230."),
    ("💻 PC / Laptop", r"laptop|kompjuter|kompjutër|\bpc\b|desktop|macbook|thinkpad|monitor|\bdell\b|lenovo|all in one|server|tablet",
     "Përshëndetje! Pashë që kërkoni kompjuter/laptop. Më thoni për çfarë do e përdorni dhe buxhetin, "
     "ju dërgoj 2–3 opsione me çmim dhe garanci. P&M Servis, 069 773 0230."),
    ("📹 Kamera / Rrjet", r"kamera|dvr|nvr|cctv|survejim|router|switch|\bups\b|wifi|wi-fi|rrjet|internet",
     "Përshëndetje! Pashë njoftimin tuaj. Bëjmë kamera sigurie, rrjete dhe wifi me montim. "
     "Ku duhet (shtëpi/biznes) dhe sa e madhe është hapësira? P&M Servis, 069 773 0230."),
    ("🔧 Riparim / Teknik", r"ripar|servis|rregull|prishur|nuk punon|defekt|formatim|instalim|teknik|mir[eë]mbajtje",
     "Përshëndetje! Pashë njoftimin tuaj. Riparojmë printera, fotokopje, laptopë dhe kompjutera; çmimin e themi para punës. "
     "Më shkruani modelin dhe problemin. P&M Servis, 069 773 0230."),
    ("🗂️ Skanim / Program", r"skanim|digjitaliz|arkiv|program|software|website|faqe interneti|aplikacion",
     "Përshëndetje! Pashë njoftimin tuaj. Bëjmë skanim/digjitalizim arkive, programe dhe faqe interneti për biznese. "
     "Më tregoni pak më shumë çfarë ju duhet. P&M Servis, 069 773 0230."),
]
# Njoftime që s'kanë lidhje (makina, shtëpi etj.) — hidhen edhe nëse përmendin "servis" ose "kamera"
JO = r"apartament|shtepi|shtëpi|tok[eë]|truall|makin|audi|bmw|benz|toyota|hyundai|playstation|\bps[345]\b|nintendo|konsol|iphone|samsung galaxy|\bs2\d|celular|telefon|vil[eë]|dyqan|ambient|qen|mace|aparat|lente|\blens|\beos\b|powershot|nikon|marmit|suzuki|suzoki|motor|televizor|televisor|\btv\b|\d+ ?hp\b|varka|gomone"
URGJENT = r"urgjent|sot\b|menjeher|shpejt|nevoj"
BUXHET = r"\d+\s?(€|euro|eur|lek|l\b|mij)"

class Lidhjet(HTMLParser):
    """Mbledh lidhjet e njoftimeve dhe titujt e tyre nga një faqe."""
    def __init__(self, modeli=r"^(https://www\.merrjep\.al)?/njoftim/[^/]+/\d+"):
        super().__init__(); self.ads = {}; self._href = None; self._txt = ""; self.rx = re.compile(modeli)
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            h = dict(attrs).get("href") or ""
            if self.rx.match(h):
                self._href = h.split("?")[0]; self._txt = ""
    def handle_data(self, d):
        if self._href is not None:
            self._txt += d
    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            t = re.sub(r"\s+", " ", self._txt).strip()
            if t and (self._href not in self.ads or len(t) > len(self.ads[self._href])):
                self.ads[self._href] = t
            self._href = None

# --- burimet e njoftimeve: (shkurtesa, adresa, modeli i lidhjes, baza, lloji)
MJ = r"^(https://www\.merrjep\.al)?/njoftim/[^/]+/\d+"
ML = r"^(https://mirlir\.com)?/shpallje/[^/?]+/[^/?]+/[^/?]+/[^/?]+-\d+/?$"
BLEJ = r"k[eë]rkoj|k[eë]rkohet|k[eë]rkojm|\bblej|blejm|blihet|\bbleme|dua t[eë] blej|nevojitet"
# Shitje që janë mundësi për ty: pajisje të prishura/për pjesë/lot, stoqe, likuidime
SHANS = r"prishur|defekt|p[eë]r pjes|nuk punon|pa prov|lot\b|stok|shumic|likuid|mbyllje|falimen|liroj|urgjent|okazion|\d+ ?cop[eë]|t[eë] gjitha"
SHITJE_FJALET = ["printer prishur", "printer per pjese", "fotokopje", "fotokopje e prishur", "printera", "toner",
                 "kase fiskale", "printer termik", "plotter", "laptop i prishur", "laptop per pjese", "kompjutera stok",
                 "ricoh", "kyocera", "toshiba", "xerox", "canon", "konica", "epson", "hp laserjet"]

MK = r"^(https://www\.merrjep\.com)?/shpallja/[^/]+/\d+"

def burimet_shpejt(cfg):
    """Faqet ku dalin njoftimet më të reja — kontrollohen çdo 5 minuta (vetëm ~8 kërkesa)."""
    out = []
    for p in ("", "?Page=2"):
        out.append(("mj", "https://www.merrjep.al/njoftime/kerkoj-te-blej" + p, MJ, "https://www.merrjep.al", "kerkese"))
    out += [("mj", u, MJ, "https://www.merrjep.al", "kerkese") for u in FAQET_KERKESAVE]
    for p in ("", "?Page=2"):
        out.append(("mj", "https://www.merrjep.al/njoftime/elektronika/ne-shitje" + p, MJ, "https://www.merrjep.al", "shitje"))
    # Kosova
    out.append(("mk", "https://www.merrjep.com/shpallje/kerkoj-te-blej", MK, "https://www.merrjep.com", "kerkese"))
    out.append(("mk", "https://www.merrjep.com/shpallje/elektronika/kerkoj-te-blej", MK, "https://www.merrjep.com", "kerkese"))
    return out

def burimet(cfg):
    """Kërkimi i plotë me të gjitha fjalët — një herë në orë."""
    q = urllib.parse.quote
    out = []
    for f in FJALET + cfg.get("FJALE_SHTESE", []):
        out.append(("mj", "https://www.merrjep.al/njoftime/kerkoj-te-blej?Search=" + q(f), MJ, "https://www.merrjep.al", "kerkese"))
        out.append(("ml", f"https://mirlir.com/shpallje/?search={q(f)}&location=shqiperi", ML, "https://mirlir.com", "perzier"))
    for f in SHITJE_FJALET:
        out.append(("mj", "https://www.merrjep.al/njoftime/elektronika/ne-shitje?Search=" + q(f), MJ, "https://www.merrjep.al", "shitje"))
    for u in cfg.get("FAQE_SHTESE", []):
        out.append(("x", u, MJ, "https://www.merrjep.al", "kerkese"))
    return out

def gjuetari_kerkesave(cfg, gj):
    pare = set(gj.get("njoftime_pare", []))
    # numri i njoftimit më të ri që kemi parë në çdo faqe: dërgojmë VETËM njoftime me numër më të madh (= postuar pas)
    maxid = gj.setdefault("maxid", {})
    fillimi = dict(maxid)
    hera_pare = not fillimi
    kerkesa, shanse, lexuar = [], [], 0
    # Çdo herë: faqet me njoftimet më të reja + vetëm 12 fjalë me radhë
    # (të gjitha fjalët mbulohen brenda ~1.5 orësh, pa e rënduar faqen dhe pa u bllokuar)
    lista = burimet_shpejt(cfg)
    te_gjitha = burimet(cfg)
    nga = gj.get("rrota", 0) % max(len(te_gjitha), 1)
    lista += (te_gjitha + te_gjitha)[nga:nga + cfg.get("FJALE_PER_HERE", 12)]
    gj["rrota"] = nga + cfg.get("FJALE_PER_HERE", 12)
    bllokuar, gabime = {}, 0
    for shk, url, modeli, baza, lloji in lista:
        host = urllib.parse.urlparse(url).netloc
        if bllokuar.get(host, 0) >= 2:
            continue
        try:
            p = Lidhjet(modeli); p.feed(merr(url, 40).decode("utf-8", errors="replace")); lexuar += 1
        except Exception as e:
            gabime += 1
            bllokuar[host] = bllokuar.get(host, 0) + 1
            time.sleep(PAUZA); continue
        bllokuar[host] = 0
        for href, titulli in p.ads.items():
            nr = int(re.search(r"(\d+)/?$", href).group(1))
            idn = f"{shk}:{nr}"
            maxid[shk] = max(maxid.get(shk, 0), nr)
            if idn in pare:
                continue
            pare.add(idn)
            if shk not in fillimi or nr <= fillimi[shk]:
                continue   # njoftim i vjetër (ose faqe që po e shohim për herë të parë)
            tl = titulli.lower()
            if re.search(JO, tl):
                continue
            tema = next((t for t in TEMA if re.search(t[1], tl)), None)
            if not tema:
                continue
            link = href if href.startswith("http") else baza + href
            if shk == "mk":
                titulli = "🇽🇰 " + titulli
            eshte_blerje = lloji == "kerkese" or re.search(BLEJ, tl)
            if eshte_blerje and not (lloji == "shitje" and not re.search(BLEJ, tl)):
                piket = 1 + (2 if re.search(URGJENT, tl) else 0) + (1 if re.search(BUXHET, tl) else 0)
                kerkesa.append((piket, tema, titulli, link))
            elif re.search(SHANS, tl) or (lloji == "shitje" and re.search(r"fotokopj|ricoh|kyocera|toshiba|konica|xerox|plotter", tl)):
                shanse.append((tema, titulli, link))
        time.sleep(PAUZA)
    gj["njoftime_pare"] = sorted(pare)[-40000:]
    if hera_pare:
        print(f"Hera e parë: {lexuar} faqe ok, {gabime} s'u lexuan.")
        telegram(cfg, "✅ Gjuetari u ndez. Nga tani të vijnë vetëm kërkesat që postohen tani e tutje.")
        return
    for piket, tema, titulli, link in sorted(kerkesa, reverse=True):
        telegram(cfg, f"{'🔥' * min(piket, 3)} {tema[0]}\n{titulli}\n{link}")
    for tema, titulli, link in shanse:
        telegram(cfg, f"🛒 Shitet (mundësi blerjeje)\n{titulli}\n{link}")
    print(f"Kërkesat: {lexuar} faqe ok, {gabime} s'u lexuan, {len(kerkesa)} kërkesa të reja, {len(shanse)} mundësi.")

# ================================================================ 4) FIRMAT QË PUNËSOJNË
ZYRE = (r"sekretar|recepsion|administrat|asistent|zyr[eë]|kontabil|financ|ekonomist|call ?cent|operator|arkiv|"
        r"burime njer|\bhr\b|logjistik|faturist|magazin|agjent|koordinator|back ?office|data entry|it\b|helpdesk|teknik kompjuter")

class Punet(HTMLParser):
    """duapune.com: titulli te h1.job-title, firma te <small>."""
    def __init__(self):
        super().__init__(); self.pune = []; self.ne = None; self.small = False; self.cur = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1" and "job-title" in (a.get("class") or ""):
            self.cur = {"titulli": "", "firma": "", "link": ""}; self.ne = "t"
        elif self.cur is not None and tag == "small":
            self.ne = "f"
        elif self.cur is not None and tag == "a" and self.ne == "t" and not self.cur["link"]:
            self.cur["link"] = a.get("href", "")
    def handle_data(self, d):
        if self.cur is not None and self.ne == "t":
            self.cur["titulli"] += d
        elif self.cur is not None and self.ne == "f":
            self.cur["firma"] += d
    def handle_endtag(self, tag):
        if tag == "small" and self.cur is not None:
            self.ne = None
        if tag == "h1" and self.cur is not None:
            self.cur = {k: re.sub(r"\s+", " ", v).strip() for k, v in self.cur.items()}
            self.pune.append(self.cur); self.cur = None; self.ne = None

def firmat_qe_punesojne(cfg, gj):
    sot = date.today().isoformat()
    if gj.get("pune_dita") == sot and "--tani" not in sys.argv:
        return
    gj["pune_dita"] = sot
    pare = gj.setdefault("firma_pare", {})       # firma -> data kur u dërgua
    hera_pare = not pare
    gjetur = {}
    try:
        p = Punet(); p.feed(merr("https://duapune.com/", 60).decode("utf-8", errors="replace"))
        for j in p.pune:
            if j["firma"] and re.search(ZYRE, j["titulli"].lower()):
                gjetur.setdefault(j["firma"], []).append((j["titulli"], j["link"]))
    except Exception as e:
        print("duapune:", e)
    for kat in ("administrim-menaxhim", "finance", "shitje-marketing", "teknologji-informacioni"):
        try:
            p = Lidhjet(r"^(https://www\.gazetacelesi\.al)?/njoftime-pune/njoftime/.+-\d+\.html")
            p.feed(merr(f"https://www.gazetacelesi.al/njoftime-pune/{kat}", 60).decode("utf-8", errors="replace"))
            for href, t in p.ads.items():
                t = re.sub(r"^NJOFTIM PREMIUM", "", t).split("Tirane •")[0].split("•")[0].strip()
                m = re.search(r"njoftime pune\s*-\s*(.+?)\s*-\s*(.+)$", t, re.I)
                firma = m.group(2).strip() if m else ""
                if firma and re.search(ZYRE, t.lower()):
                    link = href if href.startswith("http") else "https://www.gazetacelesi.al" + href
                    gjetur.setdefault(firma, []).append((m.group(1).strip(), link))
        except Exception as e:
            print("celesi:", e)
        time.sleep(PAUZA)
    te_reja = {f: v for f, v in gjetur.items()
               if f not in pare or (date.today() - date.fromisoformat(pare[f])).days > 60}
    for f in te_reja:
        pare[f] = sot
    if not te_reja:
        return
    shto("🏢 FIRMA QË PUNËSOJNË STAF ZYRE (u duhen PC, printer, toner)",
         [f"• {pastro(f)} – kërkon {pastro(v[0][0])}" for f, v in list(te_reja.items())[:8]])

# ================================================================ nisja
def main():
    kycja = os.path.join(DIR, "duke_punuar.lock")
    if os.path.exists(kycja) and time.time() - os.path.getmtime(kycja) < 40 * 60:
        print("Një kontroll tjetër po punon ende."); return
    open(kycja, "w").close()
    try:
        _main()
    finally:
        try: os.remove(kycja)
        except OSError: pass

def _main():
    cfg = lexo_json(CONFIG, {})
    cfg.setdefault("TG_TOKEN", os.environ.get("TG_TOKEN", ""))
    cfg.setdefault("TG_CHAT", os.environ.get("TG_CHAT", ""))
    if os.environ.get("VETEM_TENDERA"):
        sys.argv = [sys.argv[0], "tenderat"] + sys.argv[1:]
    gj = lexo_json(STATE, {})
    for emri, fn in (("kerkesat", gjuetari_kerkesave), ("tenderat", radari_tenderave), ("firmat", firmat_qe_punesojne)):
        if len(sys.argv) > 1 and sys.argv[1] in ("tenderat", "kerkesat", "firmat") and sys.argv[1] != emri:
            continue
        try:
            fn(cfg, gj)
        except Exception as e:
            print(f"Gabim te {emri}:", e)
        shkruaj_json(STATE, gj)
    dergo_permbledhjen(cfg)

if __name__ == "__main__":
    if sys.stdout is None:  # nisur pa dritare (pythonw) -> shkruaj te ditari.txt
        sys.stdout = sys.stderr = open(os.path.join(DIR, "ditari.txt"), "a", encoding="utf-8")
        print("\n==", datetime.now().strftime("%d.%m.%Y %H:%M"))
    main()
