# Radari i renditjes — teknoservis.al

Çdo mëngjes në 07:40 dërgon në Telegram se ku del faqja në Google: fjalët,
pozicionin, sa u ngrit ose u ul nga java e kaluar, fjalët e reja, dhe ato ku
del por askush nuk klikon.

Nuk gërvisht Google. Merr të dhënat nga **Search Console API** — zyrtare dhe falas.

---

## Çfarë duhet bërë një herë

### 1. Krijo llogarinë e shërbimit (5 minuta)

1. Hap **console.cloud.google.com** → krijo një projekt, emërtoje `radari`
2. **APIs & Services → Library** → kërko **Google Search Console API** → **Enable**
3. **APIs & Services → Credentials → Create credentials → Service account**
   - Emri: `radari`
   - Shtyp **Done**
4. Shtyp mbi llogarinë e krijuar → skeda **Keys** → **Add key → Create new key → JSON**
5. Shkarkohet një skedar `.json`. Hape me Notepad dhe **kopjo gjithë përmbajtjen**.
6. Kopjo gjithashtu adresën e llogarisë, që duket si
   `radari@projekti-xyz.iam.gserviceaccount.com`

### 2. Jepi leje te Search Console (1 minutë)

Hap **Search Console** → zgjidh `teknoservis.al` → **Settings → Users and permissions**
→ **Add user** → ngjit adresën `...iam.gserviceaccount.com` → leja **Full** → **Add**

### 3. Vendos çelësat te GitHub

Te repo-ja → **Settings → Secrets and variables → Actions → New repository secret**:

| Emri | Vlera |
|---|---|
| `GCP_SA_JSON` | gjithë përmbajtja e skedarit JSON |

(`TG_TOKEN` dhe `TG_CHAT` i ke vendosur tashmë për tenderat — përdoren të njëjtët.)

Opsionale, te skeda **Variables** (nëse s'e vendos, përdoret https://teknoservis.al/):

| Emri | Vlera |
|---|---|
| `GSC_SITE` | `https://teknoservis.al/` |

### 4. Provoje

**Actions → Radari i renditjes → Run workflow.** Mesazhi duhet të vijë brenda një minute.

---

## Shënime

- Search Console i jep të dhënat me rreth 2 ditë vonesë — kjo është normale.
- Nëse faqja sapo është verifikuar, të dhënat fillojnë pas 2–3 ditësh.
- `gjendja.json` ruan pozicionet e javës së kaluar, që të dalin shigjetat ↑ ↓.
