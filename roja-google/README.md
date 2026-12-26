# Roja e Google Biznesit — P&M Servis

Program Google Apps Script që punon në serverat e Google (PC-ja rri fikur).

- `Kodi.gs` — kodi
- `appsscript.json` — lejet që i duhen

**Çfarë bën**
1. Çdo 15 minuta lexon njoftimet e Google Biznesit te posta e ilirjan.beqo@gmail.com
   (dërguesi `businessprofile-noreply@google.com`) dhe njofton për vlerësim të ri,
   ndryshim te profili ose rrezik pezullimi — me përgjigje gati.
2. Raportin mujor të Google ia nxjerr numrat dhe i krahason me muajin para.
3. Çdo të hënë në 8:00 nxjerr raportin nga Search Console për teknoservis.al.

**Ku rri**: script.google.com, projekti "Roja e Google Biznesit — P&M Servis",
në llogarinë ilirjan.beqo@gmail.com.

**Telegram**: te Project Settings → Script Properties shto `TELEGRAM_TOKEN` dhe
`TELEGRAM_CHAT`. Pa to, njoftimet shkojnë me email te printertechn@gmail.com.
