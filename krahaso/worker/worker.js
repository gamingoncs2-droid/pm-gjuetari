// ============================================================
//  KRAHASO.AL — Worker (faqe të gatshme për Google + API)
//  Pamja: panel i errët, blu elektrik + cyan, veprimet me portokalli.
// ============================================================

const esc = s => String(s ?? "").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nr = n => n == null ? "—" : Number(n).toLocaleString("de-DE");
const L = n => n == null ? "—" : nr(n) + " Lekë";

const KATEGORI_IKONA = {
  "Toner/Bojë": "🎨", "Printer": "🖨️", "Laptop": "💻", "Kompjuter": "🖥️", "Monitor": "🖥️",
  "Telefon & Tablet": "📱", "Kufje & Audio": "🎧", "TV & Audio": "📺", "Rrjet": "🌐",
  "Kabllo & Adaptorë": "🔌", "Tastierë & Maus": "⌨️", "Komponentë PC": "🧩", "UPS & Rrymë": "🔋",
  "Lavatriçe & Tharëse": "🧺", "Elektroshtëpiake": "🏠", "Bakalli": "🛒", "Fruta & Perime": "🥬",
  "Mish & Peshk": "🥩", "Bulmet & Vezë": "🧀", "Pije joalkoolike": "🥤", "Pije alkoolike": "🍷",
  "Kafe & Çaj": "☕", "Ëmbëlsira & Snacks": "🍫", "Higjenë & Pastrim": "🧴", "Bebe": "🍼",
  "Enë & Kuzhinë": "🍽️", "Kujdes personal": "💧", "Duhan & Cigare": "🚬", "Bukë & Furrë": "🍞"
};
const ikona = e => KATEGORI_IKONA[e] || "📦";

// ---------------- shtresa e pamjes ----------------
function shtresa({ titulli, pershkrimi, kanonik, skema, shtegu, trupi, q = "" }) {
  return `<!doctype html><html lang="sq" data-tema="erret"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${esc(titulli)}</title>
<meta name="description" content="${esc(pershkrimi)}">
<link rel="canonical" href="${esc(kanonik)}">
<meta property="og:title" content="${esc(titulli)}"><meta property="og:description" content="${esc(pershkrimi)}">
<meta property="og:type" content="website"><meta property="og:locale" content="sq_AL">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap">
<style>${CSS}</style>
${skema ? `<script type="application/ld+json">${JSON.stringify(skema)}</script>` : ""}
</head><body>
${koka(q)}
<main class="vija">
${shtegu ? `<nav class="rruga">${shtegu}</nav>` : ""}
${trupi}
</main>
${fundi()}
<script>${JS_FAQES}</script>
</body></html>`;
}

const CSS = `
:root{
 --sfondi:#070D1B; --sfondi2:#101A30; --karta:#14213B;
 --blu:#168BFF; --cyan:#38D9FF; --portokalli:#FF7918; --kuqe:#F02D45; --mire:#16C784;
 --tekst:#F8FAFC; --tekst2:#94A3B8; --vija:#263751; --r:14px;
 --hije:0 1px 2px rgba(0,0,0,.4),0 10px 30px -14px rgba(0,0,0,.7);
}
html[data-tema="drite"]{
 --sfondi:#f4f7fc; --sfondi2:#ffffff; --karta:#ffffff; --tekst:#0b1220; --tekst2:#5b6b85; --vija:#dfe6f2;
 --hije:0 1px 2px rgba(15,23,42,.05),0 10px 26px -16px rgba(15,23,42,.3);
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--sfondi);color:var(--tekst);font:15px/1.6 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
 -webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.vija{max-width:1480px;margin:0 auto;padding-left:max(14px,env(safe-area-inset-left,0px));padding-right:max(14px,env(safe-area-inset-right,0px))}
.cmim{font-family:'JetBrains Mono',ui-monospace,Menlo,monospace;font-variant-numeric:tabular-nums;letter-spacing:-.02em}

/* ---- koka ---- */
header.krye{position:sticky;top:0;z-index:40;background:color-mix(in srgb,var(--sfondi) 86%,transparent);
 backdrop-filter:blur(16px);border-bottom:1px solid var(--vija)}
header.krye .vija{display:flex;align-items:center;gap:14px;padding-block:10px}
.logo{display:flex;align-items:center;gap:10px;flex:none}
.logo .shenja{width:42px;height:42px;border-radius:13px;display:grid;place-items:center;
 background:linear-gradient(140deg,#FF3B30,#C81E2B);box-shadow:0 8px 20px -10px #FF3B30}
.logo .shenja svg{width:24px;height:24px}
.logo b{font-size:19px;letter-spacing:-.03em;line-height:1.05;display:block}
.logo b span{color:var(--blu)}
.logo small{display:block;font-size:10.5px;color:var(--tekst2);letter-spacing:.01em}
nav.menu{display:flex;gap:4px;margin-left:8px;flex:1;min-width:0;overflow:auto;scrollbar-width:none}
nav.menu::-webkit-scrollbar{display:none}
nav.menu a{display:inline-flex;align-items:center;gap:7px;padding:9px 13px;border-radius:11px;font-size:13.5px;
 font-weight:600;color:var(--tekst2);white-space:nowrap}
nav.menu a:hover{color:var(--tekst);background:var(--sfondi2)}
nav.menu a.on{color:#fff;background:linear-gradient(135deg,var(--blu),#0e6fd6)}
.vegla{display:flex;align-items:center;gap:8px;flex:none}
.vegla button{width:38px;height:38px;border-radius:11px;border:1px solid var(--vija);background:var(--sfondi2);
 color:var(--tekst2);font-size:16px;cursor:pointer}
.vegla button:hover{color:var(--tekst);border-color:var(--blu)}

/* ---- heroi ---- */
.hero{position:relative;overflow:hidden;border-radius:22px;margin-top:16px;padding:34px 26px;
 background:radial-gradient(1100px 380px at 12% -10%,rgba(22,139,255,.22),transparent 62%),
            radial-gradient(760px 320px at 92% 0%,rgba(56,217,255,.14),transparent 60%),var(--sfondi2);
 border:1px solid var(--vija)}
.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,520px);gap:22px;align-items:center}
.hero .ilustrim{align-self:stretch;display:grid;place-items:center}
.hero .ilustrim svg,.hero .ilustrim img{width:100%;height:auto;max-height:300px;object-fit:cover}
@media(max-width:980px){.hero{grid-template-columns:1fr}.hero .ilustrim{display:none}}
.hero h1{font-size:clamp(25px,4.6vw,46px);line-height:1.08;letter-spacing:-.035em;margin:0 0 10px;font-weight:800}
.hero h1 em{font-style:normal;color:var(--blu)}
.hero p.nen{color:var(--tekst2);font-size:clamp(14px,1.6vw,17px);margin:0 0 20px;max-width:640px}
form.kerko{display:flex;gap:10px;max-width:760px}
form.kerko .kuti{flex:1;min-width:0;display:flex;align-items:center;gap:10px;background:var(--karta);
 border:1px solid var(--vija);border-radius:13px;padding:0 14px}
form.kerko input{flex:1;min-width:0;background:none;border:0;outline:none;color:var(--tekst);font:inherit;
 font-size:15px;padding:14px 0}
form.kerko input::placeholder{color:var(--tekst2)}
form.kerko button{padding:0 24px;border:0;border-radius:13px;font:inherit;font-weight:700;font-size:15px;color:#fff;
 cursor:pointer;background:linear-gradient(135deg,var(--blu),#0a62c4);white-space:nowrap}
.premtimet{display:flex;flex-wrap:wrap;gap:18px;margin-top:16px;font-size:13px;color:var(--tekst2)}
.premtimet b{color:var(--tekst);font-weight:600}

/* ---- rripi i kategorive ---- */
.rripi{display:flex;gap:10px;overflow:auto;padding:4px 2px 10px;scrollbar-width:none;scroll-snap-type:x proximity}
.rripi::-webkit-scrollbar{display:none}
.kat{flex:0 0 auto;width:132px;scroll-snap-align:start;background:var(--karta);border:1px solid var(--vija);
 border-radius:var(--r);padding:14px 12px;text-align:center;transition:.15s}
.kat:hover{border-color:var(--blu);transform:translateY(-2px)}
.kat .ik{font-size:24px;line-height:1}
.kat .em{font-size:12.5px;font-weight:600;margin-top:8px;line-height:1.25}
.kat .n{font-size:11px;color:var(--tekst2);margin-top:2px}

/* ---- rrjeti i panelit ---- */
.panel{display:grid;grid-template-columns:250px minmax(0,1fr) 300px;gap:16px;align-items:start;margin-top:18px}
.kuti{background:var(--karta);border:1px solid var(--vija);border-radius:var(--r);box-shadow:var(--hije)}
.kuti .tit{display:flex;align-items:center;gap:9px;padding:14px 16px;border-bottom:1px solid var(--vija);
 font-weight:700;font-size:14.5px}
.kuti .trup{padding:14px 16px}
aside .kuti{margin-bottom:14px}
label.fsh{display:block;font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--tekst2);
 font-weight:700;margin:12px 0 7px}
label.fsh:first-child{margin-top:0}
select,input.fush{width:100%;padding:10px 11px;border-radius:10px;border:1px solid var(--vija);
 background:var(--sfondi2);color:var(--tekst);font:inherit;font-size:13.5px}
.dy{display:flex;gap:8px}
.butoni{display:inline-flex;align-items:center;justify-content:center;gap:7px;width:100%;padding:11px;border:0;
 border-radius:11px;font:inherit;font-weight:700;font-size:13.5px;cursor:pointer;color:#fff;
 background:linear-gradient(135deg,var(--portokalli),#ff5a1f)}
.butoni.heshtur{background:var(--sfondi2);color:var(--tekst2);border:1px solid var(--vija)}
.butoni.heshtur:hover{color:var(--tekst);border-color:var(--blu)}

/* ---- kartela e krahasimit ---- */
.krah{display:grid;grid-template-columns:minmax(220px,1fr) repeat(auto-fit,minmax(150px,190px));gap:0;
 border-bottom:1px solid var(--vija)}
.krah:last-child{border-bottom:0}
.krah .info{padding:16px;border-right:1px solid var(--vija)}
.krah .info h3{margin:0 0 4px;font-size:16px;line-height:1.3;letter-spacing:-.01em}
.krah .info .meta{font-size:12.5px;color:var(--tekst2)}
.krah .dyqan{padding:16px;text-align:center;border-right:1px solid var(--vija)}
.krah .dyqan:last-child{border-right:0}
.krah .dyqan .emri{font-size:12.5px;font-weight:600;color:var(--tekst2);margin-bottom:6px;
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.krah .dyqan .c{font-size:19px;font-weight:800}
.krah .dyqan.liri .c{color:var(--mire)}
.krah .dyqan .shko{display:inline-block;margin-top:9px;padding:7px 13px;border-radius:9px;font-size:12px;
 font-weight:700;color:#fff;background:linear-gradient(135deg,var(--portokalli),#ff5a1f)}
.shirit{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:11px 16px;font-size:12.5px;
 border-top:1px solid var(--vija);color:var(--tekst2)}
.shirit .ok{color:var(--mire);font-weight:600}

/* ---- kartela produkti ---- */
.rrjet{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,208px),1fr));gap:12px}
.prod{display:flex;flex-direction:column;background:var(--karta);border:1px solid var(--vija);border-radius:var(--r);
 padding:13px;transition:.15s}
.prod:hover{border-color:var(--blu);transform:translateY(-2px)}
.prod .em{font-size:13.5px;font-weight:600;line-height:1.35;display:-webkit-box;-webkit-line-clamp:3;
 -webkit-box-orient:vertical;overflow:hidden;min-height:3.5em}
.prod .c{margin-top:auto;padding-top:11px;font-size:18px;font-weight:800}
.prod .dq{font-size:11.5px;color:var(--tekst2);margin-top:3px}

/* ---- ofertat ---- */
.ofe{display:flex;gap:11px;padding:11px 0;border-bottom:1px solid var(--vija)}
.ofe:last-child{border-bottom:0}
.ofe .t{flex:1;min-width:0}
.ofe .em{font-size:12.5px;font-weight:600;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;
 -webkit-box-orient:vertical;overflow:hidden}
.ofe .vj{font-size:11.5px;color:var(--tekst2);text-decoration:line-through}
.ofe .re{font-size:15px;font-weight:800;color:var(--portokalli)}
.ulje{flex:none;align-self:flex-start;background:var(--kuqe);color:#fff;font-size:11px;font-weight:800;
 padding:3px 7px;border-radius:7px}

.shen{display:inline-block;font-size:11px;padding:3px 9px;border-radius:999px;background:var(--sfondi2);
 color:var(--tekst2);border:1px solid var(--vija);margin-right:5px}
.shen.ok{color:var(--mire);border-color:rgba(22,199,132,.35);background:rgba(22,199,132,.1)}

/* ---- tabela ---- */
table{width:100%;border-collapse:collapse}
th,td{padding:12px 14px;text-align:left;border-bottom:1px solid var(--vija);font-size:14px}
th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--tekst2);font-weight:700}
tr:last-child td{border-bottom:0}
tr.liri td{background:rgba(22,199,132,.07)}
tr.liri td.c{color:var(--mire)}
td.c{font-weight:800;font-size:16px;white-space:nowrap}

/* ---- vlerat ---- */
.vlerat{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,128px),1fr));gap:10px}
.vlera{background:var(--sfondi2);border:1px solid var(--vija);border-radius:12px;padding:14px 10px;text-align:center}
.rripi-fund{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1.1fr) minmax(0,1fr);gap:14px;margin-top:16px;align-items:start}
@media(max-width:1100px){.rripi-fund{grid-template-columns:1fr}}
.vlera .ik{font-size:23px}
.vlera .em{font-weight:700;font-size:13.5px;margin-top:7px}
.vlera .pe{font-size:12px;color:var(--tekst2);margin-top:3px}

.rruga{font-size:12.5px;color:var(--tekst2);padding-block:16px 4px}
.rruga a:hover{color:var(--tekst)}
h1.faqe{font-size:clamp(20px,3.6vw,30px);line-height:1.2;letter-spacing:-.025em;margin:6px 0 6px}
h2.sek{font-size:17px;margin:26px 0 12px;letter-spacing:-.015em;display:flex;align-items:center;gap:9px}
h2.sek a{margin-left:auto;font-size:12.5px;color:var(--blu);font-weight:600}
p.nen{color:var(--tekst2);font-size:13.5px;margin:0 0 14px}
.bosh{padding:40px 16px;text-align:center;color:var(--tekst2)}
.bosh .ik{font-size:32px;display:block;margin-bottom:8px}

footer.fund{margin-top:46px;border-top:1px solid var(--vija);background:var(--sfondi2)}
footer.fund .vija{display:flex;flex-wrap:wrap;gap:18px;align-items:center;padding-block:26px;font-size:13px;color:var(--tekst2)}
footer.fund a:hover{color:var(--tekst)}
footer.fund .lidhje{display:flex;flex-wrap:wrap;gap:16px}
footer.fund .flamuri{margin-left:auto;display:inline-flex;align-items:center;gap:8px;padding:8px 14px;
 border:1px solid var(--vija);border-radius:999px;font-weight:600;font-size:12.5px;color:var(--tekst)}

@media(max-width:1180px){
  .panel{grid-template-columns:230px minmax(0,1fr)}
  .panel aside.djathtas{grid-column:1/-1}
}
@media(max-width:860px){
  header.krye .vija{flex-wrap:wrap;row-gap:8px}
  nav.menu{order:3;width:100%;margin-left:0}
  .panel{grid-template-columns:1fr}
  .panel aside.majtas{order:2}
  .panel .qender{order:1}
  .panel aside.djathtas{order:3}
  .hero{padding:24px 16px}
  form.kerko{flex-direction:column}
  form.kerko button{padding:13px}
  .krah{grid-template-columns:1fr}
  .krah .info{border-right:0;border-bottom:1px solid var(--vija)}
  .krah .dyqan{border-right:0;border-bottom:1px solid var(--vija);display:flex;align-items:center;gap:10px;text-align:left}
  .krah .dyqan .emri{margin:0;flex:1}
  .krah .dyqan .shko{margin:0}
  table{display:block}thead{display:none}tbody,tr,td{display:block}
  tr{border:1px solid var(--vija);border-radius:var(--r);margin-bottom:10px;padding:10px}
  td{border:0;padding:3px 0}
}
`;

const SHENJA = `<span class="shenja" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"
 stroke="#fff" stroke-width="2.2" stroke-linecap="round"><path d="M5 7h14l-1 12H6L5 7Z"/>
 <path d="M9 7a3 3 0 0 1 6 0"/><circle cx="11.5" cy="12.5" r="2.6"/><path d="m14 15 2 2"/></svg></span>`;

function koka(q = "") {
  const lidhje = [["/", "🏠", "Kryefaqja"], ["/kategorite", "🗂️", "Kategoritë"], ["/dyqanet", "🏪", "Dyqanet"],
    ["/ofertat", "🏷️", "Oferta"], ["/historiku", "📈", "Histori Çmimesh"], ["/rreth-nesh", "ℹ️", "Rreth Nesh"]];
  return `<header class="krye"><div class="vija">
  <a class="logo" href="/">${SHENJA}
    <span><b>KRAHASO<span>.AL</span></b><small>Një kërkim. Të gjitha dyqanet.</small></span></a>
  <nav class="menu">${lidhje.map(([u, i, e]) => `<a href="${u}" data-rr="${u}">${i} ${e}</a>`).join("")}</nav>
  <div class="vegla"><button id="tema" title="Ndrysho pamjen" aria-label="Ndrysho pamjen">🌙</button></div>
</div></header>`;
}

const fundi = () => `<footer class="fund"><div class="vija">
  <a class="logo" href="/">${SHENJA}<span><b>KRAHASO<span>.AL</span></b>
    <small>Një kërkim. Të gjitha dyqanet.</small></span></a>
  <div class="lidhje"><a href="/rreth-nesh">Rreth Nesh</a><a href="/rreth-nesh#privatesia">Politika e Privatësisë</a>
    <a href="/rreth-nesh#kushtet">Kushtet e Përdorimit</a><a href="/rreth-nesh#kontakt">Kontakt</a>
    <a href="/rreth-nesh#biznes">Për bizneset</a></div>
  <div class="flamuri">🇦🇱 Made in Albania</div>
  <div style="width:100%;text-align:center;opacity:.7">© ${new Date().getFullYear()} KRAHASO.AL</div>
</div></footer>`;

const JS_FAQES = `
(function(){
  var r=document.documentElement, ru=document.querySelector('nav.menu'), sh=location.pathname;
  if(ru)[].forEach.call(ru.querySelectorAll('a'),function(a){
    if(a.getAttribute('data-rr')===sh||(sh==='/'&&a.getAttribute('data-rr')==='/'))a.classList.add('on')});
  try{var t=localStorage.getItem('tema'); if(t)r.setAttribute('data-tema',t);}catch(e){}
  var b=document.getElementById('tema');
  function shenja(){ if(b)b.textContent=r.getAttribute('data-tema')==='drite'?'☀️':'🌙'; }
  shenja();
  if(b)b.onclick=function(){ var n=r.getAttribute('data-tema')==='drite'?'erret':'drite';
    r.setAttribute('data-tema',n); try{localStorage.setItem('tema',n)}catch(e){} shenja(); };
  var rr=document.getElementById('cm-rr'), mx=document.getElementById('cm-max'), et=document.getElementById('cm-eti');
  function etiketa(){ if(!et||!rr)return; var v=Number(rr.value);
    et.textContent='0 – '+v.toLocaleString('de-DE')+' Lekë'; }
  if(rr){ etiketa(); rr.addEventListener('input',function(){ if(mx)mx.value=rr.value; etiketa(); }); }
  if(mx)mx.addEventListener('input',function(){ if(rr&&mx.value)rr.value=mx.value; etiketa(); });
  var f=document.getElementById('lajmerim');
  if(f)f.addEventListener('submit',function(e){
    e.preventDefault();
    var d=new FormData(f), dal=document.getElementById('lajmerim-pergjigje');
    dal.textContent='Duke ruajtur…';
    fetch('/api/lajmerim',{method:'POST',headers:{'content-type':'application/json'},
      body:JSON.stringify({email:d.get('email'),slug:d.get('slug'),cmimi:d.get('cmimi')})})
      .then(function(x){return x.json()})
      .then(function(x){dal.textContent=x.gabim?('Nuk u ruajt: '+x.gabim):'U ruajt. Do të njoftohemi kur të bjerë çmimi.';})
      .catch(function(){dal.textContent='Nuk u ruajt — provo prapë.';});
  });
})();
`;

// ---------------- rrugët ----------------
export default {
  async fetch(kerkesa, env) {
    const u = new URL(kerkesa.url);
    const rr = u.pathname.replace(/\/+$/, "") || "/";
    const baza = env.FAQJA || u.origin;
    const p = u.searchParams;
    try {
      if (kerkesa.method === "POST" && rr === "/api/lajmerim") return await ruajLajmerim(env, kerkesa);
      if (rr === "/") return html(await kryefaqja(env, baza, p));
      if (rr === "/kerko") return html(await kerkimi(env, baza, p));
      if (rr === "/kategorite") return html(await listaKategorive(env, baza));
      if (rr === "/dyqanet") return html(await listaDyqaneve(env, baza));
      if (rr === "/ofertat") return html(await ofertat(env, baza, p));
      if (rr === "/historiku") return html(await historiku(env, baza));
      if (rr === "/rreth-nesh") return html(rrethNesh(baza));
      if (rr.startsWith("/p/")) return html(await produkti(env, baza, dekodo(rr.slice(3))));
      if (rr.startsWith("/k/")) return html(await kategoria(env, baza, dekodo(rr.slice(3)), p));
      if (rr.startsWith("/d/")) return html(await dyqani(env, baza, dekodo(rr.slice(3))));
      if (rr === "/sitemap.xml") return await sitemap(env, baza);
      if (rr === "/media/hero.webp") return figura(HERO_WEBP, "image/webp");
      if (rr === "/robots.txt")
        return new Response(`User-agent: *\nAllow: /\nSitemap: ${baza}/sitemap.xml\n`,
          { headers: { "content-type": "text/plain; charset=utf-8" } });
      if (rr.startsWith("/api/")) return await api(env, rr, p);
      return html(shtresa({ titulli: "Nuk u gjet — KRAHASO.AL", pershkrimi: "Faqja nuk ekziston.",
        kanonik: baza + rr, trupi: `<div class="bosh"><span class="ik">🔍</span>Faqja nuk u gjet.
        <div style="margin-top:12px"><a class="butoni" style="width:auto;padding:11px 18px" href="/">Kthehu te kryefaqja</a></div></div>` }), 404);
    } catch (e) {
      return html(shtresa({ titulli: "Gabim — KRAHASO.AL", pershkrimi: "Ndodhi një gabim.",
        kanonik: baza + rr, trupi: `<div class="bosh"><span class="ik">⚠️</span>${esc(e.message)}</div>` }), 500);
    }
  }
};

const HERO_WEBP = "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";
function figura(b64, lloji) {
  const b = atob(b64), a = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i);
  return new Response(a, { headers: { "content-type": lloji,
    "cache-control": "public, max-age=31536000, immutable" } });
}

const dekodo = s => { try { return decodeURIComponent(s); } catch { return s; } };
const html = (t, s = 200) => new Response(t, { status: s, headers: {
  "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300, s-maxage=900" } });
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: {
  "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });

// ---------------- pjesët e përbashkëta ----------------
const ILUSTRIMI = `<img src="/media/hero.webp" width="740" height="312" alt="Krahaso çmimet — kurse më shumë"
 loading="eager" decoding="async" style="width:100%;height:auto;border-radius:16px;display:block">`;
const ILUSTRIMI_VIZATIM = `<svg viewBox="0 0 460 260" xmlns="http://www.w3.org/2000/svg" role="img"
 aria-label="Kurse më shumë — krahasim çmimesh">
 <defs>
  <linearGradient id="fl" x1="0" y1="0" x2="1" y2="1">
   <stop offset="0%" stop-color="#E63946"/><stop offset="100%" stop-color="#9D1C28"/></linearGradient>
  <linearGradient id="kr" x1="0" y1="0" x2="1" y2="1">
   <stop offset="0%" stop-color="#38D9FF"/><stop offset="100%" stop-color="#168BFF"/></linearGradient>
 </defs>
 <path d="M18 54c90-26 180 26 270 0s140-18 154-6v170c-40-16-96 4-160 10s-150-24-244-6c-14 3-20-2-20-12Z"
       fill="url(#fl)" opacity=".16"/>
 <g transform="translate(36,58)">
  <path d="M0 10h26l20 92h132l22-62H52" fill="none" stroke="url(#kr)" stroke-width="7"
        stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="74" cy="122" r="11" fill="#38D9FF"/><circle cx="160" cy="122" r="11" fill="#38D9FF"/>
  <g transform="translate(96,8)">
   <rect width="76" height="54" rx="11" fill="#FF7918"/>
   <text x="38" y="36" text-anchor="middle" font-family="Inter,sans-serif" font-size="25"
         font-weight="800" fill="#fff">%</text></g>
 </g>
 <g transform="translate(252,36)">
  <text font-family="Inter,sans-serif" font-size="31" font-weight="800" fill="#F8FAFC">Kurse</text>
  <text y="34" font-family="Inter,sans-serif" font-size="31" font-weight="800" fill="#FF7918">më shumë!</text>
  <path d="M2 50c44-13 92-13 136 0" stroke="#E63946" stroke-width="5" fill="none" stroke-linecap="round"/>
 </g>
 <g transform="translate(262,112)" font-family="Inter,sans-serif">
  <rect width="168" height="40" rx="11" fill="#14213B" stroke="#263751"/>
  <circle cx="22" cy="20" r="7" fill="#16C784"/>
  <text x="40" y="25" font-size="14" font-weight="700" fill="#16C784">Më i liri</text>
  <rect y="50" width="168" height="40" rx="11" fill="#14213B" stroke="#263751"/>
  <circle cx="22" cy="70" r="7" fill="#94A3B8"/>
  <text x="40" y="75" font-size="14" font-weight="600" fill="#94A3B8">Dyqani tjetër</text>
  <rect y="100" width="168" height="40" rx="11" fill="#14213B" stroke="#263751"/>
  <circle cx="22" cy="120" r="7" fill="#94A3B8"/>
  <text x="40" y="125" font-size="14" font-weight="600" fill="#94A3B8">Dyqani tjetër</text>
 </g>
</svg>`;

function hero(q = "") {
  return `<section class="hero"><div>
  <h1>Krahaso <em>Çmimet</em> në Shqipëri</h1>
  <p class="nen">Gjej çmimin më të mirë, në të gjitha dyqanet, për çdo produkt.</p>
  <form class="kerko" action="/kerko" method="get">
    <div class="kuti"><span>🔎</span>
      <input name="q" value="${esc(q)}" placeholder="Kërko produkt, markë, model ose barkod…"
             autocomplete="off" enterkeyhint="search" list="sugjerime">
      <datalist id="sugjerime"></datalist></div>
    <button type="submit">Kërko →</button>
  </form>
  <div class="premtimet"><span>⚡ <b>Kërkim i shpejtë</b></span><span>⚖️ <b>Krahasim i saktë</b></span>
    <span>✅ <b>Çmime të përditësuara</b></span></div>
  </div>
  <div class="ilustrim">${ILUSTRIMI}</div>
</section>`;
}

async function rripiKategorive(env) {
  const k = await env.DB.prepare(
    `SELECT kr.emri, kr.slug, kr.ikona, COUNT(DISTINCT p.id) n FROM kategoria kr
     LEFT JOIN kategoria nen ON nen.prindi_id = kr.id
     LEFT JOIN produkti p ON p.kategoria_id = nen.id
     WHERE kr.niveli = 1 GROUP BY kr.id HAVING n > 0 ORDER BY kr.renditja`).all();
  return `<div class="rripi">${k.results.map(x => `<a class="kat" href="/k/${encodeURIComponent(x.slug)}">
  <div class="ik">${x.ikona || ikona(x.emri)}</div><div class="em">${esc(x.emri)}</div>
  <div class="n">${nr(x.n)} produkte</div></a>`).join("")}
  <a class="kat" href="/kategorite"><div class="ik">🧩</div><div class="em">Të gjitha kategoritë</div>
  <div class="n">shfleto</div></a></div>`;
}

async function anaMajte(env, pr = {}) {
  const [dyqanet, markat, kategorite, qytetet] = await Promise.all([
    env.DB.prepare(`SELECT b.slug, b.emri, COUNT(o.id) n FROM biznesi b JOIN oferta o ON o.biznesi_id=b.id
                    WHERE o.aktive=1 GROUP BY b.id ORDER BY n DESC LIMIT 40`).all(),
    env.DB.prepare(`SELECT m.emri, COUNT(p.id) n FROM marka m JOIN produkti p ON p.marka_id=m.id
                    GROUP BY m.id ORDER BY n DESC LIMIT 40`).all(),
    env.DB.prepare(`SELECT k.slug, k.emri FROM kategoria k JOIN produkti p ON p.kategoria_id=k.id
                    GROUP BY k.id ORDER BY COUNT(p.id) DESC LIMIT 40`).all(),
    env.DB.prepare(`SELECT DISTINCT qyteti FROM dega WHERE qyteti IS NOT NULL AND qyteti <> '' ORDER BY qyteti`).all()
  ]);
  const zgjedhur = (a, b) => String(a) === String(b) ? " selected" : "";
  return `<aside class="majtas"><div class="kuti">
  <div class="tit">⚙️ Filtrat</div>
  <form class="trup" method="get" action="${pr.veprimi || "/kerko"}">
    ${pr.q !== undefined ? `<input type="hidden" name="q" value="${esc(pr.q)}">` : ""}
    ${qytetet.results.length ? `<label class="fsh">Qyteti</label>
    <select name="qyteti"><option value="">Të gjitha</option>
      ${qytetet.results.map(x => `<option${zgjedhur(x.qyteti, pr.qyteti)}>${esc(x.qyteti)}</option>`).join("")}</select>` : ""}
    <label class="fsh">Çmimi <span id="cm-eti" style="float:right;text-transform:none;letter-spacing:0;color:var(--tekst)">0 – 500.000 Lekë</span></label>
    <input id="cm-rr" type="range" min="0" max="500000" step="1000" value="${esc(pr.cmax || "500000")}"
           style="width:100%;accent-color:var(--blu);margin:2px 0 8px">
    <div class="dy"><input class="fush" type="number" name="cmin" placeholder="nga" value="${esc(pr.cmin || "")}">
      <input class="fush" id="cm-max" type="number" name="cmax" placeholder="deri" value="${esc(pr.cmax || "")}"></div>
    <label class="fsh">Dyqani</label>
    <select name="dyqan"><option value="">Të gjithë dyqanet</option>
      ${dyqanet.results.map(x => `<option value="${esc(x.slug)}"${zgjedhur(x.slug, pr.dyqan)}>${esc(x.emri)} (${nr(x.n)})</option>`).join("")}</select>
    <label class="fsh">Marka</label>
    <select name="marka"><option value="">Të gjitha markat</option>
      ${markat.results.map(x => `<option${zgjedhur(x.emri, pr.marka)}>${esc(x.emri)}</option>`).join("")}</select>
    <label class="fsh">Kategoria</label>
    <select name="kat"><option value="">Të gjitha</option>
      ${kategorite.results.map(x => `<option value="${esc(x.slug)}"${zgjedhur(x.slug, pr.kat)}>${esc(x.emri)}</option>`).join("")}</select>
    <label class="fsh">Gjendja</label>
    <select name="stok"><option value="">Pa rëndësi</option>
      <option value="ne_stok"${zgjedhur("ne_stok", pr.stok)}>Vetëm në stok</option></select>
    <div style="margin-top:14px;display:grid;gap:8px">
      <button class="butoni" type="submit">Zbato filtrat</button>
      <a class="butoni heshtur" href="${pr.veprimi || "/kerko"}${pr.q ? "?q=" + encodeURIComponent(pr.q) : ""}">↺ Rivendos</a>
    </div>
  </form></div></aside>`;
}

async function anaDjathte(env) {
  const o = await env.DB.prepare(
    `SELECT p.emri, p.slug, o.cmimi, o.cmimi_para, o.zbritja, b.emri dyqani FROM oferta o
     JOIN produkti p ON p.id = o.produkti_id JOIN biznesi b ON b.id = o.biznesi_id
     WHERE o.aktive = 1 AND o.cmimi_para > o.cmimi AND o.cmimi > 0
       AND o.zbritja BETWEEN 15 AND 79
     ORDER BY o.zbritja DESC, o.cmimi_para - o.cmimi DESC LIMIT 8`).all();
  if (!o.results.length) return "";
  return `<aside class="djathtas"><div class="kuti">
  <div class="tit">🔥 Ofertat më të mira<a href="/ofertat" style="margin-left:auto;font-size:12.5px;color:var(--blu)">Të gjitha →</a></div>
  <div class="trup">${o.results.map(x => `<a class="ofe" href="/p/${encodeURIComponent(x.slug)}">
    <div class="t"><div class="em">${esc(x.emri)}</div>
      <div class="vj cmim">${L(x.cmimi_para)}</div>
      <div class="re cmim">${L(x.cmimi)}</div>
      <div style="font-size:11px;color:var(--tekst2)">${esc(x.dyqani)}</div></div>
    <span class="ulje">-${x.zbritja}%</span></a>`).join("")}</div></div>
  ${kutiaLajmerimit()}</aside>`;
}

const kutiaLajmerimit = (slug = "") => `<div class="kuti"><div class="tit">🔔 Njoftim për çmim</div>
<div class="trup"><p class="nen">Të njoftojmë kur çmimi bie nën shifrën që cakton ti.</p>
<form id="lajmerim">
  <input type="hidden" name="slug" value="${esc(slug)}">
  <label class="fsh">Email</label><input class="fush" type="email" name="email" required placeholder="ti@shembull.al">
  <label class="fsh">Çmimi që pret (lekë)</label><input class="fush" type="number" name="cmimi" required placeholder="p.sh. 1500">
  ${slug ? "" : `<label class="fsh">Produkti (adresa e tij)</label>
  <input class="fush" name="slug" placeholder="hape produktin dhe kopjo adresën" required>`}
  <div style="margin-top:12px"><button class="butoni" type="submit">Aktivizo njoftimin</button></div>
  <div id="lajmerim-pergjigje" style="font-size:12.5px;color:var(--tekst2);margin-top:9px"></div>
</form></div></div>`;

const vlerat = () => `<div class="kuti"><div class="tit">⭐ Pse të zgjedhësh KRAHASO.AL?</div>
<div class="trup"><div class="vlerat">
  <div class="vlera"><div class="ik">🚀</div><div class="em">Krahasim në një vend</div>
    <div class="pe">Të gjitha dyqanet bashkë, pa i hapur një nga një.</div></div>
  <div class="vlera"><div class="ik">✅</div><div class="em">Çmime nga faqet e dyqaneve</div>
    <div class="pe">Lexohen disa herë në ditë nga faqet e tyre publike.</div></div>
  <div class="vlera"><div class="ik">🔔</div><div class="em">Njoftime për ulje</div>
    <div class="pe">Cakto çmimin që pret dhe të lajmërojmë.</div></div>
  <div class="vlera"><div class="ik">❤️</div><div class="em">Kurse më shumë</div>
    <div class="pe">Shohim sa kursen vërtet mes dyqanit më të lirë dhe më të shtrenjtit.</div></div>
</div></div></div>`;

// ---------------- kërkimi me filtra ----------------
function filtra(p) {
  return { q: (p.get("q") || "").trim(), qyteti: p.get("qyteti") || "", cmin: p.get("cmin") || "",
    cmax: p.get("cmax") || "", dyqan: p.get("dyqan") || "", marka: p.get("marka") || "",
    kat: p.get("kat") || "", stok: p.get("stok") || "", rendit: p.get("rendit") || "" };
}

async function gjej(env, f, kufi = 60) {
  // kushtet dhe argumentet ndërtohen bashkë, në të njëjtën radhë si në SQL
  const ku = ["o.aktive = 1", "o.cmimi > 0"], arg = [];
  let nga = `FROM oferta o
    JOIN produkti p ON p.id = o.produkti_id
    JOIN biznesi b ON b.id = o.biznesi_id
    LEFT JOIN dega d ON d.id = o.dega_id
    LEFT JOIN marka m ON m.id = p.marka_id
    LEFT JOIN kategoria k ON k.id = p.kategoria_id`;
  if (f.q) {
    nga += ` JOIN kerkimi kk ON kk.rowid = p.id`;
    ku.push("kerkimi MATCH ?");
    arg.push(f.q.replace(/["']/g, " ").split(/\s+/).filter(Boolean).map(w => `"${w}"*`).join(" "));
  }
  if (f.cmin)   { ku.push("o.cmimi >= ?"); arg.push(+f.cmin); }
  if (f.cmax)   { ku.push("o.cmimi <= ?"); arg.push(+f.cmax); }
  if (f.stok === "ne_stok") ku.push("o.stoku = 'ne_stok'");
  if (f.dyqan)  { ku.push("b.slug = ?");   arg.push(f.dyqan); }
  if (f.qyteti) { ku.push("d.qyteti = ?"); arg.push(f.qyteti); }
  if (f.marka)  { ku.push("m.emri = ?");   arg.push(f.marka); }
  if (f.kat)    { ku.push("(k.slug = ? OR k.prindi_id = (SELECT id FROM kategoria WHERE slug = ?))");
                  arg.push(f.kat, f.kat); }
  const sql = `SELECT p.id, p.emri, p.slug, p.modeli, MIN(o.cmimi) cm, MAX(o.cmimi) cmax,
    COUNT(DISTINCT o.biznesi_id) nd, MAX(m.emri) marka, MAX(k.emri) kategoria
    ${nga} WHERE ${ku.join(" AND ")} GROUP BY p.id
    ORDER BY ${f.rendit === "shtrenjte" ? "cm DESC" : f.rendit === "dyqane" ? "nd DESC, cm ASC" : "cm ASC, nd DESC"}
    LIMIT ${Math.min(200, Math.max(1, kufi))}`;
  const r = await env.DB.prepare(sql).bind(...arg).all();
  return r.results;
}

async function ofertatE(env, pid) {
  const r = await env.DB.prepare(
    `SELECT o.*, b.emri dyqani, b.slug dslug, d.qyteti FROM oferta o
     JOIN biznesi b ON b.id = o.biznesi_id LEFT JOIN dega d ON d.id = o.dega_id
     WHERE o.produkti_id = ? AND o.aktive = 1 ORDER BY (o.cmimi IS NULL), o.cmimi ASC`).bind(pid).all();
  return r.results;
}

function bllokuKrahasimit(p, of) {
  const me = of.filter(x => x.cmimi > 0).slice(0, 4);
  if (!me.length) return "";
  const liri = me[0];
  return `<div class="krah">
  <div class="info"><h3><a href="/p/${encodeURIComponent(p.slug)}">${esc(p.emri)}</a></h3>
    <div class="meta">${p.marka ? `<span class="shen">${esc(p.marka)}</span>` : ""}
      ${p.modeli ? `<span class="shen">${esc(p.modeli)}</span>` : ""}
      ${p.kategoria ? `<span class="shen">${esc(p.kategoria)}</span>` : ""}</div></div>
  ${me.map((o, i) => `<div class="dyqan${i === 0 ? " liri" : ""}">
    <div class="emri">${esc(o.dyqani)}</div>
    <div class="c cmim">${L(o.cmimi)}</div>
    ${o.linku ? `<a class="shko" href="${esc(o.linku)}" rel="nofollow noopener" target="_blank">Shiko →</a>` : ""}
  </div>`).join("")}
</div>
<div class="shirit"><span class="ok">✔ Më i liri: ${L(liri.cmimi)} te ${esc(liri.dyqani)}</span>
  ${me.length > 1 ? `<span>· kursen ${L(me[me.length - 1].cmimi - liri.cmimi)}</span>` : ""}
  <span style="margin-left:auto">🕒 lexuar ${esc(String(liri.pare_me || "").slice(0, 16))}</span></div>`;
}

// ---------------- faqet ----------------
async function kryefaqja(env, baza, p) {
  const f = filtra(p);
  const [rripi, majtas, djathtas, numrat] = await Promise.all([
    rripiKategorive(env), anaMajte(env, { ...f, veprimi: "/kerko" }), anaDjathte(env),
    env.DB.prepare(`SELECT (SELECT COUNT(*) FROM produkti) p,(SELECT COUNT(*) FROM oferta) o,
                           (SELECT COUNT(*) FROM biznesi) b`).first()
  ]);
  const kr = await env.DB.prepare(
    `SELECT p.id, p.emri, p.slug, p.modeli, m.emri marka, k.emri kategoria,
            COUNT(DISTINCT o.biznesi_id) nd, MIN(o.cmimi) cm, MAX(o.cmimi) cx
     FROM produkti p JOIN oferta o ON o.produkti_id = p.id AND o.aktive = 1 AND o.cmimi > 0
     LEFT JOIN marka m ON m.id = p.marka_id LEFT JOIN kategoria k ON k.id = p.kategoria_id
     GROUP BY p.id
     HAVING nd >= 3 AND cx <= cm * 3   -- hendek më i madh do të thotë specifika të ndryshme, jo kursim
     ORDER BY (cx - cm) DESC LIMIT 5`).all();
  const bllok = [];
  for (const x of kr.results) bllok.push(bllokuKrahasimit(x, await ofertatE(env, x.id)));
  return shtresa({
    titulli: "KRAHASO.AL — krahaso çmimet e dyqaneve në Shqipëri",
    pershkrimi: `Krahaso çmimet e ${nr(numrat.p)} produkteve nga ${numrat.b} dyqane shqiptare dhe gjej më të lirin.`,
    kanonik: baza + "/",
    skema: { "@context": "https://schema.org", "@type": "WebSite", name: "KRAHASO.AL", url: baza,
      potentialAction: { "@type": "SearchAction", target: `${baza}/kerko?q={search_term_string}`,
        "query-input": "required name=search_term_string" } },
    trupi: `${hero()}${rripi}
<div class="panel">${majtas}
  <div class="qender"><div class="kuti">
    <div class="tit">📊 Ku ka më shumë ndryshim çmimi</div>
    ${bllok.join("") || `<div class="bosh">Ende s'ka produkte në disa dyqane.</div>`}
  </div>
  </div>
${djathtas}</div>
<div class="rripi-fund">${await kutiaHistorise(env)}${vlerat()}${kutiaLajmerimit()}</div>
<p class="nen" style="margin-top:22px">${nr(numrat.p)} produkte · ${nr(numrat.o)} çmime · ${numrat.b} dyqane</p>`
  });
}

async function kutiaHistorise(env) {
  const r = await env.DB.prepare(
    `SELECT p.emri, p.slug, p.id FROM historia_cmimit h JOIN oferta o ON o.id = h.oferta_id
     JOIN produkti p ON p.id = o.produkti_id GROUP BY p.id
     HAVING COUNT(DISTINCT h.cmimi) > 1 ORDER BY (MAX(h.cmimi) - MIN(h.cmimi)) DESC LIMIT 1`).first();
  if (!r) return `<div class="kuti"><div class="tit">📈 Historiku i Çmimeve</div>
    <div class="bosh" style="padding:28px 16px">Historia nis të mbushet nga leximi i parë e tutje.</div></div>`;
  const h = await env.DB.prepare(
    `SELECT h.cmimi, h.data FROM historia_cmimit h JOIN oferta o ON o.id = h.oferta_id
     WHERE o.produkti_id = ? ORDER BY h.data ASC`).bind(r.id).all();
  return `<div class="kuti"><div class="tit">📈 Historiku i Çmimeve
    <a href="/historiku" style="margin-left:auto;font-size:12.5px;color:var(--blu)">Shiko më shumë →</a></div>
    <div class="trup"><div style="font-size:13px;color:var(--tekst2);margin-bottom:6px">
      <a href="/p/${encodeURIComponent(r.slug)}">${esc(r.emri)}</a></div>
      ${grafikuHistorise(h.results).split('<div class="trup">')[1] || ""}</div>`;
}

async function kerkimi(env, baza, p) {
  const f = filtra(p);
  const [majtas, djathtas] = await Promise.all([anaMajte(env, { ...f, veprimi: "/kerko" }), anaDjathte(env)]);
  if (!f.q && !f.dyqan && !f.marka && !f.kat && !f.cmin && !f.cmax)
    return shtresa({ titulli: "Kërko — KRAHASO.AL", pershkrimi: "Kërko çmime në dyqanet shqiptare.",
      kanonik: baza + "/kerko", trupi: `${hero()}<div class="panel">${majtas}
      <div class="qender"><div class="kuti"><div class="bosh"><span class="ik">🔎</span>
      Shkruaj emrin, markën, modelin ose kodin e produktit.</div></div></div>${djathtas}</div>` });
  const r = await gjej(env, f);
  const bllok = [];
  for (const x of r.slice(0, 3)) if (x.nd > 1) bllok.push(bllokuKrahasimit(x, await ofertatE(env, x.id)));
  const titulli = f.q ? `${f.q} — çmimet në dyqanet shqiptare | KRAHASO.AL` : "Rezultatet — KRAHASO.AL";
  return shtresa({
    titulli, q: f.q,
    pershkrimi: `${r.length} produkte${f.q ? ` për "${f.q}"` : ""} me çmime nga dyqanet shqiptare.`,
    kanonik: `${baza}/kerko${f.q ? "?q=" + encodeURIComponent(f.q) : ""}`,
    trupi: `${hero(f.q)}
<div class="panel">${majtas}
  <div class="qender">
    ${bllok.length ? `<div class="kuti"><div class="tit">📊 Rezultatet e kërkimit</div>${bllok.join("")}</div>` : ""}
    <h2 class="sek">${r.length ? `${nr(r.length)} produkte` : "Asnjë rezultat"}
      ${r.length ? `<form method="get" style="margin-left:auto;display:flex;gap:8px;align-items:center;font-size:12.5px;font-weight:500">
        ${Object.entries(f).filter(([k2, v]) => v && k2 !== "rendit").map(([k2, v]) => `<input type="hidden" name="${k2}" value="${esc(v)}">`).join("")}
        <span style="color:var(--tekst2)">Rendit sipas:</span>
        <select name="rendit" onchange="this.form.submit()" style="width:auto;padding:7px 10px">
          <option value="lire"${f.rendit === "lire" || !f.rendit ? " selected" : ""}>Çmimi më i ulët</option>
          <option value="shtrenjte"${f.rendit === "shtrenjte" ? " selected" : ""}>Çmimi më i lartë</option>
          <option value="dyqane"${f.rendit === "dyqane" ? " selected" : ""}>Më shumë dyqane</option>
        </select></form>` : ""}</h2>
    ${r.length ? `<div class="rrjet">${r.map(x => kartelaProduktit(x)).join("")}</div>`
      : `<div class="kuti"><div class="bosh"><span class="ik">🤷</span>
         Nuk u gjet asgjë. Provo me më pak fjalë — p.sh. vetëm modelin.</div></div>`}
  </div>
${djathtas}</div>`
  });
}

const kartelaProduktit = x => `<a class="prod" href="/p/${encodeURIComponent(x.slug)}">
  <div class="em">${esc(x.emri)}</div>
  <div class="c cmim">${L(x.cm)}</div>
  <div class="dq">${x.nd > 1 ? `në ${x.nd} dyqane · deri ${L(x.cmax || x.cx)}` : "1 dyqan"}</div></a>`;

async function produkti(env, baza, slug) {
  const p = await env.DB.prepare(
    `SELECT p.*, m.emri marka, k.emri kategoria, k.slug kslug FROM produkti p
     LEFT JOIN marka m ON m.id = p.marka_id LEFT JOIN kategoria k ON k.id = p.kategoria_id
     WHERE p.slug = ?`).bind(slug).first();
  if (!p) return shtresa({ titulli: "Produkti nuk u gjet — KRAHASO.AL", pershkrimi: "",
    kanonik: `${baza}/p/${slug}`, trupi: `<div class="bosh"><span class="ik">🔍</span>Produkti nuk u gjet.</div>` });
  const of = await ofertatE(env, p.id);
  const me = of.filter(x => x.cmimi > 0);
  const liri = me[0], shtrenjte = me[me.length - 1];
  const hist = await env.DB.prepare(
    `SELECT h.cmimi, h.data FROM historia_cmimit h JOIN oferta o ON o.id = h.oferta_id
     WHERE o.produkti_id = ? ORDER BY h.data ASC`).bind(p.id).all();
  return shtresa({
    titulli: `${p.emri} — çmimet në ${of.length} dyqane | KRAHASO.AL`,
    pershkrimi: liri ? `${p.emri}: më i liri ${L(liri.cmimi)} te ${liri.dyqani}. Krahaso ${of.length} dyqane.`
                     : `${p.emri} — çmimet në dyqanet shqiptare.`,
    kanonik: `${baza}/p/${p.slug}`,
    shtegu: `<a href="/">Kryefaqja</a> › ${p.kslug ? `<a href="/k/${encodeURIComponent(p.kslug)}">${esc(p.kategoria)}</a> › ` : ""}${esc(p.emri)}`,
    skema: skemaProdukt(p, me, baza),
    trupi: `<h1 class="faqe">${esc(p.emri)}</h1>
<p class="nen">${p.marka ? `<span class="shen">${esc(p.marka)}</span>` : ""}
  ${p.modeli ? `<span class="shen">${esc(p.modeli)}</span>` : ""}
  ${p.barkodi ? `<span class="shen">EAN ${esc(p.barkodi)}</span>` : ""}
  ${liri ? `<span class="shen ok">Më i liri ${L(liri.cmimi)}</span>` : ""}
  ${liri && shtrenjte && shtrenjte.cmimi > liri.cmimi ? `<span class="shen">Kursen deri ${L(shtrenjte.cmimi - liri.cmimi)}</span>` : ""}</p>
<div class="panel" style="grid-template-columns:minmax(0,1fr) 300px">
  <div class="qender">
    <div class="kuti"><div class="tit">💰 Çmimet sipas dyqanit</div>
    <table><thead><tr><th>Çmimi</th><th>Dyqani</th><th>Gjendja</th><th></th></tr></thead><tbody>
    ${of.map((o, i) => `<tr class="${i === 0 && o.cmimi > 0 ? "liri" : ""}">
      <td class="c cmim">${L(o.cmimi)}${o.cmimi_para > o.cmimi ? ` <span class="ulje">-${o.zbritja}%</span>` : ""}</td>
      <td><a href="/d/${encodeURIComponent(o.dslug)}">${esc(o.dyqani)}</a>${o.qyteti ? `<div class="dq">${esc(o.qyteti)}</div>` : ""}</td>
      <td>${o.stoku === "ne_stok" ? '<span class="shen ok">Në stok</span>'
            : o.stoku === "pa_stok" ? '<span class="shen">Pa stok</span>' : '<span class="shen">—</span>'}</td>
      <td>${o.linku ? `<a class="shko" href="${esc(o.linku)}" rel="nofollow noopener" target="_blank">Shiko →</a>` : ""}</td>
    </tr>`).join("")}</tbody></table></div>
    ${grafikuHistorise(hist.results)}
  </div>
  <aside class="djathtas">${kutiaLajmerimit(p.slug)}</aside>
</div>`
  });
}

function grafikuHistorise(h) {
  const pika = [];
  const sipasDates = {};
  for (const x of h) { const d = String(x.data).slice(0, 10); if (!sipasDates[d] || x.cmimi < sipasDates[d]) sipasDates[d] = x.cmimi; }
  for (const d of Object.keys(sipasDates).sort()) pika.push([d, sipasDates[d]]);
  if (pika.length < 2) {
    return `<div class="kuti" style="margin-top:14px"><div class="tit">📈 Historia e çmimit</div>
      <div class="bosh" style="padding:26px 16px">Historia nis të mbushet nga leximi i parë e tutje.
      ${pika.length ? `<div style="margin-top:8px">Çmimi i parë i regjistruar: <b class="cmim">${L(pika[0][1])}</b> më ${esc(pika[0][0])}</div>` : ""}</div></div>`;
  }
  const cm = pika.map(x => x[1]), min = Math.min(...cm), max = Math.max(...cm);
  const W = 640, H = 160, P = 10;
  const x = i => P + i * (W - 2 * P) / (pika.length - 1);
  const y = v => max === min ? H / 2 : H - P - (v - min) / (max - min) * (H - 2 * P);
  const d = pika.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p[1]).toFixed(1)}`).join(" ");
  return `<div class="kuti" style="margin-top:14px"><div class="tit">📈 Historia e çmimit</div>
  <div class="trup">
    <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="Historia e çmimit">
      <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#168BFF" stop-opacity=".38"/><stop offset="100%" stop-color="#168BFF" stop-opacity="0"/>
      </linearGradient></defs>
      <path d="${d} L${x(pika.length - 1).toFixed(1)},${H - P} L${x(0).toFixed(1)},${H - P} Z" fill="url(#g)"/>
      <path d="${d}" fill="none" stroke="#38D9FF" stroke-width="2.2" stroke-linejoin="round"/>
      <circle cx="${x(pika.length - 1).toFixed(1)}" cy="${y(cm[cm.length - 1]).toFixed(1)}" r="4.5" fill="#FF7918"/>
    </svg>
    <div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--tekst2);margin-top:8px">
      <span>Sot <b class="cmim" style="color:var(--tekst)">${L(cm[cm.length - 1])}</b></span>
      <span>Më i ulëti <b class="cmim" style="color:var(--mire)">${L(min)}</b></span>
      <span>Më i larti <b class="cmim">${L(max)}</b></span>
      <span style="margin-left:auto">${pika.length} ditë të regjistruara</span>
    </div></div></div>`;
}

function skemaProdukt(p, me, baza) {
  const s = { "@context": "https://schema.org", "@type": "Product", name: p.emri, url: `${baza}/p/${p.slug}` };
  if (p.marka) s.brand = { "@type": "Brand", name: p.marka };
  if (p.modeli) s.model = p.modeli;
  if (p.barkodi) s.gtin13 = p.barkodi;
  if (me.length === 1) s.offers = { "@type": "Offer", price: me[0].cmimi, priceCurrency: "ALL",
    availability: me[0].stoku === "ne_stok" ? "https://schema.org/InStock" : "https://schema.org/OutOfStock" };
  else if (me.length > 1) s.offers = { "@type": "AggregateOffer", priceCurrency: "ALL",
    lowPrice: me[0].cmimi, highPrice: me[me.length - 1].cmimi, offerCount: me.length };
  return s;
}

async function kategoria(env, baza, slug, p) {
  const k = await env.DB.prepare(`SELECT * FROM kategoria WHERE slug = ?`).bind(slug).first();
  if (!k) return shtresa({ titulli: "Kategoria nuk u gjet", pershkrimi: "", kanonik: `${baza}/k/${slug}`,
    trupi: `<div class="bosh"><span class="ik">🗂️</span>Kategoria nuk u gjet.</div>` });
  const f = { ...filtra(p), kat: slug };
  const [majtas, djathtas, r, nen] = await Promise.all([
    anaMajte(env, { ...f, veprimi: `/k/${encodeURIComponent(slug)}` }), anaDjathte(env), gjej(env, f, 60),
    env.DB.prepare(`SELECT n.emri, n.slug, COUNT(DISTINCT p.id) n FROM kategoria n
      LEFT JOIN produkti p ON p.kategoria_id = n.id WHERE n.prindi_id = ?
      GROUP BY n.id HAVING n > 0 ORDER BY n DESC`).bind(k.id).all()]);
  return shtresa({
    titulli: `${k.emri} — çmimet më të mira në Shqipëri | KRAHASO.AL`,
    pershkrimi: `Krahaso çmimet e ${k.emri.toLowerCase()} nëpër dyqanet shqiptare dhe gjej më të lirin.`,
    kanonik: `${baza}/k/${k.slug}`,
    shtegu: `<a href="/">Kryefaqja</a> › <a href="/kategorite">Kategoritë</a> › ${esc(k.emri)}`,
    trupi: `<h1 class="faqe">${k.ikona || ikona(k.emri)} ${esc(k.emri)}</h1>
<p class="nen">${nr(r.length)} produkte me çmim</p>
${nen.results.length ? `<div class="rripi">${nen.results.map(x => `<a class="kat" href="/k/${encodeURIComponent(x.slug)}">
  <div class="ik">${ikona(x.emri)}</div><div class="em">${esc(x.emri)}</div>
  <div class="n">${nr(x.n)} produkte</div></a>`).join("")}</div>` : ""}
<div class="panel">${majtas}<div class="qender">
  ${r.length ? `<div class="rrjet">${r.map(kartelaProduktit).join("")}</div>`
    : `<div class="kuti"><div class="bosh">Asnjë produkt me këto filtra.</div></div>`}
</div>${djathtas}</div>`
  });
}

async function dyqani(env, baza, slug) {
  const b = await env.DB.prepare(`SELECT * FROM biznesi WHERE slug = ?`).bind(slug).first();
  if (!b) return shtresa({ titulli: "Dyqani nuk u gjet", pershkrimi: "", kanonik: `${baza}/d/${slug}`,
    trupi: `<div class="bosh"><span class="ik">🏪</span>Dyqani nuk u gjet.</div>` });
  const [deget, pr, numri] = await Promise.all([
    env.DB.prepare(`SELECT * FROM dega WHERE biznesi_id = ? AND aktive = 1`).bind(b.id).all(),
    env.DB.prepare(`SELECT p.emri, p.slug, o.cmimi cm, 1 nd FROM oferta o JOIN produkti p ON p.id = o.produkti_id
                    WHERE o.biznesi_id = ? AND o.cmimi > 0 AND o.aktive = 1 ORDER BY o.cmimi ASC LIMIT 48`).bind(b.id).all(),
    env.DB.prepare(`SELECT COUNT(*) n FROM oferta WHERE biznesi_id = ? AND aktive = 1`).bind(b.id).first()
  ]);
  const fizike = deget.results.filter(d => d.adresa || d.qyteti);
  return shtresa({
    titulli: `${b.emri} — çmimet dhe produktet | KRAHASO.AL`,
    pershkrimi: `${b.emri}: ${nr(numri.n)} produkte me çmime, krahasuar me dyqanet e tjera shqiptare.`,
    kanonik: `${baza}/d/${b.slug}`,
    shtegu: `<a href="/">Kryefaqja</a> › <a href="/dyqanet">Dyqanet</a> › ${esc(b.emri)}`,
    skema: { "@context": "https://schema.org", "@type": "Store", name: b.emri, url: `${baza}/d/${b.slug}`,
      ...(b.telefon ? { telephone: b.telefon } : {}),
      ...(fizike.length ? { address: fizike.map(d => ({ "@type": "PostalAddress",
        streetAddress: d.adresa, addressLocality: d.qyteti, addressCountry: "AL" })) } : {}) },
    trupi: `<h1 class="faqe">🏪 ${esc(b.emri)}</h1>
<p class="nen">${nr(numri.n)} produkte${fizike.length ? ` · ${fizike.length} degë` : ""}
  ${b.faqja ? ` · <a href="https://${esc(b.faqja)}" rel="nofollow noopener" target="_blank" style="color:var(--blu)">${esc(b.faqja)}</a>` : ""}</p>
${fizike.length ? `<div class="kuti"><div class="tit">📍 Degët</div><table><thead><tr>
  <th>Dega</th><th>Adresa</th><th>Qyteti</th><th>Telefon</th></tr></thead><tbody>
  ${fizike.map(d => `<tr><td><b>${esc(d.emri || "Degë")}</b></td><td>${esc(d.adresa || "—")}</td>
  <td>${esc(d.qyteti || "—")}</td><td>${esc(d.telefon || "—")}</td></tr>`).join("")}</tbody></table></div>` : ""}
<h2 class="sek">Produktet më të lira</h2>
<div class="rrjet">${pr.results.map(kartelaProduktit).join("")}</div>`
  });
}

async function listaKategorive(env, baza) {
  const k = await env.DB.prepare(
    `SELECT k.emri, k.slug, COUNT(DISTINCT p.id) n FROM kategoria k
     JOIN produkti p ON p.kategoria_id = k.id GROUP BY k.id ORDER BY n DESC`).all();
  return shtresa({ titulli: "Kategoritë — KRAHASO.AL",
    pershkrimi: "Të gjitha kategoritë e produkteve me çmime nga dyqanet shqiptare.",
    kanonik: baza + "/kategorite", shtegu: `<a href="/">Kryefaqja</a> › Kategoritë`,
    trupi: `<h1 class="faqe">🗂️ Kategoritë</h1><p class="nen">${k.results.length} kategori</p>
    <div class="rrjet">${k.results.map(x => `<a class="prod" href="/k/${encodeURIComponent(x.slug)}">
      <div style="font-size:24px">${ikona(x.emri)}</div>
      <div class="em" style="min-height:0;margin-top:6px">${esc(x.emri)}</div>
      <div class="c cmim" style="font-size:15px">${nr(x.n)}</div>
      <div class="dq">produkte</div></a>`).join("")}</div>` });
}

async function listaDyqaneve(env, baza) {
  const b = await env.DB.prepare(
    `SELECT b.emri, b.slug, b.faqja, COUNT(o.id) n, MIN(o.cmimi) mc FROM biznesi b
     LEFT JOIN oferta o ON o.biznesi_id = b.id AND o.aktive = 1 AND o.cmimi > 0
     GROUP BY b.id ORDER BY n DESC`).all();
  return shtresa({ titulli: "Dyqanet — KRAHASO.AL",
    pershkrimi: `${b.results.length} dyqane shqiptare me çmimet e tyre, në një vend.`,
    kanonik: baza + "/dyqanet", shtegu: `<a href="/">Kryefaqja</a> › Dyqanet`,
    trupi: `<h1 class="faqe">🏪 Dyqanet</h1><p class="nen">${b.results.length} dyqane</p>
    <div class="kuti"><table><thead><tr><th>Dyqani</th><th>Produkte</th><th>Faqja</th></tr></thead><tbody>
    ${b.results.map(x => `<tr><td><a href="/d/${encodeURIComponent(x.slug)}"><b>${esc(x.emri)}</b></a></td>
      <td class="cmim">${nr(x.n)}</td>
      <td>${x.faqja ? `<a href="https://${esc(x.faqja)}" rel="nofollow noopener" target="_blank" style="color:var(--blu)">${esc(x.faqja)}</a>` : "—"}</td>
    </tr>`).join("")}</tbody></table></div>` });
}

async function ofertat(env, baza, p) {
  const faqe = Math.max(1, +(p.get("f") || 1));
  const o = await env.DB.prepare(
    `SELECT p.emri, p.slug, o.cmimi, o.cmimi_para, o.zbritja, b.emri dyqani FROM oferta o
     JOIN produkti p ON p.id = o.produkti_id JOIN biznesi b ON b.id = o.biznesi_id
     WHERE o.aktive = 1 AND o.cmimi_para > o.cmimi AND o.cmimi > 0 AND o.zbritja BETWEEN 5 AND 79
     ORDER BY o.zbritja DESC, (o.cmimi_para - o.cmimi) DESC LIMIT 60 OFFSET ?`).bind((faqe - 1) * 60).all();
  const sa = await env.DB.prepare(
    `SELECT COUNT(*) n FROM oferta WHERE aktive=1 AND cmimi_para > cmimi AND cmimi > 0 AND zbritja BETWEEN 5 AND 79`).first();
  return shtresa({ titulli: "Ofertat — uljet e vërteta të çmimeve | KRAHASO.AL",
    pershkrimi: `${nr(sa.n)} produkte me çmim të ulur në dyqanet shqiptare.`,
    kanonik: baza + "/ofertat", shtegu: `<a href="/">Kryefaqja</a> › Oferta`,
    trupi: `<h1 class="faqe">🏷️ Ofertat</h1>
    <p class="nen">${nr(sa.n)} produkte me çmim të ulur. Ulja llogaritet vetëm kur dyqani e tregon vetë çmimin e vjetër.</p>
    <div class="rrjet">${o.results.map(x => `<a class="prod" href="/p/${encodeURIComponent(x.slug)}">
      <div class="em">${esc(x.emri)}</div>
      <div style="margin-top:auto;padding-top:11px">
        <div class="vj cmim" style="font-size:12px;color:var(--tekst2);text-decoration:line-through">${L(x.cmimi_para)}</div>
        <div class="c cmim" style="color:var(--portokalli)">${L(x.cmimi)} <span class="ulje">-${x.zbritja}%</span></div>
        <div class="dq">${esc(x.dyqani)}</div></div></a>`).join("")}</div>
    ${o.results.length === 60 ? `<div style="margin-top:18px;text-align:center">
      <a class="butoni" style="width:auto;padding:11px 20px" href="/ofertat?f=${faqe + 1}">Shfaq më shumë →</a></div>` : ""}` });
}

async function historiku(env, baza) {
  const r = await env.DB.prepare(
    `SELECT p.emri, p.slug, COUNT(DISTINCT h.cmimi) ndr, MIN(h.cmimi) mi, MAX(h.cmimi) ma
     FROM historia_cmimit h JOIN oferta o ON o.id = h.oferta_id JOIN produkti p ON p.id = o.produkti_id
     GROUP BY p.id HAVING ndr > 1 ORDER BY (ma - mi) DESC LIMIT 60`).all();
  return shtresa({ titulli: "Historia e çmimeve — KRAHASO.AL",
    pershkrimi: "Produktet ku çmimi ka lëvizur më shumë në dyqanet shqiptare.",
    kanonik: baza + "/historiku", shtegu: `<a href="/">Kryefaqja</a> › Histori Çmimesh`,
    trupi: `<h1 class="faqe">📈 Historia e çmimeve</h1>
    ${r.results.length ? `<p class="nen">Produktet ku çmimi ka lëvizur më shumë.</p>
    <div class="kuti"><table><thead><tr><th>Produkti</th><th>Më i ulëti</th><th>Më i larti</th><th>Ndryshimi</th></tr></thead><tbody>
    ${r.results.map(x => `<tr><td><a href="/p/${encodeURIComponent(x.slug)}">${esc(x.emri)}</a></td>
      <td class="c cmim" style="color:var(--mire)">${L(x.mi)}</td><td class="c cmim">${L(x.ma)}</td>
      <td class="cmim">+${nr(x.ma - x.mi)} L</td></tr>`).join("")}</tbody></table></div>`
    : `<div class="kuti"><div class="bosh"><span class="ik">📈</span>
       Historia nis të mbushet nga leximi i parë e tutje. Kthehu pas disa ditësh.</div></div>`}` });
}

const rrethNesh = baza => shtresa({
  titulli: "Rreth nesh — KRAHASO.AL", pershkrimi: "Si punon KRAHASO.AL dhe nga vijnë çmimet.",
  kanonik: baza + "/rreth-nesh", shtegu: `<a href="/">Kryefaqja</a> › Rreth nesh`,
  trupi: `<h1 class="faqe">ℹ️ Rreth nesh</h1>
<div class="kuti"><div class="trup">
  <p>KRAHASO.AL mbledh çmimet nga faqet publike të dyqaneve shqiptare dhe i vë pranë njëri-tjetrit,
     që të shohësh me një shikim ku kushton më lirë.</p>
  <h2 class="sek" id="cmimet">Nga vijnë çmimet</h2>
  <p>Çmimet lexohen disa herë në ditë nga faqet publike të dyqaneve. Çdo çmim mban orën kur u lexua
     dhe lidhjen te faqja e dyqanit, që ta kontrollosh vetë. Ne nuk shesim asgjë dhe nuk marrim
     pagesë nga dyqanet për renditjen.</p>
  <p>Çmimi mund të ketë ndryshuar pasi e lexuam. Para se të blesh, hap lidhjen e dyqanit.</p>
  <h2 class="sek" id="privatesia">Privatësia</h2>
  <p>Nuk kërkojmë llogari për të krahasuar çmime. Nëse lë email-in për njoftim çmimi, e përdorim
     vetëm për atë njoftim dhe mund ta heqësh kur të duash.</p>
  <h2 class="sek" id="kushtet">Kushtet</h2>
  <p>Të dhënat jepen ashtu siç janë, për informim. Blerja bëhet te dyqani, jo këtu.</p>
  <h2 class="sek" id="biznes">Për bizneset</h2>
  <p>Nëse ke dyqan dhe do që çmimet e tua të lexohen nga burimi yt (CSV, XML ose API) në vend që
     t'i marrim nga faqja, na shkruaj.</p>
  <h2 class="sek" id="kontakt">Kontakt</h2>
  <p>Email: <a href="mailto:info@krahaso.al" style="color:var(--blu)">info@krahaso.al</a></p>
</div></div>` });

// ---------------- njoftimet ----------------
async function ruajLajmerim(env, kerkesa) {
  let t; try { t = await kerkesa.json(); } catch { return json({ gabim: "të dhëna të pavlefshme" }, 400); }
  const email = String(t.email || "").trim().toLowerCase();
  const cmimi = Math.round(Number(t.cmimi));
  let slug = String(t.slug || "").trim();
  const m = slug.match(/\/p\/([^/?#]+)/); if (m) slug = dekodo(m[1]);
  if (!/^[^@\s]+@[^@\s.]+\.[^@\s]+$/.test(email)) return json({ gabim: "email i pavlefshëm" }, 400);
  if (!Number.isFinite(cmimi) || cmimi <= 0) return json({ gabim: "çmim i pavlefshëm" }, 400);
  const p = await env.DB.prepare(`SELECT id FROM produkti WHERE slug = ?`).bind(slug).first();
  if (!p) return json({ gabim: "produkti nuk u gjet" }, 404);
  let u = await env.DB.prepare(`SELECT id FROM perdoruesi WHERE email = ?`).bind(email).first();
  if (!u) {
    await env.DB.prepare(`INSERT INTO perdoruesi(email, fjalekalimi, roli) VALUES(?,'', 'klient')`).bind(email).run();
    u = await env.DB.prepare(`SELECT id FROM perdoruesi WHERE email = ?`).bind(email).first();
  }
  await env.DB.prepare(
    `INSERT INTO lajmerimi(perdoruesi_id, produkti_id, cmimi_synuar) VALUES(?,?,?)`).bind(u.id, p.id, cmimi).run();
  return json({ ok: true });
}

// ---------------- sitemap dhe API ----------------
async function sitemap(env, baza) {
  const [p, k, b] = await Promise.all([
    env.DB.prepare(`SELECT slug, perditesuar FROM produkti ORDER BY id LIMIT 40000`).all(),
    env.DB.prepare(`SELECT slug FROM kategoria`).all(),
    env.DB.prepare(`SELECT slug FROM biznesi`).all()]);
  const u = [`<url><loc>${baza}/</loc><priority>1.0</priority></url>`,
    ...["kategorite", "dyqanet", "ofertat", "historiku", "rreth-nesh"]
      .map(x => `<url><loc>${baza}/${x}</loc><priority>0.7</priority></url>`),
    ...k.results.map(x => `<url><loc>${baza}/k/${encodeURIComponent(x.slug)}</loc><priority>0.8</priority></url>`),
    ...b.results.map(x => `<url><loc>${baza}/d/${encodeURIComponent(x.slug)}</loc><priority>0.7</priority></url>`),
    ...p.results.map(x => `<url><loc>${baza}/p/${encodeURIComponent(x.slug)}</loc><lastmod>${String(x.perditesuar || "").slice(0, 10)}</lastmod><priority>0.6</priority></url>`)];
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${u.join("")}</urlset>`,
    { headers: { "content-type": "application/xml; charset=utf-8", "cache-control": "public, max-age=3600" } });
}

async function api(env, rr, par) {
  if (rr === "/api/kerko") {
    const f = { q: (par.get("q") || "").trim(), cmin: "", cmax: "", dyqan: "", marka: "", kat: "", stok: "", qyteti: "" };
    if (!f.q) return json({ rezultate: [] });
    const r = await gjej(env, f, 20);
    return json({ rezultate: r.map(x => ({ slug: x.slug, emri: x.emri, cmimi: x.cm, dyqane: x.nd })) });
  }
  if (rr === "/api/produkt") {
    const p = await env.DB.prepare(`SELECT id,emri,slug,modeli,barkodi FROM produkti WHERE slug=?`)
      .bind(par.get("slug")).first();
    if (!p) return json({ gabim: "nuk u gjet" }, 404);
    return json({ produkti: p, oferta: await ofertatE(env, p.id) });
  }
  return json({ gabim: "rrugë e panjohur" }, 404);
}
