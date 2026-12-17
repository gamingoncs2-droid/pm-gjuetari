# -*- coding: utf-8 -*-
"""
P&M Servis — Krahasuesi i çmimeve
Lexon docs/produktet.json (vëzhguesi i dyqaneve), nxjerr kodin e prodhuesit nga
emri i produktit, grupon të njëjtin kod nëpër dyqane dhe shkruan:
  docs/krahasimi.json  — të dhënat
  docs/krahaso.html    — faqja me kërkim
"""
import json, os, re, collections, statistics as st
from datetime import datetime, timezone, timedelta

DIR   = os.path.dirname(os.path.abspath(__file__))
DOCS  = os.path.join(DIR, "docs")
TIRANE = timezone(timedelta(hours=1))

# kodet e prodhuesve, sipas markës
PAT = [
    ("HP",       r'\b(C[EF]\d{3}[A-Z])\b'),
    ("HP",       r'\b(Q\d{4}[A-Z])\b'),
    ("HP",       r'\b(W\d{4}[A-Z])\b'),
    ("HP",       r'\b(\d{2,3}XL?)\s*(?:BK|BLACK|ZI|COLOR)?\b(?=.*\bHP\b)'),
    ("Brother",  r'\b(TN[- ]?\d{3,4}[A-Z]{0,2})\b'),
    ("Brother",  r'\b(DR[- ]?\d{3,4})\b'),
    ("Brother",  r'\b(LC[- ]?\d{3,4}[A-Z]{0,2})\b'),
    ("Kyocera",  r'\b(TK[- ]?\d{3,4}[A-Z]?)\b'),
    ("Xerox",    r'\b(\d{3}R\d{5})\b'),
    ("Canon",    r'\b(CRG[- ]?\d{3}[A-Z]?)\b'),
    ("Canon",    r'\b(G[IP]I?[- ]?\d{2,3})\b'),
    ("Canon",    r'\b(PG[- ]?\d{2,3}|CL[- ]?\d{2,3})\b'),
    ("Epson",    r'\b(T\d{4})\b'),
    ("Epson",    r'\bEPSON\D{0,12}\b(\d{3})\b'),
    ("Samsung",  r'\b(MLT[- ]?D\d{3}[A-Z])\b'),
    ("Lexmark",  r'\b(\d{2}[A-Z]\d{4})\b'),
]
# dyqane jashtë Shqipërisë — çmimet e tyre nuk vlejnë si referencë për tregun shqiptar
KOSOVE = {"Gjirafa50", "GjirafaMall"}

TIPI_RX = re.compile(r"toner|boj|kartu|ink\b|cartridge|drum|daulle|shishe|bottle", re.I)
ORIGJINAL_RX   = re.compile(r"origjinal|original|\bOEM\b|genuine", re.I)
KOMPATIBEL_RX  = re.compile(r"kompatib|compatible|alternativ|rigjeneruar|remanufact|refill|rimbush", re.I)
PAKETE_RX      = re.compile(r"value ?pack|multipack|\bmcvp\b|\b[2-9]\s*(cop[eë]|pack|x)\b|paket[eë] me", re.I)

def kodi_i(emri):
    e = (emri or "").upper()
    for marka, p in PAT:
        m = re.search(p, e)
        if m:
            return marka, re.sub(r"[\s\-]", "", m.group(1))
    return None, None

def lloji_i(emri):
    if KOMPATIBEL_RX.search(emri or ""): return "kompatibël"
    if ORIGJINAL_RX.search(emri or ""):  return "origjinal"
    return "i papërcaktuar"

def ngarko():
    d = json.load(open(os.path.join(DOCS, "produktet.json"), encoding="utf-8"))
    return d if isinstance(d, list) else (d.get("produktet") or list(d.values())[0])

def ndertо(items):
    grupe = collections.defaultdict(list)
    for i in items:
        emri = i.get("emri") or ""
        if not TIPI_RX.search(emri + " " + (i.get("lloji") or "")):
            continue
        c = i.get("cmimi")
        if not c or c <= 0:
            continue
        marka, kod = kodi_i(emri)
        if not kod:
            continue
        grupe[kod].append({
            "dyqani": i.get("dyqani"), "emri": emri[:110], "cmimi": round(float(c)),
            "stok": bool(i.get("stok")), "link": i.get("link") or "",
            "marka": marka, "lloji": lloji_i(emri),
            "pakete": bool(PAKETE_RX.search(emri)),
            "jashte": (i.get("dyqani") in KOSOVE),
        })

    out = []
    for kod, lista in grupe.items():
        dyqane = {x["dyqani"] for x in lista}
        dyqane_al = {x["dyqani"] for x in lista if x["dyqani"] not in KOSOVE}
        if len(dyqane) < 2:
            continue
        lista.sort(key=lambda x: x["cmimi"])
        njesi = [x for x in lista if not x["pakete"] and not x["jashte"]] or \
                [x for x in lista if not x["pakete"]] or lista
        komp = [x["cmimi"] for x in njesi if x["lloji"] == "kompatibël"]
        orig = [x["cmimi"] for x in njesi if x["lloji"] == "origjinal"]
        tjera = [x["cmimi"] for x in njesi]
        stok = [x for x in njesi if x["stok"]]
        out.append({
            "kodi": kod,
            "marka": lista[0]["marka"],
            "dyqane": len(dyqane),
            "dyqane_al": len(dyqane_al),
            "me_lire": tjera[0],
            "me_shtrenjte": tjera[-1],
            "mesatarja": round(st.median(tjera)),
            "komp": [min(komp), max(komp)] if komp else None,
            "orig": [min(orig), max(orig)] if orig else None,
            "ne_stok": stok[0]["cmimi"] if stok else None,
            "oferta": lista,
        })
    out.sort(key=lambda g: (-g["dyqane"], g["kodi"]))
    return out

def faqja(grupe, kur):
    data = json.dumps(grupe, ensure_ascii=False, separators=(",", ":"))
    return FAQE.replace("__DATA__", data).replace("__KUR__", kur).replace("__N__", str(len(grupe)))

FAQE = r"""<!doctype html>
<html lang="sq"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Krahasimi i çmimeve</title>
<style>
:root{--bg:#fbfbfd;--surf:#fff;--surf2:#f3f4f8;--txt:#13151a;--txt2:#5c6270;--line:#e4e6ec;--ok:#0a7d44;--warn:#b4450e;--accent:#3d5afe;color-scheme:light}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0e1014;--surf:#171a20;--surf2:#1f232b;--txt:#eceef3;--txt2:#9aa1b0;--line:#272c35;--ok:#3ddb8c;--warn:#ff9f5a;--accent:#8c9eff;color-scheme:dark}}
:root[data-theme=dark]{--bg:#0e1014;--surf:#171a20;--surf2:#1f232b;--txt:#eceef3;--txt2:#9aa1b0;--line:#272c35;--ok:#3ddb8c;--warn:#ff9f5a;--accent:#8c9eff;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:28px}
h1{font-size:clamp(1.5rem,4vw,2rem);margin:0 0 4px;letter-spacing:-.02em}
.sub{color:var(--txt2);font-size:14px;margin:0 0 22px}
.search{position:sticky;top:env(safe-area-inset-top,0px);background:var(--bg);padding:10px 0 14px;z-index:5}
input{width:100%;padding:13px 15px;font-size:16px;border:1px solid var(--line);border-radius:12px;background:var(--surf);color:var(--txt)}
input:focus{outline:2px solid var(--accent);outline-offset:1px}
.card{background:var(--surf);border:1px solid var(--line);border-radius:14px;margin-bottom:12px;overflow:hidden}
.head{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;padding:14px 16px;cursor:pointer}
.kod{font-weight:700;font-size:17px;letter-spacing:.01em}
.marka{font-size:12px;color:var(--txt2);border:1px solid var(--line);border-radius:999px;padding:2px 8px}
.spread{margin-left:auto;font-size:13px;color:var(--txt2);font-variant-numeric:tabular-nums}
.big{color:var(--warn);font-weight:600}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:9px 16px;border-top:1px solid var(--line);vertical-align:top}
th{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--txt2);font-weight:600}
td.c{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;font-weight:600}
tr.best td{background:color-mix(in srgb,var(--ok) 10%,transparent)}
tr.best td.c{color:var(--ok)}
.tag{font-size:11px;color:var(--txt2)}
.hidden{display:none}
.none{color:var(--txt2);padding:30px 0;text-align:center}
.filtra{margin-top:9px;font-size:13.5px;color:var(--txt2)}
.filtra label{display:inline-flex;align-items:center;gap:8px;cursor:pointer;line-height:1.3}
.filtra input{flex:none;margin:0;width:16px;height:16px}
.jashte td{opacity:.55}
a{color:inherit}
</style></head><body>
<div class="wrap">
<h1>Krahasimi i çmimeve</h1>
<p class="sub" id="sub">…</p>
<div class="search"><input id="q" type="search" placeholder="Shkruaj kodin ose markën — p.sh. CE285A, TN2320, Epson" autocomplete="off">
<div class="filtra"><label><input type="checkbox" id="vetemal" checked> Vetëm dyqanet në Shqipëri</label></div></div>
<div id="out"></div>
</div>
<script>
var D=__DATA__, KUR='__KUR__';
var out=document.getElementById('out'), q=document.getElementById('q'), vAL=document.getElementById('vetemal');
function lek(n){return n.toLocaleString('sq-AL')+' L'}
function card(g){
  var vetem=vAL.checked;
  var oferta=g.oferta.filter(function(o){return !vetem || !o.jashte});
  var d=document.createElement('div'); d.className='card';
  var h=document.createElement('div'); h.className='head';
  var njesi=oferta.filter(function(o){return !o.pakete});
  if(!njesi.length) njesi=oferta;
  var ck=njesi.filter(function(o){return o.lloji==='kompatibël'}).map(function(o){return o.cmimi});
  var og=njesi.filter(function(o){return o.lloji==='origjinal'}).map(function(o){return o.cmimi});
  var all=njesi.map(function(o){return o.cmimi});
  g={kodi:g.kodi,marka:g.marka,
     komp: ck.length?[Math.min.apply(0,ck),Math.max.apply(0,ck)]:null,
     orig: og.length?[Math.min.apply(0,og),Math.max.apply(0,og)]:null,
     me_lire: Math.min.apply(0,all), me_shtrenjte: Math.max.apply(0,all),
     dyqane: new Set(oferta.map(function(o){return o.dyqani})).size, oferta: oferta};
  var pj=[];
  if(g.komp) pj.push('kompatibël '+lek(g.komp[0])+(g.komp[1]!==g.komp[0]?'–'+lek(g.komp[1]):''));
  if(g.orig) pj.push('origjinal '+lek(g.orig[0])+(g.orig[1]!==g.orig[0]?'–'+lek(g.orig[1]):''));
  if(!pj.length) pj.push(lek(g.me_lire)+' – '+lek(g.me_shtrenjte));
  var baza=(g.komp?g.komp:[g.me_lire,g.me_shtrenjte]);
  var rritje=Math.round((baza[1]/baza[0]-1)*100);
  h.innerHTML='<span class="kod">'+g.kodi+'</span>'+(g.marka?'<span class="marka">'+g.marka+'</span>':'')+
    '<span class="spread">'+g.dyqane+' dyqane · '+pj.join(' · ')+
    (rritje>=50?' <span class="big">+'+rritje+'%</span>':'')+'</span>';
  var t=document.createElement('table'); t.className='hidden';
  var rows='<tr><th>Dyqani</th><th>Produkti</th><th style="text-align:right">Çmimi</th></tr>';
  var iBest=g.oferta.findIndex(function(o){return o.stok && !o.pakete});
  if(iBest<0) iBest=0;
  g.oferta.forEach(function(o,idx){
    rows+='<tr class="'+(idx===iBest?'best':(o.jashte?'jashte':''))+'"><td>'+o.dyqani+(o.stok?'':' <span class="tag">· pa stok</span>')+'</td>'+
      '<td>'+(o.link?'<a href="'+o.link+'" target="_blank" rel="noopener">'+o.emri+'</a>':o.emri)+
      (o.lloji!=='i papërcaktuar'?' <span class="tag">· '+o.lloji+'</span>':'')+
      (o.pakete?' <span class="tag">· paketë</span>':'')+'</td>'+
      '<td class="c">'+lek(o.cmimi)+'</td></tr>';
  });
  t.innerHTML=rows;
  h.onclick=function(){t.classList.toggle('hidden')};
  d.appendChild(h); d.appendChild(t); return d;
}
function vizato(){
  var s=q.value.trim().toUpperCase().replace(/[\s-]/g,'');
  var lista=D;
  if(vAL.checked) lista=lista.filter(function(g){return g.dyqane_al>=2});
  if(s) lista=lista.filter(function(g){
    return g.kodi.indexOf(s)>-1 || (g.marka||'').toUpperCase().indexOf(s)>-1 ||
           g.oferta.some(function(o){return o.emri.toUpperCase().replace(/[\s-]/g,'').indexOf(s)>-1});
  });
  out.innerHTML='';
  var sub=document.getElementById('sub');
  if(sub) sub.textContent=lista.length+' kode tonerësh e bojrash që shiten në më shumë se një dyqan'+
    (vAL.checked?' shqiptar':'')+' · përditësuar '+KUR;
  if(!lista.length){out.innerHTML='<p class="none">Asgjë nuk u gjet për “'+q.value+'”.</p>';return}
  lista.slice(0,200).forEach(function(g){out.appendChild(card(g))});
  if(lista.length>200){var p=document.createElement('p');p.className='none';p.textContent='…dhe '+(lista.length-200)+' të tjera. Ngushto kërkimin.';out.appendChild(p)}
}
q.addEventListener('input',vizato); vAL.addEventListener('change',vizato); vizato();
</script></body></html>"""

if __name__ == "__main__":
    items = ngarko()
    grupe = ndertо(items)
    kur = datetime.now(TIRANE).strftime("%d.%m.%Y %H:%M")
    json.dump(grupe, open(os.path.join(DOCS, "krahasimi.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(DOCS, "krahaso.html"), "w", encoding="utf-8").write(faqja(grupe, kur))
    print("kode me 2+ dyqane:", len(grupe))
    print("oferta gjithsej:", sum(len(g["oferta"]) for g in grupe))
