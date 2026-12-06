# Architecture

```text
MuMu Player (Clash Royale)
        │  ADB: screen frames + touch
        ▼
local console  127.0.0.1:8851
  ├─ reads arena state, hand, elixir, entities
  ├─ builds candidate rows (card ✕ tile)
  ├─ asks the policy for a score for every legal row
  └─ sends the chosen tap back through ADB
        │
        ├── SFNet policy (CPU, 4 threads, pre-warmed)
        │
        └── sidecar: telemetry  ──►  lines / frames / battles / report.md
                                      ▲
optional official CR API ─────────────┘  opponent deck intel + meta scans
```

## Components

### Emulator bridge
The bot never touches a physical phone and never uses cloud gaming. ADB is the only channel:
screenshots in, touch events out. This keeps latency predictable and makes the bot portable across
machines with the same emulator.

### Local console
A small HTTP service on `127.0.0.1:8851`:

- decodes the arena into a state snapshot (tick, towers, hand, next card, elixir, entities);
- builds one row per legal `(card, tile)` pair;
- asks the policy to score the rows;
- taps the best one;
- keeps the battle log, health, autoplay state and score.

The console is also the integration point for tools: telemetry and eval scripts only read its API.

### Policy
SFNet is a set-based scorer: every candidate row is a token group (global state, towers, hand, next,
deck, entities, objects) and the model returns a score per row plus auxiliary heads. The runtime picks
the best legal row.

**Observation mode matters.** The deployed model was trained with `partial_obs`: it sees only cards
that have already been revealed. A full opponent deck from the API is *not* injected at inference,
because that input would be out of distribution and could make play worse. A `full_obs` variant would
have to be trained with `DECK_OPP` from the start.

### Runtime tuning
Two changes are baked into the shipped build:

1. **Four inference threads**, capped to `min(4, CPU count)`.
2. **Pre-warmed worker**: three dummy decisions at startup.

Measured effect (same policy):

| Metric | Stock | Tuned |
|---|---:|---:|
| First decision after idle | 224 ms | 2 ms |
| Missed turns in the A/B run | 34 | 15 |
| Median inference | 37 ms | 32 ms |

### Telemetry sidecar
`tools/telemetry.py` polls `/api/report_log` (and `/state` when available), deduplicates the rolling
log window and joins finished battles with opponent decks. It produces per-archetype win rates and
timing distributions. It is strictly read-only.

### Official API usage
The Clash Royale API provides battle logs, decks and leaderboards. It does **not** provide placement
coordinates or replays. The project therefore uses it for:

- **opponent intel** — the opponent's equipped deck in the battle log (optional token);
- **meta scans** — what top Path of Legends players use and how often they win.

Neither path feeds the live policy.

## Data flow of one decision

1. ADB frame arrives, console parses entities and the current hand.
2. Legal rows are generated from the hand and playable tiles.
3. The policy scores rows; the top row is chosen.
4. The tap is issued; the console logs planned tile, actual tile, tick and latency.
5. Telemetry later parses those lines into metrics.

## Where the limits are

- Frame capture and tap delivery add a few ticks of latency (`tap → issued` median 5 ticks).
- Inference is not the bottleneck (32 ms of a ~250 ms decision budget), so INT8 quantisation is not
  enabled: it would add risk for no real gain.
- Placement learning requires replay data with coordinates, which the official API does not have.
