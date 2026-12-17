# -*- coding: utf-8 -*-
"""
P&M Servis — Krahasuesi i çmimeve
Lexon docs/produktet.json (vëzhguesi i dyqaneve), gjen të njëjtin produkt nëpër
dyqane dhe shkruan docs/krahasimi.json + docs/krahaso.html (faqe me kërkim).

Tonerat grupohen me kodin e prodhuesit (CE285A, TN-2320, 106R02773…).
Pjesa tjetër me markë + model + kapacitet, pa aksesorët.
"""
import json, os, re, collections, statistics as st
from datetime import datetime, timezone, timedelta

DIR, DOCS = os.path.dirname(os.path.abspath(__file__)), None
DOCS = os.path.join(DIR, "docs")
TIRANE = timezone(timedelta(hours=1))

# ---- ku ndodhet secili dyqan (ndrysho këtu nëse ndonjë s'është i saktë) ----
VENDI = {
    "Gjirafa50": "Kosovë", "GjirafaMall": "Kosovë",
}
VENDI_PARAZGJEDHJE = "Shqipëri"

KODET = [
    ("HP",      r'\b(C[EF]\d{3}[A-Z])\b'), ("HP", r'\b(Q\d{4}[A-Z])\b'), ("HP", r'\b(W\d{4}[A-Z])\b'),
    ("Brother", r'\b(TN[- ]?\d{3,4}[A-Z]{0,2})\b'), ("Brother", r'\b(DR[- ]?\d{3,4})\b'),
    ("Brother", r'\b(LC[- ]?\d{3,4}[A-Z]{0,2})\b'),
    ("Kyocera", r'\b(TK[- ]?\d{3,4}[A-Z]?)\b'),
    ("Xerox",   r'\b(\d{3}R\d{5})\b'),
    ("Canon",   r'\b(CRG[- ]?\d{3}[A-Z]?)\b'), ("Canon", r'\b(G[IP]I?[- ]?\d{2,3})\b'),
    ("Canon",   r'\b(PG[- ]?\d{2,3}|CL[- ]?\d{2,3})\b'),
    ("Epson",   r'\b(T\d{4})\b'), ("Epson", r'\bEPSON\D{0,12}\b(\d{3})\b'),
    ("Samsung", r'\b(MLT[- ]?D\d{3}[A-Z])\b'),
    ("Lexmark", r'\b(\d{2}[A-Z]\d{4})\b'),
]
TONER_KAT   = re.compile(r"toner|boj", re.I)
AKSESOR_RX  = re.compile(r"mbules|mbrojt[eë]s|case\b|cover|qelq|glass|screen protector|çant[eë]|canta\b|"
                         r"mbajt[eë]se|holder|stand\b|folie|film\b|skin\b", re.I)
KAPAC_RX    = re.compile(r"\b(\d{2,4})\s*(GB|TB)\b", re.I)
PAKETE_RX   = re.compile(r"value ?pack|multipack|\bmcvp\b|\b[2-9]\s*(cop[eë]|pack|x)\b|paket[eë] me", re.I)
ORIGJINAL_RX  = re.compile(r"origjinal|original|\bOEM\b|genuine", re.I)
KOMPATIBEL_RX = re.compile(r"kompatib|compatible|alternativ|rigjeneruar|remanufact|refill|rimbush", re.I)

def celes(i):
    """Kthen (çelësi, marka) ose (None, None)."""
    emri, kat = i.get("emri") or "", i.get("lloji") or ""
    if TONER_KAT.search(kat) or TONER_KAT.search(emri):
        e = emri.upper()
        for marka, p in KODET:
            m = re.search(p, e)
            if m:
                return "K:" + re.sub(r"[\s\-]", "", m.group(1)), marka
    if AKSESOR_RX.search(emri):
        return None, None
    marka = (i.get("marka") or "").strip().upper()
    model = re.sub(r"[^A-Z0-9]", "", (i.get("modeli") or "").strip().upper())
    if len(model) < 3:
        return None, None
    k = "M:" + (marka + "|" if marka else "") + model
    cap = KAPAC_RX.search(emri)
    if cap:
        k += "|" + cap.group(1) + cap.group(2).upper()
    return k, (marka.title() if marka else "")

def lloji_i(emri):
    if KOMPATIBEL_RX.search(emri or ""): return "kompatibël"
    if ORIGJINAL_RX.search(emri or ""):  return "origjinal"
    return ""

def ndertо():
    d = json.load(open(os.path.join(DOCS, "produktet.json"), encoding="utf-8"))
    items = d if isinstance(d, list) else (d.get("produktet") or list(d.values())[0])
    grupe = collections.defaultdict(list)
    kat_i = {}
    for i in items:
        c = i.get("cmimi")
        if not c or c <= 0:
            continue
        k, marka = celes(i)
        if not k:
            continue
        dyqani = i.get("dyqani") or ""
        grupe[k].append({
            "d": dyqani, "e": (i.get("emri") or "")[:120], "c": round(float(c)),
            "s": 1 if i.get("stok") else 0, "u": i.get("link") or "",
            "l": lloji_i(i.get("emri")), "p": 1 if PAKETE_RX.search(i.get("emri") or "") else 0,
            "j": 1 if VENDI.get(dyqani, VENDI_PARAZGJEDHJE) != "Shqipëri" else 0,
        })
        kat_i.setdefault(k, (i.get("lloji") or "Tjetër", marka))

    out = []
    for k, lista in grupe.items():
        if len({x["d"] for x in lista}) < 2:
            continue
        lista.sort(key=lambda x: x["c"])
        kat, marka = kat_i[k]
        out.append({
            "k": k[2:], "t": k[0], "kat": kat, "m": marka,
            "nd": len({x["d"] for x in lista}),
            "nal": len({x["d"] for x in lista if not x["j"]}),
            "o": lista[:25],
        })
    out.sort(key=lambda g: (-g["nal"], -g["nd"], g["k"]))
    return out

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
.wrap{max-width:1000px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:26px}
h1{font-size:clamp(1.45rem,4vw,2rem);margin:0 0 4px;letter-spacing:-.02em}
.sub{color:var(--txt2);font-size:13.5px;margin:0 0 18px}
.bar{position:sticky;top:env(safe-area-inset-top,0px);background:var(--bg);padding:10px 0 12px;z-index:5}
input[type=search]{width:100%;padding:13px 15px;font-size:16px;border:1px solid var(--line);border-radius:12px;background:var(--surf);color:var(--txt)}
input[type=search]:focus{outline:2px solid var(--accent);outline-offset:1px}
.rreshti{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin-top:10px;font-size:13.5px;color:var(--txt2)}
.rreshti label{display:inline-flex;align-items:center;gap:8px;cursor:pointer;line-height:1.3}
.rreshti input[type=checkbox]{flex:none;margin:0;width:16px;height:16px}
select{padding:7px 10px;border:1px solid var(--line);border-radius:9px;background:var(--surf);color:var(--txt);font-size:13.5px;max-width:200px}
.card{background:var(--surf);border:1px solid var(--line);border-radius:14px;margin-bottom:11px;overflow:hidden}
.head{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:baseline;padding:13px 16px;cursor:pointer}
.kod{font-weight:700;font-size:16.5px}
.pil{font-size:11.5px;color:var(--txt2);border:1px solid var(--line);border-radius:999px;padding:2px 8px;white-space:nowrap}
.spread{margin-left:auto;font-size:13px;color:var(--txt2);font-variant-numeric:tabular-nums}
.big{color:var(--warn);font-weight:600}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;padding:9px 16px;border-top:1px solid var(--line);vertical-align:top}
th{font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;color:var(--txt2);font-weight:600}
td.c{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;font-weight:600}
tr.best td{background:color-mix(in srgb,var(--ok) 10%,transparent)}
tr.best td.c{color:var(--ok)}
tr.jashte td{opacity:.5}
.tag{font-size:11px;color:var(--txt2)}
.hidden{display:none}
.none{color:var(--txt2);padding:28px 0;text-align:center}
@media(max-width:620px){
  table,thead,tbody,tr,td{display:block;width:100%}
  thead{display:none}
  tr{border-top:1px solid var(--line);padding:10px 16px}
  td{border:0;padding:0}
  td.d{display:flex;justify-content:space-between;gap:12px;align-items:baseline;font-weight:600}
  td.c{text-align:right;padding:0;font-size:15px}
  td.e{color:var(--txt2);font-size:13px;margin-top:3px}
  tr.best{background:color-mix(in srgb,var(--ok) 10%,transparent)}
  tr.best td.c{color:var(--ok)}
}
a{color:inherit}
</style></head><body>
<div class="wrap">
<h1>Krahasimi i çmimeve</h1>
<p class="sub" id="sub">Po ngarkohet…</p>
<div class="bar">
  <input id="q" type="search" placeholder="Kodi, marka ose modeli — p.sh. CE285A, TN2320, Epson L3150" autocomplete="off">
  <div class="rreshti">
    <label><input type="checkbox" id="vetemal" checked> Vetëm dyqanet në Shqipëri</label>
    <label><input type="checkbox" id="stok"> Vetëm në stok</label>
    <select id="kat"><option value="">Të gjitha kategoritë</option></select>
  </div>
</div>
<div id="out"></div>
</div>
<script>
var D=[], KUR='__KUR__';
var out=document.getElementById('out'), q=document.getElementById('q'),
    vAL=document.getElementById('vetemal'), vSTOK=document.getElementById('stok'), selKat=document.getElementById('kat');
function lek(n){return n.toLocaleString('sq-AL')+' L'}
function card(g){
  var o=g.o.filter(function(x){return (!vAL.checked||!x.j) && (!vSTOK.checked||x.s)});
  if(o.length<2) return null;
  var njesi=o.filter(function(x){return !x.p}); if(!njesi.length) njesi=o;
  var ck=njesi.filter(function(x){return x.l==='kompatibël'}).map(function(x){return x.c});
  var og=njesi.filter(function(x){return x.l==='origjinal'}).map(function(x){return x.c});
  var all=njesi.map(function(x){return x.c});
  var pj=[];
  if(ck.length) pj.push('kompatibël '+lek(Math.min.apply(0,ck))+(Math.max.apply(0,ck)!==Math.min.apply(0,ck)?'–'+lek(Math.max.apply(0,ck)):''));
  if(og.length) pj.push('origjinal '+lek(Math.min.apply(0,og))+(Math.max.apply(0,og)!==Math.min.apply(0,og)?'–'+lek(Math.max.apply(0,og)):''));
  if(!pj.length) pj.push(lek(Math.min.apply(0,all))+' – '+lek(Math.max.apply(0,all)));
  var baza=ck.length?[Math.min.apply(0,ck),Math.max.apply(0,ck)]:[Math.min.apply(0,all),Math.max.apply(0,all)];
  var rritje=Math.round((baza[1]/baza[0]-1)*100);
  var nd=new Set(o.map(function(x){return x.d})).size;

  var d=document.createElement('div'); d.className='card';
  var h=document.createElement('div'); h.className='head';
  h.innerHTML='<span class="kod">'+g.k+'</span>'+(g.m?'<span class="pil">'+g.m+'</span>':'')+
    '<span class="pil">'+g.kat+'</span><span class="spread">'+nd+' dyqane · '+pj.join(' · ')+
    (rritje>=50?' <span class="big">+'+rritje+'%</span>':'')+'</span>';
  var t=document.createElement('table'); t.className='hidden';
  var iBest=o.findIndex(function(x){return x.s && !x.p}); if(iBest<0) iBest=0;
  var gjere=window.matchMedia('(min-width:621px)').matches;
  var rows=gjere?'<tr><th>Dyqani</th><th>Produkti</th><th style="text-align:right">Çmimi</th></tr>':'';
  o.forEach(function(x,idx){
    var dyq=x.d+(x.j?' <span class="tag">· Kosovë</span>':'')+(x.s?'':' <span class="tag">· pa stok</span>');
    var pro=(x.u?'<a href="'+x.u+'" target="_blank" rel="noopener">'+x.e+'</a>':x.e)+
            (x.l?' <span class="tag">· '+x.l+'</span>':'')+(x.p?' <span class="tag">· paketë</span>':'');
    var cm='<td class="c">'+lek(x.c)+'</td>';
    rows+='<tr class="'+(idx===iBest?'best':(x.j?'jashte':''))+'">'+
      (gjere ? '<td>'+dyq+'</td><td>'+pro+'</td>'+cm
             : '<td class="d">'+dyq+cm+'</td><td class="e">'+pro+'</td>')+'</tr>';
  });
  t.innerHTML=rows;
  h.onclick=function(){t.classList.toggle('hidden')};
  d.appendChild(h); d.appendChild(t); return d;
}
function vizato(){
  var s=q.value.trim().toUpperCase().replace(/[\s-]/g,''), kat=selKat.value;
  var lista=D;
  if(vAL.checked) lista=lista.filter(function(g){return g.nal>=2});
  if(kat) lista=lista.filter(function(g){return g.kat===kat});
  if(s) lista=lista.filter(function(g){
    return g.k.indexOf(s)>-1 || (g.m||'').toUpperCase().indexOf(s)>-1 ||
           g.o.some(function(x){return x.e.toUpperCase().replace(/[\s-]/g,'').indexOf(s)>-1});
  });
  out.innerHTML='';
  var n=0;
  for(var i=0;i<lista.length && n<150;i++){var c=card(lista[i]); if(c){out.appendChild(c); n++;}}
  document.getElementById('sub').textContent=lista.length+(lista.length===1?' produkt që shitet':' produkte që shiten')+' në 2+ dyqane'+
    (vAL.checked?' shqiptare':'')+' · përditësuar '+KUR;
  if(!n) out.innerHTML='<p class="none">Asgjë nuk u gjet.</p>';
  else if(lista.length>n){var p=document.createElement('p');p.className='none';
    p.textContent='…dhe '+(lista.length-n)+' të tjera. Ngushto kërkimin.';out.appendChild(p)}
}
fetch('krahasimi.json').then(function(r){return r.json()}).then(function(j){
  D=j;
  var kats={}; D.forEach(function(g){kats[g.kat]=(kats[g.kat]||0)+1});
  Object.keys(kats).sort().forEach(function(k){
    var o=document.createElement('option'); o.value=k; o.textContent=k+' ('+kats[k]+')'; selKat.appendChild(o);
  });
  vizato();
}).catch(function(){document.getElementById('sub').textContent='Të dhënat nuk u ngarkuan.'});
[q,vAL,vSTOK,selKat].forEach(function(el){el.addEventListener(el.tagName==='INPUT'&&el.type==='search'?'input':'change',vizato)});
</script></body></html>"""

if __name__ == "__main__":
    g = ndertо()
    kur = datetime.now(TIRANE).strftime("%d.%m.%Y %H:%M")
    json.dump(g, open(os.path.join(DOCS, "krahasimi.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(DOCS, "krahaso.html"), "w", encoding="utf-8").write(FAQE.replace("__KUR__", kur))
    al = sum(1 for x in g if x["nal"] >= 2)
    print("grupe gjithsej:", len(g), "| me 2+ dyqane shqiptare:", al)
    print("kategori:", len({x["kat"] for x in g}))
