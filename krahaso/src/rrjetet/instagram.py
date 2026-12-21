# -*- coding: utf-8 -*-
"""Instagram — Graph API, vetëm për llogari Business/Creator që japin lejen.

Çfarë lejon API-ja zyrtare, kur dyqani e lidh llogarinë e vet:
  - postimet e veta (media): kodi, adresa, data, teksti, fotoja, pëlqimet;
  - komentet e postimeve të veta (me lejen instagram_manage_comments);
  - story-t e veta, vetëm 24 orë.

Çfarë NUK lejon, dhe nuk provohet: postimet e llogarive të tjera pa lejen e
tyre, dhe leximi i faqes pa API. Kjo është arsyeja pse dyqani duhet të hyjë
vetë — pa të, ky konektor rri bosh dhe e thotë.
"""
from .baza import Konektor, Postim, PaAkses

BAZA = "https://graph.facebook.com/v21.0"


class Instagram(Konektor):
    emri = "instagram"
    ndryshorja_e_tokenit = "IG_TOKEN"
    faqja_e_lejeve = "https://krahaso.al/dyqani/lidh/instagram"

    def profili(self, emri_ose_id):
        self.kerko_akses()
        d = self.merr_json(f"{BAZA}/{emri_ose_id}", {
            "fields": "id,username,name,followers_count,media_count,website"})
        return {"rrjeti": self.emri, "id": d.get("id"), "emri": d.get("username"),
                "titulli": d.get("name"), "ndjekes": d.get("followers_count"),
                "postime": d.get("media_count"), "faqja": d.get("website")}

    def postimet(self, profili, qe_nga=None, kufiri=50):
        self.kerko_akses()
        fusha = ("id,caption,media_type,media_url,permalink,timestamp,"
                 "like_count,comments_count")
        d = self.merr_json(f"{BAZA}/{profili}/media",
                           {"fields": fusha, "limit": min(kufiri, 100)})
        dalje = []
        for m in d.get("data", []):
            if qe_nga and (m.get("timestamp") or "") < qe_nga:
                continue
            dalje.append(Postim(
                self.emri, m["id"], m.get("permalink"), m.get("timestamp"),
                teksti=m.get("caption"), foto=m.get("media_url"),
                pelqime=m.get("like_count"), komente=m.get("comments_count"),
                lloji=(m.get("media_type") or "postim").lower()))
        return dalje

    def komentet(self, postimi):
        self.kerko_akses()
        try:
            d = self.merr_json(f"{BAZA}/{postimi}/comments",
                               {"fields": "id,text,timestamp,username", "limit": 100})
        except PaAkses:
            raise PaAkses("instagram: komentet kërkojnë instagram_manage_comments")
        return [{"id": c["id"], "teksti": c.get("text", ""),
                 "kur": c.get("timestamp"), "kush": c.get("username")}
                for c in d.get("data", [])]
