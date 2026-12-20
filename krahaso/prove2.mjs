import { DatabaseSync } from 'node:sqlite';
import worker from '/home/claude/pm-gjuetari/krahaso/worker/worker.js';
const db = new DatabaseSync('/home/claude/krahaso/krahaso.db');
const D1={prepare(sql){let a=[];const o={bind(...x){a=x;return o},all(){return{results:db.prepare(sql).all(...a)}},
 first(){return db.prepare(sql).get(...a)??null},run(){db.prepare(sql).run(...a);return{}}};return o}};
const env={DB:D1,FAQJA:'https://krahaso.al'};
const sa = async rr => {
  const r = await worker.fetch(new Request('https://krahaso.al'+rr), env);
  const t = await r.text();
  const q = t.split('<div class="qender">')[1]?.split('<aside')[0] || t;
  return (q.match(/class="prod"/g)||[]).length;
};
for (const rr of ['/kerko?q=printer','/kerko?q=printer&cmin=50000','/kerko?q=printer&cmin=300000',
                  '/kerko?q=printer&cmax=8000','/kerko?q=printer&marka=HP','/kerko?q=printer&stok=ne_stok'])
  console.log(`   ${String(await sa(rr)).padStart(3)} rezultate  ${rr}`);
import { writeFileSync } from 'node:fs';
const prodSlug = db.prepare(`SELECT p.slug FROM produkti p JOIN oferta o ON o.produkti_id=p.id
  WHERE o.cmimi>0 GROUP BY p.id ORDER BY COUNT(DISTINCT o.biznesi_id) DESC LIMIT 1`).get().slug;
for (const [emri, rr] of [['kryefaqja','/'], ['kerkimi','/kerko?q=toner'], ['produkti',`/p/${encodeURIComponent(prodSlug)}`]]) {
  const r = await worker.fetch(new Request('https://krahaso.al'+rr), env);
  writeFileSync(`/tmp/kr2-${emri}.html`, await r.text());
}
console.log('u ruajten faqet');
