# Roadmap and status

Last updated: 2026-12-06.

## Done

- [x] Local autoplay loop: Start consoles → Play → the bot plays battle after battle.
- [x] Runtime tuning: 4 inference threads + pre-warmed worker.
      Cold decision 224 ms → 2 ms; missed turns 34 → 15 in the A/B run.
- [x] Opponent-deck intel through the official API (optional token).
- [x] Battle telemetry: results, plays, timing, placement error, archetype report.
- [x] Top-ladder meta scanner (50 players, 1107 battles on 2026-12-06).
- [x] 15-battle ladder session recorded and analysed (10W-4L-1D).
- [x] Cleaned the app window: vendor contact lines, Help, Account and Notifications tabs removed.
- [x] English and Russian README, setup, architecture, telemetry, results and meta docs.

## Next

- [ ] 50+ battles per archetype to turn the bait/beatdown hints into statistics.
- [ ] One-command HTML dashboard over `telemetry.json`.
- [ ] Convert recorded frames into training rows — requires a richer state export than `PLAY_ONLY`
      provides today.
- [ ] Optional `full_obs` policy variant trained with `DECK_OPP`, instead of injecting a full deck
      at inference (which would be out of distribution).
- [ ] Package the tools as a single `pip install -e .` CLI.

## Blocked / not possible with public data

- **Placement learning from replays.** No public dataset provides coordinates for high-level
  replays. The official API has decks and results only. Anything promising placement learning from
  the API alone is not describing reality.
- **Win-rate claim vs stock policy.** Needs hundreds of controlled battles, not 15.
- **Reproducing the vendor's paid model.** Out of scope by design; this repository documents the
  local free build and the analytics around it.

## Non-goals

- Redistributing the game, paid model weights, activation keys or third-party source.
- Cloud inference or account sharing.
- Any automation of payments, accounts or the API beyond read-only public data.

## How progress is measured

Every item above is checked against recorded logs in `samples/` or `docs/RESULTS.md`. If a number
is not in a log, it does not go in the README.
