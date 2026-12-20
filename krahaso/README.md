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
