<div align="center">
  <img src="assets/banner.svg" alt="ClashRoyale AI" width="100%">

  <h1>ClashRoyale AI</h1>

  <p><strong>Start consoles → Play. The bot plays Clash Royale on MuMu Player by itself.</strong></p>

  <p>
    <a href="https://github.com/topics/clash-royale"><img alt="Clash Royale" src="https://img.shields.io/badge/Clash%20Royale-bot-7c3aed"></a>
    <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D4?logo=windows&logoColor=white">
    <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white">
    <img alt="License" src="https://img.shields.io/badge/license-MIT-2ea44f">
    <img alt="Local" src="https://img.shields.io/badge/runs-100%25%20locally-0ea5e9">
  </p>

  <p>
    <a href="#quick-start">Quick start</a> ·
    <a href="README.ru.md">Русский</a> ·
    <a href="#features">Features</a> ·
    <a href="#verified-results">Results</a> ·
    <a href="#how-it-works">How it works</a> ·
    <a href="docs/">Docs</a>
  </p>
  <p>
    <strong>Problems, cooperation, help:</strong> <a href="https://t.me/OGshizik">Telegram @OGshizik</a>
  </p>
</div>

---

## Quick start

Four steps after a one-time MuMu setup. No account, no key, no cloud server — everything runs on your PC.

**Before the first run, configure MuMu once:**

1. **Root:** MuMu Player → **Device settings** → **Developer options** → enable **Root**.
2. **Screen:** MuMu Player → **Display** → **Custom resolution** → width **900**, height **2000**, DPI **300**.
3. Restart the emulator so both settings apply.

> The build is tested with exactly this portrait frame (900 × 2000 at 300 DPI). Other sizes or DPI
> can shift tap coordinates and the arena crop.

| # | Step | What happens |
|---|------|--------------|
| **1** | Open **MuMu Player** and launch **Clash Royale** | The bot plays through the emulator, not a phone. |
| **2** | Open **ClashRoyale AI** (the local Windows build) | A window with the battle log, latency and score appears. |
| **3** | Press **Start consoles** | The bot connects to MuMu over ADB and loads the policy on your CPU. |
| **4** | Press **Play** | The bot starts battles on its own and plays every card itself. |

> **Want non-stop play?** In the window choose **Play again → Keep playing without stopping**.
> To stop after the current battle, press **Stop** — the bot finishes the battle and does not start a new one.

<p align="center">
  <img src="assets/metrics.svg" alt="Measured on 15 ladder battles: 67% win rate, 32 ms per decision, 0.0 tiles placement error" width="100%">
</p>

> **Runtime note.** This repository is the open analytics, tooling and documentation layer.
> The Windows build itself is distributed separately by the project author and is **not** hosted here
> (see [NOTICE.md](NOTICE.md)). If you already have the build, the MuMu setup and the four steps
> above are all you need.

---

## Features

- **One-click autoplay.** Start consoles, press Play — the bot reads the arena, picks a card, picks
  a tile and taps. It keeps playing battle after battle.
- **100% local inference.** The policy runs on your CPU through MuMu's ADB bridge. There is no
  account, activation key or remote server in the loop.
- **Opponent-deck intel (optional).** With a free Clash Royale API token the bot writes the
  opponent's equipped deck into the battle log, so the report can group results by archetype.
- **Real battle telemetry.** `tools/telemetry.py` records every play, latency, placement error,
  missed turns and the final score, then builds a win-rate report by opponent archetype.
- **Top-ladder meta scanner.** `tools/meta_scan.py` reads the Path of Legends leaderboard and counts
  what the strongest players actually use.
- **Tuned runtime.** Four inference threads and a pre-warmed worker cut the first decision from
  **224 ms to 2 ms** and reduced missed turns in the A/B run from **34 to 15**.
- **Honest numbers.** Every claim below comes from real ladder logs stored in this repository.

---

## Verified results

### Battle session (15 ladder battles)

| Opponent archetype | Battles | W | L | D | Win rate |
|---|---:|---:|---:|---:|---:|
| Bait / swarm | 6 | 3 | 3 | 0 | 50% |
| Control (P.E.K.K.A, Graveyard) | 4 | 3 | 0 | 1 | 75% |
| Cycle (Hog, Miner) | 2 | 1 | 1 | 0 | 50% |
| Bridge spam | 1 | 1 | 0 | 0 | 100% |
| No deck intel | 2 | 2 | 0 | 0 | 100% |
| **Total** | **15** | **10** | **4** | **1** | **67%** |

All four losses were **0–1**: close games, no blowouts. The weak spot is bait/swarm decks that combine
splash damage (Witch, Wizard) with skeleton army / barbarians. Six battles is a hint, not proof.

### Runtime measurements (medians)

| Metric | Before tuning | After tuning | Notes |
|---|---:|---:|---|
| Cold decision | 224 ms | **2 ms** | worker warm-up |
| Missed turns (A/B, 7 events) | 34 | **15** | same policy, tuned runtime |
| Inference per decision | 37 ms | **32 ms** | 4 CPU threads |
| Placement error | 0.0 tiles | **0.0 tiles** | asked vs. actual tile |
| Late plays | 3 ticks | **3 ticks** | p90 5 |
| Frame age | 14 ms | **12 ms** | ADB capture |

> Small samples. The tuning improvements (latency, missed turns) are measured and repeatable.
> The win rate is **not** proven to be higher than stock — 3 to 15 battles cannot show that.

---

## Opponent-deck intel (optional)

The official Clash Royale API exposes decks, battle logs and leaderboards — **not placements**.
That is exactly how this project uses it: as intel for the log and the report, never as an input to
the policy (the model was trained on revealed cards only; feeding a full deck without retraining
would be out of distribution).

1. Create a key at <https://developer.clashroyale.com>. Whitelist the IP **45.79.218.79**
   (the RoyaleAPI proxy the app talks through).
2. Save it as one line in
   `%LOCALAPPDATA%\Clash AI\build\cr_api_token.txt`.
3. Restart the bot. The battle log will show:

   ```text
   opponent #TAG Name (2690 trophies), equipped deck per API:
   Prince, P.E.K.K.A, Valkyrie, Skeleton Dragons, Goblin Barrel, Wizard, Mini P.E.K.K.A, Baby Dragon
   ```

4. Run the telemetry recorder (below) — the report now splits results by archetype.

Without a token everything still works; battles are simply grouped under `unknown`.

---

## Telemetry

Record a session (stop after N battles or T seconds):

```powershell
python tools/telemetry.py --out telemetry/run --games 10 --seconds 7200
```

Re-analyse an existing folder without touching the bot:

```powershell
python tools/telemetry.py --report telemetry/run
```

Output files:

| File | Contents |
|---|---|
| `lines.jsonl` | deduplicated console log lines (plays, results, latency, decks) |
| `frames.jsonl` | state snapshots when the build exposes them |
| `battles.jsonl` | one row per battle: result, plays, opponent deck, archetype |
| `telemetry.json` | aggregates: win rate by archetype, timing, placement error |
| `report.md` | human-readable report |

Example from the 15-battle session: [samples/run20/report.md](samples/run20/report.md).

---

## Top-ladder meta scan

```powershell
python tools/meta_scan.py --players 50 --out meta/2026-12-06
python tools/meta_scan.py --from-json meta/2026-12-06/meta.json --out meta/2026-12-06
```

Result on **2026-12-06** — 50 Path of Legends players, **1107 ranked battles**:

| What the top plays | Battles | Win rate |
|---|---:|---:|
| Bait | 383 | 64% |
| Beatdown | 216 | 68% |
| Cycle | 207 | 65% |
| Other | 160 | 69% |
| Siege | 57 | 70% |
| Bridge spam | 45 | 69% |
| Control | 39 | 72% |

| Opponent archetype | Battles | Top-player win rate |
|---|---:|---:|
| Bait | 327 | 70% |
| Cycle | 206 | 67% |
| **Beatdown** | 173 | **60%** |
| Control | 137 | 77% |
| Bridge spam | 115 | 65% |
| **Other / off-meta** | 86 | **52%** |
| Siege | 61 | 67% |

Top cards: **Knight 40%**, **Cannon 35%**, **Skeletons 34%**, **Arrows 27%**, **Princess 22%**.
Full report: [samples/meta/meta.md](samples/meta/meta.md).

Even the best players win least against **beatdown** and **off-meta** decks — the same rows worth
watching in our own telemetry.

---

## How it works

<p align="center">
  <img src="assets/architecture.svg" alt="Architecture: MuMu Player → local console → SFNet policy → taps; telemetry and API intel on the side" width="100%">
</p>

1. **MuMu Player + Clash Royale** render the game. ADB is the only bridge — no screen scraping of a
   physical phone, no cloud gaming.
2. A **local console** (`127.0.0.1:8851`) reads the arena state, runs the policy and sends taps back
   through ADB.
3. The **SFNet policy** scores legal card + tile pairs on the CPU and picks one. Four threads and a
   warm worker keep a decision around **32 ms**.
4. **Telemetry** is a sidecar: it polls the console API and joins battle results with opponent decks.
5. **Meta scans** use the official API separately and never touch a live battle.

Read more in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Repository layout

```text
ClashRoyale-AI/
├─ README.md               English README (this file)
├─ README.ru.md            Russian README
├─ assets/                 banner, architecture and metric graphics (SVG)
├─ docs/                   setup, architecture, telemetry, results, meta, roadmap
├─ tools/
│  ├─ telemetry.py         battle recorder + per-archetype report
│  ├─ meta_scan.py         Path of Legends meta scanner
│  ├─ eval_watch.py        long-running eval recorder
│  └─ compare_eval.py      A/B comparison of two eval folders
├─ samples/
│  ├─ run20/               anonymised 15-battle telemetry report
│  └─ meta/                anonymised top-ladder meta report
├─ NOTICE.md               what is and is not distributed here
└─ LICENSE                 MIT (original code only)
```

---

## Limitations, honestly

- **The official API cannot teach placements.** It returns decks and results, not coordinates. Any
  project claiming to "learn placements from the API" is guessing.
- **The free policy is weaker than the paid one.** That is the vendor's design, not a bug here.
- **Small samples.** The 15-battle run is a smoke test for stability, not a scientific win-rate.
- **In `PLAY_ONLY` mode the build may not expose arena frames**, so `frames.jsonl` can be empty;
  decks, results, timings and placement accuracy are still recorded.
- **Botting can violate Supercell's Terms of Service.** Use at your own risk.

---

## Roadmap

- [ ] 50+ battle sessions per archetype to turn hints into statistics.
- [ ] Convert recorded frames into training samples (needs a richer state export).
- [ ] Fine-tune the policy on strong-player replays (blocked: no replay dataset with placements).
- [ ] Optional full-deck observation model, trained with `DECK_OPP` instead of injecting it at runtime.
- [ ] One-command HTML dashboard on top of `telemetry.json`.

See [docs/ROADMAP.md](docs/ROADMAP.md) and [docs/RESULTS.md](docs/RESULTS.md).

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Start consoles` does nothing | Make sure MuMu is running and ADB is enabled; check `adb devices` shows `emulator-5554`. |
| `The battle is not played: the free version is not downloaded yet` | First run only: press **Download and play** on the Main tab, wait for 100%, then **Start consoles → Play**. Needs internet and about 1 GB free disk. |
| Taps land on the wrong tile | MuMu is not at **root on** + **900 × 2000, 300 DPI**. Fix both and restart the emulator. |
| Console is up but `health=unresolved` | The bot has not seen the arena yet. Open Clash Royale to the main screen, then press Play. |
| Autoplay stops after a battle | Set **Play again → Keep playing without stopping**. |
| No opponent deck in the log | The API token is missing, expired, or not whitelisted for `45.79.218.79`. |
| `frames.jsonl` is empty | Normal in `PLAY_ONLY`; the build does not expose arena frames there. |
| Telemetry says `errors=0` but no battles | The bot is idle. Press Play or check that a battle is actually running. |

More in [docs/SETUP.md](docs/SETUP.md).

---

## Disclaimer

This is a fan-made project. **Clash Royale** and **Supercell** are trademarks of Supercell Oy.
This project is not affiliated with, endorsed by, or sponsored by Supercell. It does not contain or
redistribute the game, the paid Clash AI product, its model weights, or any leaked source code.

Automating battles may violate Supercell's Terms of Service and can lead to an account ban.
You run this software at your own risk.

The original code in this repository is released under the [MIT License](LICENSE).
