#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Radari i renditjes — teknoservis.al
Merr të dhënat nga Google Search Console dhe dërgon përmbledhjen në Telegram.
Punon çdo ditë në GitHub Actions. Nuk gërvisht asgjë: përdor API-n zyrtare.
"""
import os, re, json, datetime, urllib.parse, urllib.request, sys

SITE      = os.environ.get("GSC_SITE") or "https://teknoservis.al/"
TOKEN     = os.environ.get("TELEGRAM_TOKEN") or os.environ["TG_TOKEN"]
CHAT      = os.environ.get("TELEGRAM_CHAT_ID") or os.environ["TG_CHAT"]
SA_JSON   = os.environ.get("GCP_SA_JSON", "")
STATE     = "radari_gjendja.json"   # i veçantë nga gjendja.json e tenderave
TOP_N     = 15          # sa fjalë të shfaqen
MIN_IMPR  = 3           # injoro fjalët me më pak se kaq shfaqje

# ---------- Google ----------
def gsc_client():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    info = json.loads(SA_JSON)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return build("searchconsole", "v1", credentials=creds, cache_discovery=False)

def merr(svc, nga, deri, dimensionet, rreshta=500):
    body = {"startDate": nga, "endDate": deri, "dimensions": dimensionet,
            "rowLimit": rreshta, "dataState": "all"}
    r = svc.searchanalytics().query(siteUrl=SITE, body=body).execute()
    return r.get("rows", [])

# ---------- ndihmëse ----------
def ngarko():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}

def ruaj(d):
    json.dump(d, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def shigjeta(tani, more):
    if more is None:
        return "·"
    d = more - tani            # pozicioni: më i vogël = më mirë
    if d >= 1:   return "↑%.0f" % d
    if d <= -1:  return "↓%.0f" % abs(d)
    return "="

def dergo(tekst):
    url = "https://api.telegram.org/bot%s/sendMessage" % TOKEN
    data = urllib.parse.urlencode({
        "chat_id": CHAT, "text": tekst,
        "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=30) as r:
        return r.status


# ---------- faqet e sajtit ----------
import unicodedata

NDALESA = set("""ne te ne per me nga dhe apo ose si sa ku kur cfare çfarë nje një
i e te të a ai ajo tirane tiranë tirana shqiperi shqipëri al com www http https""".split())

def pa_theks(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("ç", "c").replace("ë", "e")

def fjale_kuptimplota(q):
    return [w for w in re.findall(r"[a-zçë0-9]+", q.lower())
            if len(w) > 3 and pa_theks(w) not in {pa_theks(x) for x in NDALESA}]

def slugs_e_sajtit():
    """Merr listën e faqeve nga sitemap-i. Nëse dështon, kthen listë bosh."""
    try:
        req = urllib.request.Request(
            SITE.rstrip("/") + "/sitemap-0.xml",
            headers={"User-Agent": "radari/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            xml = r.read().decode("utf-8", "replace")
        return [pa_theks(u) for u in re.findall(r"<loc>([^<]+)</loc>", xml)]
    except Exception:
        return []

def ka_faqe(q, slugs):
    """A ka faqe që e mbulon këtë kërkim?"""
    fj = [pa_theks(w) for w in fjale_kuptimplota(q)]
    if not fj or not slugs:
        return True
    kryesore = fj[:2]
    return any(all(w in s for w in kryesore) for s in slugs)

def krahaso(svc, dit=28):
    """Kthen (tani, para) si fjalorë me klikime, shfaqje, pozicion."""
    fund  = datetime.date.today() - datetime.timedelta(days=2)
    n1, d1 = fund - datetime.timedelta(days=dit - 1), fund
    d2 = n1 - datetime.timedelta(days=1)
    n2 = d2 - datetime.timedelta(days=dit - 1)
    def total(a, b):
        rows = merr(svc, a.isoformat(), b.isoformat(), ["query"], 1000)
        k = sum(r["clicks"] for r in rows)
        i = sum(r["impressions"] for r in rows)
        p = sum(r["position"] * r["impressions"] for r in rows) / max(i, 1)
        return {"klik": k, "shf": i, "poz": p, "fjale": len(rows),
                "rows": {r["keys"][0]: r for r in rows}}
    return total(n1, d1), total(n2, d2)

def perqindje(tani, para):
    if not para:
        return "—"
    d = (tani - para) / para * 100
    return "%+.0f%%" % d

# ---------- raporti ----------
def main():
    if not SA_JSON.strip():
        print("Mungon GCP_SA_JSON te GitHub Secrets — radari i renditjes s'mund të punojë ende."); return
    sot   = datetime.date.today()
    deri  = sot - datetime.timedelta(days=2)      # GSC vonon ~2 ditë
    nga   = deri - datetime.timedelta(days=6)     # dritare 7-ditore

    svc = gsc_client()
    fjalet = merr(svc, nga.isoformat(), deri.isoformat(), ["query"])
    faqet  = merr(svc, nga.isoformat(), deri.isoformat(), ["page"], 100)

    if not fjalet:
        dergo("<b>Radari i renditjes</b>\nAsnjë e dhënë ende nga Search Console. "
              "Nëse faqja është verifikuar sot, të dhënat fillojnë pas 2–3 ditësh.")
        return

    gj = ngarko()
    e_vjeter = gj.get("fjalet", {})

    fjalet = [r for r in fjalet if r["impressions"] >= MIN_IMPR]
    fjalet.sort(key=lambda r: -r["impressions"])

    rreshta = []
    for r in fjalet[:TOP_N]:
        q   = r["keys"][0]
        poz = r["position"]
        sh  = shigjeta(poz, e_vjeter.get(q))
        rreshta.append("%2d. <b>%.1f</b> %s  %s  <i>%d shf · %d klik</i>"
                       % (len(rreshta) + 1, poz, sh, q, r["impressions"], r["clicks"]))

    # fjalë të reja që s'ishin javën e kaluar
    te_reja = [r["keys"][0] for r in fjalet[:60] if r["keys"][0] not in e_vjeter][:6]

    # mundësi: faqja e parë por pa klikime
    mundesi = [r for r in fjalet
               if 4 <= r["position"] <= 20 and r["impressions"] >= 10 and r["clicks"] == 0][:5]

    tot_k = sum(r["clicks"] for r in fjalet)
    tot_i = sum(r["impressions"] for r in fjalet)
    poz_m = sum(r["position"] * r["impressions"] for r in fjalet) / max(tot_i, 1)

    t = ["<b>Radari i renditjes — teknoservis.al</b>",
         "<i>%s deri %s</i>" % (nga.strftime("%d.%m"), deri.strftime("%d.%m")),
         "",
         "%d klikime · %d shfaqje · pozicioni mesatar %.1f" % (tot_k, tot_i, poz_m),
         "", "<b>Fjalët kryesore</b>"] + rreshta

    if te_reja:
        t += ["", "<b>Fjalë të reja</b>", ", ".join(te_reja)]

    if mundesi:
        t += ["", "<b>Dalin por nuk klikohen</b> — ndrysho titullin"]
        t += ["• %s (poz. %.0f, %d shfaqje)" % (r["keys"][0], r["position"], r["impressions"])
              for r in mundesi]

    if faqet:
        faqet.sort(key=lambda r: -r["clicks"])
        t += ["", "<b>Faqet me më shumë klikime</b>"]
        t += ["• %s — %d" % (r["keys"][0].replace("https://teknoservis.al", ""), r["clicks"])
              for r in faqet[:5] if r["clicks"] > 0]

    # ---- progresi 28 ditë kundrejt 28 të mëparshmeve ----
    try:
        tani, para = krahaso(svc)
        t += ["", "<b>Progresi — 28 ditë kundrejt 28 të mëparshmeve</b>",
              "Klikime: %d (%s)" % (tani["klik"], perqindje(tani["klik"], para["klik"])),
              "Shfaqje: %d (%s)" % (tani["shf"], perqindje(tani["shf"], para["shf"])),
              "Pozicioni mesatar: %.1f (ishte %.1f)" % (tani["poz"], para["poz"]),
              "Fjalë ku dalim: %d (ishte %d)" % (tani["fjale"], para["fjale"])]

        # fjalët që po rriten më shumë
        rritje = []
        for q, r in tani["rows"].items():
            v = para["rows"].get(q)
            d = r["impressions"] - (v["impressions"] if v else 0)
            if d >= 5:
                rritje.append((d, q, r["impressions"], r["position"]))
        rritje.sort(reverse=True)
        if rritje:
            t += ["", "<b>Fjalë në rritje</b>"]
            t += ["• %s  +%d shfaqje (poz. %.0f)" % (q, d, p) for d, q, _, p in rritje[:5]]
    except Exception as e:
        t += ["", "<i>Progresi nuk u llogarit: %s</i>" % str(e)[:80]]

    # ---- kërkime pa faqe përkatëse ----
    try:
        slugs = slugs_e_sajtit()
        mungojne = [r for r in fjalet[:80]
                    if r["impressions"] >= 5 and not ka_faqe(r["keys"][0], slugs)]
        if mungojne:
            t += ["", "<b>Kërkohen, por s'kemi faqe për to</b>"]
            t += ["• %s — %d shfaqje, poz. %.0f"
                  % (r["keys"][0], r["impressions"], r["position"]) for r in mungojne[:6]]
            t += ["<i>Këtu fitohet më shpejt: një faqe e re për secilën.</i>"]
    except Exception:
        pass

    dergo("\n".join(t)[:4000])

    gj["fjalet"] = {r["keys"][0]: r["position"] for r in fjalet[:120]}
    gj["perditesuar"] = deri.isoformat()
    ruaj(gj)
    print("U dërgua. Fjalë:", len(fjalet), "Klikime:", tot_k)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        try:
            dergo("<b>Radari i renditjes — gabim</b>\n<code>%s</code>" % str(e)[:300])
        finally:
            raise
