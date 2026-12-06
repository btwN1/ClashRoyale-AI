# Verified results

Everything here comes from real ladder logs produced by the local bot and parsed by
`tools/telemetry.py` / `tools/eval_watch.py`. Raw captures are summarised in the tables; small
samples are labelled as such.

## Runs

| Run | Date | Battles | W-L-D | Win rate | What changed |
|---|---|---:|---|---:|---|
| Baseline | 2026-12-05 | 3 | 2-1-0 | 67% | stock runtime |
| A/B: 4 threads + warm worker | 2026-12-05 | 3 | 3-0-0 | 100% | runtime only |
| Shipped build | 2026-12-05 | 2 | 2-0-0 | 100% | first exe check |
| Shipped build (repeat) | 2026-12-06 | 2 | 2-0-0 | 100% | autostart + intel patch |
| Opponent intel on | 2026-12-06 | 2 | 2-0-0 | 100% | API token present |
| **15-battle session** | 2026-12-06 | **15** | **10-4-1** | **67%** | live ladder |

The first rows are smoke tests. The 15-battle session is the only one worth reading as a result, and
even it is too small for a win-rate claim.

## 15-battle session by opponent archetype

| Archetype | Battles | W | L | D | Win rate |
|---|---:|---:|---:|---:|---:|
| Bait / swarm | 6 | 3 | 3 | 0 | 50% |
| Control | 4 | 3 | 0 | 1 | 75% |
| Cycle | 2 | 1 | 1 | 0 | 50% |
| Bridge spam | 1 | 1 | 0 | 0 | 100% |
| Unknown (no intel) | 2 | 2 | 0 | 0 | 100% |

- Every loss was **0-1** at full time: close games, no blowouts.
- The three bait losses shared a pattern: splash damage (Witch / Wizard) plus a swarm
  (Skeleton Army, Barbarians, Goblin Barrel).
- One draw ended 0-0 after overtime and was decided on tower health.

## Timing and precision

All numbers are medians over every recorded play in that run.

| Metric | Baseline | A/B tuned | 15-battle run |
|---|---:|---:|---:|
| Inference per decision | 37 ms | 35 ms | **32 ms** |
| p90 inference | 47 ms | 42 ms | 43 ms |
| Frame age | 14 ms | 13 ms | 12 ms |
| Late play (ticks) | 3 | 3 | 3 |
| p90 late play | 7 | 4 | 5 |
| Placement error (tiles) | 0.0 | 0.0 | **0.0** |
| Tap → issued (ticks) | 5 | 5 | 5 |
| Missed turns, total | 34 | **15** | — |
| Cold decision | 224 ms | **2 ms** (worst 95 ms) | — |

Runtime tuning changed *speed*, not the policy. The cold-decision spike and the missed-turn count are
the two clear, repeatable wins.

## Raw capture folders

| Folder | Contents |
|---|---|
| `eval/baseline_2026-12-05` | stock runtime, 3 battles |
| `eval/threads4_warm_2026-12-05` | 4 threads + warm worker, 3 battles |
| `eval/exe_ship_2026-12-05` | first shipped build, 2 battles |
| `telemetry/exe_20261206` | shipped build repeat, 2 battles |
| `telemetry/intel_20261206` | API intel enabled, 2 battles |
| `telemetry/run20` | 15-battle session (stopped early) |

Each folder has `metrics.json` or `telemetry.json`, the raw `lines.jsonl`, and a report.

## What is proven, what is not

**Proven (repeatable):**
- placement error stays at 0.0 tiles — the tap lands on the requested tile;
- inference stays around 32 ms, well inside the decision budget;
- the warm worker removes the 200+ ms cold decision;
- the 4-thread runtime cuts missed turns in the A/B run.

**Not proven:**
- that the tuned runtime wins more battles than stock;
- that the bot beats the ladder average;
- that any specific archetype is a stable weakness.

Those need 50+ battles per bucket. The honest next step is data collection, not a victory lap.

## Reproduce

```powershell
python tools/eval_watch.py --out eval/run --seconds 1200 --games 5
python tools/compare_eval.py eval/baseline eval/run
python tools/telemetry.py --out telemetry/run --games 10
```
