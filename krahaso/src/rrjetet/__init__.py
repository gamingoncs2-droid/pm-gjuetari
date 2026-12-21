# -*- coding: utf-8 -*-
"""Konektorët e rrjeteve sociale për KRAHASO.AL — modularë, vetëm rrugë zyrtare."""
from .baza import Konektor, Postim, PaAkses          # noqa: F401


def konektoret():
    """Të gjithë konektorët e njohur, pa i lidhur ende me ndonjë llogari."""
    from .instagram import Instagram
    from .facebook import Facebook
    from .tiktok import TikTok
    return {k.emri: k for k in (Instagram, Facebook, TikTok)}
