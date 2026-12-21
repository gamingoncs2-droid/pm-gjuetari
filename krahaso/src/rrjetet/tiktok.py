# -*- coding: utf-8 -*-
"""TikTok — Display API, vetëm për llogarinë që jep lejen vetë.

TikTok është më i mbylluri nga të tretë: Display API jep videot e llogarisë që
ka dhënë lejen (video.list), dhe asgjë për llogari të tjera. Komentet nuk jepen
fare nga ky API. Prandaj këtu lexohet teksti dhe mbulesa e videos; çmimi nga
komentet mbetet i pamundur derisa dyqani të hyjë me Business API.
"""
from .baza import Konektor, Postim, PaAkses

BAZA = "https://open.tiktokapis.com/v2"


class TikTok(Konektor):
    emri = "tiktok"
    ndryshorja_e_tokenit = "TT_TOKEN"
    faqja_e_lejeve = "https://krahaso.al/dyqani/lidh/tiktok"

    def _koka(self):
        self.kerko_akses()
        return {"Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"}

    def profili(self, _=None):
        import json, urllib.request
        k = urllib.request.Request(
            f"{BAZA}/user/info/?fields=open_id,display_name,follower_count,"
            "likes_count,video_count", headers=self._koka())
        with urllib.request.urlopen(k, timeout=30) as r:
            d = json.loads(r.read()).get("data", {}).get("user", {})
        return {"rrjeti": self.emri, "id": d.get("open_id"),
                "emri": d.get("display_name"), "titulli": d.get("display_name"),
                "ndjekes": d.get("follower_count"), "postime": d.get("video_count")}

    def postimet(self, profili=None, qe_nga=None, kufiri=20):
        import json, urllib.request
        trupi = json.dumps({"max_count": min(kufiri, 20)}).encode()
        k = urllib.request.Request(
            f"{BAZA}/video/list/?fields=id,title,video_description,create_time,"
            "share_url,cover_image_url,like_count,comment_count",
            data=trupi, headers=self._koka(), method="POST")
        with urllib.request.urlopen(k, timeout=30) as r:
            d = json.loads(r.read()).get("data", {})
        dalje = []
        for v in d.get("videos", []):
            kur = v.get("create_time")
            import time as _t
            data = _t.strftime("%Y-%m-%dT%H:%M:%S", _t.gmtime(kur)) if kur else None
            if qe_nga and data and data < qe_nga:
                continue
            dalje.append(Postim(
                self.emri, v["id"], v.get("share_url"), data,
                teksti=v.get("video_description") or v.get("title"),
                foto=v.get("cover_image_url"), pelqime=v.get("like_count"),
                komente=v.get("comment_count"), lloji="video"))
        return dalje

    def komentet(self, postimi):
        raise PaAkses("tiktok: Display API nuk jep komente; duhet Business API "
                      "me lejen e vetë dyqanit")
