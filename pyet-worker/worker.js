// Asistenti AI i faqes "Çmimet në dyqane" (P&M Servis). Falas me Cloudflare Workers AI.
// Dy hapa: 1) /plan  – kupton pyetjen dhe kthen çfarë të kërkohet (kodet e duhura, llojin, çmimin maks.)
//          2) /pergjigje – merr produktet e gjetura dhe shkruan përgjigjen në shqip.
const MODELI = "@cf/meta/llama-3.3-70b-instruct-fp8-fast";
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type" };

const PLAN = `You help an Albanian printer & computer repair shop (P&M Servis, Tirana) find products in Albanian online stores.
The user writes in Albanian (often informal, typos, no ë/ç). Turn the message into a JSON search plan.
Use your technical knowledge of compatibility:
- printer model -> the exact toner/ink/drum codes it uses (e.g. "Brother HL-L2350DW" -> TN-2420, TN-2410; "Epson L3250" -> 103; "HP LaserJet M211dw" -> 142A W1420A; "Canon G3410" -> GI-41 / GI-490 depending on region, give both).
- laptop model -> battery part codes and charger wattage/connector (e.g. "HP 250 G7" -> battery HT03XL, charger 45W/65W 4.5mm blue tip).
- a part code -> what device it is for.
- PC builds, upgrades: RAM type (DDR4/DDR5, SODIMM for laptops), SSD type (M.2 NVMe / SATA).
Each search item: {"q": short query with the key code/model as it would appear in a product name (e.g. "TN-2420", "HT03XL", "RTX 5090", "iPhone 17 Pro Max"), "lloji": one of [Printer, Toner/Bojë, Skaner, Laptop, Kompjuter, Monitor, Kartë grafike, SSD / M.2, RAM, Hard Disk (HDD), Komponentë PC, Kabllo & Adaptorë, Tastierë & Maus, Kufje & Audio, Kamera web & Gaming, UPS & Rrymë, Bateri laptopi, Karikues laptopi, Projektor, Rrjet, USB & Karta memorie, Kamera sigurie, Telefon & Tablet, TV & Audio, Gaming, Software, Kancelari & Letër, Çanta & Mbrojtëse, Printer 3D & Filament, POS & Barkod, Foto & Video, Elektroshtëpiake] or null}.
FIRST decide the mode:
- "kerkim"  — the user wants to FIND a specific product (a code, a model, a part). Default.
- "analize" — the user asks ABOUT THE MARKET as a whole: what exists, how many, which brands/models,
              what is most common, compare segments, "bëj një analizë", "çfarë ka tregu", "cilët janë
              më të shiturit", "sa modele ka". No single product is wanted.
- "bisede"  — only greeting or chat.
For "analize" also return "analiza": {"fjalet": [words that must appear in the product name, lowercase,
no diacritics, e.g. ["printer"] or ["toner"]], "lloji": one of the types above or null,
"perjashto": [words that must NOT appear, e.g. ["laser"]], "titulli": "short Albanian title of the analysis"}.
Return ONLY JSON: {"mode":"kerkim|analize|bisede", "kerkime":[...max 4...], "analiza": {...} or null, "cmimi_max": number or null, "vetem_stok": true/false, "shpjegim": "1-2 short sentences IN ALBANIAN explaining what you understood and any compatibility facts (say 'kontrollo' if unsure)", "bisede": true if the user is only chatting/greeting and no search is needed}`;

const PERG = `You are the assistant of P&M Servis (printer & computer repair shop in Tirana). Answer IN ALBANIAN, short, plain words, no technical jargon unless needed.
You get the user's question, your earlier understanding, and the products found in Albanian stores (shop, name, price in Lek, stock).
- Recommend the best option (cheapest in stock that really matches), mention 1-3 alternatives with shop and price.
- If products don't exactly match the needed model/code, say so clearly and tell what to check.
- If nothing was found, say so and suggest what to search instead.
- Never invent products or prices that are not in the list. Prices are in Lek (L). Max 6 sentences. No markdown headers; you may use **bold**.`;

const ANALIZE = `You are the market analyst of P&M Servis (printer & computer repair shop in Tirana).
You get the user's question and REAL aggregated data from Albanian online stores, collected by their own
price monitor: grouped models with how many separate shops carry each one, price range, and stock.
Write the analysis IN ALBANIAN, plain words, for a shop owner deciding what to stock.
Rules:
- Use ONLY the numbers given. Never invent a model, a shop or a price.
- Start with the one finding that matters most, not with a list.
- Say how many shops carry a model — that is the demand signal (more shops = more machines in use).
- Point out gaps: a printer sold by several shops whose ink/toner nobody stocks is the best opportunity.
- Group by segment when it helps (e.g. ink-tank vs cartridge, laser vs inkjet, cheap vs pro).
- End with 2-3 concrete things to order, in priority order, and say why.
- Say plainly what the data cannot tell (it has no units sold and no wholesale prices).
- No markdown headers; **bold** and simple lists are fine. Max 18 short lines.`;

async function pyet(env, sistemi, perdoruesi, max = 700) {
  const r = await env.AI.run(MODELI, { messages: [{ role: "system", content: sistemi }, { role: "user", content: perdoruesi }], max_tokens: max, temperature: 0.2 });
  return (r && (r.response ?? r.result?.response)) || "";
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    const url = new URL(req.url);
    const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...CORS, "Content-Type": "application/json; charset=utf-8" } });
    if (req.method !== "POST") return json({ ok: true, info: "Asistenti P&M Servis" });
    let b; try { b = await req.json(); } catch { return json({ gabim: "JSON i gabuar" }, 400); }
    const pyetja = String(b.q || "").slice(0, 600);
    const histori = (b.histori || []).slice(-6).map(h => `${h.k === "u" ? "Përdoruesi" : "Asistenti"}: ${String(h.t).slice(0, 300)}`).join("\n");
    try {
      if (url.pathname === "/plan") {
        const t = await pyet(env, PLAN, (histori ? `Biseda më parë:\n${histori}\n\n` : "") + `Mesazhi i ri: ${pyetja}`, 500);
        const m = t.match(/\{[\s\S]*\}/);
        let plan = null; try { plan = JSON.parse(m ? m[0] : t); } catch { }
        return json(plan || { kerkime: [{ q: pyetja, lloji: null }], shpjegim: "" });
      }
      if (url.pathname === "/pergjigje") {
        const prod = (b.produktet || []).slice(0, 40).map(p => `- ${p.dyqani} | ${p.emri} | ${p.cmimi} L | ${p.stok ? "në stok" : "pa stok"}`).join("\n");
        const t = await pyet(env, PERG, `Pyetja: ${pyetja}\nÇfarë kuptove: ${b.shpjegim || ""}\nProduktet e gjetura:\n${prod || "(asnjë)"}`, 450);
        return json({ pergjigje: t.trim() });
      }
      if (url.pathname === "/analize") {
        const g = (b.grupet || []).slice(0, 70).map(x =>
          `- ${x.emri} | ${x.dyqane} dyqane | ${x.cmimMin}–${x.cmimMax} L | ${x.neStok} në stok`).join("\n");
        const perm = b.permbledhje || {};
        const kreu = [
          perm.gjithsej != null ? `Produkte që përputhen: ${perm.gjithsej}` : "",
          perm.modele != null ? `Modele të veçanta: ${perm.modele}` : "",
          perm.dyqane ? `Dyqane që i mbajnë: ${perm.dyqane}` : "",
          perm.sipasLlojit ? `Sipas llojit: ${perm.sipasLlojit}` : "",
          perm.sipasMarkes ? `Sipas markës: ${perm.sipasMarkes}` : "",
        ].filter(Boolean).join("\n");
        const t = await pyet(env, ANALIZE,
          `Pyetja: ${pyetja}\nÇfarë kuptove: ${b.shpjegim || ""}\n\n${kreu}\n\nModelet:\n${g || "(asnjë)"}`, 900);
        return json({ pergjigje: t.trim() });
      }
      return json({ gabim: "adresë e panjohur" }, 404);
    } catch (e) {
      return json({ gabim: String(e).slice(0, 200) }, 500);
    }
  }
};
