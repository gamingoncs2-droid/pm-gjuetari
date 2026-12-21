#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ndërton një faqe statike rezervë, që punon pa bazën e të dhënave.

Pse: kur kuota e D1-së mbaron, çdo faqe kthen gabim dhe vizitori sheh vetëm një
mesazh. Kjo faqe nuk e pyet bazën fare — kategoritë dhe ofertat janë shkruar
brenda saj gjatë ndërtimit, dhe kërkimi bëhet te shfletuesi mbi p.json, i cili
rifreskohet bashkë me dyqanet. Shërbehet nga GitHub Pages, pa kufij leximi.

Dalja: docs/statike/index.html
"""
import json, io, os, sqlite3, html, sys

BAZA = sys.argv[1] if len(sys.argv) > 1 else "krahaso.db"
DALJA = sys.argv[2] if len(sys.argv) > 2 else "../docs/statike"
PAMJA = "https://krahaso.printertechn.workers.dev"   # figurat i shërben Worker-i, pa bazë


def nr(n):
    return f"{n:,}".replace(",", ".")


def main():
    db = sqlite3.connect(BAZA)
    db.row_factory = sqlite3.Row
    pb = {r["celesi"]: json.loads(r["vlera"])
          for r in db.execute("SELECT celesi, vlera FROM permbledhje")}
    kat = pb.get("kategorite_kryesore") or []
    ofertat = (pb.get("ofertat") or [])[:12]
    numrat = pb.get("numrat") or {}

    e = html.escape
    kartelat = "".join(f'''<a class="kat" href="#" data-kat="{e(k['emri'])}">
      <span class="ik">{e(k.get('ikona') or '📦')}</span>
      <b>{e(k['emri'])}</b><i>{nr(k['n'])} produkte</i></a>''' for k in kat)

    oferta_html = "".join(f'''<div class="of">
      <div class="em">{e(o['emri'])[:90]}</div>
      <div class="cm"><s>{nr(o['cmimi_para'])} L</s> <b>{nr(o['cmimi'])} L</b>
      <span class="zb">-{o['zbritja']}%</span></div>
      <div class="dq">{e(o['dyqani'])}</div></div>''' for o in ofertat if o.get("cmimi_para"))

    faqja = f'''<!doctype html>
<html lang="sq"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>KRAHASO.AL — krahaso çmimet e dyqaneve në Shqipëri</title>
<meta name="description" content="Krahaso çmimet e {nr(numrat.get('dyqane', 0))} dyqaneve shqiptare.">
<style>
:root{{--sfond:#070D1B;--siper:#101A30;--rrezja:#14213B;--vije:#263751;
--tekst:#F8FAFC;--tekst2:#94A3B8;--kuqe:#FF3B30;--jeshile:#16C784}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--sfond);color:var(--tekst);
font:15px/1.5 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}}
.kuti{{max-width:1240px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px))}}
header{{background:var(--siper);border-bottom:1px solid var(--vije);padding:12px 0}}
header .kuti{{display:flex;align-items:center;gap:14px;flex-wrap:wrap}}
.shenja{{width:42px;height:42px;border-radius:11px;display:grid;place-items:center;
background:linear-gradient(140deg,#FF3B30,#C81E2B);font-size:21px}}
.emri{{font-weight:900;font-size:21px;letter-spacing:-.02em}}
.emri span{{color:#38D9FF}}
.nenemri{{color:var(--tekst2);font-size:12px}}
.baner{{position:relative;margin:16px 0;border-radius:18px;overflow:hidden;line-height:0;
background:#0d1830;box-shadow:0 18px 50px rgba(0,0,0,.42)}}
/* Raporti mbahet edhe nëse figura vonon ose s'ngarkohet: ndryshe kutia e
   kërkimit, që rri mbi të, do të shembej bashkë me të. */
.i-gjere{{aspect-ratio:1536/1024}}
.i-ngushte{{aspect-ratio:1210/510}}
.baner img{{width:100%;height:100%;object-fit:cover;display:block}}
.i-ngushte,.pikat,form.kerko.poshte{{display:none}}
/* kutia e vërtetë pikërisht mbi atë të vizatuarin, në përqindje të figurës */
form.kerko.mbi{{position:absolute;left:3.15%;top:75.3%;width:35.05%;height:8.35%;
display:flex;background:#fff;border-radius:999px;padding:0}}
form.kerko.mbi input{{flex:1;min-width:0;border:0;outline:0;background:transparent;
font:inherit;font-size:min(1.45vw,21px);color:#0b1220;padding:0 2% 0 4.4%}}
form.kerko.mbi button{{border:0;border-radius:999px;cursor:pointer;color:#fff;font-weight:800;
white-space:nowrap;font-size:min(1.45vw,21px);padding:0 min(2.6vw,38px);
background:linear-gradient(140deg,#FF2E25,#E01B22)}}
@media(max-width:860px){{
  .i-gjere{{display:none}}
  .i-ngushte{{display:block}}
  .pikat{{display:flex;flex-direction:column;gap:9px;list-style:none;margin:12px 0 0;padding:0}}
  .pikat li{{display:flex;align-items:center;gap:11px;font-weight:700;font-size:16px}}
  .pikat i{{flex:0 0 auto;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;
    font-style:normal;font-size:14px;background:linear-gradient(140deg,#FF3B30,#C81E2B)}}
  form.kerko.poshte{{display:flex;flex-direction:column;gap:7px;background:#fff;border-radius:18px;
    padding:7px;margin:12px 0 0;box-shadow:0 14px 34px rgba(0,0,0,.34)}}
  form.kerko.poshte input{{border:0;outline:0;background:#f1f5f9;border-radius:13px;
    font:inherit;font-size:16px;color:#0b1220;padding:13px 12px}}
  form.kerko.poshte button{{border:0;border-radius:13px;background:linear-gradient(140deg,#FF2E25,#E01B22);
    color:#fff;font-weight:800;padding:13px;cursor:pointer;width:100%}}
}}
h2{{font-size:19px;margin:26px 0 12px}}
.kategorite{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:11px}}
.kat{{background:var(--siper);border:1px solid var(--vije);border-radius:14px;padding:14px;
text-align:center;text-decoration:none;color:var(--tekst)}}
.kat .ik{{font-size:24px;display:block;margin-bottom:6px}}
.kat b{{display:block;font-size:14px}}
.kat i{{display:block;color:var(--tekst2);font-size:12px;font-style:normal;margin-top:3px}}
.ofertat{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:11px}}
.of{{background:var(--siper);border:1px solid var(--vije);border-radius:14px;padding:13px}}
.of .em{{font-size:13.5px;line-height:1.35;min-height:54px}}
.of .cm{{margin-top:8px}}
.of s{{color:var(--tekst2);font-size:12.5px}}
.of b{{color:var(--jeshile);font-size:17px;margin-left:6px}}
.of .zb{{background:var(--kuqe);border-radius:6px;padding:1px 6px;font-size:11.5px;font-weight:800}}
.of .dq{{color:var(--tekst2);font-size:12px;margin-top:5px}}
#rez{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:11px}}
.pr{{background:var(--siper);border:1px solid var(--vije);border-radius:14px;padding:13px}}
.pr .fig{{width:100%;aspect-ratio:4/3;border-radius:10px;overflow:hidden;background:var(--rrezja);
margin-bottom:9px;display:block}}
.pr .fig img{{width:100%;height:100%;object-fit:contain;background:#fff;display:block}}
.pr a{{color:var(--tekst);text-decoration:none;font-size:13.5px;line-height:1.35}}
.pr .c{{color:var(--jeshile);font-weight:800;font-size:16px;margin-top:7px}}
.pr .d{{color:var(--tekst2);font-size:12px}}
.njoftim{{background:#1b2a1f;border:1px solid #2f5a3a;border-radius:12px;padding:11px 14px;
margin:14px 0;font-size:13.5px;color:#b9f6ca}}
footer{{margin-top:34px;padding:20px 0;border-top:1px solid var(--vije);
color:var(--tekst2);font-size:13px;text-align:center}}
</style></head><body>
<header><div class="kuti">
  <div class="shenja">🔍</div>
  <div><div class="emri">KRAHASO<span>.AL</span></div>
       <div class="nenemri">Një kërkim. Të gjitha dyqanet.</div></div>
</div></header>
<main class="kuti">
  <div class="baner i-gjere">
    <img src="{PAMJA}/media/hero.webp" alt="KRAHASO.AL" loading="eager">
    <form class="kerko mbi" onsubmit="kerko(event)">
      <input id="q" placeholder="Kërko produktin…" autocomplete="off">
      <button type="submit">Kërko →</button>
    </form>
  </div>
  <div class="baner i-ngushte">
    <img src="{PAMJA}/media/hero-tel.webp" alt="KRAHASO.AL" loading="eager">
  </div>
  <ul class="pikat">
    <li><i>🏷️</i>Gjej ofertat më të mira</li>
    <li><i>%</i>Kurse më shumë</li>
    <li><i>🛡️</i>Bli me besim</li>
  </ul>
  <form class="kerko poshte" onsubmit="kerko(event)">
    <input id="q2" placeholder="Kërko produktin…" autocomplete="off">
    <button type="submit">Kërko →</button>
  </form>
  <div class="njoftim">Kjo faqe punon pa bazën e të dhënave: kërkimi bëhet te
  shfletuesi yt mbi {nr(numrat.get('produkte', 0))} produkte të përditësuara çdo tre orë.</div>
  <div id="rez"></div>
  <h2>🗂️ Kategoritë</h2>
  <div class="kategorite">{kartelat}</div>
  <h2>🔥 Ofertat më të mira</h2>
  <div class="ofertat">{oferta_html}</div>
</main>
<footer>© 2026 KRAHASO.AL · Made in Albania</footer>
<script>
// Adresa e plotë: kjo faqe shërbehet edhe nga Worker-i, ku një shteg relativ
// do të tregonte te një vend ku p.json nuk ndodhet.
const BURIMI = 'https://gamingoncs2-droid.github.io/pm-gjuetari/p.json';
let P = null, duke = false;
async function ngarko() {{
  if (P || duke) return P;
  duke = true;
  const r = await fetch(BURIMI);
  const d = await r.json();
  // formati i ngjeshur: [dyqani, lloji, emri, cmimi, ..., shtegu, modeli]
  P = (d.p || []).filter(x => x[3] > 0).map(x => ({{
    emri: x[2], cmimi: x[3], dyqani: d.d[x[0]] || '', lloji: d.l[x[1]] || '',
    link: (d.h[x[0]] || '') + (x[7] || ''), foto: x[9] || ''
  }}));
  duke = false;
  return P;
}}
function nrf(n) {{ return String(Math.round(n)).replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.'); }}
async function kerko(ev) {{
  if (ev) ev.preventDefault();
  const q = (document.activeElement && document.activeElement.value !== undefined
             ? document.activeElement.value
             : (document.getElementById('q').value || document.getElementById('q2').value)
            ).trim().toLowerCase();
  const rez = document.getElementById('rez');
  if (q.length < 2) {{ rez.innerHTML = ''; return; }}
  rez.innerHTML = '<p>Po kërkoj…</p>';
  const p = await ngarko();
  const fjalet = q.split(/\\s+/);
  const gj = p.filter(x => {{
    const em = (x.emri || '').toLowerCase();
    return fjalet.every(f => em.includes(f));
  }}).sort((a, b) => a.cmimi - b.cmimi).slice(0, 60);
  rez.innerHTML = gj.length
    ? gj.map(x => `<div class="pr">${{x.foto ? `<span class="fig"><img src="${{x.foto}}" alt="" loading="lazy" onerror="this.style.display='none'"></span>` : ''}}<a href="${{x.link || '#'}}" target="_blank" rel="noopener">
        ${{(x.emri || '').replace(/[<>]/g, '')}}</a>
        <div class="c">${{nrf(x.cmimi)}} Lekë</div>
        <div class="d">${{(x.dyqani || '').replace(/[<>]/g, '')}}</div></div>`).join('')
    : '<p>Nuk u gjet asgjë për këtë kërkim.</p>';
}}
document.querySelectorAll('.kat').forEach(a => a.addEventListener('click', e => {{
  e.preventDefault();
  document.getElementById('q').value = a.dataset.kat;
  document.getElementById('q2').value = a.dataset.kat;
  kerko();
}}));
</script></body></html>'''

    os.makedirs(DALJA, exist_ok=True)
    io.open(os.path.join(DALJA, "index.html"), "w", encoding="utf-8").write(faqja)
    print(f"faqja statike u shkrua: {len(faqja)//1024} KB, "
          f"{len(kat)} kategori, {len(ofertat)} oferta")


main()
