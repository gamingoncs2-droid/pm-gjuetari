# Ngarkimi nga Termux

Në telefon, te dosja e projektit:

```sh
git pull
cd krahaso
bash ngarko.sh
```

Nëse wrangler-i yt kërkon `NODE_OPTIONS`, nise kështu:

```sh
WRANGLER="wrangler" NODE_OPTIONS="--require $HOME/fake.js" bash ngarko.sh
```

## Çfarë bën skripti

1. Krijon bazën `krahaso` në Cloudflare D1 (ose e gjen nëse ekziston) dhe e vendos
   vetë ID-në te `worker/wrangler.toml` — nuk ke ç'të shkruash me dorë.
2. Ngarkon 34 copat e të dhënave, një nga një. Çdo copë e ngarkuar shënohet te
   `.ngarkuar`, prandaj mund ta ndërpresësh kur të duash dhe ta nisësh prapë —
   vazhdon aty ku mbeti, pa i përsëritur.
3. Ngarkon Worker-in.

## Sa të dhëna janë

98.720 rreshta: 46.512 produkte, 51.681 çmime, 30 biznese me degët e tyre.
Rreth 37 MB SQL.

Kufiri falas i D1-it është rreth **100 mijë shkrime në ditë**. Kjo ngarkesë rri
pak nën të, prandaj duhet të hyjë në një ditë të vetme. Nëse Cloudflare thotë se
e kalove, prite nesër dhe nis prapë të njëjtin komandë.

Historia e çmimeve nuk ngarkohet tani — ajo nis të mbushet vetë nga leximi i
radhës i dyqaneve.
