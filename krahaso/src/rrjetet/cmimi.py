# -*- coding: utf-8 -*-
"""Nxjerrja e çmimit nga një postim — nga teksti, nga komentet, nga fotoja.

Tri burime, me besueshmëri të ndryshme, dhe secili ruhet me emrin e vet:

  tekst  (0.85) — çmimi shkruhet te përshkrimi: '12.000 lekë', '120 €', 'Çmimi: 8500'
  koment (0.60) — dyqani përgjigjet te komentet: 'sa kushton?' → '8500 lekë'.
                  Më i dobët se teksti: mund t'i përgjigjet një produkti tjetër
                  te i njëjti postim.
  foto   (0.50) — çmimi është shkruar mbi figurë. Kërkon OCR; derisa të vihet,
                  kthehet bosh, jo hamendje.

Monedha: lekë kur s'thuhet ndryshe. Euro kthehet në lekë vetëm kur kursi jepet
nga jashtë — brenda s'shpiket kurs, se një çmim i gabuar është më keq se asnjë.
"""
import re

# '12.000 lekë', '12,000 Lek', '8500 L', '120 euro', '120€', 'çmimi 7.900'
NJESIA = r"(lek[ëe]?|lek|l|all|eur[o]?|€|\$|usd)"
CMIMI = re.compile(
    r"(?:(?:[çc]mimi|price|kushton|vler[ëe]sim|ofert[ëa])\s*[:=\-]?\s*)?"
    r"(\d{1,3}(?:[.\s]\d{3})+|\d{3,7})(?:[,.](\d{1,2}))?\s*" + NJESIA,
    re.I)
# numri pa njësi, por pas fjalës 'çmimi' — pranohet me besim më të ulët
CMIMI_PA_NJESI = re.compile(
    r"(?:[çc]mimi|kushton|price)\s*[:=\-]?\s*(\d{1,3}(?:[.\s]\d{3})+|\d{3,7})", re.I)

PYETJE = re.compile(r"\bsa\s+kushton|\b[çc]mimi\?|\bprice\?|\bsa\s+ben\b", re.I)


def _numri(teksti, dhjetoret=None):
    t = re.sub(r"[.\s]", "", teksti)
    if not t.isdigit():
        return None
    n = int(t)
    return n


def nga_teksti(teksti, kursi_i_euros=None):
    """Kthen (cmimi_ne_leke, monedha_e_pare, siguria) ose (None, None, 0)."""
    if not teksti:
        return None, None, 0.0
    m = CMIMI.search(teksti)
    if m:
        n = _numri(m.group(1))
        njesia = (m.group(3) or "").lower()
        if n is None:
            return None, None, 0.0
        if njesia.startswith(("eur", "€")):
            if not kursi_i_euros:
                # pa kurs nuk kthehet: ruhet si euro, që ta kthejë kush e di
                return n, "EUR", 0.80
            return int(round(n * kursi_i_euros)), "EUR", 0.80
        if njesia.startswith(("$", "usd")):
            return n, "USD", 0.70
        return n, "ALL", 0.85
    m = CMIMI_PA_NJESI.search(teksti)
    if m:
        n = _numri(m.group(1))
        if n:
            return n, "ALL", 0.65
    return None, None, 0.0


def nga_komentet(komentet, emri_i_dyqanit=None, kursi_i_euros=None):
    """Çmimi nga komentet. Komenti i vetë dyqanit vlen më shumë se i një klienti."""
    me_i_miri = (None, None, 0.0, None)
    for k in komentet or []:
        n, mon, sig = nga_teksti(k.get("teksti"), kursi_i_euros)
        if not n:
            continue
        sig = min(0.75, sig)
        if emri_i_dyqanit and (k.get("kush") or "").lower() == emri_i_dyqanit.lower():
            sig = min(0.80, sig + 0.15)      # përgjigjja e dyqanit vetë
        else:
            sig = max(0.35, sig - 0.20)      # klienti mund të gabojë
        if sig > me_i_miri[2]:
            me_i_miri = (n, mon, round(sig, 2), k.get("id"))
    return me_i_miri


def ka_pyetje_per_cmimin(komentet):
    """A po e pyesin çmimin te komentet? Shenjë se postimi s'e ka çmimin brenda."""
    return sum(1 for k in (komentet or []) if PYETJE.search(k.get("teksti") or ""))


def nga_fotoja(shtegu_i_fotos):
    """OCR mbi figurë — faza pasuese.

    Deri sa të vihet OCR-ja (tesseract me shqipen te xhirimi i Actions-it), kjo
    kthen bosh me qëllim. Më mirë asnjë çmim se një çmim i hamendësuar nga një
    figurë e palexuar.
    """
    return None, None, 0.0


def lexo(postimi, komentet=None, emri_i_dyqanit=None, kursi_i_euros=None):
    """Një postim → çmimi më i besueshëm që gjendet, me burimin e tij."""
    n, mon, sig = nga_teksti(postimi.get("teksti"), kursi_i_euros)
    if n:
        return {"cmimi": n, "monedha": mon, "siguria": sig, "nga_ku": "tekst"}
    n, mon, sig, kid = nga_komentet(komentet, emri_i_dyqanit, kursi_i_euros)
    if n:
        return {"cmimi": n, "monedha": mon, "siguria": sig, "nga_ku": "koment",
                "komenti": kid}
    n, mon, sig = nga_fotoja(postimi.get("foto"))
    if n:
        return {"cmimi": n, "monedha": mon, "siguria": sig, "nga_ku": "foto"}
    return {"cmimi": None, "monedha": None, "siguria": 0.0, "nga_ku": None,
            "pyetje_per_cmimin": ka_pyetje_per_cmimin(komentet)}
