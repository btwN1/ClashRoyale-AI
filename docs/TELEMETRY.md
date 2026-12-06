# Telemetry

`tools/telemetry.py` turns the bot's battle log into evidence: win rate by opponent archetype,
timing, placement error and missed turns.

## Running

```powershell
# record until 10 battles or 2 hours
python tools/telemetry.py --out telemetry/run --games 10 --seconds 7200

# re-analyse an existing folder (no bot access needed)
python tools/telemetry.py --report telemetry/run
```

Key options:

| Option | Meaning |
|---|---|
| `--out DIR` | output folder |
| `--games N` | stop after N finished battles |
| `--seconds T` | hard stop after T seconds |
| `--base URL` | console base URL (default `http://127.0.0.1:8851`) |
| `--report DIR` | recompute aggregates from recorded files |

## What is recorded

| File | Contents |
|---|---|
| `lines.jsonl` | unique console lines with timestamps |
| `frames.jsonl` | state snapshots, one per observed tick (if `/state` is available) |
| `battles.jsonl` | one row per finished battle |
| `telemetry.json` | aggregates and distributions |
| `report.md` | readable summary |

The console returns a rolling log window, so the recorder keeps a counter per line and only appends
lines it has not seen (by count and text). This avoids duplicates without dropping repeated events.

## Parsed patterns

| Pattern | Example |
|---|---|
| battle result | `battle over at t=180.5s: YOU WON - 1-0 on crowns at full time. 25 plays` |
| late play | `late play: landed 3 tick(s) after its target` |
| placement | `placement ...: asked native (x, y), game got (x, y), off 0.0 tiles` |
| latency | `latency ...: frame age 13 ms ... inference 32 ms ... tap -> issued 5 ticks` |
| opponent deck | `opponent #TAG Name (2690 trophies), equipped deck per API: ...` |
| missed turn | `missed 2 decision turn(s)` |
| play | `t= 42.0s hog-rider row 5 col 12` |

## Metrics

| Metric | Definition | Why it matters |
|---|---|---|
| `win_rate` | wins / battles | outcome, but sample-sensitive |
| `plays_per_battle` | card placements per battle | activity / idle detection |
| `late_ticks` | ticks between target and actual play | timing quality |
| `placement_tiles` | distance between asked and actual tile | input accuracy |
| `inference_ms` | policy time per decision | headroom |
| `frame_age_ms` | age of the frame when deciding | capture latency |
| `tap_to_issued_ticks` | tap → server tick | end-to-end delay |
| `missed_turns` | decision turns without a play | stall detection |

## Archetypes

Decks are bucketed by their main win condition:

| Bucket | Cards that trigger it |
|---|---|
| siege | X-Bow, Mortar |
| bait | Goblin Barrel, Goblin Gang, Skeleton Army, Princess, Goblin Drill |
| bridge spam | Battle Ram, Ram Rider, Bandit, Royal Ghost, Wall Breakers |
| cycle | Hog Rider, Miner, Skeletons, Ice Spirit, Goblin Curse |
| beatdown | Golem, Lava Hound, Electro Giant, Goblin Giant, Elixir Golem |
| air | Balloon, Lava Hound, Phoenix |
| control | Graveyard, Royal Giant, Mega Knight, P.E.K.K.A, Goblin Cage |

Heavy win conditions are checked before support cards, so a P.E.K.K.A + Goblin Barrel deck is
classified as **control**, not bait. The label is a grouping heuristic, not a claim about the
opponent's exact plan.

## Privacy

Opponent tags come from the official API. The sample in this repository is anonymised
(`#OPP01`, `#OPP02`, ...). If you publish a report, strip tags and names first.

## Limits

- In `PLAY_ONLY` the build may not expose `/state`, so `frames.jsonl` can be empty.
- Win rate is only meaningful with enough battles per bucket. Below ~20 battles per archetype treat
  the number as a hint.
- Archetype buckets are coarse; off-meta decks land in `other` or `unknown`.
