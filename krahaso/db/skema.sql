-- ============================================================
--  KRAHASO.AL — skema e bazës së të dhënave (Cloudflare D1)
--  Çdo biznes, degë, adresë, katalog dhe çmim ruhet veçmas.
-- ============================================================
PRAGMA foreign_keys = ON;

-- ---------- 1. BIZNESET DHE DEGËT ----------
CREATE TABLE IF NOT EXISTS biznesi (
  id            INTEGER PRIMARY KEY,
  emri          TEXT NOT NULL,
  slug          TEXT NOT NULL UNIQUE,
  nipt          TEXT,                         -- NUIS/NIPT, kur dihet
  lloji         TEXT NOT NULL DEFAULT 'dyqan',-- dyqan | supermarket | shumice | sherbim | njoftime
  faqja         TEXT,
  logo          TEXT,
  telefon       TEXT,
  email         TEXT,
  facebook      TEXT,
  instagram     TEXT,
  i_verifikuar  INTEGER NOT NULL DEFAULT 0,   -- 1 = biznesi e ka marrë vetë llogarinë
  shenim        TEXT,
  lexuar_me     TEXT,                         -- hera e fundit që u lexua ky dyqan

  krijuar       TEXT NOT NULL DEFAULT (datetime('now')),
  perditesuar   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Një biznes ka shumë degë. Çdo degë ka adresën, qytetin dhe orarin e vet.
CREATE TABLE IF NOT EXISTS dega (
  id            INTEGER PRIMARY KEY,
  biznesi_id    INTEGER NOT NULL REFERENCES biznesi(id) ON DELETE CASCADE,
  emri          TEXT,                         -- p.sh. "Dega Laprakë"
  adresa        TEXT,
  qyteti        TEXT,
  rrethi        TEXT,
  kodi_postar   TEXT,
  gjeresia      REAL,                         -- gjerësia gjeografike
  gjatesia      REAL,
  telefon       TEXT,
  orari         TEXT,                         -- JSON: {"e hene":"08:00-20:00", ...}
  eshte_online  INTEGER NOT NULL DEFAULT 0,   -- 1 = dyqan online, pa adresë fizike
  aktive        INTEGER NOT NULL DEFAULT 1,
  krijuar       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_dega_biznes ON dega(biznesi_id);
CREATE INDEX IF NOT EXISTS idx_dega_qytet  ON dega(qyteti);

-- ---------- 2. KATEGORITË (hierarkike) ----------
CREATE TABLE IF NOT EXISTS kategoria (
  id            INTEGER PRIMARY KEY,
  prindi_id     INTEGER REFERENCES kategoria(id) ON DELETE SET NULL,
  emri          TEXT NOT NULL,
  slug          TEXT NOT NULL UNIQUE,
  shtegu        TEXT NOT NULL,                -- "elektronike/printera/tonera"
  niveli        INTEGER NOT NULL DEFAULT 1,
  ikona         TEXT,
  njesia        TEXT,                         -- njësia për krahasim: kg | l | cope | faqe
  renditja      INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_kat_prindi ON kategoria(prindi_id);
CREATE INDEX IF NOT EXISTS idx_kat_shtegu ON kategoria(shtegu);

-- ---------- 3. MARKAT ----------
CREATE TABLE IF NOT EXISTS marka (
  id       INTEGER PRIMARY KEY,
  emri     TEXT NOT NULL UNIQUE,
  slug     TEXT NOT NULL UNIQUE,
  logo     TEXT
);

-- ---------- 4. PRODUKTI (një i vetëm për të gjitha dyqanet) ----------
CREATE TABLE IF NOT EXISTS produkti (
  id            INTEGER PRIMARY KEY,
  emri          TEXT NOT NULL,                -- emri i njësuar
  slug          TEXT NOT NULL UNIQUE,
  marka_id      INTEGER REFERENCES marka(id) ON DELETE SET NULL,
  kategoria_id  INTEGER REFERENCES kategoria(id) ON DELETE SET NULL,
  modeli        TEXT,                         -- p.sh. CF259A
  barkodi       TEXT,                         -- EAN/UPC
  pershkrimi    TEXT,
  foto          TEXT,
  sasia         REAL,                         -- 1.5 (për njësinë më poshtë)
  njesia        TEXT,                         -- l | kg | g | ml | cope | faqe
  cmimi_min     INTEGER,                      -- parallogaritur nga ofertat
  cmimi_max     INTEGER,
  dyqane        INTEGER DEFAULT 0,
  krijuar       TEXT NOT NULL DEFAULT (datetime('now')),
  perditesuar   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_prod_marka  ON produkti(marka_id);
CREATE INDEX IF NOT EXISTS idx_prod_kat    ON produkti(kategoria_id);
CREATE INDEX IF NOT EXISTS idx_prod_model  ON produkti(modeli);
CREATE UNIQUE INDEX IF NOT EXISTS idx_prod_barkod ON produkti(barkodi) WHERE barkodi IS NOT NULL;

-- Kodet e barabarta: CF259A = 59A, PG-545 = 8287B001
CREATE TABLE IF NOT EXISTS kodi_i_barabarte (
  id           INTEGER PRIMARY KEY,
  produkti_id  INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  kodi         TEXT NOT NULL,
  lloji        TEXT NOT NULL DEFAULT 'alias'  -- alias | oem | kompatibil
);
CREATE INDEX IF NOT EXISTS idx_kodi ON kodi_i_barabarte(kodi);

-- Cili konsumabël shkon me cilin printer
CREATE TABLE IF NOT EXISTS pershtatshmeria (
  id            INTEGER PRIMARY KEY,
  produkti_id   INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  modeli_pajisjes TEXT NOT NULL               -- p.sh. "Brother HL-L2350DW"
);
CREATE INDEX IF NOT EXISTS idx_persh ON pershtatshmeria(modeli_pajisjes);

-- ---------- 5. OFERTA: produkti i një dege, me çmimin e vet ----------
-- Këtu lidhet gjithçka: cili produkt, te cili biznes, te cila degë, me ç'çmim.
CREATE TABLE IF NOT EXISTS oferta (
  id              INTEGER PRIMARY KEY,
  produkti_id     INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  biznesi_id      INTEGER NOT NULL REFERENCES biznesi(id) ON DELETE CASCADE,
  dega_id         INTEGER REFERENCES dega(id) ON DELETE SET NULL,  -- NULL = çmim i njëjtë për çdo degë
  emri_te_dyqani  TEXT NOT NULL,              -- si e quan vetë dyqani
  kodi_te_dyqani  TEXT,                       -- SKU i dyqanit
  cmimi           INTEGER,                    -- në lekë, i plotë
  cmimi_para      INTEGER,                    -- çmimi i mëparshëm, vetëm kur është parë vërtet
  monedha         TEXT NOT NULL DEFAULT 'ALL',
  zbritja         INTEGER,                    -- përqindje, vetëm kur cmimi_para është i vërtetë
  stoku           TEXT NOT NULL DEFAULT 'i panjohur', -- ne_stok | pa_stok | porosi | i_panjohur
  sasia_ne_stok   INTEGER,
  cmimi_per_njesi REAL,                       -- lekë/kg, lekë/l, lekë/faqe
  linku           TEXT,
  burimi          TEXT NOT NULL,              -- vezhgues | api | csv | xml | biznesi
  pare_me         TEXT NOT NULL DEFAULT (datetime('now')),
  aktive          INTEGER NOT NULL DEFAULT 1,
  -- Koha e LEXIMIT të fundit nga vëzhguesi. E ndarë nga 'pare_me' (hera e parë
  -- që e pamë ofertën): faqja shkruante "lexuar" por tregonte 'pare_me', dhe
  -- një çmim i parë para dy javësh dukej sikur ishte lexuar para dy javësh.
  lexuar_me       TEXT,
  UNIQUE(biznesi_id, dega_id, kodi_te_dyqani, emri_te_dyqani)
);
CREATE INDEX IF NOT EXISTS idx_of_prod   ON oferta(produkti_id);
CREATE INDEX IF NOT EXISTS idx_of_biznes ON oferta(biznesi_id);
CREATE INDEX IF NOT EXISTS idx_of_dega   ON oferta(dega_id);
CREATE INDEX IF NOT EXISTS idx_of_cmim   ON oferta(produkti_id, cmimi) WHERE aktive = 1;

-- ---------- 6. HISTORIA E ÇMIMIT ----------
-- Një rresht vetëm kur çmimi ndryshon vërtet.
CREATE TABLE IF NOT EXISTS historia_cmimit (
  id         INTEGER PRIMARY KEY,
  oferta_id  INTEGER NOT NULL REFERENCES oferta(id) ON DELETE CASCADE,
  cmimi      INTEGER NOT NULL,
  stoku      TEXT,
  data       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_hist ON historia_cmimit(oferta_id, data);

-- ---------- 7. MBLEDHJA E TË DHËNAVE ----------
CREATE TABLE IF NOT EXISTS importi (
  id          INTEGER PRIMARY KEY,
  biznesi_id  INTEGER REFERENCES biznesi(id) ON DELETE SET NULL,
  burimi      TEXT NOT NULL,                  -- vezhgues | csv | excel | xml | api | dore
  gjendja     TEXT NOT NULL DEFAULT 'ne_pritje', -- ne_pritje | ne_punе | perfunduar | deshtoi
  rreshta     INTEGER DEFAULT 0,
  te_rinj     INTEGER DEFAULT 0,
  te_ndryshuar INTEGER DEFAULT 0,
  gabime      INTEGER DEFAULT 0,
  mesazhi     TEXT,
  nisur       TEXT NOT NULL DEFAULT (datetime('now')),
  mbaruar     TEXT
);
CREATE INDEX IF NOT EXISTS idx_import ON importi(biznesi_id, nisur);

-- ---------- 8. PËRDORUESIT ----------
CREATE TABLE IF NOT EXISTS perdoruesi (
  id          INTEGER PRIMARY KEY,
  email       TEXT NOT NULL UNIQUE,
  fjalekalimi TEXT NOT NULL,                  -- hash
  emri        TEXT,
  roli        TEXT NOT NULL DEFAULT 'klient', -- klient | biznes | admin
  biznesi_id  INTEGER REFERENCES biznesi(id) ON DELETE SET NULL,
  krijuar     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS lajmerimi (
  id          INTEGER PRIMARY KEY,
  perdoruesi_id INTEGER NOT NULL REFERENCES perdoruesi(id) ON DELETE CASCADE,
  produkti_id INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  cmimi_synuar INTEGER NOT NULL,
  aktiv       INTEGER NOT NULL DEFAULT 1,
  krijuar     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS raportimi (
  id          INTEGER PRIMARY KEY,
  oferta_id   INTEGER NOT NULL REFERENCES oferta(id) ON DELETE CASCADE,
  arsyeja     TEXT NOT NULL,
  shenim      TEXT,
  gjendja     TEXT NOT NULL DEFAULT 'i_ri',
  krijuar     TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ---------- 9. KËRKIMI ----------
-- Pa 'content' të zbrazët: një tabelë FTS5 "contentless" NUK pranon DELETE,
-- dhe rifreskimi i treguesit ndalej me "cannot DELETE from contentless fts5".
-- Me tabelë të rregullt teksti ruhet dy herë, po fshirja dhe përditësimi punojnë.
CREATE VIRTUAL TABLE IF NOT EXISTS kerkimi USING fts5(
  emri, marka, modeli, kodet, kategoria,
  tokenize='unicode61 remove_diacritics 2'
);

-- Përmbledhje e parallogaritur: kryefaqja dhe filtrat lexonin 15 skanime të
-- plota të tabelës së ofertave për çdo hapje — rreth një milion rreshta.
-- Kufiri falas i D1-së është 5 milionë lexime në ditë, pra dhjetë hapje.
-- Tani ato numra shkruhen një herë te ngarkimi dhe lexohen si pak rreshta.
CREATE TABLE IF NOT EXISTS permbledhje (
  id      INTEGER PRIMARY KEY,
  celesi  TEXT NOT NULL UNIQUE,
  vlera   TEXT NOT NULL
);

-- Çmimi më i ulët dhe numri i dyqaneve, të shkruar te vetë produkti.
-- Pa to, çdo faqe listimi grupon gjithë tabelën e ofertave: rreth 120 mijë
-- rreshta të lexuar për një faqe me 24 produkte, dhe 40 hapje e mbushin kuotën
-- ditore prej 5 milionësh. Me to, listimi lexon vetëm produktet, me indeks.
CREATE INDEX IF NOT EXISTS idx_prod_cmim ON produkti(cmimi_min);
CREATE INDEX IF NOT EXISTS idx_prod_kat_cmim ON produkti(kategoria_id, cmimi_min);
CREATE INDEX IF NOT EXISTS idx_prod_marka_cmim ON produkti(marka_id, cmimi_min);

-- ===== Rrjetet sociale =====
-- Postimet e dyqaneve në FB/Instagram/TikTok rrinë në KËTË bazë, si tabela të
-- lidhura me biznesin — jo në një bazë të dytë. Një bazë e dytë do të thoshte
-- dy vende për të njëjtin dyqan, dhe çdo pyetje e bashkuar me dorë.

CREATE TABLE IF NOT EXISTS profili (
  id          INTEGER PRIMARY KEY,
  biznesi_id  INTEGER REFERENCES biznesi(id) ON DELETE CASCADE,
  rrjeti      TEXT NOT NULL,        -- facebook | instagram | tiktok | youtube
  emri        TEXT NOT NULL,        -- @emri ose ID-ja e faqes
  adresa      TEXT,
  ndjekes     INTEGER,
  i_verifikuar INTEGER DEFAULT 0,   -- dyqani e ka lidhur vetë profilin
  pare_me     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(rrjeti, emri)
);

CREATE TABLE IF NOT EXISTS postimi (
  id          INTEGER PRIMARY KEY,
  profili_id  INTEGER NOT NULL REFERENCES profili(id) ON DELETE CASCADE,
  kodi        TEXT NOT NULL,        -- ID-ja e postimit te rrjeti
  lloji       TEXT,                 -- postim | story | reel | video
  teksti      TEXT,
  foto        TEXT,
  adresa      TEXT,
  botuar_me   TEXT,
  pelqime     INTEGER,
  komente     INTEGER,
  -- çmimi mund të vijë nga teksti, nga fotoja, ose nga komentet
  cmimi       INTEGER,
  nga_ku      TEXT,                 -- tekst | foto | koment
  siguria     REAL,                 -- sa i besueshëm është leximi, 0–1
  produkti_id INTEGER REFERENCES produkti(id) ON DELETE SET NULL,
  pare_me     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(profili_id, kodi)
);

-- Kur e njëjta foto del te disa profile: kush e sjell dhe kush e rishet
CREATE TABLE IF NOT EXISTS gjurma_fotos (
  id          INTEGER PRIMARY KEY,
  gjurma      TEXT NOT NULL,        -- shenja e figurës
  postimi_id  INTEGER NOT NULL REFERENCES postimi(id) ON DELETE CASCADE,
  UNIQUE(gjurma, postimi_id)
);

CREATE INDEX IF NOT EXISTS idx_post_profil ON postimi(profili_id, botuar_me);
CREATE INDEX IF NOT EXISTS idx_post_produkt ON postimi(produkti_id);
CREATE INDEX IF NOT EXISTS idx_gjurma ON gjurma_fotos(gjurma);
CREATE INDEX IF NOT EXISTS idx_profil_biznes ON profili(biznesi_id);

-- ===== Identiteti Kanonik =========================================
-- Një "identitet" është produkti i vërtetë, ai që klienti kërkon: HP CE505A,
-- jo gjashtë emrat me të cilët e shkruajnë gjashtë dyqane. Produktet dhe
-- ofertat NUK preken — identiteti është një shtresë sipër tyre, dhe lidhja
-- mban me ç'metodë u vendos dhe sa e sigurt është.
CREATE TABLE IF NOT EXISTS identiteti (
  id           INTEGER PRIMARY KEY,
  celesi       TEXT NOT NULL UNIQUE,  -- barkod, markë+kod, ose shenjë e llogaritur
  emri         TEXT NOT NULL,         -- emri përfaqësues (më i plotë i grupit)
  marka_id     INTEGER REFERENCES marka(id) ON DELETE SET NULL,
  kategoria_id INTEGER REFERENCES kategoria(id) ON DELETE SET NULL,
  barkodi      TEXT,
  modeli       TEXT,
  familja      TEXT,                  -- i njëjti model me ngjyra/variante të tjera
  varianti     TEXT,                  -- ngjyra ose varianti i këtij identiteti
  specifika    TEXT,                  -- JSON: ram, disk, ekran, faqe…
  produkte     INTEGER NOT NULL DEFAULT 0,
  -- Numrat që e bëjnë faqen krahasues, jo katalog: sa dyqane e shesin vërtet
  -- këtë produkt, dhe sa kursen mes më të lirit e më të shtrenjtit. Llogariten
  -- një herë te mbushja, që faqja të mos i nxjerrë me pyetje të rënda.
  dyqane       INTEGER NOT NULL DEFAULT 0,
  cmimi_min    INTEGER,
  cmimi_max    INTEGER,
  kursimi      INTEGER NOT NULL DEFAULT 0,
  slug         TEXT,
  foto         TEXT,
  krijuar      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Një produkt i përket një identiteti të vetëm. Hiqet lidhja, jo produkti.
CREATE TABLE IF NOT EXISTS lidhja_identitetit (
  id            INTEGER PRIMARY KEY,
  identiteti_id INTEGER NOT NULL REFERENCES identiteti(id) ON DELETE CASCADE,
  produkti_id   INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  metoda        TEXT NOT NULL,        -- barkod | marka+kod | marka+specifika | fuzzy | ai | dore
  siguria       REAL NOT NULL,        -- 0–1
  gjendja       TEXT NOT NULL DEFAULT 'aktive',  -- aktive | per_rishikim | refuzuar
  krijuar       TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(produkti_id)
);

-- Radha e rishikimit: çiftet ku makina nuk është e sigurt. Asgjë nuk bashkohet
-- prej këtej pa një vendim.
CREATE TABLE IF NOT EXISTS rishikimi (
  id          INTEGER PRIMARY KEY,
  produkti_a  INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  produkti_b  INTEGER NOT NULL REFERENCES produkti(id) ON DELETE CASCADE,
  ngjashmeria REAL NOT NULL,
  arsyeja     TEXT NOT NULL,          -- fuzzy | roja_cmimit | ai
  shenim      TEXT,
  vendimi     TEXT,                   -- NULL = pa vendim | i_njejti | ndryshe
  vendosur_me TEXT,
  UNIQUE(produkti_a, produkti_b)
);

CREATE INDEX IF NOT EXISTS idx_lidhja_identitet ON lidhja_identitetit(identiteti_id);
CREATE INDEX IF NOT EXISTS idx_identitet_marka ON identiteti(marka_id);
CREATE INDEX IF NOT EXISTS idx_identitet_familja ON identiteti(familja);
CREATE INDEX IF NOT EXISTS idx_identitet_krahaso ON identiteti(dyqane, kursimi);
CREATE INDEX IF NOT EXISTS idx_rishikim_pa_vendim ON rishikimi(vendimi, ngjashmeria);
