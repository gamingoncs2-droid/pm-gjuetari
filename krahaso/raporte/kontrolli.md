# Kontroll i bazës — 23.12.2026 08:56 UTC

## 1. Tabelat — 21 (plus 5 të brendshme të FTS-së)

| tabela | rreshta |
|---|---:|
| biznesi | 51 |
| dega | 0 |
| gjurma_fotos | 0 |
| historia_cmimit | 0 |
| identiteti | 72,859 |
| importi | 0 |
| kategoria | 62 |
| kerkimi | 76,728 |
| kodi_i_barabarte | 253 |
| lajmerimi | 0 |
| lidhja_identitetit | 64,248 |
| marka | 42 |
| oferta | 0 |
| perdoruesi | 0 |
| permbledhje | 9 |
| pershtatshmeria | 0 |
| postimi | 0 |
| produkti | 76,729 |
| profili | 0 |
| raportimi | 0 |
| rishikimi | 1,784 |

**PROBLEM:** tabela bosh që s'duhej të ishte: oferta

## 2. Provat e SQLite-it

- `integrity_check`: në rregull
- `foreign_key_check`: në rregull

## 3. Çelësat e huaj

- të 15 lidhjet janë të plota, asnjë rresht jetim

## 4. Indekset

- të 28 indekset e skemës janë te baza

## 5. Dublikatat

- produkte me të njëjtin slug: 0
- produkte me të njëjtin barkod: 0
- produkte me emër fiks të njëjtë: **324**
- oferta të dyfishta (i njëjti biznes, i njëjti link): 0
- i njëjti produkt dy herë te i njëjti dyqan: 0

> Dublikata këtu do të thotë rreshta identikë te e njëjta tabelë. I njëjti produkt me emra të ndryshëm nëpër dyqane nuk kapet kështu — atë e bën grupimi (identiteti kanonik).

## 6. Historia e çmimeve

- **bosh** — grafiku s'ka ç'të tregojë

## 7. Çmimet te produkti ndaj ofertave

- produkte me ofertë me çmim por pa `cmimi_min`: 0
- produkte ku minimumi del më i madh se maksimumi: 0
- produkte që dalin te faqja (kanë çmim): 73,614

---
**Përfundimi: 2 probleme.**
