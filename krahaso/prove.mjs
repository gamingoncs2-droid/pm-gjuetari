import { DatabaseSync } from 'node:sqlite';
import worker from '/home/claude/pm-gjuetari/krahaso/worker/worker.js';

const db = new DatabaseSync('/home/claude/krahaso/krahaso.db');
// Shtresë e vogël që imiton D1-in e Cloudflare-it mbi SQLite lokale
const D1 = {
  prepare(sql) {
    let args = [];
    const o = {
      bind(...a) { args = a; return o; },
      all() { return { results: db.prepare(sql).all(...args) }; },
      first() { return db.prepare(sql).get(...args) ?? null; }
    };
    return o;
  }
};
const env = { DB: D1, FAQJA: 'https://krahaso.al' };
const merr = async (rruga) => {
  const r = await worker.fetch(new Request('https://krahaso.al' + rruga), env);
  return { kodi: r.status, lloji: r.headers.get('content-type'), teksti: await r.text() };
};

const prodSlug = db.prepare(`SELECT p.slug FROM produkti p JOIN oferta o ON o.produkti_id=p.id
  WHERE o.cmimi>0 GROUP BY p.id ORDER BY COUNT(DISTINCT o.biznesi_id) DESC LIMIT 1`).get().slug;
const katSlug = db.prepare(`SELECT slug FROM kategoria ORDER BY id LIMIT 1`).get().slug;
const dySlug = db.prepare(`SELECT slug FROM biznesi ORDER BY id LIMIT 1`).get().slug;

for (const rr of ['/', '/kerko?q=toner%20brother', `/p/${prodSlug}`, `/k/${katSlug}`, `/d/${dySlug}`,
                  '/sitemap.xml', '/robots.txt', '/api/kerko?q=TN-2420', '/nuk-ekziston']) {
  const t0 = Date.now();
  const r = await merr(rr);
  const t = Date.now() - t0;
  const tit = (r.teksti.match(/<title>(.*?)<\/title>/) || [, ''])[1];
  const skema = r.teksti.includes('application/ld+json');
  const kanonik = /<link rel="canonical"/.test(r.teksti);
  console.log(`${String(r.kodi).padEnd(4)} ${String(t + 'ms').padEnd(7)} ${rr.slice(0, 42).padEnd(44)} ${(tit || r.teksti.slice(0, 44)).slice(0, 52)}${skema ? ' [skemë]' : ''}${kanonik ? ' [kanonik]' : ''}`);
}
console.log('\n--- faqja e produktit: a ka tabelë çmimesh? ---');
const p = await merr(`/p/${prodSlug}`);
const rreshta = (p.teksti.match(/<tr/g) || []).length;
console.log('rreshta tabele:', rreshta, '| ka AggregateOffer:', p.teksti.includes('AggregateOffer'));
console.log((p.teksti.match(/<h1>(.*?)<\/h1>/) || [, ''])[1]);
const ld = JSON.parse((p.teksti.match(/<script type="application\/ld\+json">(.*?)<\/script>/s) || [, '{}'])[1]);
console.log('skema:', JSON.stringify(ld).slice(0, 200));

// ruaj faqet per pamje
import { writeFileSync } from 'node:fs';
for (const [emri, rr] of [['kryefaqja','/'], ['produkti',`/p/${prodSlug}`], ['kategoria',`/k/${katSlug}`]]) {
  const r = await merr(rr);
  writeFileSync(`/tmp/kr-${emri}.html`, r.teksti);
}
console.log('u ruajten faqet');
