#!/usr/bin/env python3
"""Hap dokumentet e ÇDO tenderi në fushën tonë, jo vetëm të atyre të hapurve.

Regjistri zyrtar (app_*.csv) na jep numrin e referencës së 6.589 tenderave.
Ky program i kërkon një nga një, hap dokumentet dhe nxjerr artikujt.

Ndahet në pjesë që punojnë njëkohësisht:
    PJESA=0 PJESET=6 python3 tregu_plote.py
Secila pjesë shkruan skedarin e vet, pra nuk përplasen me njëra-tjetrën.
"""
import csv
import io
import json
import os
import re
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tregu

RRUGA = os.path.dirname(os.path.abspath(__file__))
PJESA = int(os.environ.get("PJESA", "0"))
PJESET = int(os.environ.get("PJESET", "1"))
KUFIRI = int(os.environ.get("KUFIRI", "0"))  # 0 = pa kufi
DALJA = os.path.join(RRUGA, "pjeset", f"pjesa-{PJESA}.json")

FUSHA = re.compile(
    r"toner|bojra|boj[ëe]|fotokopj|printim|printer|skaner|skanim|kancelari|"
    r"pjes[ëe]\s+k[ëe]mbimi|materiale\s+zyre|kartridg|cartridge|riparim.*(printer|fotokopj)|"
    r"mir[ëe]mbajtje.*(printer|fotokopj|pajisje)", re.I)


def referencat():
    """Çdo tender i fushës sonë nga regjistri zyrtar, me të dhënat e çmimit."""
    out, pare = [], set()
    for vit in (2024, 2025, 2026):
        p = os.path.join(RRUGA, f"app_{vit}.csv")
        if not os.path.exists(p):
            continue
        for x in csv.DictReader(io.open(p, encoding="utf-8-sig")):
            ref = (x.get("Numri_i_references") or "").strip()
            obj = x.get("Objekti_i_prokurimit") or ""
            cpv = x.get("Kodet_CPV") or ""
            if not ref or ref in pare:
                continue
            if not (FUSHA.search(obj) or any(k in cpv for k in tregu.KODET)):
                continue
            pare.add(ref)
            out.append({
                "referenca": ref,
                "autoriteti": (x.get("Autoriteti_kontraktues") or "").strip(),
                "objekti": obj.strip(),
                "fondi": (x.get("Fondi_limit") or "").strip(),
                "fituesi": (x.get("Fituesi") or "").strip(),
                "nipt": (x.get("NIPT_i_fituesit") or "").strip(),
                "vlera": (x.get("Vlera_e_fituesit") or "").strip(),
                "oferta": (x.get("Numri_i_ofertave_te_dorezuara") or "").strip(),
                "kualifikuar": (x.get("Numri_i_ofertave_te_kualifikuara") or "").strip(),
                "mbyllet": (x.get("Data_e_mbylljes") or "").strip(),
                "cpv": cpv.strip(),
            })
    out.sort(key=lambda r: r["referenca"])
    return [r for i, r in enumerate(out) if i % PJESET == PJESA]


def kerko(s, ref, celesat_tani, faqja):
    """Kërkon një referencë të vetme dhe kthen tenderat e gjetur."""
    tok, uf = celesat_tani
    fusha = {"TenderSubject": "", "ContractAuthorityName": "", "ContractAuthorityID": "",
             "ReferenceNumber": ref, "DateFrom": "", "DateTo": "30.12.9999",
             "FundFrom": "", "FundTo": "", "CPV": "", "ContractTypeID": "",
             "ProcedureID": "", "__RequestVerificationToken": tok, "ufprt": uf}
    p = s.post(faqja, files={k: (None, v) for k, v in fusha.items()}, timeout=120)
    return list(tregu.nga_faqja(p.text)), p.text


def main():
    lista = referencat()
    if KUFIRI:
        lista = lista[:KUFIRI]
    print(f"pjesa {PJESA}/{PJESET}: {len(lista)} tendera për t'u hapur", flush=True)
    os.makedirs(os.path.dirname(DALJA), exist_ok=True)
    os.makedirs(os.path.join(RRUGA, "dok_plote"), exist_ok=True)

    # çfarë është bërë më parë nuk ribëhet
    bere = {}
    if os.path.exists(DALJA):
        try:
            bere = {t["referenca"]: t for t in json.load(io.open(DALJA, encoding="utf-8"))}
        except Exception:
            bere = {}
    print(f"   {len(bere)} tashmë të lexuar më parë", flush=True)

    s = tregu.seanca()
    dalje = list(bere.values())
    celesat_tani = None
    faqja = tregu.FAQJA
    nga_arkiva = 0

    for i, rr in enumerate(lista, 1):
        if rr["referenca"] in bere:
            continue
        try:
            if celesat_tani is None or i % 40 == 0:
                g = s.get(faqja, timeout=90)
                celesat_tani = tregu.celesat(g.text)
                if not celesat_tani:
                    print("   s'u morën çelësat, pritje", flush=True)
                    time.sleep(20)
                    continue
                time.sleep(1.0)

            gjetur, txt = kerko(s, rr["referenca"], celesat_tani, faqja)
            if not gjetur and faqja == tregu.FAQJA:
                # tenderat e mbyllur rrinë në arkivë, me çelësat e vet
                g = s.get(tregu.ARKIVA, timeout=90)
                c2 = tregu.celesat(g.text)
                if c2:
                    gjetur, txt = kerko(s, rr["referenca"], c2, tregu.ARKIVA)
                    if gjetur:
                        nga_arkiva += 1

            artikuj = []
            for t in gjetur:
                n_dok = 0
                for emri, adresa in t.get("dokumente", []):
                    if not emri.lower().endswith((".docx", ".doc", ".pdf")):
                        continue
                    if not re.search(r"dst|specifik|preventiv|kriter|ftes|shtoj|formular",
                                     emri, re.I):
                        continue
                    if n_dok >= 4:
                        break
                    rruga_dok = os.path.join(
                        "dok_plote",
                        re.sub(r"[^A-Za-z0-9._-]", "_", rr["referenca"] + "_" + emri)[:90])
                    try:
                        d = s.get(adresa, timeout=180)
                        io.open(rruga_dok, "wb").write(d.content)
                        n_dok += 1
                        artikuj += [{"kodi": k, "emri": e, "sasia": sa, "dokumenti": emri}
                                    for k, e, sa in tregu.artikujt(rruga_dok)]
                        os.remove(rruga_dok)
                    except Exception as e:
                        print(f"   dok {emri[:30]}: {e}", flush=True)
                        if os.path.exists(rruga_dok):
                            os.remove(rruga_dok)
                    time.sleep(0.6)

            rr["artikuj"] = artikuj
            rr["cn"] = gjetur[0].get("cn") if gjetur else None
            dalje.append(rr)
            bere[rr["referenca"]] = rr

            if i % 25 == 0 or i == len(lista):
                json.dump(dalje, io.open(DALJA, "w", encoding="utf-8"),
                          ensure_ascii=False)
                me_artikuj = sum(1 for x in dalje if x.get("artikuj"))
                print(f"   {i}/{len(lista)} · {len(dalje)} të ruajtur · "
                      f"{me_artikuj} me artikuj · {nga_arkiva} nga arkiva", flush=True)
            time.sleep(0.8)
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"   {rr['referenca']}: {e}", flush=True)
            traceback.print_exc()
            time.sleep(3)
            celesat_tani = None

    json.dump(dalje, io.open(DALJA, "w", encoding="utf-8"), ensure_ascii=False)
    artikuj = sum(len(x.get("artikuj") or []) for x in dalje)
    print(f"pjesa {PJESA}: {len(dalje)} tendera, {artikuj} artikuj → {DALJA}", flush=True)


if __name__ == "__main__":
    main()
