# Setup and daily use

## Requirements

| Item | What you need |
|---|---|
| OS | Windows 10 or 11, 64-bit |
| Emulator | MuMu Player 12 with **Clash Royale** installed |
| Root | enabled in MuMu: **Device settings → Developer options → Root** |
| Screen | custom resolution **900 × 2000**, DPI **300** |
| ADB | enabled in MuMu (the app ships its own `adb`) |
| Runtime | the local **ClashRoyale AI** Windows build |
| Python (optional) | 3.10+ for the tools in `tools/` — standard library only |

No account, no activation key and no cloud server are required for the free local build.

## First run

1. **Configure MuMu once.**
   - **Root:** MuMu Player → **Device settings** → **Developer options** → enable **Root**.
   - **Screen:** MuMu Player → **Display** → **Custom resolution** → width **900**, height **2000**,
     DPI **300**.
   - Restart the emulator so both settings apply.
2. **Open MuMu Player** and start **Clash Royale**. Leave the game on the main screen.
3. **Open ClashRoyale AI.** The window shows the battle log, latency, score and the device list.
4. Press **Start consoles**.
   - The app connects to MuMu over ADB.
   - The policy is loaded on your CPU.
   - In the log you should see a line like `policy:Standard Free Version loaded ... ARMED`.
5. Press **Play**. The bot joins a battle and plays by itself.
6. For a long session, set **Play again → Keep playing without stopping**.

To stop: press **Stop**. The current battle finishes and no new battle starts.

> Why these values: the build was tested at 900 × 2000 and 300 DPI. A different frame changes the
> tap mapping and the arena crop, which can make the bot play on the wrong tiles.

## Console API

The app exposes a small local HTTP API on `127.0.0.1:8851` (the port can change if several
consoles run; check the window).

| Endpoint | Purpose |
|---|---|
| `GET /state` | current arena snapshot (when the build exposes it) |
| `GET /api/report_log` | mode, autoplay state, health and the battle log |
| `GET /api/bot?action=...` | start / stop the bot |
| `GET /api/mode` | current mode (`play`, `off`, ...) |
| `GET /api/autoplay?mode=off` | stop starting new battles, finish the current one |
| `GET /api/autoplay?mode=games&target=N` | play N battles, then stop |
| `GET /api/temperature` | policy sampling temperature |

Quick health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8851/api/report_log |
  Select-Object mode, status, health, autoplay
```

## Opponent deck intel

1. Create a key at <https://developer.clashroyale.com>.
2. Whitelist the IP **45.79.218.79** (RoyaleAPI proxy).
3. Save the key as one line:

   ```text
   %LOCALAPPDATA%\Clash AI\build\cr_api_token.txt
   ```

4. Restart the app. After the next battle the log contains:

   ```text
   opponent #TAG Name (2690 trophies), equipped deck per API: ...
   ```

The deck goes to the log and the report only. The policy input does not change.

## Recording a session

```powershell
python tools/telemetry.py --out telemetry/run --games 10 --seconds 7200
```

Stop conditions: whichever comes first — 10 finished battles or 7200 seconds.
The recorder only reads the local API; it never sends taps.

Reports are written to `telemetry/run/report.md` and `telemetry/run/telemetry.json`.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `Start consoles` does nothing | MuMu is not running or ADB is off. Check `adb devices` shows `emulator-5554`. |
| `The battle is not played: the free version is not downloaded yet` | The one-time model download has not finished. Main → **Download and play**, wait for 100%, then Start consoles → Play. |
| Taps land on the wrong tile | MuMu must have root enabled and the screen at **900 × 2000, 300 DPI**; restart the emulator after changing them. |
| `health=unresolved` | The console has not seen the arena. Bring Clash Royale to the main screen, then Play. |
| `console not up` when polling | The app is still starting. The console usually listens ~30–90 s after launch. |
| Autoplay stops after one battle | Set **Play again → Keep playing without stopping**. |
| No opponent deck | Token missing, expired, or not whitelisted for `45.79.218.79`. |
| `frames.jsonl` empty | Normal in `PLAY_ONLY`; this build does not expose arena frames there. |
| Battle log repeats lines | The API returns a rolling window; the recorder deduplicates by count and text. |

## Safety

- Stop only the **ClashRoyale AI** processes. Do not kill MuMu or Clash Royale.
- The tools are read-only: they poll HTTP endpoints and write files under `telemetry/` or `meta/`.
- The token file lives outside the repository. Never commit it.
