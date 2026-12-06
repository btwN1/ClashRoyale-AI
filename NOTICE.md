# NOTICE

## What this repository contains

- Original tooling written for this project: battle telemetry, eval comparison, top-ladder meta
  scanner.
- Documentation: setup, architecture, telemetry format, verified results, meta analysis, roadmap,
  FAQ, in English and Russian.
- Sanitised sample data: a 15-battle telemetry report and a top-ladder meta scan, with opponent tags
  removed.

All original code and text here is released under the MIT License (see `LICENSE`).

## What this repository does **not** contain

- **No game.** Clash Royale is not included, and no game assets are redistributed.
- **No paid Clash AI product.** The vendor's paid model weights, loaders, activation system and
  source are not part of this repository.
- **No Windows executable.** The local build is distributed separately by the project author. The
  binary is not hosted here.
- **No leaked or third-party source code.** No vendor packages, cracked patches, archives or
  decompiled files.
- **No keys or tokens.** API tokens, activation keys and personal paths are excluded; see
  `.gitignore`.

## Trademarks

**Clash Royale** and **Supercell** are trademarks of Supercell Oy. This project is not affiliated
with, endorsed by, or sponsored by Supercell. All card names, game terms and related marks belong to
their respective owners and are used here only for descriptive, informational purposes.

## Third-party services

- **Clash Royale API** (<https://developer.clashroyale.com>) — public decks, battle logs and
  leaderboards. Subject to Supercell's API terms.
- **RoyaleAPI proxy** (`proxy.royaleapi.dev`) — the HTTP proxy used for API requests. Subject to its
  own terms.
- **MuMu Player** — the Android emulator used to run the game on Windows. Subject to its own terms.

## Data and privacy

Published samples are anonymised: opponent tags are replaced with `#OPP01`, `#OPP02`, ... and no
player names are stored. Raw captures in `samples/` contain aggregated statistics only.

## Risk

Automating battles may violate Supercell's Terms of Service and can lead to an account ban. The
software and data are provided **as is**, without warranty of any kind. You use them at your own
risk. See `LICENSE` for the full disclaimer.
