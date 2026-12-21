# -*- coding: utf-8 -*-
"""Facebook — Pages API, vetëm për faqe që e lidhin vetë llogarinë.

Postimet e një faqeje publike duken te shfletuesi, por API-ja i jep vetëm me
Page Access Token të dhënë nga administratori i faqes. Pa të, konektori rri
bosh — s'ka rrugë tjetër që qëndron.
"""
from .baza import Konektor, Postim, PaAkses

BAZA = "https://graph.facebook.com/v21.0"


class Facebook(Konektor):
    emri = "facebook"
    ndryshorja_e_tokenit = "FB_TOKEN"
    faqja_e_lejeve = "https://krahaso.al/dyqani/lidh/facebook"

    def profili(self, faqja):
        self.kerko_akses()
        d = self.merr_json(f"{BAZA}/{faqja}", {
            "fields": "id,name,username,fan_count,link,single_line_address,phone"})
        return {"rrjeti": self.emri, "id": d.get("id"),
                "emri": d.get("username") or d.get("id"), "titulli": d.get("name"),
                "ndjekes": d.get("fan_count"), "adresa": d.get("single_line_address"),
                "telefon": d.get("phone"), "faqja": d.get("link")}

    def postimet(self, faqja, qe_nga=None, kufiri=50):
        self.kerko_akses()
        fusha = ("id,message,created_time,permalink_url,full_picture,"
                 "shares,likes.summary(true),comments.summary(true)")
        d = self.merr_json(f"{BAZA}/{faqja}/posts",
                           {"fields": fusha, "limit": min(kufiri, 100)})
        dalje = []
        for m in d.get("data", []):
            if qe_nga and (m.get("created_time") or "") < qe_nga:
                continue
            dalje.append(Postim(
                self.emri, m["id"], m.get("permalink_url"), m.get("created_time"),
                teksti=m.get("message"), foto=m.get("full_picture"),
                pelqime=(m.get("likes", {}).get("summary", {}) or {}).get("total_count"),
                komente=(m.get("comments", {}).get("summary", {}) or {}).get("total_count")))
        return dalje

    def komentet(self, postimi):
        self.kerko_akses()
        d = self.merr_json(f"{BAZA}/{postimi}/comments",
                           {"fields": "id,message,created_time,from", "limit": 100})
        return [{"id": c["id"], "teksti": c.get("message", ""),
                 "kur": c.get("created_time"),
                 "kush": (c.get("from") or {}).get("name")}
                for c in d.get("data", [])]
