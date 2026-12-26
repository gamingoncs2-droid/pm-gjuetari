#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Nxjerr skedarët e ndjeshëm nga GitHub Secrets në disk, pak para se t'i duhen.

Pse: depoja është publike, që Actions të mbetet falas. Kostot, marzhet dhe
profili i firmës nuk rrinë dot në një depo publike — një konkurrent i lexon.
Prandaj rrinë te Secrets (të koduara, s'i lexon dot askush pas vendosjes) dhe
shkruhen në disk vetëm brenda makinës së GitHub-it, për sekondat që zgjat puna.

Nëse një sekret mungon, skedari lihet siç është — kështu puna lokale vazhdon
me skedarët e tu pa pasur nevojë për asgjë.
"""
import os
import sys

# sekreti -> ku shkruhet
HARTA = {
    "PROFILI_JSON": "profili.json",
    "COSTS_JSON": os.path.join("config", "config_costs.json"),
    "COSTS_LEDGER": os.path.join("config", "costs_ledger.csv"),
    "THRESHOLDS_JSON": os.path.join("config", "thresholds.json"),
}

RRENJA = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    shkruar, munguar = [], []
    for sekreti, shtegu in HARTA.items():
        permbajtja = os.environ.get(sekreti, "")
        if not permbajtja.strip():
            munguar.append(sekreti)
            continue
        plot = os.path.join(RRENJA, shtegu)
        os.makedirs(os.path.dirname(plot), exist_ok=True)
        with open(plot, "w", encoding="utf-8") as f:
            f.write(permbajtja)
        shkruar.append(f"{shtegu} ({len(permbajtja)} shkronja)")

    for rresht in shkruar:
        print(f"  u shkrua: {rresht}")
    for sekreti in munguar:
        shtegu = os.path.join(RRENJA, HARTA[sekreti])
        gjendja = "ekziston në disk" if os.path.exists(shtegu) else "MUNGON"
        print(f"  pa sekretin {sekreti}: {HARTA[sekreti]} — {gjendja}")

    # S'është gabim nëse mungon: puna lokale vazhdon me skedarët e tu.
    return 0


if __name__ == "__main__":
    sys.exit(main())
