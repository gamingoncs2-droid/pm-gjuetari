# KRAHASO.AL

Platformë krahasimi çmimesh për Shqipërinë. Ndërtohet mbi të dhënat e vëzhguesit
ekzistues, po me bazë të dhënash të vërtetë në vend të skedarëve të sheshtë.

## Struktura

- `db/skema.sql` — skema e plotë (Cloudflare D1 / SQLite), 18 tabela
- `src/mbush.py` — mbush bazën nga `docs/produktet.json`

## Si ndërtohet baza

    python3 src/mbush.py ../docs/produktet.json krahaso.db

## Parimi i bazës

Biznesi dhe dega janë gjëra të ndara. Një biznes ka shumë degë; çdo degë ka
adresën, qytetin, koordinatat dhe orarin e vet. Çmimi i përket **ofertës** —
lidhjes produkt × biznes × degë — jo produktit. Kështu i njëjti produkt mund të
ketë çmim tjetër në Tiranë dhe tjetër në Durrës, te i njëjti zinxhir.

Produkti është një i vetëm për të gjitha dyqanet. Dy artikuj bashkohen në të
njëjtin produkt vetëm kur:

- kanë të njëjtin barkod, ose
- kanë të njëjtin kod modeli **dhe** të njëjtën markë **dhe** të njëjtën kategori

Dhe asnjëherë kur çmimi i ri është mbi 4 herë larg çmimit mesatar të grupit —
atëherë trajtohet si produkt më vete, sepse s'mund të jetë i njëjti artikull.

## Worker-i (faza 3)

`worker/worker.js` — Cloudflare Worker që shërben faqe të gatshme:

| Adresa | Çfarë jep |
|---|---|
| `/` | kryefaqja me kategoritë dhe produktet e krahasuara |
| `/p/<slug>` | produkti me tabelën e çmimeve në çdo dyqan |
| `/k/<slug>` | kategoria |
| `/d/<slug>` | dyqani me degët dhe produktet |
| `/kerko?q=` | kërkimi |
| `/sitemap.xml`, `/robots.txt` | për Google-in |
| `/api/kerko`, `/api/produkt` | JSON |

Çdo faqe ka titull e përshkrim të vetin, adresë kanonike dhe të dhëna të
strukturuara (Product + AggregateOffer, Store, WebSite). Kjo është arsyeja
kryesore e Worker-it: faqja e vjetër nuk kishte asnjë adresë që Google-i ta
indeksonte.

## Provat

    node prove.mjs        # provon çdo rrugë mbi bazën lokale

Prova ngre një shtresë mbi SQLite që imiton D1-in, pra kodi i Worker-it provohet
pa pasur nevojë për Cloudflare.
