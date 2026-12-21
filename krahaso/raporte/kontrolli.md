# Kontroll i bazës — 21.12.2026 09:21 UTC

## 1. Tabelat — 18 (plus 5 të brendshme të FTS-së)

| tabela | rreshta |
|---|---:|
| biznesi | 44 |
| dega | 44 |
| gjurma_fotos | 0 |
| historia_cmimit | 62.947 |
| importi | 0 |
| kategoria | 62 |
| kerkimi | 59.748 |
| kodi_i_barabarte | 523 |
| lajmerimi | 0 |
| marka | 42 |
| oferta | 66.027 |
| perdoruesi | 0 |
| permbledhje | 7 |
| pershtatshmeria | 0 |
| postimi | 0 |
| produkti | 59.748 |
| profili | 0 |
| raportimi | 0 |

## 2. Provat e SQLite-it

- `integrity_check`: në rregull
- `foreign_key_check`: në rregull

## 3. Çelësat e huaj

- të 15 lidhjet janë të plota, asnjë rresht jetim

## 4. Indekset

- të 23 indekset e skemës janë te baza

## 5. Dublikatat

- produkte me të njëjtin slug: 0
- produkte me të njëjtin barkod: 0
- produkte me emër fiks të njëjtë: **356**
- oferta të dyfishta (i njëjti biznes. i njëjti link): **353**
- i njëjti produkt dy herë te i njëjti dyqan: **1.636**

> Dublikata këtu do të thotë rreshta identikë te e njëjta tabelë. I njëjti produkt me emra të ndryshëm nëpër dyqane nuk kapet kështu — atë e bën grupimi (identiteti kanonik).

## 6. Historia e çmimeve

- 62.947 pika për 62.947 oferta
- nga 2026-12-21 08:50:24 deri 2026-12-21 08:50:42
- pika pa ofertë prapa: 0
- oferta me 2+ pika (ku grafiku vizatohet): 0

## 7. Çmimet te produkti ndaj ofertave

- produkte me ofertë me çmim por pa `cmimi_min`: 0
- produkte ku minimumi del më i madh se maksimumi: 0
- produkte që dalin te faqja (kanë çmim): 56.935

---
**Përfundimi: asnjë problem.**
