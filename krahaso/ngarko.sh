#!/usr/bin/env bash
# ============================================================
#  KRAHASO.AL — ngarkimi në Cloudflare nga Termux
#  Përdorimi:  bash ngarko.sh
#  Mund ta ndërpresësh dhe ta nisësh prapë — vazhdon aty ku mbeti.
# ============================================================
set -u
BAZA="krahaso"
KETU="$(cd "$(dirname "$0")" && pwd)"
COPAT="$KETU/d1"
GJENDJA="$KETU/.ngarkuar"
TOML="$KETU/worker/wrangler.toml"

# wrangler-i: ai i Termux-it punon me NODE_OPTIONS, prandaj e lëmë të vendoset nga jashtë
W="${WRANGLER:-wrangler}"

thuaj() { printf '\n\033[1;36m%s\033[0m\n' "$*"; }

thuaj "1) Baza e të dhënave"
if ! $W d1 list 2>/dev/null | grep -q "\b$BAZA\b"; then
  $W d1 create "$BAZA" || { echo "S'u krijua baza"; exit 1; }
fi
ID="$($W d1 list --json 2>/dev/null | tr -d ' \n' | grep -o "\"name\":\"$BAZA\",\"[^}]*\"uuid\":\"[0-9a-f-]*\"" | grep -o '[0-9a-f]\{8\}-[0-9a-f-]*' | head -1)"
if [ -z "${ID:-}" ]; then
  ID="$($W d1 info "$BAZA" --json 2>/dev/null | grep -o '[0-9a-f]\{8\}-[0-9a-f]\{4\}-[0-9a-f]\{4\}-[0-9a-f]\{4\}-[0-9a-f]\{12\}' | head -1)"
fi
if [ -z "${ID:-}" ]; then
  echo "S'e gjeta ID-në e bazës. Hape: $W d1 list"; exit 1
fi
echo "   ID: $ID"
if grep -q "VENDOS_ID_E_BAZES" "$TOML"; then
  sed -i "s/VENDOS_ID_E_BAZES/$ID/" "$TOML"
  echo "   u vendos te wrangler.toml"
fi

thuaj "2) Të dhënat (çdo copë vetëm një herë)"
touch "$GJENDJA"
TOTALI=$(ls "$COPAT"/*.sql 2>/dev/null | wc -l)
I=0
for f in $(ls "$COPAT"/*.sql | sort); do
  I=$((I+1)); emri="$(basename "$f")"
  if grep -qxF "$emri" "$GJENDJA"; then
    echo "   [$I/$TOTALI] $emri — u ngarkua më parë"
    continue
  fi
  echo "   [$I/$TOTALI] $emri …"
  if $W d1 execute "$BAZA" --remote --yes --file="$f"; then
    echo "$emri" >> "$GJENDJA"
  else
    echo
    echo "   Ndaloi te $emri."
    echo "   Nëse thotë që kalove kufirin e ditës, prite nesër dhe nis prapë: bash ngarko.sh"
    exit 1
  fi
done

thuaj "3) Worker-i"
cd "$KETU/worker" && $W deploy

thuaj "Gati. Hape adresën që tregoi wrangler-i."
