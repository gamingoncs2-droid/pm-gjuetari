"""Raporti ekzekutiv i mengjesit — Telegram / email.

Seksionet:
  🚨 Delta, Vonesa & KPP
  🎯 Tendera & Oferta e Rekomanduar ("Futu me X lekë")
  🛒 Sourcing & Fitimi (max_landed_cost + RFQ kur s'ka kosto)
  ⏳ Mbyllen brenda 7 ditësh
  📡 Gjendja & Mbulimi i të dhënave
"""
from __future__ import annotations

import logging
import os
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date

log = logging.getLogger(__name__)

NDARES = "━" * 12


def lek(v: float | None) -> str:
    return "—" if v is None else f"{v:,.0f} L".replace(",", ".")


@dataclass
class Raporti:
    dita: date
    seksionet: dict[str, list[str]] = field(default_factory=dict)

    def shto(self, seksioni: str, rreshta: list[str]) -> None:
        if rreshta:
            self.seksionet.setdefault(seksioni, []).extend(rreshta)

    @property
    def bosh(self) -> bool:
        return not self.seksionet

    def tekst(self) -> str:
        pj = [f"📋 INTELIGJENCA E PROKURIMIT — {self.dita.strftime('%d.%m.%Y')}"]
        for sek, rr in self.seksionet.items():
            pj.append(f"\n{NDARES}\n{sek}\n\n" + "\n\n".join(rr))
        return "\n".join(pj).strip()


def dergo_telegram(tekst: str, token: str | None = None, chat: str | None = None,
                   copa: int = 3800) -> bool:
    token = token or os.environ.get("TG_TOKEN", "")
    chat = chat or os.environ.get("TG_CHAT", "")
    if not token or not chat:
        print("--- (pa TG_TOKEN/TG_CHAT — raporti do shkonte kështu) ---\n" + tekst)
        return False
    pjeset: list[str] = []
    cope = ""
    for rresht in tekst.split("\n"):
        if len(cope) + len(rresht) + 1 > copa:
            pjeset.append(cope)
            cope = ""
        cope += rresht + "\n"
    if cope.strip():
        pjeset.append(cope)
    ok = True
    for p in pjeset:
        body = urllib.parse.urlencode({"chat_id": chat, "text": p,
                                       "disable_web_page_preview": "true"}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request(
                f"https://api.telegram.org/bot{token}/sendMessage", data=body), timeout=30).read()
        except Exception as e:
            log.error("Telegram: %s", e)
            ok = False
        time.sleep(0.5)
    return ok


# ------------------------------------------------------------ ndertuesit
IKONAT = {
    "E_RE": "🆕", "AFAT_SHTYRE": "⏭️", "AFAT_PERPARA": "⏮️", "FOND_NDRYSHOI": "💰",
    "CPV_NDRYSHOI": "🏷️", "OBJEKT_NDRYSHOI": "✏️", "ANULLUAR": "❌", "PEZULLUAR": "⏸️",
    "FITUES_U_SHPALL": "🏆", "FITUES_NDRYSHOI": "🔄", "VLERE_NDRYSHOI": "💱",
    "VONESE_ANORMALE": "🐌",
}


def rresht_delte(n) -> str:
    ikona = IKONAT.get(n.lloji, "•")
    r = [f"{ikona} {n.lloji.replace('_', ' ').title()} — {n.kategoria}",
         f"     🏛️ {n.autoriteti[:52]}",
         f"     📄 {n.objekti[:70]}"]
    if n.me_pare != "—" or n.tani != "—":
        r.append(f"     {n.me_pare}  →  {n.tani}")
    if n.shenim:
        r.append(f"     ℹ️ {n.shenim}")
    if n.besueshmeria != "High":
        r.append(f"     🔎 besueshmëria: {n.besueshmeria}")
    return "\n".join(r)


def rresht_tenderi(p, oferta, grafi=None, dite: int | None = None, vl=None) -> str:
    r = [f"{p.kategoria}",
         f"📄 {p.objekti[:80]}",
         f"🏛️ {p.autoriteti[:52]}"]
    if vl is not None and vl.eshte_proxy:
        r.append(f"💰 fondi ZYRTAR MUNGON → proxy {lek(vl.fondi)}  {vl.etiketa()}")
        r.append(f"     🧮 {vl.baza}")
        if vl.interval:
            r.append(f"     intervali P25–P75: {lek(vl.interval[0])} – {lek(vl.interval[1])}")
    else:
        r.append(f"💰 fondi {lek(p.fondi)}  [FAKT]")
    if oferta:
        r.append(f"🎯 FUTU ME {lek(oferta.objektiv)}")
        r.append(f"     korridori {lek(oferta.konservator)} – {lek(oferta.agresiv)}")
        s = oferta.shp_aut if (oferta.shp_aut and oferta.shp_aut.n >= 3) else oferta.shp_kat
        if s:
            r.append(f"     P25 {s.p25*100:.0f}% · P50 {s.p50*100:.0f}% · P75 {s.p75*100:.0f}%"
                     f" · P90 {s.p90*100:.0f}%  (n={s.n})")
        r.append(f"     ⚠️ OAV: {oferta.rrezik_oav}")
        r.append(f"     🔎 {oferta.metoda} · besueshmëria {oferta.besueshmeria}")
    if p.mbyllja:
        sa = f"{dite} ditë" if dite is not None else p.mbyllja.strftime("%d.%m.%Y")
        r.append(f"⏰ mbyllet {p.mbyllja.strftime('%d.%m.%Y')} ({sa})")
    if p.oferta_dorezuar:
        r.append(f"👥 {p.oferta_dorezuar} oferta u dorëzuan (FAKT)")
    if grafi:
        kund = grafi.kunder_kujt(p.autoriteti, p.kategoria, n=3)
        if kund:
            r.append("🥊 te ky institucion kanë fituar:")
            for emri, fitore, zbr in kund:
                z = f" · zbritje tipike {zbr*100:.0f}%" if zbr is not None else ""
                r.append(f"     • {emri[:34]} ({fitore}×){z}")
        perq = grafi.perqendrimi(p.autoriteti)
        if perq.get("hhi") is not None and perq.get("tendera", 0) >= 5:
            r.append(f"📊 përqendrimi HHI {perq['hhi']:.2f} · "
                     f"{str(perq.get('dominuesi'))[:26]} mban "
                     f"{(perq.get('pjesa_e_dominuesit') or 0)*100:.0f}% të vlerës")
    return "\n".join(r)


def rresht_sourcing(p, rezultat, bom=None, rfq_rruga: str = "", vl=None) -> str:
    r = [f"{p.kategoria} {p.objekti[:60]}",
         f"🏛️ {p.autoriteti[:48]}"]
    if vl is not None and vl.eshte_proxy:
        r.append(f"⚠️ fondi: {vl.statusi} · {vl.metoda} · besueshmëria {vl.besueshmeria}")
    if bom is not None:
        r.append(f"🧾 specifikimi: {bom.klasa}")
    r.append(f"➡️ VENDIMI: {rezultat.vendimi}")
    if rezultat.kosto is None:
        r.append(f"     kosto maksimale e mallit: {lek(rezultat.kufiri.max_landed_cost)}")
        r.append(f"     (për marzh {rezultat.kufiri.marzh_target*100:.0f}% mbi "
                 f"{lek(rezultat.kufiri.oferta)})")
        for kid, v in rezultat.kufiri.max_buy_price.items():
            r.append(f"     • {kid}: blej deri në {lek(v)}")
    else:
        r.append(f"     kosto {lek(rezultat.kosto.totali)} [{rezultat.kosto.burimi}]"
                 f" · fitim {lek(rezultat.fitimi)}"
                 f" ({(rezultat.marzhi or 0)*100:.0f}%)")
    if bom and bom.zerat:
        kode = sorted({z.kodi for z in bom.zerat if z.kodi})
        marka = sorted({z.marka for z in bom.zerat if z.lloji == "markë e përmendur" and z.marka})
        if kode:
            r.append("     🔩 kode: " + ", ".join(kode[:8]))
        elif marka:
            r.append("     🔩 marka: " + ", ".join(marka[:6]) + " (pa modele publike)")
    if bom and bom.sinjale_te_mbyllura:
        for s in bom.sinjale_te_mbyllura[:3]:
            r.append(f"     🚩 {s}")
    if rezultat.arsyet:
        r.append("     ℹ️ " + "; ".join(rezultat.arsyet[:3]))
    if rfq_rruga:
        r.append(f"     📎 RFQ: {os.path.basename(rfq_rruga)}")
    return "\n".join(r)


def rresht_telemetrie(t: dict) -> str:
    r = ["📡 Burimet:"]
    for v, n in sorted(t.get("vitet", {}).items()):
        r.append(f"     • {v}: {n:,} procedura".replace(",", "."))
    r.append(f"📂 në kategoritë tona: {t.get('te_fushave', 0)}")
    r.append(f"🔓 të hapura tani: {t.get('te_hapura', 0)}")
    if t.get("pa_fond") is not None:
        r.append(f"⚠️ pa Fondi_limit: {t['pa_fond']} nga {t.get('te_hapura', 0)} të hapura "
                 f"({t.get('pa_fond_perqind', 0):.0f}%) — mangësi e APP-së, jo e botit")
    r.append(f"⏳ të mbyllura pa fitues: {t.get('ne_pritje', 0)}")
    pr = t.get("proxy", {})
    if pr:
        r.append("🧮 fondi, si u morr:")
        for m, n in sorted(pr.items(), key=lambda x: -x[1]):
            r.append(f"     • {m}: {n}")
    sp = t.get("spec", {})
    if sp:
        r.append("🧾 specifikimi: " + " · ".join(f"{k.split('_')[0]} {v}" for k, v in sp.items()))
    b = t.get("bom", {})
    if b:
        r.append(f"🔩 BOM: {b.get('me_kode', 0)} me kode · {b.get('vetem_marke', 0)} vetëm markë · "
                 f"{b.get('bosh', 0)} pa specifikim")
    r.append(f"💶 kuota të futura nga ti: {t.get('kuota', 0)}")
    mungesa = t.get("mungesa", [])
    if mungesa:
        r.append("🚫 s'arrihen nga sistemi:")
        for m in mungesa:
            r.append(f"     • {m}")
    return "\n".join(r)
