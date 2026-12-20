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
.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,460px);gap:20px;align-items:center}
.hero .ilustrim{align-self:stretch;display:grid;place-items:center}
.hero .ilustrim svg{width:100%;height:auto;max-height:260px}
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

const dekodo = s => { try { return decodeURIComponent(s); } catch { return s; } };
const html = (t, s = 200) => new Response(t, { status: s, headers: {
  "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300, s-maxage=900" } });
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: {
  "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });

// ---------------- pjesët e përbashkëta ----------------
const ILUSTRIMI = `<svg viewBox="0 0 460 260" xmlns="http://www.w3.org/2000/svg" role="img"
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
