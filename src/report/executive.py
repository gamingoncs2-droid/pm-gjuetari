"""Raporti i mengjesit — i shkruar per t'u lexuar ne telefon, jo per inxhinier.

Rregullat e ketij moduli:
  • Pa kode teknike. "NEEDS_COST_INPUT" behet "Prit cmimin e furnitorit".
  • Pa percentila ne tekst. "P50 46%" behet "ketu zakonisht fitohet 46% nen fondin".
  • Renditja sipas asaj qe duhet BERE, jo sipas llojit te te dhenes.
  • Nje tender = nje bllok i shkurter, me nje veprim te qarte.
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

THONJEZA = "\u201c\u201d\"'\u00ab\u00bb"

DITET = ("e hënë", "e martë", "e mërkurë", "e enjte", "e premte", "e shtunë", "e diel")
MUAJT = ("janar", "shkurt", "mars", "prill", "maj", "qershor", "korrik",
         "gusht", "shtator", "tetor", "nëntor", "dhjetor")

PROCEDURA_SHQIP = {
    "open int": "E hapur, ndërkombëtare",
    "open simple": "E hapur, e thjeshtuar",
    "open": "E hapur",
    "restricted": "E kufizuar",
    "request for proposal": "Kërkesë për propozim",
    "rfp": "Kërkesë për propozim",
    "negotiated without prior publication": "Negociim pa shpallje",
    "negotiated with prior publication": "Negociim me shpallje",
    "consultancy service": "Shërbim konsulence",
    "design contest": "Konkurs projektimi",
    "framework agreement": "Marrëveshje kuadër",
    "minicontract": "Minikontratë",
    "small value": "Vlerë e vogël",
}


def procedura(x: str) -> str:
    t = (x or "").strip()
    return PROCEDURA_SHQIP.get(t.lower(), t)


KANALET_SHQIP = {
    "shqiperi_shumice": "nga shumica në Shqipëri",
    "import_be": "nga Europa",
    "import_kine": "nga Kina",
    "partner_oem_ose_ekip_brendshem": "nga partneri i prodhuesit ose me ekipin tënd",
}

VENDIMI_SHQIP = {
    "FUTU": "HYR — ia vlen",
    "KONTROLLO KOSTON": "SHIKO KOSTON para se të hysh",
    "LËRE": "LËRE — nuk del fitim",
    "NEEDS_COST_INPUT": "PRIT ÇMIMIN e furnitorit",
    "AUTO_SKIP": "LËRE — s'ia vlen",
}

NDRYSHIMI_SHQIP = {
    "E_RE": "Tender i ri",
    "AFAT_SHTYRE": "Afati u shty",
    "AFAT_PERPARA": "Afati u afrua",
    "FOND_NDRYSHOI": "Fondi u ndryshua",
    "CPV_NDRYSHOI": "Kategoria u ndryshua",
    "OBJEKT_NDRYSHOI": "Objekti u rishkrua",
    "ANULLUAR": "U anulua",
    "PEZULLUAR": "U pezullua",
    "FITUES_U_SHPALL": "Doli fituesi",
    "FITUES_NDRYSHOI": "Fituesi ndryshoi",
    "VLERE_NDRYSHOI": "Vlera ndryshoi",
    "VONESE_ANORMALE": "Po vonohet pa shpjegim",
}


def lek(v: float | None) -> str:
    return "—" if v is None else f"{v:,.0f}".replace(",", ".") + " L"


def afati(dite: int | None) -> str:
    if dite is None:
        return "pa afat të njohur"
    if dite < 0:
        return "ka mbaruar"
    if dite == 0:
        return "MBYLLET SOT"
    if dite == 1:
        return "mbyllet nesër"
    if dite <= 3:
        return f"mbyllet pas {dite} ditësh"
    return f"{dite} ditë kohë"


@dataclass
class Raporti:
    dita: date
    bllok: list[tuple[str, list[str]]] = field(default_factory=list)
    i_shpejte: bool = False

    def shto(self, titulli: str, rreshta: list[str]) -> None:
        if rreshta:
            self.bllok.append((titulli, rreshta))

    @property
    def bosh(self) -> bool:
        return not self.bllok

    def tekst(self) -> str:
        if self.i_shpejte:
            pj = [f"⚡ KONTROLL — {time.strftime('%H:%M')}"]
        else:
            pj = [f"TENDERAT — {DITET[self.dita.weekday()]}, "
                  f"{self.dita.day} {MUAJT[self.dita.month - 1]}"]
        for titulli, rr in self.bllok:
            pj.append(f"\n━━━  {titulli}  ━━━\n")
            pj.append("\n\n– – – – –\n\n".join(rr))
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
    for bllok in tekst.split("\n\n"):
        if cope and len(cope) + len(bllok) + 2 > copa:
            pjeset.append(cope.rstrip())
            cope = ""
        cope += bllok + "\n\n"
    if cope.strip():
        pjeset.append(cope.rstrip())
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


# ====================================================================== blloqet
def bllok_tenderi(p, oferta, rezultat=None, vl=None, bom=None, dite: int | None = None,
                  grafi=None, rfq: str = "", te_perjashtuar: dict | None = None,
                  artikujt: list | None = None, kriteret: list | None = None,
                  bllokuese: int = 0) -> str:
    """Nje tender si flete e rregullt: fusha te emertuara, radhe fikse."""
    objekti = p.objekti.strip().strip(THONJEZA).strip(" .,;:").strip(THONJEZA)
    r: list[str] = [p.kategoria or "TENDER", objekti[:100], ""]

    # --------------------------------------------------- 0. çfarë kërkojnë
    # Dokumentet e tenderit janë publike (jo brenda bid.app.gov.al siç mbahej
    # më parë), prandaj kodet dhe sasitë vijnë nga vetë ftesa për ofertë.
    if artikujt:
        r.append("▸ ÇFARË KËRKOJNË")
        for x in artikujt[:12]:
            r.append(f"   {x}")
        r.append("")

    # ------------------------------------------------- 0.5 kriteret e hyrjes
    if kriteret:
        koka = "▸ KRITERET"
        if bllokuese:
            koka += f"  —  {bllokuese} QË S'I PLOTËSON"
        r.append(koka)
        for x in kriteret[:10]:
            r.append(f"   {x}")
        if bllokuese:
            r.append("   ⛔ Mos u fut pa e zgjidhur këtë — oferta skualifikohet")
        r.append("")

    # ---------------------------------------------------------- 1. kush e kujt
    r.append(f"👤 Autoriteti: {p.autoriteti.strip()}")
    if p.referenca:
        r.append(f"🔖 Referenca: {p.referenca}")
    if p.lloji_procedures:
        r.append(f"📑 Procedura: {procedura(p.lloji_procedures)}")
    sa = afati(dite)
    sa = sa.replace("mbyllet ", "").replace("MBYLLET ", "")
    if p.mbyllja:
        r.append(f"📅 Mbyllet: {p.mbyllja.strftime('%d.%m.%Y')} — {sa}")
    else:
        r.append(f"📅 Mbyllet: {sa}")
    if p.oferta_dorezuar:
        kual = (f", {p.oferta_kualifikuar} u kualifikuan"
                if getattr(p, "oferta_kualifikuar", 0) else "")
        r.append(f"👥 Oferta të dorëzuara: {p.oferta_dorezuar}{kual}")

    # ---------------------------------------------------------------- 2. fondi
    if vl is not None and vl.eshte_proxy:
        r.append(f"💰 Fondi: {lek(vl.fondi)} — I LLOGARITUR, nuk është publikuar")
        r.append(f"       si u llogarit: {vl.baza}")
        if vl.interval:
            r.append(f"       mund të jetë mes {lek(vl.interval[0])} dhe {lek(vl.interval[1])}")
    else:
        r.append(f"💰 Fondi: {lek(p.fondi)} — i publikuar nga autoriteti")

    if oferta is None:
        r.append("")
        r.append("⚠ As fond, as bazë krahasimi. Kërko sqarim zyrtar te autoriteti "
                 "para se të ofertosh.")
        return "\n".join(r)

    # --------------------------------------------------------------- 3. oferta
    r.append("")
    r.append("▸ OFERTA")
    r.append(f"   Futu me: {lek(oferta.objektiv)}")
    if oferta.konservator > oferta.agresiv:
        r.append(f"   E sigurt: {lek(oferta.konservator)}")
        r.append(f"   Agresive: {lek(oferta.agresiv)}")
    r.append(f"   Zbritja tipike këtu: {oferta.zbritja_e_pritshme*100:.0f}% nën fondin")
    if oferta.rrezik_oav.startswith("I LARTË"):
        r.append("   ⚠ Mos zbrit më poshtë — mund të të kërkojnë shpjegim çmimi")
    elif oferta.rrezik_oav.startswith("NUK"):
        r.append("   Shifra është orientuese — fondi zyrtar mungon")
    else:
        r.append("   Rreziku i çmimit tepër të ulët: i ulët")

    # -------------------------------------------------------------- 4. kostoja
    if rezultat is not None:
        r.append("")
        r.append("▸ KOSTOJA")
        r.append(f"   Vendimi: {VENDIMI_SHQIP.get(rezultat.vendimi, rezultat.vendimi)}")
        if rezultat.kosto is None:
            cm = {k: v for k, v in rezultat.kufiri.max_buy_price.items() if v}
            vetem_partner = list(cm) == ["partner_oem_ose_ekip_brendshem"]
            if vetem_partner:
                r.append(f"   Tavani i zbatimit: {lek(rezultat.kufiri.max_landed_cost)}")
                r.append("   Shërbim, jo mall — kostoja janë orët e punës dhe tarifa")
                r.append("   e partnerit të prodhuesit, jo blerje nga importi")
            else:
                r.append(f"   Tavani i mallit: {lek(rezultat.kufiri.max_landed_cost)}, "
                         "i sjellë në Tiranë")
                for k, v in cm.items():
                    r.append(f"   {KANALET_SHQIP.get(k, k).capitalize()}: deri {lek(v)}")
        else:
            mk = rezultat.markup
            r.append(f"   Fitimi: {lek(rezultat.fitimi)}")
            r.append(f"   Marzhi: {(rezultat.marzhi or 0)*100:.0f}% e ofertës"
                     + (f"  ·  shtesa mbi koston: {mk*100:.0f}%" if mk is not None else ""))
            r.append(f"   Kostoja totale: {lek(rezultat.kosto.totali)}")
            if rezultat.kosto.burimi != "VERIFIED":
                r.append("   ⚠ Një nga çmimet është vlerësim, jo kuotë e marrë")

    # --------------------------------------------------------- 5. konkurrenca
    if grafi is not None:
        kund = grafi.kunder_kujt(p.autoriteti, p.kategoria, n=3)
        if kund:
            r.append("")
            r.append("▸ KONKURRENCA")
            for emri, fitore, zbr in kund:
                z = f"  ·  zbritje tipike {zbr*100:.0f}%" if zbr is not None else ""
                x = (te_perjashtuar or {}).get(emri.strip())
                r.append(f"   {emri.strip()[:40]} — {fitore} fitore{z}")
                if x:
                    r.append(f"      ⛔ I PËRJASHTUAR nga prokurimi "
                             f"(vendimi i APP-së Nr.{x.nr}, {x.data})")
            perq = grafi.perqendrimi(p.autoriteti)
            if perq.get("hhi") is not None and perq.get("tendera", 0) >= 5:
                dom = str(perq.get("dominuesi") or "")[:30]
                r.append(f"   Përqendrimi: {dom} mban "
                         f"{(perq.get('pjesa_e_dominuesit') or 0)*100:.0f}% të vlerës "
                         f"te ky institucion")

    # ------------------------------------------------------------- 6. shenime
    shenime: list[str] = []
    for f in getattr(rezultat, "flamuj", []) or []:
        shenime.append(f"   {f}")
    if bom is not None and bom.klasa == "RESTRICTED_SPEC":
        shenime.append("   🚩 Kërkesat duken të qepura për një furnitor të caktuar")
    if bom is not None and bom.klasa == "AMBIGUOUS_SPEC":
        if not artikujt:
            shenime.append("   ℹ️ Specifikimet s'u lexuan dot nga dokumentet — "
                           "shihi te app.gov.al")
    for a2 in (getattr(rezultat, "arsyet", []) or [])[:2]:
        shenime.append(f"   · {a2}")
    if rfq:
        shenime.append(f"   📎 Kërkesa për furnitorin: {os.path.basename(rfq)}")
    if shenime:
        r.append("")
        r.append("▸ SHËNIME")
        r.extend(shenime)
    return "\n".join(r)


def bllok_skip(p, rezultat, dite: int | None = None) -> str:
    """Nje tender qe u hoq, me arsyen — qe te dish pse s'e sheh me."""
    objekti = p.objekti.strip().strip(THONJEZA).strip(" .,;:")
    r = [objekti[:70], f"{p.autoriteti.strip()[:46]}  ·  {afati(dite)}"]
    for a in (rezultat.arsyet or [])[:2]:
        r.append(f"Pse u hoq: {a}")
    return "\n".join(r)


def bllok_perjashtimi(x, grafi=None) -> str:
    """Nje operator i perjashtuar nga prokurimi publik."""
    r = [f"{x.operatori or 'operator i panjohur'}" + (f"  ·  NIPT {x.nipt}" if x.nipt else "")]
    r.append(f"Vendimi i APP-së Nr.{x.nr}, {x.data}"
             + (f"  ·  përjashtim {x.periudha}" if x.periudha else ""))
    if x.arsyeja:
        r.append(f"Arsyeja: {x.arsyeja}")
    if x.gjykata:
        r.append(f"Në gjykatë: {x.gjykata}")
    if grafi is not None and x.operatori:
        from src.entity_graph.graph import normalizo
        op = grafi.operatoret.get(normalizo(x.operatori))
        if op:
            r.append(f"Ka fituar {op.fitore} tendera në fushat tona.")
    r.append("Lexuar me OCR nga dokumenti i skanuar — kontrollo vendimin para se ta përdorësh.")
    return "\n".join(r)


def bllok_ndryshimi(n) -> str:
    r = [f"{NDRYSHIMI_SHQIP.get(n.lloji, n.lloji)} — {n.autoriteti.strip()[:46]}",
         n.objekti.strip().strip(THONJEZA).strip(" .,;:")[:72]]
    if n.me_pare != "—" and n.tani != "—":
        r.append(f"{n.me_pare}  →  {n.tani}")
    elif n.tani != "—":
        r.append(n.tani)
    if n.shenim:
        r.append(n.shenim)
    return "\n".join(r)


def bllok_permbledhja(t: dict) -> str:
    r = [f"{t.get('te_hapura', 0)} tendera të hapur tani."]
    if t.get("pa_fond"):
        r.append(f"{t['pa_fond']} prej tyre pa fond të publikuar — ua llogarita vetë fondin.")
    if t.get("proxy", {}).get("COST_FLOOR_ONLY"):
        r.append(f"{t['proxy']['COST_FLOOR_ONLY']} s'patën as bazë krahasimi.")
    if t.get("fitues_te_perjashtuar"):
        r.append(f"{t['fitues_te_perjashtuar']} firma që kanë fituar tendera janë "
                 "të përjashtuara nga prokurimi.")
    if t.get("skip"):
        r.append(f"{t['skip']} i hoqa vetë sepse s'ia vlejnë.")
    if t.get("spec", {}).get("RESTRICTED_SPEC"):
        r.append(f"{t['spec']['RESTRICTED_SPEC']} me kërkesa që duken të qepura.")
    if t.get("kuota"):
        r.append(f"Çmime furnitori të futura prej teje: {t['kuota']}.")
    else:
        r.append("Nuk ke futur ende asnjë çmim furnitori — prandaj fitimi s'llogaritet dot.")
    if t.get("mungesa"):
        r.append("")
        r.append("Çfarë s'e shoh dot:")
        for m in t["mungesa"]:
            r.append(f"· {m}")
    return "\n".join(r)
