/**
 * Matësi — pret klikimet "Telefono" dhe "WhatsApp" nga teknoservis.al dhe i
 * shkruan te Turso, që të dimë cila faqe sjell punë, jo vetëm shfaqje.
 *
 * Pse jo Google Analytics: s'ka nevojë. Kodi që i kap klikimet është tashmë
 * në faqe; mungonte vetëm vendi ku t'i dërgojë. Kështu të dhënat mbeten tonat
 * dhe hyjnë drejt te raportet që kemi.
 *
 * Pse Turso dhe jo D1: kufiri ditor i D1-shit është i përbashkët për gjithë
 * llogarinë dhe na ka prishur punë më parë.
 *
 * Nuk ruan asgjë personale: vetëm shtegun e faqes, llojin e klikimit dhe
 * orën. Pa IP, pa cookie, pa identifikues.
 */

const LEJOHET = ["https://teknoservis.al", "https://www.teknoservis.al"];
const NGJARJET = new Set(["klik_telefon", "klik_whatsapp", "klik_email"]);

function kokat(origjina) {
  const burimi = LEJOHET.includes(origjina) ? origjina : LEJOHET[0];
  return {
    "Access-Control-Allow-Origin": burimi,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
  };
}

async function turso(env, sql, args = []) {
  const pergjigja = await fetch(`${env.TURSO_URL}/v2/pipeline`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.TURSO_TOKEN}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      requests: [
        { type: "execute", stmt: { sql, args: args.map((v) => ({ type: "text", value: String(v) })) } },
        { type: "close" },
      ],
    }),
  });
  if (!pergjigja.ok) throw new Error(`Turso ${pergjigja.status}`);
  return pergjigja.json();
}

export default {
  async fetch(kerkesa, env) {
    const origjina = kerkesa.headers.get("Origin") || "";
    const h = kokat(origjina);

    if (kerkesa.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    if (kerkesa.method !== "POST") return new Response("vetem POST", { status: 405, headers: h });

    let trupi;
    try {
      trupi = await kerkesa.json();
    } catch {
      return new Response("json i keq", { status: 400, headers: h });
    }

    const ngjarja = String(trupi.ngjarja || "");
    if (!NGJARJET.has(ngjarja)) return new Response("ngjarje e panjohur", { status: 400, headers: h });

    // Vetem shtegu, pa pyetje dhe pa fragment — qe te mos hyje asgje personale.
    let faqja = String(trupi.faqja || "/").split("?")[0].split("#")[0].slice(0, 200);
    if (!faqja.startsWith("/")) faqja = "/" + faqja;
    const vendi = String(trupi.vendi || "faqe").slice(0, 40);

    try {
      await turso(
        env,
        `INSERT INTO klikimet (ngjarja, faqja, vendi, koha) VALUES (?, ?, ?, datetime('now'))`,
        [ngjarja, faqja, vendi]
      );
    } catch (gabimi) {
      // Nje klikim i humbur s'ia vlen te prishe pervojen e vizitorit.
      return new Response("u pranua", { status: 202, headers: h });
    }
    return new Response("ok", { status: 200, headers: h });
  },
};
