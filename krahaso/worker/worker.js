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
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Caveat+Brush&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap">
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
.hero{position:relative;margin-top:16px}
.vetem-lexuesve{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
/* kutia e vertete e kerkimit, pikerisht mbi ate te vizatuarin (perqindje te banerit) */
@media(max-width:860px){
      form.kerko.poshte{display:flex}
}
/* Vetëm te ekrani i gjerë kutia e kërkimit rri brenda banerit, ndaj vetëm aty
   duhet që baneri të mos e presë listën e sugjerimeve. */
form.kerko.poshte{gap:8px;max-width:620px;background:#fff;border-radius:999px;
  padding:6px 6px 6px 10px;box-shadow:0 14px 34px rgba(0,0,0,.34)}
.kerko.poshte .kuti{flex:1;min-width:0;display:flex;align-items:center;gap:9px;
  background:transparent;border:0;padding:0 4px}
.kerko.poshte .kuti span{opacity:.55;font-size:17px}
.kerko.poshte input{flex:1;min-width:0;border:0;background:transparent;outline:0;color:#0b1220;
  font:inherit;font-size:16px;padding:12px 0}
.kerko.poshte input::placeholder{color:#94a3b8}
.kerko.poshte button{border:0;border-radius:999px;cursor:pointer;color:#fff;font-weight:800;font-size:15.5px;
  padding:12px 22px;background:linear-gradient(140deg,#FF2E25,#E01B22);white-space:nowrap}
.premtimet{display:flex;flex-wrap:wrap;gap:18px;margin-top:16px;font-size:13px;color:var(--tekst2)}
.premtimet b{color:var(--tekst);font-weight:600}

/* ---- hero: tekst majtas, foto djathtas; te telefoni foto sipër, tekst poshtë ---- */
.hero{margin-top:16px}
.hero-kuti{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,40%);gap:10px;
  align-items:end;border-radius:22px;overflow:hidden;border:1px solid #1d2b47;
  background:radial-gradient(120% 130% at 12% 18%,#17254a 0%,#0a1225 55%,#070d1b 100%);
  box-shadow:0 22px 60px rgba(0,0,0,.5)}
.hero-tekst{padding:30px 10px 30px 30px;min-width:0}
.hero-tit{margin:0 0 16px;line-height:.92;font-weight:900;letter-spacing:-.02em;text-wrap:balance}
.hero-tit .h-1{display:block;font-size:clamp(26px,3.4vw,44px);color:#fff;font-style:italic;font-weight:800}
.hero-tit .h-2{display:block;font-size:clamp(46px,7.4vw,96px);color:var(--kuqe);
  text-shadow:0 2px 0 rgba(0,0,0,.35)}
.hero-tit .h-3{display:block;font-size:clamp(22px,2.9vw,38px);color:#fff;font-weight:800}
.hero .pikat{list-style:none;margin:0 0 18px;padding:0;display:grid;gap:9px}
.hero .pikat li{display:flex;align-items:center;gap:11px;font-size:clamp(14px,1.5vw,17px);
  font-weight:600;color:#eaf0fb}
.hero .pikat .p-ik{flex:0 0 auto;width:30px;height:30px;border-radius:50%;display:grid;
  place-items:center;background:var(--kuqe);font-size:14px;font-style:normal;color:#fff}
.hero-foto{align-self:end;line-height:0}
.hero-foto img{width:100%;height:auto;display:block}
@media(max-width:860px){
  .hero-kuti{grid-template-columns:1fr}
  .hero-foto{order:-1}
  .hero-tekst{padding:18px 16px 22px}
  .hero-tit{text-align:center}
  .hero .pikat{justify-items:center}
}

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
.panel.dy{grid-template-columns:minmax(0,1fr) 300px}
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
  .panel.dy{grid-template-columns:minmax(0,1fr)}
  .panel aside.djathtas{grid-column:1/-1}
}
@media(max-width:860px){
  header.krye .vija{flex-wrap:wrap;row-gap:8px}
  nav.menu{order:3;width:100%;margin-left:0}
  .panel,.panel.dy{grid-template-columns:1fr}
  .panel aside.majtas{order:2}
  .panel .qender{order:1}
  .panel aside.djathtas{order:3}
    form.kerko{flex-direction:column;border-radius:20px;padding:7px;gap:7px}
  form.kerko .kuti{background:#f1f5f9;border-radius:14px;padding:2px 12px}
  form.kerko button{padding:13px;border-radius:14px;width:100%}
  .krah{grid-template-columns:1fr}
  .krah .info{border-right:0;border-bottom:1px solid var(--vija)}
  .krah .dyqan{border-right:0;border-bottom:1px solid var(--vija);display:flex;align-items:center;gap:10px;text-align:left}
  .krah .dyqan .emri{margin:0;flex:1}
  .krah .dyqan .shko{margin:0}
  table{display:block}thead{display:none}tbody,tr,td{display:block}
  tr{border:1px solid var(--vija);border-radius:var(--r);margin-bottom:10px;padding:10px}
  td{border:0;padding:3px 0}
}

@media(max-width:860px){
  form.kerko.poshte{flex-direction:column;gap:7px;margin:12px auto 0;border-radius:18px;padding:7px;
    max-width:620px}
  form.kerko.poshte .kuti{background:#f1f5f9;border-radius:13px;padding:3px 12px}
  form.kerko.poshte button{width:100%;border-radius:13px;padding:13px}
}


.kerko{position:relative}
.sugj{position:absolute;left:0;right:0;top:calc(100% + 8px);z-index:40;overflow:hidden;
  backdrop-filter:saturate(140%) blur(6px);
  background:var(--karta);border:1px solid var(--vija);border-radius:14px;
  box-shadow:0 22px 50px rgba(0,0,0,.45);max-height:58vh;overflow-y:auto}
.sugj a{display:flex;align-items:center;gap:10px;padding:10px 13px;text-decoration:none;
  color:var(--tekst);border-bottom:1px solid var(--vija);font-size:14.5px;line-height:1.3}
.sugj a:last-child{border-bottom:0}
.sugj a:hover,.sugj a.zgjedhur{background:var(--sfondi2)}
.sugj .sfig{flex:0 0 auto;width:34px;height:34px;object-fit:contain;border-radius:7px;background:#fff}
.sugj .em{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sugj .cm{flex:0 0 auto;font-weight:800;color:var(--mire);font-size:14px;
  font-family:'JetBrains Mono',ui-monospace,monospace}
.sugj .nd{flex:0 0 auto;font-size:11.5px;color:var(--tekst2)}
.sugj .asgje{padding:12px 13px;color:var(--tekst2);font-size:14px}

.fig{position:relative;display:block;width:100%;aspect-ratio:4/3;border-radius:12px;overflow:hidden;
  background:var(--sfondi2);margin-bottom:9px}
.fig::before{content:attr(data-sh);position:absolute;inset:0;display:grid;place-items:center;
  font-size:30px;font-weight:800;color:var(--tekst2);opacity:.35}
.fig img{position:relative;width:100%;height:100%;object-fit:contain;display:block;background:#fff}
.fig.vogel{width:58px;height:58px;aspect-ratio:1;flex:0 0 auto;margin:0 11px 0 0;border-radius:10px}
.fig.vogel::before{font-size:20px}
.krah .info{display:flex;align-items:center}
@media(max-width:860px){.fig.vogel{width:46px;height:46px}}

.krye-prod{display:flex;align-items:center;gap:18px;margin-top:16px}
.krye-prod h1.faqe{margin:0}
.fig.madhe{width:150px;height:150px;aspect-ratio:1;flex:0 0 auto;margin:0;border-radius:14px}
.fig.madhe::before{font-size:46px}
@media(max-width:860px){
  .krye-prod{gap:12px}
  .fig.madhe{width:92px;height:92px}
  .fig.madhe::before{font-size:30px}
}
`;

const SHENJA = `<span class="shenja" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"
 stroke="#fff" stroke-width="2.2" stroke-linecap="round"><path d="M5 7h14l-1 12H6L5 7Z"/>
 <path d="M9 7a3 3 0 0 1 6 0"/><circle cx="11.5" cy="12.5" r="2.6"/><path d="m14 15 2 2"/></svg></span>`;

function koka(q = "") {
  const lidhje = [["/", "🏠", "Kryefaqja"], ["/krahaso", "⚖️", "Krahaso"],
    ["/kategorite", "🗂️", "Kategoritë"], ["/dyqanet", "🏪", "Dyqanet"],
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

  // Sugjerime ndërsa shkruhet. Kërkesa nisën vetëm pas 200ms pushim, që të mos
  // dërgohet një pyetje për çdo shkronjë.
  [].forEach.call(document.querySelectorAll('form.kerko'), function(f){
    var inp=f.querySelector('input[name=q]'), kuti=f.querySelector('.sugj');
    if(!inp||!kuti) return;
    var afat=null, nr=-1, i_fundit=0;
    function mbyll(){ kuti.hidden=true; kuti.innerHTML=''; nr=-1; }
    function vizato(lista){
      if(!lista.length){ kuti.innerHTML='<div class="asgje">Asgjë për këtë kërkim</div>';
        kuti.hidden=false; return; }
      kuti.innerHTML=lista.map(function(x){
        var cm = x.cmimi ? ((x.dyqane>1?'nga ':'')+(''+x.cmimi).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+' L') : '';
        var nd = x.dyqane>1 ? x.dyqane+' dyqane' : '1 dyqan';
        var fo = (x.foto||'').replace(/["<>]/g,'');
        return '<a href="/p/'+encodeURIComponent(x.slug)+'" role="option">'+
          (fo?'<img class="sfig" src="'+fo+'" alt="" loading="lazy" onerror="this.remove()">':'')+
          '<span class="em">'+x.emri.replace(/[<>&]/g,'')+'</span>'+
          (nd?'<span class="nd">'+nd+'</span>':'')+
          (cm?'<span class="cm">'+cm+'</span>':'')+'</a>'; }).join('');
      kuti.hidden=false; nr=-1;
    }
    inp.addEventListener('input', function(){
      var q=inp.value.trim();
      clearTimeout(afat);
      if(q.length<2){ mbyll(); return; }
      afat=setTimeout(function(){
        var imi=++i_fundit;
        fetch('/api/kerko?q='+encodeURIComponent(q)).then(function(p){return p.json();})
          .then(function(d){ if(imi===i_fundit) vizato((d.rezultate||[]).slice(0,8)); })
          .catch(function(){ mbyll(); });
      }, 200);
    });
    inp.addEventListener('keydown', function(e){
      var v=kuti.querySelectorAll('a');
      if(e.key==='Escape'){ mbyll(); return; }
      if(!v.length||kuti.hidden) return;
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault();
        nr += (e.key==='ArrowDown'?1:-1);
        if(nr<0) nr=v.length-1; if(nr>=v.length) nr=0;
        [].forEach.call(v,function(a,k){ a.classList.toggle('zgjedhur',k===nr); });
        // lista rri brenda një kutie me lartësi të kufizuar: pa këtë, shigjeta
        // zbret te një rresht që s'duket, dhe duket sikur s'ndodh asgjë
        if(v[nr]&&v[nr].scrollIntoView) v[nr].scrollIntoView({block:'nearest'});
      } else if(e.key==='Enter' && nr>=0){ e.preventDefault(); v[nr].click(); }
    });
    function pershtat(){
      var vv = window.visualViewport;
      if(!vv || !kuti || kuti.hidden) return;
      var r = kuti.getBoundingClientRect();
      var hapsira = vv.height - r.top - 10;
      kuti.style.maxHeight = Math.max(120, hapsira) + 'px';
    }
    if(window.visualViewport){
      window.visualViewport.addEventListener('resize', pershtat);
      window.visualViewport.addEventListener('scroll', pershtat);
    }
    var _vizato = vizato;
    vizato = function(lista){ _vizato(lista); pershtat(); };
    inp.addEventListener('focus', function(){
      if(window.innerWidth > 860) return;
      setTimeout(function(){
        var r = inp.getBoundingClientRect();
        window.scrollBy({ top: r.top - 70, behavior: 'smooth' });
        setTimeout(pershtat, 400);
      }, 250);
    });
    inp.addEventListener('blur', function(){ setTimeout(mbyll, 180); });
    inp.addEventListener('focus', function(){ if(inp.value.trim().length>1) inp.dispatchEvent(new Event('input')); });
  });
`;

// ---------------- rrugët ----------------
// ===== Turso =====
// Kufijtë e D1-së falas janë ditorë (100 mijë shkrime, 5 milionë lexime).
// Turso i ka mujorë, ndaj mbushja e parë hyn brenda. Ky përshtatës i jep
// pjesës tjetër të kodit të njëjtën ndërfaqe si D1, që asgjë tjetër s'ndryshon.
function tursoDB(url, token) {
  const baza = String(url).replace(/\/+$/, "").replace(/^libsql:/, "https:");
  async function kryej(sql, args) {
    const arg = (args || []).map(v =>
      v === null || v === undefined ? { type: "null", value: null }
      : typeof v === "number"
        ? (Number.isInteger(v) ? { type: "integer", value: String(v) }
                               : { type: "float", value: v })
        : { type: "text", value: String(v) });
    const p = await fetch(`${baza}/v2/pipeline`, {
      method: "POST",
      headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ requests: [
        { type: "execute", stmt: { sql, args: arg } }, { type: "close" }] }),
    });
    if (!p.ok) throw new Error(`Turso HTTP ${p.status}`);
    const d = await p.json();
    const r = (d.results || [])[0];
    if (!r || r.type === "error") throw new Error((r && r.error && r.error.message) || "Turso: gabim");
    const res = r.response.result;
    const emrat = (res.cols || []).map(c => c.name);
    return (res.rows || []).map(rresht => {
      const o = {};
      rresht.forEach((qeliza, i) => {
        o[emrat[i]] = qeliza.type === "null" ? null
          : qeliza.type === "integer" ? Number(qeliza.value)
          : qeliza.type === "float" ? Number(qeliza.value)
          : qeliza.value;
      });
      return o;
    });
  }
  return {
    prepare(sql) {
      let args = [];
      const o = {
        bind(...a) { args = a; return o; },
        async all() { return { results: await kryej(sql, args) }; },
        async first() { const r = await kryej(sql, args); return r[0] ?? null; },
        async run() { await kryej(sql, args); return {}; },
      };
      return o;
    },
  };
}

export default {
  async fetch(kerkesa, env, ctx) {
    if (env.TURSO_URL && env.TURSO_TOKEN && !env.__turso) {
      env = { ...env, DB: tursoDB(env.TURSO_URL, env.TURSO_TOKEN), __turso: true };
    }
    // Ruajtje në cache: pa të, çdo rifreskim i faqes e prek sërish bazën, dhe
    // kufiri falas i D1-së (5 milionë lexime në ditë) mbushet me pak dhjetëra
    // hapje. Faqja ndryshon vetëm kur lexohen dyqanet, ndaj 10 minuta janë pa dëm.
    const kesh = typeof caches !== "undefined" ? caches.default : null;
    if (kesh && kerkesa.method === "GET") {
      const gjetur = await kesh.match(kerkesa);
      if (gjetur) return gjetur;
    }
    const pergjigja = await this.puno(kerkesa, env);
    // Një faqe e dalë gabim nuk ruhet kurrë: gjatë një ngarkimi të gjatë, ajo
    // do mbetej e ruajtur për gjysmë ore dhe do dukej sikur faqja s'punon edhe
    // pasi baza është gati. Prandaj ruhen vetëm përgjigjet 200 me përmbajtje,
    // dhe për pesë minuta, jo për tridhjetë.
    if (kesh && kerkesa.method === "GET" && pergjigja.status === 200
        && !pergjigja.headers.get("cache-control")) {
      const kopja = new Response(pergjigja.body, pergjigja);
      kopja.headers.set("cache-control", "public, max-age=300");
      if (ctx && ctx.waitUntil) ctx.waitUntil(kesh.put(kerkesa, kopja.clone()));
      else await kesh.put(kerkesa, kopja.clone());
      return kopja;
    }
    return pergjigja;
  },

  async puno(kerkesa, env) {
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
      if (rr === "/krahaso") return html(await krahasimet(env, baza, p));
      if (rr === "/ofertat") return html(await ofertat(env, baza, p));
      if (rr === "/historiku") return html(await historiku(env, baza));
      if (rr === "/rreth-nesh") return html(rrethNesh(baza));
      if (rr.startsWith("/p/")) return html(await produkti(env, baza, dekodo(rr.slice(3))));
      if (rr.startsWith("/k/")) return html(await kategoria(env, baza, dekodo(rr.slice(3)), p));
      if (rr.startsWith("/d/")) return html(await dyqani(env, baza, dekodo(rr.slice(3))));
      if (rr === "/sitemap.xml") return await sitemap(env, baza);
      if (rr === "/media/vajza.webp") return figura(VAJZA_WEBP, "image/webp");
      if (rr === "/robots.txt")
        return new Response(`User-agent: *\nAllow: /\nSitemap: ${baza}/sitemap.xml\n`,
          { headers: { "content-type": "text/plain; charset=utf-8" } });
      if (rr.startsWith("/api/")) return await api(env, rr, p);
      return html(shtresa({ titulli: "Nuk u gjet — KRAHASO.AL", pershkrimi: "Faqja nuk ekziston.",
        kanonik: baza + rr, trupi: `<div class="bosh"><span class="ik">🔍</span>Faqja nuk u gjet.
        <div style="margin-top:12px"><a class="butoni" style="width:auto;padding:11px 18px" href="/">Kthehu te kryefaqja</a></div></div>` }), 404);
    } catch (e) {
      // Kur baza s'përgjigjet — kuota e mbushur, mirëmbajtje, çfarëdo — faqja
      // nuk duhet t'i tregojë vizitorit një mesazh gabimi. Kthehet pamja
      // rezervë: e njëjta përmbajtje, e ndërtuar gjatë ngarkimit dhe e
      // shërbyer nga GitHub Pages, ku nuk ka kufij leximi.
      try {
        const rez = await fetch(REZERVA, { cf: { cacheTtl: 300 } });
        if (rez.ok) {
          return new Response(await rez.text(), {
            status: 200,
            headers: { "content-type": "text/html; charset=utf-8",
                       "cache-control": "public, max-age=300" },
          });
        }
      } catch (e2) { /* po deshtoi edhe kjo, tregoji gabimin e vertetë */ }
      return html(shtresa({ titulli: "Gabim — KRAHASO.AL", pershkrimi: "Ndodhi një gabim.",
        kanonik: baza + rr, trupi: `<div class="bosh"><span class="ik">⚠️</span>${esc(e.message)}</div>` }), 500);
    }
  }
};

const REZERVA = "https://gamingoncs2-droid.github.io/pm-gjuetari/statike/index.html";
const VAJZA_WEBP = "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";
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
  // Hero-ja e vjetër ishte një figurë e vetme me titullin, tri pikat dhe një
  // kuti kërkimi TË PIKTURUARA brenda. Prandaj gjithçka dilte dy herë te
  // telefoni, kutia e pikturuar nuk shkruhej dot, dhe teksti s'lexohej as nga
  // Google. Tani figura mban vetëm fotografinë; çdo fjalë është tekst i vërtetë.
  return `<section class="hero">
  <div class="hero-kuti">
    <div class="hero-tekst">
      <h1 class="hero-tit"><span class="h-1">Krahaso</span><span class="h-2">ÇMIMET</span><span class="h-3">në Shqipëri!</span></h1>
      <ul class="pikat">
        <li><i class="p-ik">🏷️</i>Gjej ofertat më të mira</li>
        <li><i class="p-ik">%</i>Kurse më shumë</li>
        <li><i class="p-ik">🛡️</i>Bli me besim</li>
      </ul>
      <form class="kerko poshte" action="/kerko" method="get">
        <div class="kuti"><span>🔎</span>
          <input name="q" value="${esc(q)}" placeholder="Kërko produktin…" aria-label="Kërko produkt"
                 autocomplete="off" enterkeyhint="search" aria-autocomplete="list"></div>
        <button type="submit">Kërko <span class="shigjeta">→</span></button>
        <div class="sugj" hidden role="listbox" aria-label="Sugjerime"></div>
      </form>
    </div>
    <div class="hero-foto">
      <img src="/media/vajza.webp" width="800" height="933" fetchpriority="high" decoding="async"
        alt="Vajzë me fustan blu që mban një çantë KRAHASO.AL para flamurit shqiptar.">
    </div>
  </div>
</section>`;
}

// Çdo bllok i kryefaqes dikur bënte skanimin e vet të tabelës së ofertave.
// Tani lexohen nga tabela e përmbledhjeve: një pyetje, shtatë rreshta.
async function permbledhja(env) {
  if (env.__pb) return env.__pb;
  const r = await env.DB.prepare(`SELECT celesi, vlera FROM permbledhje`).all();
  const o = {};
  for (const x of r.results || []) {
    try { o[x.celesi] = JSON.parse(x.vlera); } catch (e) { o[x.celesi] = null; }
  }
  env.__pb = o;
  return o;
}

async function rripiKategorive(env) {
  const k = { results: (await permbledhja(env)).kategorite_kryesore || [] };
  return `<div class="rripi">${k.results.map(x => `<a class="kat" href="/k/${encodeURIComponent(x.slug)}">
  <div class="ik">${x.ikona || ikona(x.emri)}</div><div class="em">${esc(x.emri)}</div>
  <div class="n">${nr(x.n)} produkte</div></a>`).join("")}
  <a class="kat" href="/kategorite"><div class="ik">🧩</div><div class="em">Të gjitha kategoritë</div>
  <div class="n">shfleto</div></a></div>`;
}

async function anaMajte(env, pr = {}) {
  const [dyqanet, markat, kategorite, qytetet] = await Promise.all([
    permbledhja(env).then(b => ({ results: (b.dyqanet || []).slice(0, 40) })),
    permbledhja(env).then(b => ({ results: (b.markat || []).slice(0, 40).map(e => ({ emri: e })) })),
    permbledhja(env).then(b => ({ results: (b.nenkategorite || []).slice(0, 40) })),
    env.DB.prepare(`SELECT DISTINCT qyteti FROM dega WHERE qyteti IS NOT NULL AND qyteti <> '' ORDER BY qyteti`).all()
  ]);
  const zgjedhur = (a, b) => String(a) === String(b) ? " selected" : "";
  return `<aside class="majtas"><div class="kuti">
  <div class="tit">⚙️ Filtrat</div>
  <form class="trup" method="get" action="${pr.veprimi || "/kerko"}">
    ${pr.q !== undefined ? `<input type="hidden" name="q" value="${esc(pr.q)}">` : ""}
    ${qytetet.results.length ? `<label class="fsh">Qyteti</label>
    <select name="qyteti" onchange="this.form.submit()"><option value="">Të gjitha</option>
      ${qytetet.results.map(x => `<option${zgjedhur(x.qyteti, pr.qyteti)}>${esc(x.qyteti)}</option>`).join("")}</select>` : ""}
    <label class="fsh">Çmimi <span id="cm-eti" style="float:right;text-transform:none;letter-spacing:0;color:var(--tekst)">0 – 500.000 Lekë</span></label>
    <input id="cm-rr" type="range" min="0" max="500000" step="1000" value="${esc(pr.cmax || "500000")}"
           style="width:100%;accent-color:var(--blu);margin:2px 0 8px">
    <div class="dy"><input class="fush" type="number" name="cmin" placeholder="nga" value="${esc(pr.cmin || "")}">
      <input class="fush" id="cm-max" type="number" name="cmax" placeholder="deri" value="${esc(pr.cmax || "")}"></div>
    <label class="fsh">Dyqani</label>
    <select name="dyqan" onchange="this.form.submit()"><option value="">Të gjithë dyqanet</option>
      ${dyqanet.results.map(x => `<option value="${esc(x.slug)}"${zgjedhur(x.slug, pr.dyqan)}>${esc(x.emri)} (${nr(x.n)})</option>`).join("")}</select>
    <label class="fsh">Marka</label>
    <select name="marka" onchange="this.form.submit()"><option value="">Të gjitha markat</option>
      ${markat.results.map(x => `<option${zgjedhur(x.emri, pr.marka)}>${esc(x.emri)}</option>`).join("")}</select>
    <label class="fsh">Kategoria</label>
    <select name="kat" onchange="this.form.submit()"><option value="">Të gjitha</option>
      ${kategorite.results.map(x => `<option value="${esc(x.slug)}"${zgjedhur(x.slug, pr.kat)}>${esc(x.emri)}</option>`).join("")}</select>
    <label class="fsh">Gjendja</label>
    <select name="stok" onchange="this.form.submit()"><option value="">Pa rëndësi</option>
      <option value="ne_stok"${zgjedhur("ne_stok", pr.stok)}>Vetëm në stok</option></select>
    <div style="margin-top:14px;display:grid;gap:8px">
      <button class="butoni" type="submit">Zbato filtrat</button>
      <a class="butoni heshtur" href="${pr.veprimi || "/kerko"}${pr.q ? "?q=" + encodeURIComponent(pr.q) : ""}">↺ Rivendos</a>
    </div>
  </form></div></aside>`;
}

async function anaDjathte(env) {
  const o = { results: ((await permbledhja(env)).ofertat || []).slice(0, 8) };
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
  // Listimi lexon VETËM tabelën e produkteve, ku çmimi më i ulët dhe numri i
  // dyqaneve rrinë të shkruar. Më parë grupohej gjithë tabela e ofertave për
  // çdo faqe — rreth 120 mijë rreshta të lexuar për 24 produkte, dhe kuota
  // ditore e D1-së falas mbushej me pak dhjetëra hapje.
  const ku = ["p.cmimi_min IS NOT NULL"], arg = [];
  let nga = `FROM produkti p
    LEFT JOIN marka m ON m.id = p.marka_id
    LEFT JOIN kategoria k ON k.id = p.kategoria_id`;
  let me = "";
  if (f.q) {
    me = `WITH kk AS MATERIALIZED (SELECT rowid rid,
            bm25(kerkimi, 12.0, 4.0, 6.0, 5.0, 1.0) pesha
            FROM kerkimi WHERE kerkimi MATCH ?) `;
    nga += ` JOIN kk ON kk.rid = p.id`;
    arg.push(f.q.replace(/["']/g, " ").split(/\s+/).filter(Boolean).map(w => `"${w}"*`).join(" "));
  }
  // Filtrat mbi dyqanin, qytetin dhe gjendjen prekin ofertat; përdoret EXISTS,
  // që lexon vetëm rreshtat e atij produkti përmes indeksit, jo gjithë tabelën.
  const oKu = [];
  if (f.dyqan)  { oKu.push("b.slug = ?"); }
  if (f.qyteti) { oKu.push("d.qyteti = ?"); }
  if (f.stok === "ne_stok") oKu.push("o.stoku = 'ne_stok'");
  if (oKu.length) {
    ku.push(`EXISTS (SELECT 1 FROM oferta o
      JOIN biznesi b ON b.id = o.biznesi_id
      LEFT JOIN dega d ON d.id = o.dega_id
      WHERE o.produkti_id = p.id AND o.aktive = 1 AND o.cmimi > 0
        AND ${oKu.join(" AND ")})`);
    if (f.dyqan) arg.push(f.dyqan);
    if (f.qyteti) arg.push(f.qyteti);
  }
  if (f.cmin)  { ku.push("p.cmimi_min >= ?"); arg.push(+f.cmin); }
  if (f.cmax)  { ku.push("p.cmimi_min <= ?"); arg.push(+f.cmax); }
  if (f.marka) { ku.push("m.emri = ?"); arg.push(f.marka); }
  if (f.kat)   { ku.push("(k.slug = ? OR k.prindi_id = (SELECT id FROM kategoria WHERE slug = ?))");
                 arg.push(f.kat, f.kat); }
  const sql = `${me}SELECT p.id, p.emri, p.slug, p.modeli, p.foto,
    p.cmimi_min cm, p.cmimi_max cmax, p.dyqane nd, m.emri marka, k.emri kategoria
    ${nga} WHERE ${ku.join(" AND ")}
    ORDER BY ${f.rendit === "shtrenjte" ? "cm DESC"
      : f.rendit === "dyqane" ? "nd DESC, cm ASC"
      : f.rendit === "lire" ? "cm ASC, nd DESC"
      : f.q ? "kk.pesha ASC, cm ASC"
      : "cm ASC, nd DESC"}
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

function njeRreshtPerDyqan(of) {
  const sipas = new Map();
  for (const x of of) {
    if (!(x.cmimi > 0)) continue;
    const q = sipas.get(x.biznesi_id);
    if (!q) sipas.set(x.biznesi_id, { ...x, sa_oferta: 1 });
    else {
      q.sa_oferta++;
      if (x.cmimi < q.cmimi) sipas.set(x.biznesi_id, { ...x, sa_oferta: q.sa_oferta });
    }
  }
  return [...sipas.values()].sort((a, b) => a.cmimi - b.cmimi);
}

function bllokuKrahasimit(p, of) {
  const me = njeRreshtPerDyqan(of).slice(0, 4);
  if (!me.length) return "";
  const liri = me[0];
  return `<div class="krah">
  <div class="info">${fotoja(p, "vogel")}<h3><a href="/p/${encodeURIComponent(p.slug)}">${esc(p.emri)}</a></h3>
    <div class="meta">${p.marka ? `<span class="shen">${esc(p.marka)}</span>` : ""}
      ${p.modeli ? `<span class="shen">${esc(p.modeli)}</span>` : ""}
      ${p.kategoria ? `<span class="shen">${esc(p.kategoria)}</span>` : ""}</div></div>
  ${me.map((o, i) => `<div class="dyqan${i === 0 ? " liri" : ""}">
    <div class="emri">${esc(o.dyqani)}${o.sa_oferta > 1
      ? `<span class="shen" style="margin-left:5px;font-size:10.5px">${o.sa_oferta} oferta</span>` : ""}</div>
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
    permbledhja(env).then(b => { const n = b.numrat || {};
      return { p: n.produkte || 0, o: n.oferta || 0, b: n.dyqane || 0 }; })
  ]);
  const kr = { results: (await permbledhja(env)).krahasimet || [] };
  const krn = (await permbledhja(env)).krahasimet_numrat || {};
  const bllok = [];
  for (const x of kr.results) bllok.push(bllokuKrahasimit(x, await ofertatE(env, x.id)));
  return shtresa({
    titulli: "KRAHASO.AL — krahaso çmimet e dyqaneve në Shqipëri",
    pershkrimi: krn.n
      ? `${nr(krn.n)} produkte krahasohen në ${krn.dyqane} dyqane shqiptare — mesatarisht kursen ${L(krn.mesatarja || 0)}.`
      : `Krahaso çmimet e ${nr(numrat.p)} produkteve nga ${numrat.b} dyqane shqiptare dhe gjej më të lirin.`,
    kanonik: baza + "/",
    skema: { "@context": "https://schema.org", "@type": "WebSite", name: "KRAHASO.AL", url: baza,
      potentialAction: { "@type": "SearchAction", target: `${baza}/kerko?q={search_term_string}`,
        "query-input": "required name=search_term_string" } },
    trupi: `${hero()}${rripi}
<div class="panel">${majtas}
  <div class="qender"><div class="kuti">
    <div class="tit">⚖️ Ku kursen më shumë
      <a href="/krahaso" style="float:right;font-size:12.5px;font-weight:700;color:var(--blu);text-decoration:none">
        Të gjitha →</a></div>
    ${bllok.join("") || `<div class="bosh">Ende s'ka produkte në disa dyqane.</div>`}
  </div>
  </div>
${djathtas}</div>
<div class="rripi-fund">${await kutiaHistorise(env)}${vlerat()}${kutiaLajmerimit()}</div>
<p class="nen" style="margin-top:22px">
  ${krn.n ? `<b style="color:var(--tekst)">${nr(krn.n)} produkte krahasohen</b> në ${krn.dyqane} dyqane ·
     mesatarisht kursen ${L(krn.mesatarja || 0)} · ` : ""}${nr(numrat.p)} produkte gjithsej · ${numrat.b} dyqane</p>`
  });
}

async function kutiaHistorise(env) {
  const r = ((await permbledhja(env)).krahasimet || [])[0] || null;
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

// Fotot shërbehen drejt nga dyqani — ne ruajmë vetëm adresën, jo figurën.
// Kur dyqani s'e jep ose e bllokon, mbetet shkronja e parë e emrit.
const HOSTE_PA_FOTO = /tonerandtoner\.al/i;
const fotoja = (x, kl = "") => {
  if (x && x.foto && HOSTE_PA_FOTO.test(x.foto)) x = { ...x, foto: null };
  const f = (x.foto || "").trim();
  const shkronja = esc((x.emri || "?").trim().charAt(0).toUpperCase());
  return `<span class="fig ${kl}" data-sh="${shkronja}">${f
    ? `<img src="${esc(f)}" alt="${esc(x.emri || "")}" loading="lazy" decoding="async"
         onerror="this.remove()">` : ""}</span>`;
};

const kartelaProduktit = x => `<a class="prod" href="/p/${encodeURIComponent(x.slug)}">
  ${fotoja(x)}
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
    trupi: `<div class="krye-prod">${fotoja(p, "madhe")}<h1 class="faqe">${esc(p.emri)}</h1></div>
<p class="nen">${p.marka ? `<span class="shen">${esc(p.marka)}</span>` : ""}
  ${p.modeli ? `<span class="shen">${esc(p.modeli)}</span>` : ""}
  ${p.barkodi ? `<span class="shen">EAN ${esc(p.barkodi)}</span>` : ""}
  ${liri ? `<span class="shen ok">Më i liri ${L(liri.cmimi)}</span>` : ""}
  ${liri && shtrenjte && shtrenjte.cmimi > liri.cmimi ? `<span class="shen">Kursen deri ${L(shtrenjte.cmimi - liri.cmimi)}</span>` : ""}</p>
<div class="panel dy">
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
    env.DB.prepare(`SELECT p.emri, p.slug, p.foto, o.cmimi cm, 1 nd FROM oferta o JOIN produkti p ON p.id = o.produkti_id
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

// Zemra e faqes: produktet që i shesin dy a më shumë dyqane, ku krahasimi ka
// kuptim. Lexohen nga identiteti kanonik, dhe tregohen vetëm ato ku diferenca
// është e besueshme — roja e çmimit i ka lënë jashtë ato mbi 2,5 herë.
async function krahasimet(env, baza, p) {
  const faqe = Math.max(1, +(p.get("f") || 1));
  const [r, b] = await Promise.all([
    env.DB.prepare(
      `SELECT emri, slug, foto, dyqane, cmimi_min, cmimi_max, kursimi
       FROM identiteti WHERE dyqane > 1 AND kursimi > 0
       ORDER BY kursimi DESC, dyqane DESC LIMIT 60 OFFSET ?`).bind((faqe - 1) * 60).all(),
    permbledhja(env)
  ]);
  const n = b.krahasimet_numrat || {};
  return shtresa({
    titulli: "Krahaso çmimet — produktet që i shesin disa dyqane | KRAHASO.AL",
    pershkrimi: `${nr(n.n || 0)} produkte që shiten në 2 a më shumë dyqane shqiptare, `
      + `me diferencën e çmimit mes tyre.`,
    kanonik: baza + "/krahaso", shtegu: `<a href="/">Kryefaqja</a> › Krahaso`,
    trupi: `<h1 class="faqe">⚖️ Produktet që krahasohen</h1>
    <p class="nen">${nr(n.n || 0)} produkte i shesin dy a më shumë nga ${n.dyqane || 0} dyqane.
      Mesatarisht kursen <b>${L(n.mesatarja || 0)}</b> po të blesh te më i liri.
      Produktet që i ka një dyqan i vetëm nuk dalin këtu — aty s'ka ç'të krahasosh.</p>
    ${r.results.length ? `<div class="rrjet">${r.results.map(x => `
      <a class="prod" href="/p/${encodeURIComponent(x.slug || "")}">
        ${fotoja(x)}
        <div class="em">${esc(x.emri)}</div>
        <div style="margin-top:auto;padding-top:11px">
          <div class="c cmim">nga ${L(x.cmimi_min)}</div>
          <div class="vj cmim" style="font-size:12px;color:var(--tekst2)">deri ${L(x.cmimi_max)}</div>
          <div class="dq" style="color:var(--mire);font-weight:700">kursen ${L(x.kursimi)}</div>
          <div class="dq">${x.dyqane} dyqane</div>
        </div></a>`).join("")}</div>
    ${r.results.length === 60 ? `<div style="margin-top:18px;text-align:center">
      <a class="butoni" style="width:auto;padding:11px 20px" href="/krahaso?f=${faqe + 1}">Shfaq më shumë →</a></div>` : ""}`
    : `<p class="nen">Krahasimet po llogariten. Kthehu pas leximit të radhës.</p>`}` });
}

async function ofertat(env, baza, p) {
  const faqe = Math.max(1, +(p.get("f") || 1));
  const o = await env.DB.prepare(
    `SELECT p.emri, p.slug, p.foto, o.cmimi, o.cmimi_para, o.zbritja, b.emri dyqani FROM oferta o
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
      ${fotoja(x)}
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
    return json({ rezultate: r.map(x => ({ slug: x.slug, emri: x.emri, cmimi: x.cm, dyqane: x.nd, foto: x.foto || '' })) });
  }
  if (rr === "/api/produkt") {
    const p = await env.DB.prepare(`SELECT id,emri,slug,modeli,barkodi FROM produkti WHERE slug=?`)
      .bind(par.get("slug")).first();
    if (!p) return json({ gabim: "nuk u gjet" }, 404);
    return json({ produkti: p, oferta: await ofertatE(env, p.id) });
  }
  return json({ gabim: "rrugë e panjohur" }, 404);
}
