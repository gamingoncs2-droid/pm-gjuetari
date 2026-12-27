#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Afër majës — teknoservis.al

Pyetja që i përgjigjet: ku jemi aq pranë sa një shtytje e vogël sjell punë?

Një kërkim në pozicionin 8 na sheh, po nuk na klikon. Një kërkim në
pozicionin 30 as që na sheh. Prandaj puna nuk duhet shpërndarë kudo —
duhet aty ku jemi tashmë në faqen e parë ose në prag të saj.

Raporti nuk parashikon sa klikime do të vijnë. Nuk e dimë dhe nuk e
shpikim. Tregon vetëm atë që ka ndodhur: sa veta e panë, sa klikuan,
në ç'pozicion ishim, dhe cila faqe doli.

Punon mbi Search Console. Nuk gërvisht asgjë.
"""
import os, json, datetime, collections

SITE      = os.environ.get("GSC_SITE") or "sc-domain:teknoservis.al"
SA_JSON   = os.environ.get("GCP_SA_JSON", "")
DITE      = 90

# Pragjet. Nën 5 shfaqje në 90 ditë s'ka ende të dhëna për të gjykuar.
MIN_SHFAQJE   = 5
POZ_MIN       = 3.0     # mbi pozicionin 3 ka vend për t'u ngjitur
POZ_MAX       = 20.0    # mbi 20 është shumë larg për një shtytje të vogël
PRAGU_I_AFERT = 10.0    # brenda kësaj quhet "faqja e parë"

DALJA = "data/afer_majes.json"


def klienti():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    creds = service_account.Credentials.from_service_account_info(
        json.loads(SA_JSON),
        scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return build("searchconsole", "v1", credentials=creds, cache_discovery=False)


def merr(svc, nga, deri, dimensionet, rreshta=25000):
    """Merr të gjitha rreshtat, faqe pas faqeje."""
    out, fillimi = [], 0
    while True:
        trupi = {"startDate": nga, "endDate": deri, "dimensions": dimensionet,
                 "rowLimit": min(rreshta, 25000), "startRow": fillimi,
                 "dataState": "all"}
        r = svc.searchanalytics().query(siteUrl=SITE, body=trupi).execute()
        rr = r.get("rows", [])
        out.extend(rr)
        if len(rr) < 25000:
            break
        fillimi += len(rr)
        if fillimi >= 100000:
            break
    return out


def shteg(url: str) -> str:
    for p in ("https://teknoservis.al", "http://teknoservis.al",
              "https://www.teknoservis.al"):
        if url.startswith(p):
            return url[len(p):] or "/"
    return url


def main() -> int:
    if not SA_JSON:
        print("Pa GCP_SA_JSON — s'bëhet dot.")
        return 1

    sot = datetime.date.today()
    deri = (sot - datetime.timedelta(days=3)).isoformat()   # GSC vonon ~2-3 ditë
    nga = (sot - datetime.timedelta(days=DITE + 3)).isoformat()

    svc = klienti()

    # Nje pamje per faqe: a eshte problemi pozicioni apo fjalia qe shkruajme?
    sipas_faqes = []
    for r in merr(svc, nga, deri, ["page"]):
        sipas_faqes.append((
            shteg(r["keys"][0]),
            int(r.get("impressions", 0)),
            int(r.get("clicks", 0)),
            float(r.get("position", 0)),
        ))
    sipas_faqes.sort(key=lambda x: -x[1])

    rreshtat = merr(svc, nga, deri, ["query", "page"])
    print(f"rreshta nga Search Console: {len(rreshtat)}")

    afer, tashme_lart, larg = [], [], 0
    for r in rreshtat:
        kerkimi, faqja = r["keys"][0], shteg(r["keys"][1])
        shf = int(r.get("impressions", 0))
        klik = int(r.get("clicks", 0))
        poz = float(r.get("position", 0))
        if shf < MIN_SHFAQJE:
            continue
        if poz <= POZ_MIN:
            tashme_lart.append((kerkimi, faqja, shf, klik, poz))
            continue
        if poz > POZ_MAX:
            larg += 1
            continue
        afer.append((kerkimi, faqja, shf, klik, poz))

    # Rendit sipas asaj që humbasim: sa veta na panë pa na klikuar.
    afer.sort(key=lambda x: -(x[2] - x[3]))
    tashme_lart.sort(key=lambda x: -x[2])

    # Sa faqe ndajnë të njëjtin kërkim — shenjë se po konkurrojmë me veten
    nga_kerkimi = collections.defaultdict(set)
    for kerkimi, faqja, *_ in afer + tashme_lart:
        nga_kerkimi[kerkimi].add(faqja)
    vetevrasje = {k: sorted(v) for k, v in nga_kerkimi.items() if len(v) > 1}

    r = []
    r.append(f"AFËR MAJËS — {DITE} ditë ({nga} → {deri})")
    r.append("")
    r.append(f"  afër majës (poz. {POZ_MIN:.0f}–{POZ_MAX:.0f}): {len(afer)} kërkime")
    r.append(f"  tashmë lart (poz. ≤{POZ_MIN:.0f}):        {len(tashme_lart)} kërkime")
    r.append(f"  shumë larg (poz. >{POZ_MAX:.0f}):          {larg} kërkime")
    r.append("")

    brenda = [x for x in afer if x[4] <= PRAGU_I_AFERT]
    jashte = [x for x in afer if x[4] > PRAGU_I_AFERT]

    r.append(f"── Në faqen e parë, po pa klikime ({len(brenda)}) ──")
    r.append("Këta na shohin tashmë. Titulli dhe përshkrimi vendosin a na klikojnë.")
    r.append("")
    for kerkimi, faqja, shf, klik, poz in brenda[:25]:
        r.append(f"  poz {poz:4.1f} · {shf:4} panë · {klik:2} klikuan   “{kerkimi}”")
        r.append(f"             {faqja}")
    r.append("")

    r.append(f"── Në prag të faqes së parë ({len(jashte)}) ──")
    r.append("Këta duan përmbajtje më të fortë te faqja, jo vetëm titull.")
    r.append("")
    for kerkimi, faqja, shf, klik, poz in jashte[:20]:
        r.append(f"  poz {poz:4.1f} · {shf:4} panë · {klik:2} klikuan   “{kerkimi}”")
        r.append(f"             {faqja}")

    if vetevrasje:
        r.append("")
        r.append(f"── Kërkime ku dalim me disa faqe ({len(vetevrasje)}) ──")
        r.append("Google-i duhet të zgjedhë një; kur ngatërrohet, na ul të dyja.")
        r.append("")
        for k, faqet in sorted(vetevrasje.items())[:12]:
            r.append(f"  “{k}”")
            for f in faqet:
                r.append(f"       {f}")

    r.append("")
    r.append("── Faqet me shumë shfaqje po pa klikime ──")
    r.append("Pozicioni tregon ç'duhet ndrequr: nën 10 faji është fjalia jonë;")
    r.append("mbi 15 faji është renditja, dhe fjalia s'e ndryshon dot.")
    r.append("")
    for shtegu, shf, klik, poz in sipas_faqes[:30]:
        if klik == 0 and shf >= 10:
            faji = "fjalia jonë" if poz <= 10 else ("kufi" if poz <= 15 else "renditja")
            r.append(f"  {shf:4} panë · 0 klikuan · poz {poz:5.1f} → {faji:12} {shtegu}")
    r.append("")
    r.append("── 12 faqet me më shumë shfaqje ──")
    for shtegu, shf, klik, poz in sipas_faqes[:12]:
        r.append(f"  {shf:4} panë · {klik:3} klikuan · poz {poz:5.1f}  {shtegu}")

    teksti = "\n".join(r)
    print(teksti)

    os.makedirs("data", exist_ok=True)
    with open(DALJA, "w", encoding="utf-8") as f:
        json.dump({
            "nga": nga, "deri": deri,
            "ne_faqen_e_pare_pa_klikime": [
                {"kerkimi": a, "faqja": b, "shfaqje": c, "klikime": d, "pozicioni": round(e, 1)}
                for a, b, c, d, e in brenda],
            "ne_prag": [
                {"kerkimi": a, "faqja": b, "shfaqje": c, "klikime": d, "pozicioni": round(e, 1)}
                for a, b, c, d, e in jashte],
            "tashme_lart": [
                {"kerkimi": a, "faqja": b, "shfaqje": c, "klikime": d, "pozicioni": round(e, 1)}
                for a, b, c, d, e in tashme_lart[:60]],
            "sipas_faqes": [
                {"faqja": a, "shfaqje": b, "klikime": c, "pozicioni": round(d, 1)}
                for a, b, c, d in sipas_faqes[:120]],
            "me_disa_faqe": vetevrasje,
        }, f, ensure_ascii=False, indent=1)

    with open("AFER-MAJES.txt", "w", encoding="utf-8") as f:
        f.write(teksti + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
