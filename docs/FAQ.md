# FAQ

### How do I start the bot?

Open **MuMu Player** with **Clash Royale**, open the **ClashRoyale AI** window, press
**Start consoles**, then press **Play**. That is the whole flow. The bot joins battles and plays
cards by itself.

For non-stop play choose **Play again → Keep playing without stopping**. Press **Stop** to finish
the current battle and stop.

### How do I report a problem or contact the author?

Open an issue on GitHub, or message **[@OGshizik](https://t.me/OGshizik)** on Telegram for problems,
cooperation or setup help. For bugs, include the battle log and your MuMu settings (root on,
900 × 2000 at 300 DPI).

### The battle is not played: "the free version is not downloaded yet"

That is the first-run state, not a crash. The free model is **not bundled inside the exe** — it is a
one-time download to `%LOCALAPPDATA%\Clash AI\local-model`:

1. Open the **Main** tab and find **Play free: one download first**.
2. Press **Download and play** and keep the window open until it reaches **100%**.
3. Then press **Start consoles**, and **Play**.

It needs internet and about 1 GB of free disk space (the model itself is ~100 MB, plus the runtime).
If the download fails, free some space, check the connection and press **Try again**. If the button
is missing entirely, the server is not offering the free model to that machine right now — restart
the app and press **Check my Clash AI**.

### Why root and the 900 × 2000 screen?

The build is tested with **root enabled** inside MuMu and a custom portrait screen of
**900 × 2000 at 300 DPI**. Root lets ADB access the emulator reliably; the fixed frame keeps tap
coordinates and the arena crop stable. Different sizes or DPI can shift taps, so change them back
before reporting a placement bug.

### Do I need an account, key or subscription?

No. The local free build runs without an account, activation key or cloud server. The optional
Clash Royale API token is only used to show opponent decks in the log and to split telemetry by
archetype.

### Is the .exe in this repository?

No. This repository contains the open analytics, tooling and documentation. The Windows build is
distributed separately by the project author; see [NOTICE.md](../NOTICE.md).

### Does the bot learn from the official API?

No, and it cannot. The official API returns decks, battle logs and leaderboards — **not placement
coordinates**. The bot uses the API for opponent intel and meta scans. The policy sees only cards
that have already been revealed, which is what it was trained on.

### Why is this build weaker than the paid one?

The free policy is intentionally the lighter model. That is the vendor's product decision. This
repository does not contain or reverse-engineer the paid weights.

### How many battles did you test?

The main session is **15 ladder battles: 10W-4L-1D (67%)**. Smaller smoke runs of 2–3 battles are
listed in [RESULTS.md](RESULTS.md). Fifteen battles are enough to check that the loop is stable, not
enough to claim a win rate.

### What is actually proven?

- the tap lands on the requested tile (**0.0 tiles** placement error);
- inference stays around **32 ms** per decision;
- the warm worker removes the **224 ms** cold decision;
- the 4-thread runtime cut missed turns from **34 to 15** in the A/B run.

Not proven: that the tuned runtime wins more battles than stock.

### Why is `frames.jsonl` empty?

In `PLAY_ONLY` the build may not expose arena frames through `/state`. Results, decks, timing and
placement accuracy are still recorded.

### The bot does nothing after pressing Play.

Check `adb devices` shows `emulator-5554`, bring Clash Royale to the main screen, then press Play
again. If the console says `health=unresolved`, it has not seen the arena yet.

### Can I get banned?

Automating battles may violate Supercell's Terms of Service and can lead to an account ban. Use it
at your own risk, ideally on an account you can afford to lose.

### Is this affiliated with Supercell or Clash AI?

No. It is a fan-made project. Clash Royale and Supercell are trademarks of Supercell Oy. The
repository does not redistribute the game, the paid product, its model weights or any leaked code.

### Which license applies?

The original code (tools, docs, samples) is MIT — see [LICENSE](../LICENSE). Third-party names and
game assets remain the property of their owners.

### Can I contribute data?

Yes — battle logs with tags removed are the most useful contribution. Run
`python tools/telemetry.py --out telemetry/run --games 20`, strip opponent tags, and open an issue
with the `telemetry.json` and `report.md`.
