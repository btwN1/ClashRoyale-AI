# Top-ladder meta

`tools/meta_scan.py` answers a simple question with public data: **what are the strongest players
actually playing, and how often do they win with it?**

It walks the global Path of Legends leaderboard through the official Clash Royale API, reads each
player's battle log and counts:

- archetypes those players use and their win rate;
- archetypes they **face** and their win rate against each;
- card usage across decks;
- the most repeated 8-card decks.

## Running a scan

```powershell
python tools/meta_scan.py --players 50 --out meta/2026-12-06
```

The token is read from `%LOCALAPPDATA%\Clash AI\build\cr_api_token.txt` unless `--token-file` is
passed. The token must be whitelisted for the IP that makes the requests — the app uses the
RoyaleAPI proxy at **45.79.218.79**.

Re-render the Markdown from an existing JSON without any network calls:

```powershell
python tools/meta_scan.py --from-json meta/2026-12-06/meta.json --out meta/2026-12-06
```

## Scan of 2026-12-06

50 players, **1107 ranked battles**. Full output: [../samples/meta/meta.md](../samples/meta/meta.md),
raw aggregates in [../samples/meta/meta.json](../samples/meta/meta.json).

### What the top plays

| Archetype | Battles | Win rate |
|---|---:|---:|
| Bait | 383 | 64% |
| Beatdown | 216 | 68% |
| Cycle | 207 | 65% |
| Other | 160 | 69% |
| Siege | 57 | 70% |
| Bridge spam | 45 | 69% |
| Control | 39 | 72% |

### How the top fares against each archetype

| Opponent archetype | Battles | Top-player win rate |
|---|---:|---:|
| Bait | 327 | 70% |
| Cycle | 206 | 67% |
| **Beatdown** | 173 | **60%** |
| Control | 137 | 77% |
| Bridge spam | 115 | 65% |
| **Other / off-meta** | 86 | **52%** |
| Siege | 61 | 67% |

### Top cards

| Card | Share of decks | Win rate |
|---|---:|---:|
| Knight | 40% | 67% |
| Cannon | 35% | 66% |
| Skeletons | 34% | 66% |
| Arrows | 27% | 67% |
| Princess | 22% | 65% |
| Goblin Barrel | 21% | 64% |
| Ice Spirit | 21% | 63% |
| The Log | 21% | 67% |

## How to read it

- **This is opponent-side statistics, not a training set.** The API returns decks and results, not
  placements. Nothing here can teach the bot *where* to put a card.
- The sample is one day of one leaderboard slice. Archetype labels are heuristics; "other" mixes
  off-meta decks and decks whose win condition the classifier does not recognise.
- A 60% win rate over 173 battles is a signal, not a law. Use it to decide which matchups deserve
  more of your own telemetry, not as a promise.
- Our own 15-battle session showed the same weak spot the top players show: the hardest games are
  against beatdown and unusual decks. That consistency is the useful part.

## Why it matters for this project

The meta scan sets the context for the bot's own results. If the top of the ladder wins only ~60%
against beatdown, then a 50% row against bait in a 15-battle sample is not automatically a bug — it
may simply be small-sample noise around a hard matchup.

## Privacy

The scanner only reads public leaderboard and battle-log data. The published sample contains no
player tags or names: deck counts and win rates are aggregated, and any tag in a raw capture is
replaced with `#OPP01`, `#OPP02`, ... before publishing.

## Rate limits

The script pauses 150 ms between players and retries HTTP 429 twice with backoff. Keep `--players`
modest (50 is usually enough) and do not run several scans at once with the same token.
