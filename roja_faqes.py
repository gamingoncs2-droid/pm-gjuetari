#!/usr/bin/env python3
"""Rojtari i faqes teknoservis.al.

Kontrollon çdo orë nëse faqja punon, sa ditë i kanë mbetur certifikatës,
sa faqe ka sitemap-i dhe nëse faqet kryesore përgjigjen. Njofton në Telegram
vetëm kur diçka prishet ose kur rregullohet — jo çdo orë.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import socket
import ssl
import sys
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

TOKEN = os.environ.get("TG_TOKEN") or os.environ.get("TELEGRAM_TOKEN", "")
CHAT = os.environ.get("TG_CHAT") or os.environ.get("TELEGRAM_CHAT", "")

HOST = "teknoservis.al"
BAZA = f"https://{HOST}"
SITEMAP = f"{BAZA}/sitemap-index.xml"
GJENDJA = "data/roja_faqes.json"

# Faqet qe sjellin pune — nese bie njera prej ketyre, humbet klient.
FAQET = [
    "/",
    "/servis-printerash-tirane/",
    "/riparim-laptopesh-tirane/",
    "/riparim-fotokopjesh-tirane/",
    "/kontrata-mirembajtje-printerash/",
    "/toner-dhe-konsumabel-tirane/",
    "/kodet-e-gabimit/",
    "/diagnoza/",
    "/llogaritesi-i-kostos/",
    "/cmimet/",
    "/kontakt/",
    "/rreth-nesh/",
    # faqet qe i kane butonat e postimeve te Google mbi vete
    "/bllokim-letre-printeri/",
    "/printeri-nuk-printon/",
    "/printeri-eshte-offline/",
    "/fotokopja-del-e-erret-ose-e-zbehte/",
    "/servis-epson-tirane/",
]

KOHA_MAX = 8.0          # sekonda; me shume se kaq quhet e ngadalte
SSL_KUJDES = 21         # dite para skadimit te certifikates
RENIE_SITEMAP = 3       # sa faqe mund te bien pa alarmuar
GOD = 2                 # sa here rresht duhet te deshtoje para se te njoftoje


def merr(url: str, timeout: float = 20.0):
    """Kthen (status, sekonda, gjatesia) ose (0, sekonda, 0) kur deshton."""
    kerkesa = urllib.request.Request(
        url,
        headers={"User-Agent": "roja-teknoservis/1.0 (+https://teknoservis.al)"},
        method="GET",
    )
    nisi = time.monotonic()
    try:
        with urllib.request.urlopen(kerkesa, timeout=timeout) as pergjigjja:
            trupi = pergjigjja.read()
            return pergjigjja.status, time.monotonic() - nisi, len(trupi)
    except urllib.error.HTTPError as gabimi:
        return gabimi.code, time.monotonic() - nisi, 0
    except Exception:
        return 0, time.monotonic() - nisi, 0


def ditet_e_certifikates(host: str) -> int | None:
    """Sa dite i kane mbetur certifikates; None kur nuk lexohet dot."""
    try:
        konteksti = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=15) as priza:
            with konteksti.wrap_socket(priza, server_hostname=host) as e_sigurt:
                deshmia = e_sigurt.getpeercert()
        skadon = dt.datetime.strptime(deshmia["notAfter"], "%b %d %H:%M:%S %Y %Z")
        skadon = skadon.replace(tzinfo=dt.timezone.utc)
        return (skadon - dt.datetime.now(dt.timezone.utc)).days
    except Exception:
        return None


def numri_i_faqeve() -> int | None:
    """Sa adresa ka sitemap-i, duke ndjekur edhe sitemap-at e brendshem."""
    try:
        kerkesa = urllib.request.Request(
            SITEMAP, headers={"User-Agent": "roja-teknoservis/1.0"}
        )
        with urllib.request.urlopen(kerkesa, timeout=25) as pergjigjja:
            rrenja = ET.fromstring(pergjigjja.read())
    except Exception:
        return None

    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    femijet = [e.text.strip() for e in rrenja.findall(".//s:sitemap/s:loc", ns) if e.text]
    if not femijet:
        return len(rrenja.findall(".//s:url/s:loc", ns))

    gjithsej = 0
    for adresa in femijet:
        try:
            kerkesa = urllib.request.Request(
                adresa, headers={"User-Agent": "roja-teknoservis/1.0"}
            )
            with urllib.request.urlopen(kerkesa, timeout=25) as pergjigjja:
                nen_rrenja = ET.fromstring(pergjigjja.read())
            gjithsej += len(nen_rrenja.findall(".//s:url/s:loc", ns))
        except Exception:
            return None
    return gjithsej


def lexo_gjendjen() -> dict:
    try:
        with open(GJENDJA, encoding="utf-8") as skedari:
            return json.load(skedari)
    except Exception:
        return {}


def ruaj_gjendjen(gjendja: dict) -> None:
    os.makedirs(os.path.dirname(GJENDJA), exist_ok=True)
    with open(GJENDJA, "w", encoding="utf-8") as skedari:
        json.dump(gjendja, skedari, ensure_ascii=False, indent=1, sort_keys=True)


def dergo(teksti: str) -> None:
    if not (TOKEN and CHAT):
        print("Pa Telegram — po e shtyp vetem ketu:\n" + teksti)
        return
    try:
        import urllib.parse

        te_dhenat = urllib.parse.urlencode(
            {
                "chat_id": CHAT,
                "text": teksti,
                "parse_mode": "HTML",
                "disable_web_page_preview": "true",
            }
        ).encode()
        urllib.request.urlopen(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage", te_dhenat, timeout=25
        ).read()
    except Exception as gabimi:
        print(f"Telegrami nuk shkoi: {gabimi}", file=sys.stderr)


def main() -> int:
    gjendja = lexo_gjendjen()
    goditjet = gjendja.get("goditjet", {})
    probleme_te_hapura = set(gjendja.get("te_hapura", []))

    te_reja: list[str] = []      # probleme qe sapo u shfaqen
    te_mbyllura: list[str] = []  # probleme qe u rregulluan

    def shenjo(celesi: str, ka_problem: bool, pershkrimi: str, menjehere: bool = False) -> None:
        numri = goditjet.get(celesi, 0)
        if ka_problem:
            numri += 1
            goditjet[celesi] = numri
            kufiri = 1 if menjehere else GOD
            if numri >= kufiri and celesi not in probleme_te_hapura:
                probleme_te_hapura.add(celesi)
                te_reja.append(pershkrimi)
        else:
            goditjet[celesi] = 0
            if celesi in probleme_te_hapura:
                probleme_te_hapura.discard(celesi)
                te_mbyllura.append(celesi)

    # 1. Faqet
    te_ngadalta = 0
    for shtegu in FAQET:
        adresa = BAZA + shtegu
        status, sekonda, gjatesia = merr(adresa)
        emri = shtegu if shtegu != "/" else "/ (kryefaqja)"
        # Kryefaqja njoftohet qe heren e pare; te tjerat duan dy radhe rresht.
        kryesore = shtegu == "/"
        if status != 200:
            shenjo(
                f"faqe:{shtegu}",
                True,
                f"❌ {emri} — përgjigjet me {status or 'asgjë'}",
                menjehere=kryesore,
            )
        elif gjatesia < 1000:
            shenjo(
                f"faqe:{shtegu}",
                True,
                f"⚠️ {emri} — hapet po del bosh",
                menjehere=kryesore,
            )
        else:
            shenjo(f"faqe:{shtegu}", False, "")
            if sekonda > KOHA_MAX:
                te_ngadalta += 1

    shenjo(
        "ngadalesi",
        te_ngadalta >= 3,
        f"🐢 Faqja është e ngadaltë — {te_ngadalta} faqe mbi {KOHA_MAX:.0f} sekonda",
    )

    # 2. Certifikata
    ditet = ditet_e_certifikates(HOST)
    if ditet is None:
        shenjo("ssl", True, "🔒 Certifikata nuk lexohet dot — faqja mund të dalë 'e pasigurt'")
    else:
        shenjo(
            "ssl",
            ditet <= SSL_KUJDES,
            f"🔒 Certifikata skadon për {ditet} ditë — pas saj Chrome e shënon faqen si të pasigurt",
        )

    # 3. Sitemap-i
    faqe_tani = numri_i_faqeve()
    faqe_me_pare = gjendja.get("faqe")
    if faqe_tani is None:
        shenjo("sitemap", True, "🗺️ Sitemap-i nuk hapet — Google s'i gjen dot faqet e reja")
    else:
        shenjo("sitemap", False, "")
        if isinstance(faqe_me_pare, int) and faqe_tani < faqe_me_pare - RENIE_SITEMAP:
            te_reja.append(
                f"🗺️ Sitemap-i ra nga {faqe_me_pare} në {faqe_tani} faqe — "
                f"{faqe_me_pare - faqe_tani} faqe u zhdukën"
            )
        gjendja["faqe"] = faqe_tani

    # 4. Njoftimi
    tani = dt.datetime.now(dt.timezone.utc).astimezone(
        dt.timezone(dt.timedelta(hours=1))
    )
    if te_reja:
        teksti = "<b>Roja e faqes</b>\n\n" + "\n".join(te_reja)
        teksti += f"\n\n<i>{tani:%d.%m.%Y %H:%M}</i>"
        dergo(teksti)
    if te_mbyllura:
        dergo(
            f"<b>Roja e faqes</b>\n\n✅ U rregullua ({len(te_mbyllura)} gjëra).\n"
            f"<i>{tani:%d.%m.%Y %H:%M}</i>"
        )

    # Njehere ne jave, te henen ne mengjes, nje fjali qe gjithcka eshte ne rregull.
    celesi_javor = tani.strftime("%G-W%V")
    if (
        tani.weekday() == 0
        and 7 <= tani.hour <= 10
        and gjendja.get("javore") != celesi_javor
        and not probleme_te_hapura
    ):
        gjendja["javore"] = celesi_javor
        dergo(
            f"<b>Roja e faqes</b>\n\n✅ Java kaloi pa asnjë problem.\n"
            f"{len(FAQET)} faqe kontrollohen çdo orë · {faqe_tani or '?'} faqe te Google · "
            f"certifikata edhe {ditet if ditet is not None else '?'} ditë"
        )

    gjendja["goditjet"] = {k: v for k, v in goditjet.items() if v}
    gjendja["te_hapura"] = sorted(probleme_te_hapura)
    gjendja["kontrolli_i_fundit"] = tani.isoformat(timespec="seconds")
    ruaj_gjendjen(gjendja)

    print(
        f"{tani:%d.%m %H:%M} · faqe te kontrolluara: {len(FAQET)} · "
        f"probleme te hapura: {len(probleme_te_hapura)} · sitemap: {faqe_tani} · ssl: {ditet}d"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
