#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Radari i mungesave — kush e mban dhe kush s'e mban cilin kod.

Lexon docs/produktet.json (nga vezhguesi.py) dhe raporton ne Telegram:
  • boshlleku: kode qe s'i mban ASKUSH ne Shqiperi po makinat shiten
  • kode te reja qe hyjne ne treg
  • kur nje dyqan fillon te mbaje nje kod te boshllekut (konkurrent ne nishin tone)
  • cfare i mungon secilit dyqan (klientet e mundshem per shumice)

Pa paketa shtese. Cilesimet: TG_TOKEN, TG_CHAT.
"""
import os, re, json, time, collections, urllib.request, urllib.parse

DIR = os.path.dirname(os.path.abspath(__file__))
PROD = os.path.join(DIR, "docs", "produktet.json")
STATE = os.path.join(DIR, "gjendja-mungesat.json")

KOSOVE = {"Gjirafa50", "GjirafaMall"}

KODET = [
    ("HP", r'\b(C[EF]\d{3}[A-Z])\b'), ("HP", r'\b(Q\d{4}[A-Z])\b'), ("HP", r'\b(W\d{4}[A-Z])\b'),
    ("Brother", r'\b(TN[- ]?\d{3,4}[A-Z]{0,2})\b'), ("Brother", r'\b(DR[- ]?\d{3,4})\b'),
    ("Kyocera", r'\b(TK[- ]?\d{3,4})\b'), ("Kyocera", r'\b(DK[- ]?\d{3,4})\b'),
    ("Samsung", r'\b(MLT[- ]?D\d{3}[A-Z]?)\b'), ("Samsung", r'\b(CLT[- ]?[A-Z]\d{3}[A-Z]?)\b'),
    ("Xerox", r'\b(\d{3}R\d{5})\b'), ("Canon", r'\b(CRG[- ]?\d{3})\b'),
    ("Epson", r'\b(T\d{3,4})\b'), ("Lexmark", r'\b(\d{2}[A-Z]\d[A-Z]\d{2})\b'),
    ("Canon", r'\b(PG[- ]?\d{3})\b'), ("Canon", r'\b(CL[- ]?\d{3})\b'),
    ("Canon", r'\b(GI[- ]?\d{2,3})\b'), ("Brother", r'\b(BT[- ]?\d{4})\b'),
    ("Pantum", r'\b(P[AC][- ]?\d{3}[A-Z]?)\b'), ("Ricoh", r'\b(SP[- ]?\d{3,4}[A-Z]{0,2})\b'),
]
KONSUM = re.compile(r'toner|boj|kartu|cartridge|\bdrum\b|cilind|fishek|\bink\b', re.I)
AKSESOR = re.compile(r'\bkuti|case|cover|xham|glass|karrige|mouse|tastier', re.I)

# Kodet e boshllekut: makinat shiten mire ne Shqiperi po askush s'i mban konsumablet.
BOSHLLEKU = {
    "Canon PG545": "PIXMA MG2551S / MG2550 / TS3150",
    "Canon CL546": "PIXMA MG2551S / MG2550 / TS3150",
    "Canon PG575": "PIXMA TS3750i / TS3350 / TR4750",
    "Canon CL576": "PIXMA TS3750i / TS3350 / TR4750",
    "Canon GI490": "PIXMA G2416 / G3410 / G1410",
    "Brother BT5000": "DCP-T435W / T420W / T520W",
    "Brother BT6000": "DCP-T435W / T420W / T520W",
    "Pantum PA210": "BP2300NW / BM2300AW / P2500W",
    "Pantum PC211": "BP2300NW / BM2300AW / P2500W",
    "Brother TN421": "DCP-L8410CDW / MFC-L8690CDW",
    "Brother TN423": "DCP-L8410CDW / MFC-L8690CDW",
    "Xerox 106R02773": "WorkCentre 3025BI / Phaser 3020",
}


def telegram(tekst):
    tok, chat = os.environ.get("TG_TOKEN", ""), os.environ.get("TG_CHAT", "")
    if not tok or not chat:
        print("[pa TG_TOKEN/TG_CHAT — s'u dërgua]\n" + tekst)
        return
    for i in range(0, len(tekst), 3800):
        p = tekst[i:i + 3800]
        body = urllib.parse.urlencode({"chat_id": chat, "text": p,
                                       "disable_web_page_preview": "true"}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request(
                f"https://api.telegram.org/bot{tok}/sendMessage", data=body), timeout=30)
        except Exception as e:
            print("telegram:", e)
        time.sleep(0.4)


def lexo():
    with open(PROD, encoding="utf-8") as f:
        d = json.load(f)
    return d.get("produktet", d if isinstance(d, list) else [])


def nxirr(items):
    """-> has[kod] = {dyqane}, cmimet[kod] = {dyqan: cmim}, madhesia[dyqan] = n"""
    has = collections.defaultdict(set)
    cmimet = collections.defaultdict(dict)
    madhesia = collections.Counter()
    for it in items:
        dy = it.get("dyqani")
        if not dy or dy in KOSOVE:
            continue
        em = str(it.get("emri") or "")
        if not KONSUM.search(em) or AKSESOR.search(em):
            continue
        madhesia[dy] += 1
        u = em.upper()
        for marka, p in KODET:
            m = re.search(p, u)
            if m:
                k = marka + " " + re.sub(r"[\s\-]", "", m.group(1))
                has[k].add(dy)
                try:
                    v = float(re.sub(r"[^\d.]", "", str(it.get("cmimi"))))
                    if 150 < v < 80000:
                        cmimet[k][dy] = v
                except Exception:
                    pass
                break
    return has, cmimet, madhesia


def lek(v):
    return f"{v:,.0f}".replace(",", ".") + " L"


def main():
    items = lexo()
    if not items:
        return
    has, cmimet, madhesia = nxirr(items)

    try:
        with open(STATE, encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        st = {}
    pa = {k: set(v) for k, v in st.get("has", {}).items()}
    i_pare = not pa

    # 1. Konkurrent ne nishin tone: dikush filloi te mbaje nje kod boshlleku
    pushtuar = []
    for k, makina in BOSHLLEKU.items():
        tani, dikur = has.get(k, set()), pa.get(k, set())
        te_rinj = tani - dikur
        if te_rinj and not i_pare:
            pushtuar.append((k, makina, sorted(te_rinj)))

    # 2. Kode krejt te reja ne treg
    te_reja = [k for k in has if k not in pa and len(has[k]) >= 2] if not i_pare else []

    # 3. Boshlleku qe mbetet i hapur
    hapur = [(k, m) for k, m in BOSHLLEKU.items() if not has.get(k)]
    thuajse = [(k, m) for k, m in BOSHLLEKU.items() if len(has.get(k, ())) == 1]

    msg = []
    if pushtuar:
        msg.append("🚨 DIKUSH HYRI NE NISHIN TONE")
        for k, makina, dyq in pushtuar:
            cm = sorted(cmimet.get(k, {}).values())
            msg.append(f"• {k} — {', '.join(dyq)}" + (f"\n   {lek(cm[0])}" if cm else ""))
            msg.append(f"   {makina}")
        msg.append("")

    if te_reja:
        msg.append(f"🆕 KODE TE REJA NE TREG ({len(te_reja)})")
        for k in sorted(te_reja, key=lambda x: -len(has[x]))[:12]:
            cm = sorted(cmimet.get(k, {}).values())
            msg.append(f"• {k} — {len(has[k])} dyqane" + (f", {lek(cm[0])}" if cm else ""))
        msg.append("")

    # Permbledhja ditore vetem ne nisjen e pare te dites (ora 05:xx UTC)
    ditore = time.gmtime().tm_hour == 5
    if ditore or i_pare:
        msg.append("🕳️ BOSHLLEKU — askush s'i mban ne Shqiperi")
        if hapur:
            for k, m in sorted(hapur):
                msg.append(f"• {k}  →  {m}")
        else:
            msg.append("• asnje — te gjitha u mbuluan")
        if thuajse:
            msg.append("")
            msg.append("🔸 vetem NJE dyqan i mban:")
            for k, m in sorted(thuajse):
                dy = sorted(has[k])[0]
                cm = sorted(cmimet.get(k, {}).values())
                msg.append(f"• {k} — {dy}" + (f", {lek(cm[0])}" if cm else ""))
                msg.append(f"   {m}")
        msg.append("")

        msg.append("🏪 SHITESIT REALE TE KONSUMABLIT")
        for dy, n in madhesia.most_common(6):
            msg.append(f"• {dy}: {n}")
        msg.append("")

        baze = {k for k, s in has.items() if len(s) >= 3}
        msg.append("📭 CFARE I MUNGON SECILIT (nga kodet baze)")
        for dy, n in madhesia.most_common():
            if n < 3:
                continue
            miss = [k for k in baze if dy not in has[k]]
            if miss:
                msg.append(f"• {dy}: i mungojne {len(miss)}")
                msg.append("   " + ", ".join(sorted(miss, key=lambda x: -len(has[x]))[:5]))

    if msg:
        kreu = "📊 RADARI I MUNGESAVE — " + time.strftime("%d.%m.%Y %H:%M")
        telegram(kreu + "\n\n" + "\n".join(msg).strip())

    with open(STATE, "w", encoding="utf-8") as f:
        json.dump({"has": {k: sorted(v) for k, v in has.items()},
                   "kur": time.strftime("%Y-%m-%d %H:%M")}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
