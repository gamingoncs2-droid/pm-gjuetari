// ============================================================
//  KRAHASO.AL — Worker: faqe të gatshme për Google + API
//  Çdo produkt, kategori dhe dyqan ka adresën e vet.
// ============================================================

const esc = s => String(s ?? "").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const L = n => n == null ? "—" : Number(n).toLocaleString("de-DE") + " L";

// ---------- pamja ----------
function faqja({ titulli, pershkrimi, kanonik, trupi, skema, shtegu }) {
  return `<!doctype html><html lang="sq"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${esc(titulli)}</title>
<meta name="description" content="${esc(pershkrimi)}">
<link rel="canonical" href="${esc(kanonik)}">
<meta property="og:title" content="${esc(titulli)}"><meta property="og:description" content="${esc(pershkrimi)}">
<meta property="og:type" content="website"><meta property="og:locale" content="sq_AL">
<style>
:root{--bg:#0b1020;--siper:#121a30;--kart:#18223d;--vije:#273252;--tekst:#eef2ff;--zbeht:#94a3b8;
 --theks:#6366f1;--mire:#34d399;--keq:#f87171;--r:16px}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--bg);color:var(--tekst);font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
 -webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.vija{max-width:1180px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
header{position:sticky;top:0;z-index:30;background:rgba(11,16,32,.86);backdrop-filter:blur(14px);
 border-bottom:1px solid var(--vije)}
header .vija{display:flex;align-items:center;gap:14px;padding-block:12px}
.logo{font-weight:800;font-size:19px;letter-spacing:-.02em;white-space:nowrap}
.logo span{color:var(--theks)}
form.kerko{flex:1;min-width:0;display:flex;gap:8px}
form.kerko input{flex:1;min-width:0;padding:11px 14px;border-radius:12px;border:1px solid var(--vije);
 background:var(--siper);color:var(--tekst);font:inherit;font-size:15px}
form.kerko input::placeholder{color:var(--zbeht)}
form.kerko button{padding:11px 16px;border:0;border-radius:12px;background:var(--theks);color:#fff;
 font:inherit;font-weight:700;cursor:pointer}
.rruga{font-size:12.5px;color:var(--zbeht);padding-block:14px 6px}
.rruga a:hover{color:var(--tekst)}
h1{font-size:clamp(21px,4.4vw,31px);line-height:1.22;letter-spacing:-.02em;margin:8px 0 6px}
h2{font-size:17px;margin:26px 0 12px;letter-spacing:-.01em}
.nen{color:var(--zbeht);font-size:14px;margin:0 0 18px}
.rrjet{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,228px),1fr));gap:12px}
.kart{display:flex;flex-direction:column;background:var(--kart);border:1px solid var(--vije);
 border-radius:var(--r);padding:14px;transition:border-color .15s,transform .15s}
.kart:hover{border-color:var(--theks);transform:translateY(-2px)}
.kart .em{font-size:14px;font-weight:600;line-height:1.35;display:-webkit-box;-webkit-line-clamp:3;
 -webkit-box-orient:vertical;overflow:hidden;min-height:3.5em}
.kart .cm{margin-top:auto;padding-top:12px;font-size:19px;font-weight:800;letter-spacing:-.02em}
.kart .dq{font-size:11.5px;color:var(--zbeht);margin-top:4px}
.shen{display:inline-block;font-size:11px;padding:3px 8px;border-radius:999px;background:#1e293b;color:var(--zbeht);margin-right:5px}
.shen.mire{background:rgba(52,211,153,.14);color:var(--mire)}
table{width:100%;border-collapse:collapse;background:var(--kart);border:1px solid var(--vije);
 border-radius:var(--r);overflow:hidden}
th,td{padding:12px 14px;text-align:left;border-bottom:1px solid var(--vije);font-size:14.5px}
th{font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--zbeht);font-weight:700}
tr:last-child td{border-bottom:0}
td.cm{font-weight:800;font-size:17px;white-space:nowrap;font-variant-numeric:tabular-nums}
tr.liri td.cm{color:var(--mire)}
.dal{display:inline-block;padding:7px 12px;border-radius:10px;background:var(--theks);color:#fff;font-size:13px;font-weight:700}
footer{margin-top:48px;padding-block:28px;border-top:1px solid var(--vije);color:var(--zbeht);font-size:13px}
@media(max-width:620px){
  header .vija{flex-wrap:wrap;row-gap:10px}
  form.kerko{order:3;width:100%}
  table{display:block;border:0;background:none}
  thead{display:none}
  tbody,tr,td{display:block}
  tr{background:var(--kart);border:1px solid var(--vije);border-radius:var(--r);margin-bottom:10px;padding:12px}
  td{border:0;padding:3px 0}
}
</style>
${skema ? `<script type="application/ld+json">${JSON.stringify(skema)}</script>` : ""}
</head><body>
<header><div class="vija">
  <a class="logo" href="/">KRAHASO<span>.AL</span></a>
  <form class="kerko" action="/kerko"><input name="q" placeholder="Kërko produkt, markë ose kod…" value=""><button>Kërko</button></form>
</div></header>
<main class="vija">
${shtegu ? `<nav class="rruga">${shtegu}</nav>` : ""}
${trupi}
</main>
<footer><div class="vija">KRAHASO.AL — çmimet mblidhen nga faqet publike të dyqaneve. Çmimi vlen në çastin e leximit.</div></footer>
</body></html>`;
}

// ---------- rrugët ----------
export default {
  async fetch(kerkesa, env) {
    const u = new URL(kerkesa.url);
    const rr = u.pathname.replace(/\/+$/, "") || "/";
    const baza = env.FAQJA || u.origin;
    try {
      if (rr === "/") return html(await kryefaqja(env, baza));
      if (rr === "/kerko") return html(await kerkimi(env, baza, u.searchParams.get("q") || ""));
      if (rr.startsWith("/p/")) return html(await produkti(env, baza, rr.slice(3)));
      if (rr.startsWith("/k/")) return html(await kategoria(env, baza, rr.slice(3)));
      if (rr.startsWith("/d/")) return html(await dyqani(env, baza, rr.slice(3)));
      if (rr === "/sitemap.xml") return await sitemap(env, baza);
      if (rr === "/robots.txt")
        return new Response(`User-agent: *\nAllow: /\nSitemap: ${baza}/sitemap.xml\n`,
          { headers: { "content-type": "text/plain; charset=utf-8" } });
      if (rr.startsWith("/api/")) return await api(env, rr, u.searchParams);
      return html(faqja({ titulli: "Nuk u gjet — KRAHASO.AL", pershkrimi: "Faqja nuk ekziston.",
        kanonik: baza + rr, trupi: "<h1>Nuk u gjet</h1><p class='nen'>Provo kërkimin lart.</p>" }), 404);
    } catch (e) {
      return html(faqja({ titulli: "Gabim — KRAHASO.AL", pershkrimi: "Ndodhi një gabim.",
        kanonik: baza + rr, trupi: `<h1>Ndodhi një gabim</h1><p class="nen">${esc(e.message)}</p>` }), 500);
    }
  }
};

const html = (t, s = 200) => new Response(t, {
  status: s,
  headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300, s-maxage=900" }
});

// ---------- faqet ----------
async function kryefaqja(env, baza) {
  const kat = await env.DB.prepare(
    `SELECT k.emri, k.slug, COUNT(DISTINCT p.id) n FROM kategoria k
     JOIN produkti p ON p.kategoria_id = k.id GROUP BY k.id ORDER BY n DESC LIMIT 24`).all();
  const lire = await env.DB.prepare(
    `SELECT p.emri, p.slug, MIN(o.cmimi) cm, COUNT(DISTINCT o.biznesi_id) nd
     FROM produkti p JOIN oferta o ON o.produkti_id = p.id
     WHERE o.cmimi > 0 AND o.aktive = 1 GROUP BY p.id HAVING nd >= 3
     ORDER BY nd DESC, cm ASC LIMIT 12`).all();
  const nr = await env.DB.prepare(
    `SELECT (SELECT COUNT(*) FROM produkti) p, (SELECT COUNT(*) FROM oferta) o,
            (SELECT COUNT(*) FROM biznesi) b`).first();
  return faqja({
    titulli: "KRAHASO.AL — krahaso çmimet e dyqaneve në Shqipëri",
    pershkrimi: `Krahaso çmimet e ${Number(nr.p).toLocaleString("de-DE")} produkteve nga ${nr.b} dyqane shqiptare. Gjej më të lirin para se të blesh.`,
    kanonik: baza + "/",
    skema: { "@context": "https://schema.org", "@type": "WebSite", name: "KRAHASO.AL", url: baza,
      potentialAction: { "@type": "SearchAction", target: `${baza}/kerko?q={search_term_string}`, "query-input": "required name=search_term_string" } },
    trupi: `<h1>Një vend. Të gjitha dyqanet. Çmimi më i mirë.</h1>
<p class="nen">${Number(nr.p).toLocaleString("de-DE")} produkte · ${Number(nr.o).toLocaleString("de-DE")} çmime · ${nr.b} dyqane</p>
<h2>Kategoritë</h2>
<div class="rrjet">${kat.results.map(k => `<a class="kart" href="/k/${esc(k.slug)}">
  <div class="em">${esc(k.emri)}</div><div class="cm">${Number(k.n).toLocaleString("de-DE")}</div>
  <div class="dq">produkte</div></a>`).join("")}</div>
<h2>Produkte në disa dyqane</h2>
<div class="rrjet">${lire.results.map(p => `<a class="kart" href="/p/${esc(p.slug)}">
  <div class="em">${esc(p.emri)}</div><div class="cm">${L(p.cm)}</div>
  <div class="dq">në ${p.nd} dyqane</div></a>`).join("")}</div>`
  });
}

async function produkti(env, baza, slug) {
  const p = await env.DB.prepare(
    `SELECT p.*, m.emri marka, k.emri kategoria, k.slug kslug FROM produkti p
     LEFT JOIN marka m ON m.id = p.marka_id LEFT JOIN kategoria k ON k.id = p.kategoria_id
     WHERE p.slug = ?`).bind(slug).first();
  if (!p) return faqja({ titulli: "Nuk u gjet — KRAHASO.AL", pershkrimi: "", kanonik: baza + "/p/" + slug,
    trupi: "<h1>Produkti nuk u gjet</h1>" });
  const of = await env.DB.prepare(
    `SELECT o.*, b.emri dyqani, b.slug dslug, d.qyteti, d.adresa FROM oferta o
     JOIN biznesi b ON b.id = o.biznesi_id LEFT JOIN dega d ON d.id = o.dega_id
     WHERE o.produkti_id = ? AND o.aktive = 1 ORDER BY (o.cmimi IS NULL), o.cmimi ASC`).bind(p.id).all();
  const me = of.results.filter(x => x.cmimi > 0);
  const liri = me[0], shtrenjte = me[me.length - 1];
  const kurs = liri && shtrenjte && shtrenjte.cmimi > liri.cmimi
    ? Math.round((shtrenjte.cmimi - liri.cmimi) / liri.cmimi * 100) : 0;
  return faqja({
    titulli: `${p.emri} — çmimet në ${of.results.length} dyqane | KRAHASO.AL`,
    pershkrimi: liri ? `${p.emri}: më i liri ${L(liri.cmimi)} te ${liri.dyqani}. Krahaso ${of.results.length} dyqane në Shqipëri.`
                     : `${p.emri} — çmimet në dyqanet shqiptare.`,
    kanonik: `${baza}/p/${p.slug}`,
    shtegu: `<a href="/">Kryefaqja</a> › ${p.kslug ? `<a href="/k/${esc(p.kslug)}">${esc(p.kategoria)}</a> › ` : ""}${esc(p.emri)}`,
    skema: skemaProdukt(p, me, baza),
    trupi: `<h1>${esc(p.emri)}</h1>
<p class="nen">${p.marka ? `<span class="shen">${esc(p.marka)}</span>` : ""}${p.modeli ? `<span class="shen">${esc(p.modeli)}</span>` : ""}${p.barkodi ? `<span class="shen">EAN ${esc(p.barkodi)}</span>` : ""}
${liri ? ` Më i liri <b>${L(liri.cmimi)}</b>${kurs ? ` · kurse deri <b>${L(shtrenjte.cmimi - liri.cmimi)}</b> (${kurs}%)` : ""}` : ""}</p>
<table><thead><tr><th>Çmimi</th><th>Dyqani</th><th>Gjendja</th><th></th></tr></thead><tbody>
${of.results.map((o, i) => `<tr class="${i === 0 && o.cmimi > 0 ? "liri" : ""}">
  <td class="cm">${L(o.cmimi)}${o.cmimi_para && o.cmimi_para > o.cmimi ? ` <span class="shen">-${o.zbritja}%</span>` : ""}</td>
  <td><a href="/d/${esc(o.dslug)}">${esc(o.dyqani)}</a>${o.qyteti ? `<div class="dq">${esc(o.qyteti)}</div>` : ""}</td>
  <td>${o.stoku === "ne_stok" ? '<span class="shen mire">Në stok</span>' : o.stoku === "pa_stok" ? '<span class="shen">Pa stok</span>' : '<span class="shen">—</span>'}</td>
  <td>${o.linku ? `<a class="dal" href="${esc(o.linku)}" rel="nofollow noopener" target="_blank">Shko</a>` : ""}</td></tr>`).join("")}
</tbody></table>`
  });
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

async function kategoria(env, baza, slug) {
  const k = await env.DB.prepare(`SELECT * FROM kategoria WHERE slug = ?`).bind(slug).first();
  if (!k) return faqja({ titulli: "Nuk u gjet", pershkrimi: "", kanonik: baza + "/k/" + slug, trupi: "<h1>Kategoria nuk u gjet</h1>" });
  const pr = await env.DB.prepare(
    `SELECT p.emri, p.slug, MIN(o.cmimi) cm, COUNT(DISTINCT o.biznesi_id) nd FROM produkti p
     JOIN oferta o ON o.produkti_id = p.id WHERE p.kategoria_id = ? AND o.cmimi > 0 AND o.aktive = 1
     GROUP BY p.id ORDER BY nd DESC, cm ASC LIMIT 60`).bind(k.id).all();
  return faqja({
    titulli: `${k.emri} — çmimet më të mira në Shqipëri | KRAHASO.AL`,
    pershkrimi: `Krahaso çmimet e ${k.emri.toLowerCase()} nëpër dyqanet shqiptare dhe gjej më të lirin.`,
    kanonik: `${baza}/k/${k.slug}`,
    shtegu: `<a href="/">Kryefaqja</a> › ${esc(k.emri)}`,
    trupi: `<h1>${esc(k.emri)}</h1><p class="nen">${pr.results.length} produkte të krahasuara</p>
<div class="rrjet">${pr.results.map(p => `<a class="kart" href="/p/${esc(p.slug)}">
  <div class="em">${esc(p.emri)}</div><div class="cm">${L(p.cm)}</div>
  <div class="dq">${p.nd > 1 ? `në ${p.nd} dyqane` : "1 dyqan"}</div></a>`).join("")}</div>`
  });
}

async function dyqani(env, baza, slug) {
  const b = await env.DB.prepare(`SELECT * FROM biznesi WHERE slug = ?`).bind(slug).first();
  if (!b) return faqja({ titulli: "Nuk u gjet", pershkrimi: "", kanonik: baza + "/d/" + slug, trupi: "<h1>Dyqani nuk u gjet</h1>" });
  const deget = await env.DB.prepare(`SELECT * FROM dega WHERE biznesi_id = ? AND aktive = 1`).bind(b.id).all();
  const pr = await env.DB.prepare(
    `SELECT p.emri, p.slug, o.cmimi FROM oferta o JOIN produkti p ON p.id = o.produkti_id
     WHERE o.biznesi_id = ? AND o.cmimi > 0 AND o.aktive = 1 ORDER BY o.cmimi ASC LIMIT 48`).bind(b.id).all();
  const n = await env.DB.prepare(`SELECT COUNT(*) n FROM oferta WHERE biznesi_id = ? AND aktive = 1`).bind(b.id).first();
  return faqja({
    titulli: `${b.emri} — çmimet dhe produktet | KRAHASO.AL`,
    pershkrimi: `${b.emri}: ${Number(n.n).toLocaleString("de-DE")} produkte me çmime, krahasuar me dyqanet e tjera shqiptare.`,
    kanonik: `${baza}/d/${b.slug}`,
    shtegu: `<a href="/">Kryefaqja</a> › ${esc(b.emri)}`,
    skema: { "@context": "https://schema.org", "@type": "Store", name: b.emri, url: `${baza}/d/${b.slug}`,
      ...(b.telefon ? { telephone: b.telefon } : {}),
      ...(deget.results.length ? { address: deget.results.filter(d => d.adresa).map(d => (
        { "@type": "PostalAddress", streetAddress: d.adresa, addressLocality: d.qyteti, addressCountry: "AL" })) } : {}) },
    trupi: `<h1>${esc(b.emri)}</h1>
<p class="nen">${Number(n.n).toLocaleString("de-DE")} produkte${deget.results.length ? ` · ${deget.results.length} degë` : ""}</p>
${deget.results.filter(d => d.adresa || d.qyteti).length ? `<h2>Degët</h2><table><tbody>${deget.results.filter(d => d.adresa || d.qyteti).map(d => `<tr>
  <td><b>${esc(d.emri || "Degë")}</b></td><td>${esc(d.adresa || "")}</td><td>${esc(d.qyteti || "")}</td>
  <td>${esc(d.telefon || "")}</td></tr>`).join("")}</tbody></table>` : ""}
<h2>Produktet më të lira</h2>
<div class="rrjet">${pr.results.map(p => `<a class="kart" href="/p/${esc(p.slug)}">
  <div class="em">${esc(p.emri)}</div><div class="cm">${L(p.cmimi)}</div></a>`).join("")}</div>`
  });
}

async function kerkimi(env, baza, q) {
  q = (q || "").trim();
  if (!q) return faqja({ titulli: "Kërko — KRAHASO.AL", pershkrimi: "Kërko çmime.", kanonik: baza + "/kerko",
    trupi: "<h1>Kërko</h1><p class='nen'>Shkruaj emrin, markën ose kodin e produktit.</p>" });
  const fts = q.replace(/["']/g, " ").split(/\s+/).filter(Boolean).map(w => `"${w}"*`).join(" ");
  const r = await env.DB.prepare(
    `SELECT p.emri, p.slug, MIN(o.cmimi) cm, COUNT(DISTINCT o.biznesi_id) nd
     FROM kerkimi k JOIN produkti p ON p.id = k.rowid
     LEFT JOIN oferta o ON o.produkti_id = p.id AND o.aktive = 1 AND o.cmimi > 0
     WHERE kerkimi MATCH ? GROUP BY p.id ORDER BY (cm IS NULL), nd DESC, cm ASC LIMIT 60`).bind(fts).all();
  return faqja({
    titulli: `${q} — çmimet në dyqanet shqiptare | KRAHASO.AL`,
    pershkrimi: `Rezultatet për "${q}": ${r.results.length} produkte me çmime nga dyqanet shqiptare.`,
    kanonik: `${baza}/kerko?q=${encodeURIComponent(q)}`,
    trupi: `<h1>${esc(q)}</h1><p class="nen">${r.results.length} produkte</p>
<div class="rrjet">${r.results.map(p => `<a class="kart" href="/p/${esc(p.slug)}">
  <div class="em">${esc(p.emri)}</div><div class="cm">${L(p.cm)}</div>
  <div class="dq">${p.nd > 1 ? `në ${p.nd} dyqane` : ""}</div></a>`).join("")}</div>`
  });
}

async function sitemap(env, baza) {
  const [p, k, b] = await Promise.all([
    env.DB.prepare(`SELECT slug, perditesuar FROM produkti ORDER BY id LIMIT 40000`).all(),
    env.DB.prepare(`SELECT slug FROM kategoria`).all(),
    env.DB.prepare(`SELECT slug FROM biznesi`).all()
  ]);
  const u = [`<url><loc>${baza}/</loc><priority>1.0</priority></url>`,
    ...k.results.map(x => `<url><loc>${baza}/k/${x.slug}</loc><priority>0.8</priority></url>`),
    ...b.results.map(x => `<url><loc>${baza}/d/${x.slug}</loc><priority>0.7</priority></url>`),
    ...p.results.map(x => `<url><loc>${baza}/p/${x.slug}</loc><lastmod>${String(x.perditesuar || "").slice(0, 10)}</lastmod><priority>0.6</priority></url>`)];
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${u.join("")}</urlset>`,
    { headers: { "content-type": "application/xml; charset=utf-8", "cache-control": "public, max-age=3600" } });
}

async function api(env, rr, par) {
  const json = o => new Response(JSON.stringify(o), {
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=120" } });
  if (rr === "/api/kerko") {
    const q = (par.get("q") || "").trim();
    if (!q) return json({ rezultate: [] });
    const fts = q.replace(/["']/g, " ").split(/\s+/).filter(Boolean).map(w => `"${w}"*`).join(" ");
    const r = await env.DB.prepare(
      `SELECT p.slug, p.emri, MIN(o.cmimi) cmimi, COUNT(DISTINCT o.biznesi_id) dyqane
       FROM kerkimi k JOIN produkti p ON p.id = k.rowid
       LEFT JOIN oferta o ON o.produkti_id = p.id AND o.aktive = 1 AND o.cmimi > 0
       WHERE kerkimi MATCH ? GROUP BY p.id ORDER BY (cmimi IS NULL), dyqane DESC, cmimi LIMIT 40`).bind(fts).all();
    return json({ rezultate: r.results });
  }
  if (rr === "/api/produkt") {
    const s = par.get("slug");
    const p = await env.DB.prepare(`SELECT id, emri, slug, modeli, barkodi FROM produkti WHERE slug=?`).bind(s).first();
    if (!p) return json({ gabim: "nuk u gjet" });
    const o = await env.DB.prepare(
      `SELECT b.emri dyqani, o.cmimi, o.stoku, o.linku FROM oferta o JOIN biznesi b ON b.id=o.biznesi_id
       WHERE o.produkti_id=? AND o.aktive=1 ORDER BY (o.cmimi IS NULL), o.cmimi`).bind(p.id).all();
    return json({ produkti: p, oferta: o.results });
  }
  return json({ gabim: "rrugë e panjohur" });
}
