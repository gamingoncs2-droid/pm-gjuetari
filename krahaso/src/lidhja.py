#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lidhja me bazën te Turso — vetëm leximi dhe pyetjet.

E ndarë nga turso.py me qëllim: turso.py e bën mbushjen dhe nuk preket më,
që ngarkimi që punon të mos prishet nga puna e re. Këtu rrinë pyetjet që
lexojnë (kontrolli, rezerva, raportet).

Kërkon TURSO_URL dhe TURSO_TOKEN si ndryshore mjedisi. Nuk i shkruan askund
dhe nuk i shfaq — tokeni nuk del as te regjistri i Actions-it.
"""
import json, os, urllib.request, urllib.error

URL = (os.environ.get("TURSO_URL") or "").strip().rstrip("/")
if URL.startswith("libsql://"):
    URL = "https://" + URL[len("libsql://"):]
TOKEN = (os.environ.get("TURSO_TOKEN") or "").strip()


class Gabim(Exception):
    pass


def ka_lidhje():
    return bool(URL and TOKEN)


def _vlera(q):
    """Një qelizë e përgjigjes së Turso-s → vlerë Python."""
    t = q.get("type")
    if t == "null":
        return None
    v = q.get("value")
    if t == "integer":
        return int(v)
    if t == "float":
        return float(v)
    if t == "blob":
        return v
    return v


def pyet(sql, args=None):
    """Një pyetje e vetme → (kolonat, rreshtat si lista vlerash)."""
    (k, r), = pyet_shume([(sql, args or [])])
    return k, r


def pyet_shume(pyetjet):
    """Disa pyetje në një kërkesë → lista me (kolonat, rreshtat) për secilën.

    pyetjet: [(sql, args), …]. args pranon None, int, float, tekst.
    """
    kerkesat = []
    for sql, args in pyetjet:
        a = []
        for v in (args or []):
            if v is None:
                a.append({"type": "null"})
            elif isinstance(v, bool):
                a.append({"type": "integer", "value": str(int(v))})
            elif isinstance(v, int):
                a.append({"type": "integer", "value": str(v)})
            elif isinstance(v, float):
                a.append({"type": "float", "value": v})
            else:
                a.append({"type": "text", "value": str(v)})
        kerkesat.append({"type": "execute", "stmt": {"sql": sql, "args": a}})
    kerkesat.append({"type": "close"})

    k = urllib.request.Request(
        f"{URL}/v2/pipeline",
        data=json.dumps({"requests": kerkesat}).encode("utf-8"),
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(k, timeout=300) as p:
            d = json.loads(p.read())
    except urllib.error.HTTPError as e:
        raise Gabim(f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")

    dalje = []
    for nr, r in enumerate(d.get("results", [])):
        if r.get("type") == "error":
            raise Gabim(f"pyetja {nr + 1}: {r.get('error', {}).get('message')}")
        pergj = r.get("response") or {}
        if pergj.get("type") == "error":
            raise Gabim(f"pyetja {nr + 1}: {pergj.get('error', {}).get('message')}")
        rez = pergj.get("result") or {}
        if "cols" not in rez and "rows" not in rez:
            continue                      # përgjigjja e "close"
        kolonat = [c.get("name") for c in rez.get("cols", [])]
        rreshtat = [[_vlera(q) for q in rr] for rr in rez.get("rows", [])]
        dalje.append((kolonat, rreshtat))
    return dalje


def numri(sql, args=None):
    """Pyetje që kthen një numër të vetëm."""
    _, r = pyet(sql, args)
    return r[0][0] if r and r[0] else 0


def cit(v):
    """Vlerë → tekst SQL i sigurt (për dump-in)."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"
