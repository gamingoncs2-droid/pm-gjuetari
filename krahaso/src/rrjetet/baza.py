#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baza e konektorëve të rrjeteve sociale — një formë e vetme për të gjithë.

Rregullat, të njëjta për Instagram, Facebook dhe TikTok:

  1. VETËM RRUGË ZYRTARE. Çdo konektor flet me API-n zyrtar të rrjetit, me një
     token që e jep vetë dyqani. Pa token nuk ka akses — dhe kjo thuhet hapur,
     nuk hiqet sikur s'ka të dhëna.
  2. ASGJË NUK SUPOZOHET E HAPUR. Postimet, komentet dhe story-t janë tri gjëra
     të ndara, me leje të ndara. Konektori kthen edhe ç'mundi të lexojë, edhe
     ç'nuk i lejohet, që raporti të tregojë të vërtetën.
  3. BURIMI RUHET GJITHMONË: adresa e postimit, data e botimit dhe rrjeti. Pa
     to një çmim i lexuar nga një postim s'ka vlerë — dhe s'verifikohet dot.
  4. ASNJË FJALËKALIM. Konektori merr token nga mjedisi, s'kërkon kurrë
     kredenciale, dhe s'i shkruan askund.

Mënyra e hyrjes së dyqanit (opt-in): dyqani lidh llogarinë e vet te krahaso.al
dhe jep leje për faqen e tij. Kjo është e vetmja rrugë që qëndron në këmbë edhe
ligjërisht, edhe teknikisht — API-t e rrjeteve e kërkojnë pikërisht atë.
"""
import json, os, time, urllib.parse, urllib.request, urllib.error


class PaAkses(Exception):
    """Ngrihet kur rrjeti nuk na lejon ta lexojmë diçka. S'është gabim programi."""


class Postim(dict):
    """Një postim i njësuar. Fushat e detyrueshme ruhen gjithmonë."""

    def __init__(self, rrjeti, kodi, adresa, botuar_me, teksti=None, foto=None,
                 pelqime=None, komente=None, lloji="postim", shtese=None):
        super().__init__(
            rrjeti=rrjeti, kodi=str(kodi), adresa=adresa, botuar_me=botuar_me,
            teksti=teksti or "", foto=foto, pelqime=pelqime, komente=komente,
            lloji=lloji, lexuar_me=time.strftime("%Y-%m-%d %H:%M:%S"),
            shtese=shtese or {})


class Konektor:
    """Prindi i të gjithë konektorëve. Fëmija zbaton tri metoda."""

    emri = "baza"
    ndryshorja_e_tokenit = None      # p.sh. "IG_TOKEN"
    faqja_e_lejeve = ""              # ku shkon dyqani për të dhënë lejen

    def __init__(self, token=None):
        self.token = token or (os.environ.get(self.ndryshorja_e_tokenit or "") or "").strip()

    def ka_akses(self):
        return bool(self.token)

    def kerko_akses(self):
        if not self.ka_akses():
            raise PaAkses(
                f"{self.emri}: s'ka token. Dyqani duhet ta japë lejen vetë "
                f"({self.faqja_e_lejeve}); pa të, asnjë postim nuk lexohet.")

    # --- fëmija i zbaton këto ---------------------------------------------
    def profili(self, emri):
        raise NotImplementedError

    def postimet(self, profili, qe_nga=None, kufiri=50):
        raise NotImplementedError

    def komentet(self, postimi):
        """Komentet shpesh kërkojnë leje më vete. Mungesa kthehet si PaAkses."""
        raise PaAkses(f"{self.emri}: komentet s'janë të hapura pa leje më vete.")

    # --- ndihmësit e përbashkët -------------------------------------------
    def merr_json(self, adresa, parametra=None, afati=30):
        p = dict(parametra or {})
        if self.token:
            p.setdefault("access_token", self.token)
        plote = adresa + ("?" + urllib.parse.urlencode(p) if p else "")
        k = urllib.request.Request(plote, headers={
            "User-Agent": "KRAHASO.AL/1.0 (+https://krahaso.al)",
            "Accept": "application/json"})
        try:
            with urllib.request.urlopen(k, timeout=afati) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            trupi = e.read()[:400].decode("utf-8", "replace")
            if e.code in (401, 403):
                raise PaAkses(f"{self.emri}: {e.code} — {trupi[:160]}")
            raise
