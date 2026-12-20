import { DatabaseSync } from 'node:sqlite';
import worker from '/home/claude/pm-gjuetari/krahaso/worker/worker.js';
const db = new DatabaseSync('/home/claude/krahaso/krahaso.db');
const D1 = { prepare(sql){ let a=[]; const o={
  bind(...x){a=x;return o}, all(){return {results:db.prepare(sql).all(...a)}},
  first(){return db.prepare(sql).get(...a)??null}, run(){db.prepare(sql).run(...a);return{}} }; return o; } };
const env = { DB: D1, FAQJA: 'https://krahaso.al' };
const merr = async (rruga, init) => {
  const r = await worker.fetch(new Request('https://krahaso.al'+rruga, init), env);
  return { kodi:r.status, teksti: await r.text() };
};
const prodSlug = db.prepare(`SELECT p.slug FROM produkti p JOIN oferta o ON o.produkti_id=p.id
  WHERE o.cmimi>0 GROUP BY p.id ORDER BY COUNT(DISTINCT o.biznesi_id) DESC LIMIT 1`).get().slug;
const katSlug = db.prepare(`SELECT slug FROM kategoria ORDER BY id LIMIT 1`).get().slug;
const dySlug = db.prepare(`SELECT slug FROM biznesi ORDER BY id LIMIT 1`).get().slug;

const rrugët = ['/', '/kerko?q=toner%20brother', '/kerko?q=printer&cmin=5000&cmax=20000&stok=ne_stok',
  '/kerko?marka=HP', `/p/${encodeURIComponent(prodSlug)}`, `/k/${encodeURIComponent(katSlug)}`,
  `/d/${encodeURIComponent(dySlug)}`, '/kategorite', '/dyqanet', '/ofertat', '/historiku', '/rreth-nesh',
  '/sitemap.xml', '/robots.txt', '/api/kerko?q=TN-2420', '/nuk-ekziston'];
let gabime = 0;
for (const rr of rrugët) {
  const t0 = Date.now();
  let r; try { r = await merr(rr); } catch(e){ console.log('GABIM', rr, e.message); gabime++; continue; }
  const t = Date.now()-t0;
  const tit = (r.teksti.match(/<title>(.*?)<\/title>/)||[,''])[1];
  const pritet = rr==='/nuk-ekziston' ? 404 : 200;
  const ok = r.kodi===pritet;
  if(!ok) gabime++;
  console.log(`${ok?'✓':'✗'} ${String(r.kodi).padEnd(4)} ${String(t+'ms').padEnd(7)} ${rr.slice(0,46).padEnd(48)} ${(tit||r.teksti.slice(0,40)).slice(0,46)}`);
}
console.log('\n--- formulari i njoftimit (POST) ---');
for (const [emri, trup] of [
  ['i sakte', {email:'test@shembull.al', slug:prodSlug, cmimi:'1000'}],
  ['email i gabuar', {email:'jo-email', slug:prodSlug, cmimi:'1000'}],
  ['produkt i paqene', {email:'a@b.al', slug:'nuk-ekziston-xyz', cmimi:'500'}]]) {
  const r = await merr('/api/lajmerim', {method:'POST', headers:{'content-type':'application/json'}, body:JSON.stringify(trup)});
  console.log(`   ${emri.padEnd(18)} ${r.kodi}  ${r.teksti.slice(0,60)}`);
}
console.log('   ne baze:', db.prepare('SELECT COUNT(*) n FROM lajmerimi').get().n, 'njoftime');
console.log('\n--- a punojne filtrat vertet? ---');
const a = await merr('/kerko?q=printer');
const b = await merr('/kerko?q=printer&cmin=50000');
const na = (a.teksti.match(/class="prod"/g)||[]).length, nb = (b.teksti.match(/class="prod"/g)||[]).length;
console.log(`   pa filtër: ${na} kartela | me cmin=50000: ${nb} kartela | filtri ${nb<na?'punon':'NUK punon'}`);
console.log('\ngabime gjithsej:', gabime);
